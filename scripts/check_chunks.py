import json
from pathlib import Path
from collections import Counter

FILE = Path("data/processed/chunks.jsonl")

chunks = []
errors = []

with FILE.open(encoding="utf-8") as f:
    for line_number, line in enumerate(f, start=1):
        try:
            chunks.append(json.loads(line))
        except json.JSONDecodeError as e:
            errors.append(f"Ligne {line_number}: {e}")

ids = [c.get("chunk_id") for c in chunks]
duplicates = [k for k, v in Counter(ids).items() if v > 1]

empty = [c.get("chunk_id") for c in chunks if not c.get("text", "").strip()]
missing_metadata = [
    c.get("chunk_id") for c in chunks
    if not c.get("document_id") or not c.get("title")
]

lengths = [len(c.get("text", "")) for c in chunks]
by_document = Counter(c.get("document_id") for c in chunks)

print("===== CONTROLE DES CHUNKS =====")
print(f"Nombre total : {len(chunks)}")
print(f"Identifiants dupliqués : {len(duplicates)}")
print(f"Chunks vides : {len(empty)}")
print(f"Métadonnées manquantes : {len(missing_metadata)}")
print(f"Erreurs JSON : {len(errors)}")

if lengths:
    print(f"Taille minimale : {min(lengths)} caractères")
    print(f"Taille moyenne : {sum(lengths) // len(lengths)} caractères")
    print(f"Taille maximale : {max(lengths)} caractères")

print("\n===== REPARTITION PAR DOCUMENT =====")
for doc_id, count in sorted(by_document.items()):
    print(f"{doc_id}: {count}")

print("\n===== EXEMPLE DE CHUNK =====")
if chunks:
    print(json.dumps(chunks[0], indent=2, ensure_ascii=False))

if duplicates or empty or missing_metadata or errors:
    print("\nVERIFICATION : PROBLEMES DETECTES")
else:
    print("\nVERIFICATION : OK")
