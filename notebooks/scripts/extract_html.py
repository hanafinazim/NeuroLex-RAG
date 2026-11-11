
from pathlib import Path
from bs4 import BeautifulSoup


# 1. Définir le chemin du fichier HTML
PROJECT_DIR = Path(__file__).resolve().parent.parent

HTML_FILE = (
    PROJECT_DIR
    / "data"
    / "raw"
    / "html"
    / "DOC002_references_nutritionnelles.html"
)

# 2. Lire le fichier HTML
with open(HTML_FILE, "r", encoding="utf-8") as file:
    html_content = file.read()

# 3. Analyser le HTML
soup = BeautifulSoup(html_content, "html.parser")

# 4. Identifier l'article scientifique
article = soup.find("article", class_="article-scientifique")

if article is None:
    raise ValueError("Article scientifique introuvable.")

# 5. Supprimer les éléments inutiles
for element in article.find_all(
    ["nav", "script", "style", "button"]
):
    element.decompose()

# 6. Extraire le titre
title = article.find("h1")

if title:
    title = title.get_text(" ", strip=True)
else:
    title = "Titre inconnu"

# 7. Extraire le texte
text = article.get_text(separator="\n", strip=True)

# 8. Enregistrer le texte nettoyé
OUTPUT_DIR = PROJECT_DIR / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "DOC002_references_nutritionnelles.txt"

OUTPUT_FILE.write_text(
    f"{title}\n\n{text}",
    encoding="utf-8"
)

# 9. Afficher le résultat
print("Extraction terminée !")
print("Titre :", title)
print("Nombre de caractères :", len(text))
print("Fichier enregistré :", OUTPUT_FILE)
