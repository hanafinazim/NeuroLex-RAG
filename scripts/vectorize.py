import json
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "data" / "processed" / "chunks_400.jsonl"
OUTPUT = ROOT / "data" / "processed" / "vectors_400.npy"

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

print("Lecture des chunks...")
with INPUT.open("r", encoding="utf-8") as f:
    chunks = [json.loads(line) for line in f if line.strip()]

print("Nombre de chunks :", len(chunks))

texts = [chunk["text"] for chunk in chunks]

print("Chargement du modele...")
model = SentenceTransformer(MODEL_NAME)

print("Generation des embeddings...")
vectors = model.encode(
    texts,
    batch_size=32,
    show_progress_bar=True,
    convert_to_numpy=True,
    normalize_embeddings=True
)

np.save(OUTPUT, vectors)

print("Vectorisation terminee.")
print("Dimensions :", vectors.shape)
print("Fichier :", OUTPUT)
