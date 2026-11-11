# NeuroLex-RAG

## Présentation du projet

NeuroLex-RAG est un projet de recherche et de développement d'un système de question-réponse basé sur l'approche RAG (Retrieval-Augmented Generation).

Le thème retenu pour ce projet est **Nutrition et alimentation**.

L'objectif est de constituer un corpus documentaire fiable à partir de sources institutionnelles, puis de préparer son exploitation pour répondre à des questions en s'appuyant sur les documents de référence.

## Objectifs

- Constituer un corpus documentaire sur la nutrition et l'alimentation.
- Collecter des documents provenant de sources institutionnelles.
- Extraire le contenu des fichiers PDF et HTML.
- Organiser les documents et leurs métadonnées.
- Préparer le corpus pour les futures étapes du système RAG.

## Sources documentaires

Le corpus initial comprend 17 documents provenant notamment de :

- Organisation mondiale de la Santé (OMS).
- Agence nationale de sécurité sanitaire de l'alimentation, de l'environnement et du travail (ANSES).
- Santé publique France.
- Organisation des Nations unies pour l'alimentation et l'agriculture (FAO).

Les documents traitent notamment des recommandations alimentaires, des références nutritionnelles, de la sécurité alimentaire, du Nutri-Score et des systèmes alimentaires.

## Structure du projet

```text
NeuroLex-RAG/
├── README.md
├── .gitignore
├── docs/
│   ├── cadrage.md
│   ├── sources.md
│   └── questions_validation.md
├── data/
│   ├── metadata.json
│   ├── raw/
│   │   ├── pdf/
│   │   └── html/
│   └── processed/
└── scripts/
    ├── extract_pdf.py
    └── extract_html.py
```

## Technologies utilisées

- Python
- PyMuPDF4LLM
- pypdf
- RapidOCR
- BeautifulSoup
- JSON
- Git

## État d'avancement

### Étape 1 — Cadrage, corpus et stratégie d'ingestion

- [x] Définition du thème.
- [x] Constitution du corpus documentaire initial.
- [x] Collecte de 17 documents PDF et HTML.
- [x] Extraction du contenu textuel.
- [x] Correction de l'extraction du document DOC017 avec OCR.
- [x] Création des métadonnées documentaires.
- [x] Premiers contrôles de qualité du corpus.
- [ ] Vérification complète des métadonnées et des licences.
- [ ] Finalisation de la documentation.

Les étapes suivantes du projet porteront sur la préparation avancée des données et la mise en place du système RAG.