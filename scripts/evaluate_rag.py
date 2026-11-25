
import json
import requests
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "data" / "processed" / "evaluation_results.json"
API_URL = "http://127.0.0.1:8000/chat"

questions = [
    ("Q01", "Quelles sont les recommandations alimentaires générales destinées aux adultes ?", "DOC001"),
    ("Q02", "Quelles recommandations sont formulées concernant la consommation de fruits et légumes chez les adultes ?", "DOC001"),
    ("Q03", "Qu'est-ce qu'une référence nutritionnelle et à quoi sert-elle ?", "DOC002"),
    ("Q04", "Quels sont les différents types de références nutritionnelles présentés par l'ANSES ?", "DOC002"),
    ("Q05", "Quelles recommandations alimentaires sont formulées pour les enfants et les adolescents de 4 à 17 ans ?", "DOC004"),
    ("Q06", "À quelle fréquence est-il recommandé de consommer des légumes secs chez les enfants et adolescents ?", "DOC004"),
    ("Q07", "Quels sont les quatre principes fondamentaux d'une alimentation saine selon l'OMS ?", "DOC005"),
    ("Q08", "Quelle quantité minimale de fruits et légumes par jour est recommandée pour les personnes de plus de 10 ans par l'OMS ?", "DOC005"),
    ("Q09", "Quels travaux liés à la nutrition et à l'alimentation sont mentionnés dans le programme de travail 2024 de l'ANSES ?", "DOC003"),
    ("Q10", "Quel rôle joue l'évaluation des risques sanitaires dans les activités de l'ANSES liées à l'alimentation ?", "DOC003"),
]

results = []

for question_id, question, expected_document in questions:
    print(f"\nEvaluation {question_id}...")

    try:
        response = requests.post(
            API_URL,
            json={"question": question, "top_k": 10},
            timeout=300
        )
        response.raise_for_status()
        data = response.json()

        sources = data.get("sources", [])

        found_documents = list(dict.fromkeys(
            source.get("document_id") for source in sources
        ))

        document_found = expected_document in found_documents

        results.append({
            "id": question_id,
            "question": question,
            "expected_document": expected_document,
            "retrieved_documents": found_documents,
            "expected_document_found": document_found,
            "answer": data.get("answer", ""),
            "sources": sources,
            "status": "success"
        })

        print("Document attendu retrouve :", document_found)
        print("Documents recuperes :", found_documents)

    except Exception as error:
        results.append({
            "id": question_id,
            "question": question,
            "expected_document": expected_document,
            "status": "error",
            "error": str(error)
        })

        print("ERREUR :", error)

successful = [
    result for result in results
    if result["status"] == "success"
]

correct = sum(
    1 for result in successful
    if result["expected_document_found"]
)

report = {
    "date": datetime.now().isoformat(),
    "total_questions": len(questions),
    "successful_requests": len(successful),
    "expected_documents_found": correct,
    "retrieval_rate_percent": round(
        correct / len(questions) * 100, 2
    ),
    "results": results
}

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

OUTPUT.write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n========== BILAN ==========")
print("Questions :", len(questions))
print("Requetes reussies :", len(successful))
print("Documents attendus retrouves :", correct)
print("Taux de recuperation :", report["retrieval_rate_percent"], "%")
print("Rapport :", OUTPUT)
