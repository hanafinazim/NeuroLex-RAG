
from pathlib import Path
from bs4 import BeautifulSoup


# 1. Définir les chemins du projet
PROJECT_DIR = Path(__file__).resolve().parent.parent

HTML_FILE = (
    PROJECT_DIR
    / "data"
    / "raw"
    / "html"
    / "DOC002_references_nutritionnelles.html"
)

OUTPUT_DIR = PROJECT_DIR / "data" / "processed"
OUTPUT_FILE = OUTPUT_DIR / "DOC002_references_nutritionnelles.txt"


# 2. Lire le fichier HTML
html_content = HTML_FILE.read_text(encoding="utf-8")

# 3. Analyser le HTML
soup = BeautifulSoup(html_content, "html.parser")

# 4. Identifier l'article scientifique
article = soup.find("article", class_="article-scientifique")

if article is None:
    raise ValueError("Article scientifique introuvable.")


# 5. Supprimer les éléments techniques et inutiles
for element in article.find_all(
    ["script", "style", "nav", "button", "svg", "iframe"]
):
    element.decompose()


# 6. Supprimer les zones de partage et les éléments sociaux
for element in article.select(
    ".social-share, .share, .article-share, .print"
):
    element.decompose()


# 7. Extraire le titre
title_element = article.find("h1")

if title_element:
    title = title_element.get_text(" ", strip=True)
else:
    title = "Titre inconnu"


# 8. Supprimer les éventuelles répétitions du titre
if title_element:
    title_element.decompose()


# 9. Supprimer les éléments de sommaire
for element in article.select(".anchor-list, .article-toc"):
    element.decompose()


# 10. Extraire le texte scientifique
text = article.get_text(separator="\n", strip=True)

# Nettoyer les lignes vides et les espaces
lines = [line.strip() for line in text.splitlines() if line.strip()]
clean_text = "\n".join(lines)


# 11. Créer le dossier de sortie
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 12. Enregistrer le résultat
OUTPUT_FILE.write_text(
    f"{title}\n\n{clean_text}",
    encoding="utf-8"
)


# 13. Afficher le bilan
print("Extraction HTML terminée !")
print("Titre :", title)
print("Nombre de caractères :", len(clean_text))
print("Nombre de lignes :", len(lines))
print("Fichier enregistré :", OUTPUT_FILE)
