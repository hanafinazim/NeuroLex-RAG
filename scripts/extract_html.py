
from pathlib import Path
from bs4 import BeautifulSoup


# 1. Définir les chemins du projet
PROJECT_DIR = Path(__file__).resolve().parent.parent

HTML_DIR = PROJECT_DIR / "data" / "raw" / "html"
OUTPUT_DIR = PROJECT_DIR / "data" / "processed"


# 2. Créer le dossier de sortie
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 3. Parcourir tous les fichiers HTML
for html_file in sorted(HTML_DIR.glob("DOC*.html")):

    print(f"\nExtraction de : {html_file.name}")

    # Lire le fichier HTML
    html_content = html_file.read_text(
        encoding="utf-8",
        errors="replace"
    )

    soup = BeautifulSoup(html_content, "html.parser")

    # 4. Identifier le contenu principal

    # Cas du site ANSES (DOC002)
    article = soup.find(
        "article",
        class_="article-scientifique"
    )

    # Cas du site Manger Bouger (DOC004)
    if article is None:
        article = soup.find(
            "div",
            id="lexicon_content"
        )

    # Cas du site OMS (DOC005)
    if article is None:
        article = soup.find(
            "article",
            class_="sf-detail-body-wrapper"
        )

    # Si aucun contenu principal n'est trouvé
    if article is None:
        print("Contenu principal introuvable : document ignoré.")
        continue

    # 5. Récupérer le titre avant le nettoyage
    title_element = article.find("h1") or soup.find("h1")

    if title_element:
        title = title_element.get_text(" ", strip=True)
    else:
        title = html_file.stem

    # 6. Supprimer les éléments inutiles
    for element in article.find_all(
        [
            "script",
            "style",
            "nav",
            "button",
            "svg",
            "iframe",
            "video"
        ]
    ):
        element.decompose()

    # Supprimer les éléments de partage et de navigation
    for element in article.select(
        ".social-share, .share, .article-share, "
        ".print, .anchor-list, .article-toc"
    ):
        element.decompose()

    # 7. Extraire et nettoyer le texte
    text = article.get_text(
        separator="\n",
        strip=True
    )

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    clean_text = "\n".join(lines)

    # 8. Créer le fichier TXT correspondant
    output_file = OUTPUT_DIR / f"{html_file.stem}.txt"

    output_file.write_text(
        f"{title}\n\n{clean_text}",
        encoding="utf-8"
    )

    # 9. Afficher le bilan
    print("Titre :", title)
    print("Nombre de caractères :", len(clean_text))
    print("Nombre de lignes :", len(lines))
    print("Fichier créé :", output_file.name)


print("\nExtraction HTML terminée !")
