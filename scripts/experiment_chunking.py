import json
import re
from pathlib import Path

METADATA_FILE = Path("data/metadata.json")
INPUT_DIR = Path("data/processed")

CONFIGS = [
    (150, 30),
    (400, 80),
    (1000, 200)
]


def split_text(text, size, overlap):
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + size, len(text))

        if end < len(text):
            split_at = text.rfind(" ", start, end)
            if split_at > start + size // 2:
                end = split_at

        content = text[start:end].strip()

        if content:
            chunks.append(content)

        if end >= len(text):
            break

        start = max(end - overlap, start + 1)

    return chunks


def extract_sections(text):
    parts = re.split(r"--- Page (\d+) ---", text)

    if len(parts) > 1:
        sections = []
        for i in range(1, len(parts), 2):
            page = int(parts[i])
            content = parts[i + 1].strip()
            if content:
                sections.append((page, content))
        return sections

    return [(None, text.strip())]


def main():
    metadata = json.loads(
        METADATA_FILE.read_text(encoding="utf-8")
    )

    for size, overlap in CONFIGS:
        output_file = INPUT_DIR / f"chunks_{size}.jsonl"
        all_chunks = []

        for document in metadata:
            doc_id = document["id"]
            prefix = Path(document["file"]).stem
            text_file = INPUT_DIR / f"{prefix}.txt"

            if not text_file.exists():
                print(f"Missing: {doc_id}")
                continue

            text = text_file.read_text(encoding="utf-8")
            sections = extract_sections(text)
            number = 0

            for page, section in sections:
                for content in split_text(section, size, overlap):
                    number += 1
                    all_chunks.append({
                        "chunk_id": f"{doc_id}_CH{number:05d}",
                        "document_id": doc_id,
                        "title": document["title"],
                        "organization": document["organization"],
                        "publication_date": document.get("publication_date"),
                        "category": document.get("category"),
                        "language": document.get("language"),
                        "source_url": document.get("source_url"),
                        "page": page,
                        "text": content
                    })

        with output_file.open("w", encoding="utf-8") as f:
            for chunk in all_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

        lengths = [len(c["text"]) for c in all_chunks]
        docs = len(set(c["document_id"] for c in all_chunks))

        print(f"\n===== SIZE {size} / OVERLAP {overlap} =====")
        print(f"Documents: {docs}/{len(metadata)}")
        print(f"Chunks: {len(all_chunks)}")

        if lengths:
            print(f"Min: {min(lengths)}")
            print(f"Average: {sum(lengths) // len(lengths)}")
            print(f"Max: {max(lengths)}")

        print(f"File: {output_file}")


if __name__ == "__main__":
    main()
