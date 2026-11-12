import json
from pathlib import Path

docs = json.loads(Path("data/metadata.json").read_text(encoding="utf-8"))

champs = [
    "id", "title", "organization", "format",
    "language", "category", "file", "source_url", "license"
]

print("=== CONTROLE DES METADONNEES ===")

for doc in docs:
    doc_id = doc.get("id", "SANS ID")
    print(f"\n{doc_id}")

    for champ in champs:
        if not doc.get(champ):
            print(f"  CHAMP MANQUANT : {champ}")

    dossier = "pdf" if doc.get("format", "").upper() == "PDF" else "html"
    original = Path("data/raw") / dossier / str(doc.get("file", ""))

    if not original.is_file():
        print(f"  FICHIER ORIGINAL INTROUVABLE : {original}")

    textes = list(Path("data/processed").glob(f"{doc_id}*.txt"))
    if not textes:
        print("  FICHIER TXT INTROUVABLE")

print("\n=== FIN DU CONTROLE ===")
