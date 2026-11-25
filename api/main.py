
import json
import urllib.request
import urllib.error

import chromadb
import numpy as np

from pathlib import Path
from collections import defaultdict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent

DB_PATH = ROOT / "data" / "chroma"
CHUNKS_FILE = ROOT / "data" / "processed" / "chunks_400.jsonl"
VECTORS_FILE = ROOT / "data" / "processed" / "vectors_400.npy"

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
OLLAMA_MODEL = "qwen2.5:3b"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"

MAX_CONTEXT_CHARS = 9000
OLLAMA_TIMEOUT = 300

app = FastAPI(
    title="NeuroLex-RAG API",
    description="API de recherche semantique sur un corpus nutrition.",
    version="1.1.0"
)

client = chromadb.PersistentClient(path=str(DB_PATH))

collection = client.get_or_create_collection(
    name="nutrition_chunks",
    metadata={"hnsw:space": "cosine"}
)

model = None


# ============================================================
# MODELE D'EMBEDDING
# ============================================================

def get_model():
    global model

    if model is None:
        model = SentenceTransformer(MODEL_NAME)

    return model


# ============================================================
# MODELES DE REQUETES
# ============================================================

class IndexRequest(BaseModel):
    batch_size: int = Field(default=500, ge=1, le=2000)


class SearchRequest(BaseModel):
    question: str = Field(min_length=2)
    top_k: int = Field(default=5, ge=1, le=20)


class ChatRequest(BaseModel):
    question: str = Field(min_length=2)
    top_k: int = Field(default=5, ge=1, le=10)


# ============================================================
# DETECTION DU PUBLIC CONCERNE
# ============================================================

def detect_audience(question):
    """
    Détecte le public explicitement demandé.
    Si la question parle à la fois des adultes et des enfants,
    aucun filtrage n'est appliqué afin de permettre les comparaisons.
    """
    q = question.lower()

    pregnancy_terms = [
        "grossesse", "enceinte", "enceintes",
        "allaitement", "allaitante", "femme enceinte"
    ]
    child_terms = [
        "enfant", "enfants", "adolescent", "adolescents",
        "4-17 ans", "4 à 17 ans", "4-11 ans",
        "nourrisson", "nourrissons", "bébé", "bebe"
    ]
    adult_terms = [
        "adulte", "adultes", "personne adulte", "personnes adultes"
    ]

    if any(term in q for term in pregnancy_terms):
        return "pregnancy"

    asks_about_children = any(term in q for term in child_terms)
    asks_about_adults = any(term in q for term in adult_terms)

    if asks_about_children and asks_about_adults:
        return None

    if asks_about_children:
        return "child"

    if asks_about_adults:
        return "adult"

    return None


# Exclusion des documents dont le titre indique clairement un public différent.
# Les documents généraux (OMS, ANSES, sécurité alimentaire, etc.) restent accessibles.
EXCLUDED_DOCUMENTS = {
    "adult": {
        "DOC004",  # Recommandations alimentaires pour les 4-17 ans
        "DOC007",  # Femmes enceintes ou allaitantes
        "DOC008",  # Guide pour les personnes âgées
        "DOC011",  # Diversification alimentaire du jeune enfant
        "DOC015",  # Alimentation et développement des enfants
        "DOC020"   # Guide pour les parents d'enfants de 4 à 11 ans
    },
    "child": {
        "DOC001",  # Recommandations spécifiques aux adultes
        "DOC007",  # Femmes enceintes ou allaitantes
        "DOC008"   # Guide pour les personnes âgées
    },
    "pregnancy": {
        "DOC004",
        "DOC008",
        "DOC011",
        "DOC015",
        "DOC020"
    }
}


# ============================================================
# RECHERCHE SEMANTIQUE
# ============================================================

