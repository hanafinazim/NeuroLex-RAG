import json
import numpy as np
import chromadb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CHUNKS_FILE = ROOT / "data" / "processed" / "chunks_400.jsonl"
VECTORS_FILE = ROOT / "data" / "processed" / "vectors_400.npy"
DB_PATH = ROOT / "data" / "chroma"

print("Chargement des chunks...")
with CHUNKS_FILE.open("r", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f if line.strip()]

print("Chargement des vecteurs...")
vectors = np.load(VECTORS_FILE)

if len(chunks) != len(vectors):
    raise ValueError("Le nombre de chunks ne correspond pas au nombre de vecteurs.")

client = chromadb.PersistentClient(path=str(DB_PATH))

collection = client.get_or_create_collection(
    name="nutrition_chunks",
    metadata={"hnsw:space": "cosine"}
)

print("Indexation dans ChromaDB...")

BATCH_SIZE = 500

for start in range(0, len(chunks), BATCH_SIZE):
    batch_chunks = chunks[start:start + BATCH_SIZE]
    batch_vectors = vectors[start:start + BATCH_SIZE]

    collection.upsert(
        ids=[c["chunk_id"] for c in batch_chunks],
        embeddings=batch_vectors.tolist(),
        documents=[c["text"] for c in batch_chunks],
        metadatas=[
            {
                "document_id": c["document_id"],
                "title": c["title"],
                "organization": c["organization"],
                "publication_date": c["publication_date"],
                "category": c["category"],
                "language": c["language"],
                "source_url": c["source_url"],
                "page": c["page"] if c["page"] is not None else -1
            }
            for c in batch_chunks
        ]
    )

    print(f"{min(start + BATCH_SIZE, len(chunks))}/{len(chunks)}")

print("\nIndexation terminee.")
print("Nombre de chunks indexes :", collection.count())
print("Base ChromaDB :", DB_PATH)
