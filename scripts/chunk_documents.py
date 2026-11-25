import json
import re
from pathlib import Path

METADATA_FILE = Path("data/metadata.json")
INPUT_DIR = Path("data/processed")
OUTPUT_FILE = INPUT_DIR / "chunks.jsonl"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def split_text(text):
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))

        if end < len(text):
            split_at = text.rfind(" ", start, end)
            if split_at > start + CHUNK_SIZE // 2:
                end = split_at

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(end - CHUNK_OVERLAP, start + 1)

    return chunks


def extract_sections(text):
    parts = re.split(r"--- Page (\d+) ---", text)

    if len(parts) > 1:
        sections = []
        for i in range(1, len(parts), 2):
            page_number = int(parts[i])
            page_text = parts[i + 1].strip()
            if page_text:
                sections.append((page_number, page_text))
        return sections

    # Aucun marqueur de page : le document est traité en entier.
    return [(None, text.strip())]


def main():
    metadata = json.loads(
        METADATA_FILE.read_text(encoding="utf-8")
    )

    all_chunks = []
    missing_files = []
    empty_documents = []

    for document in metadata:
        doc_id = document["id"]
        prefix = Path(document["file"]).stem
        text_file = INPUT_DIR / f"{prefix}.txt"

        if not text_file.exists():
            missing_files.append(doc_id)
            print(f"{doc_id} : FICHIER TXT INTROUVABLE")
            continue

        text = text_file.read_text(encoding="utf-8")
        sections = extract_sections(text)

        chunk_number = 0

        for page_number, section_text in sections:
            for content in split_text(section_text):
                chunk_number += 1

                all_chunks.append({
                    "chunk_id": f"{doc_id}_CH{chunk_number:04d}",
                    "document_id": doc_id,
                    "title": document["title"],
                    "organization": document["organization"],
                    "publication_date": document.get("publication_date"),
                    "category": document.get("category"),
                    "language": document.get("language"),
                    "source_url": document.get("source_url"),
                    "page": page_number,
                    "text": content
                })

        if chunk_number == 0:
            empty_documents.append(doc_id)

        print(f"{doc_id} : {chunk_number} chunks")

    with OUTPUT_FILE.open("w", encoding="utf-8") as output:
        for chunk in all_chunks:
            output.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    documents_with_chunks = len({
        chunk["document_id"] for chunk in all_chunks
    })

    print("\n===== RESULTAT DU CHUNKING =====")
    print(f"Documents avec chunks : {documents_with_chunks}/{len(metadata)}")
    print(f"Chunks créés : {len(all_chunks)}")
    print(f"Fichier : {OUTPUT_FILE}")

    if missing_files:
        print(f"Fichiers manquants : {missing_files}")

    if empty_documents:
        print(f"Documents vides : {empty_documents}")


if __name__ == "__main__":
    main()