def retrieve_passages(question, top_k=5):

    if collection.count() == 0:
        return []

    embedding_model = get_model()

    query_vector = embedding_model.encode(
        [question],
        normalize_embeddings=True
    )[0]

    # On récupère davantage de candidats pour compenser les exclusions
    # et permettre la diversification des sources.
    candidate_count = min(max(top_k * 6, 30), collection.count())

    results = collection.query(
        query_embeddings=[query_vector.tolist()],
        n_results=candidate_count,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    audience = detect_audience(question)
    excluded_ids = EXCLUDED_DOCUMENTS.get(audience, set())

    candidates = []

    for i, chunk_id in enumerate(results["ids"][0]):

        metadata = results["metadatas"][0][i]
        text = results["documents"][0][i]
        distance = float(results["distances"][0][i])

        # L'indexation stocke l'identifiant sous la clé document_id.
        document_id = metadata.get("document_id", "")

        # Exclure les documents explicitement consacrés à un autre public.
        if document_id in excluded_ids:
            continue

        candidates.append({
            "chunk_id": chunk_id,
            "text": text,
            "distance": distance,
            "document_id": document_id,
            "title": metadata.get("title", ""),
            "organization": metadata.get("organization", ""),
            "page": metadata.get("page", -1),
            "source_url": metadata.get("source_url", "")
        })

    # Les passages les plus proches sémantiquement sont prioritaires.
    candidates.sort(key=lambda x: x["distance"])

    # Diversification : limiter le nombre de passages par document.
    selected = []
    document_counts = defaultdict(int)

    MAX_PER_DOCUMENT = 3

    for candidate in candidates:

        document_id = candidate["document_id"]

        if document_counts[document_id] >= MAX_PER_DOCUMENT:
            continue

        selected.append(candidate)
        document_counts[document_id] += 1

        if len(selected) >= top_k:
            break

    return selected


# ============================================================
# PAGE D'ACCUEIL
# ============================================================

@app.get("/")
def home():

    return {
        "project": "NeuroLex-RAG",
        "status": "online",
        "documentation": "/docs"
    }


# ============================================================
# STATISTIQUES
# ============================================================

@app.get("/stats")
def stats():

    return {
        "collection": collection.name,
        "total_chunks": collection.count(),
        "embedding_model": MODEL_NAME,
        "embedding_dimensions": 384,
        "llm_model": OLLAMA_MODEL
    }


# ============================================================
# RECHERCHE
# ============================================================

@app.post("/search")
def search(request: SearchRequest):

    try:

        passages = retrieve_passages(
            request.question,
            request.top_k
        )

        return {
            "question": request.question,
            "results_count": len(passages),
            "results": passages
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur de recherche : {str(error)}"
        )


# ============================================================
# INDEXATION
# ============================================================

@app.post("/index")
def index(request: IndexRequest):

    try:

        with CHUNKS_FILE.open("r", encoding="utf-8") as f:
            chunks = [
                json.loads(line)
                for line in f
                if line.strip()
            ]

        vectors = np.load(VECTORS_FILE)

        if len(chunks) != len(vectors):
            raise ValueError(
                "Chunks et vecteurs incompatibles."
            )

        for start in range(0, len(chunks), request.batch_size):

            batch_chunks = chunks[
                start:start + request.batch_size
            ]

            batch_vectors = vectors[
                start:start + request.batch_size
            ]

            collection.upsert(
                ids=[
                    c["chunk_id"]
                    for c in batch_chunks
                ],
                embeddings=batch_vectors.tolist(),
                documents=[
                    c["text"]
                    for c in batch_chunks
                ],
                metadatas=[
                    {
                        "document_id": c["document_id"],
                        "title": c["title"],
                        "organization": c["organization"],
                        "publication_date": c["publication_date"],
                        "category": c["category"],
                        "language": c["language"],
                        "source_url": c["source_url"],
                        "page": (
                            c["page"]
                            if c["page"] is not None
                            else -1
                        )
                    }
                    for c in batch_chunks
                ]
            )

        return {
            "message": "Indexation terminee.",
            "indexed_chunks": collection.count()
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur d'indexation : {str(error)}"
        )


# ============================================================
# CHAT RAG
# ============================================================

@app.post("/chat")
def chat(request: ChatRequest):

    try:

        passages = retrieve_passages(
            request.question,
            request.top_k
        )

        if not passages:

            raise HTTPException(
                status_code=404,
                detail="Aucun passage pertinent trouve."
            )

        context_parts = []
        sources = []

        for passage in passages:

            page = passage["page"]

            page_label = (
                str(page)
                if page != -1
                else "non disponible"
            )

            context_parts.append(
                f"[{passage['document_id']}, page {page_label}]\n"
                f"Titre : {passage['title']}\n"
                f"Organisme : {passage['organization']}\n"
                f"Contenu : {passage['text']}"
            )

            sources.append({
                "chunk_id": passage["chunk_id"],
                "document_id": passage["document_id"],
                "title": passage["title"],
                "organization": passage["organization"],
                "page": page,
                "source_url": passage["source_url"],
                "distance": passage["distance"]
            })

        context = "\n\n".join(context_parts)

        # Limitation de la taille du contexte.
        context = context[:MAX_CONTEXT_CHARS]

        prompt = f"""
Tu es NeuroLex-RAG, un assistant specialise en nutrition.

REGLES STRICTES :

- Reponds uniquement avec les informations du CONTEXTE.
- N'utilise jamais tes connaissances generales.
- Respecte le public concerne par la question.
- Ne melange pas les recommandations pour adultes et enfants.
- Ne transforme pas une recommandation pour enfants en conseil pour adultes.
- Ne fabrique aucune information.
- Si une information est absente, indique-le clairement.
- Cite les identifiants des documents et les pages disponibles.
- Reponds clairement en francais.
- Structure la reponse avec des listes si necessaire.

QUESTION :
{request.question}

CONTEXTE :
{context}

REPONSE :
"""

        payload = {
            "model": OLLAMA_MODEL,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0,
                "num_predict": 500
            }
        }

        data = json.dumps(
            payload,
            ensure_ascii=False
        ).encode("utf-8")

        ollama_request = urllib.request.Request(
            OLLAMA_URL,
            data=data,
            headers={
                "Content-Type": "application/json"
            },
            method="POST"
        )

        with urllib.request.urlopen(
            ollama_request,
            timeout=OLLAMA_TIMEOUT
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        return {
            "question": request.question,
            "answer": result.get("response", "").strip(),
            "model": OLLAMA_MODEL,
            "sources": sources
        }

    except HTTPException:
        raise

    except urllib.error.URLError as error:

        raise HTTPException(
            status_code=503,
            detail=f"Ollama indisponible ou delai depasse : {error}"
        )

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Erreur interne : {str(error)}"
        )
