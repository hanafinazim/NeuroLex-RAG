from pathlib import Path
from pypdf import PdfReader


# 1. Définir les chemins
PROJECT_DIR = Path(__file__).resolve().parent.parent
PDF_DIR = PROJECT_DIR / "data" / "raw" / "pdf"
OUTPUT_DIR = PROJECT_DIR / "data" / "processed"


# 2. Créer le dossier de sortie
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 3. Parcourir tous les PDF
for pdf_file in PDF_DIR.glob("*.pdf"):

    print(f"\nExtraction de : {pdf_file.name}")

    reader = PdfReader(str(pdf_file))

    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""

        extracted_pages.append(
            f"\n--- Page {page_number} ---\n{page_text}"
        )

    full_text = "\n".join(extracted_pages)

    # 4. Enregistrer le texte
    output_file = OUTPUT_DIR / f"{pdf_file.stem}.txt"

    output_file.write_text(full_text, encoding="utf-8")

    print(f"Nombre de pages : {len(reader.pages)}")
    print(f"Nombre de caractères : {len(full_text)}")
    print(f"Fichier créé : {output_file.name}")


print("\nExtraction de tous les PDF terminée !")