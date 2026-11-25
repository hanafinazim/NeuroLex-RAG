
import json
from pathlib import Path

import requests
import streamlit as st
import pandas as pd
import plotly.express as px


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent
API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="NeuroLex-RAG",
    page_icon="🧠",
    layout="wide"
)


# ============================================================
# EN-TETE
# ============================================================

st.title("🧠 NeuroLex-RAG")
st.caption(
    "Assistant intelligent spécialisé en nutrition et alimentation"
)


# ============================================================
# NAVIGATION
# ============================================================

with st.sidebar:
    st.title("Navigation")

    page = st.radio(
        "Choisir une page",
        ["💬 Chatbot", "📊 Statistiques"]
    )

    st.divider()

    st.markdown("**Technologies**")
    st.write("• FastAPI")
    st.write("• ChromaDB")
    st.write("• Sentence Transformers")
    st.write("• Ollama / Qwen 2.5:3B")


# ============================================================
# PAGE CHATBOT
# ============================================================

if page == "💬 Chatbot":

    st.header("Assistant nutritionnel")

    st.write(
        "Posez vos questions à partir des documents "
        "scientifiques du corpus."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Affichage de l'historique
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message["role"] == "assistant":

                sources = message.get("sources", [])

                if sources:
                    st.markdown("**Sources documentaires**")

                    for source in sources:

                        document_id = source.get(
                            "document_id", "Document"
                        )
                        title = source.get(
                            "title", "Titre indisponible"
                        )

                        with st.expander(
                            f"{document_id} — {title}"
                        ):

                            st.write(
                                "Organisme :",
                                source.get(
                                    "organization", "Non renseigné"
                                )
                            )

                            page_number = source.get("page", -1)

                            st.write(
                                "Page :",
                                page_number
                                if page_number != -1
                                else "Non disponible"
                            )

                            source_url = source.get("source_url", "")

                            if source_url:
                                st.markdown(
                                    f"[Consulter le document]({source_url})"
                                )

    # Zone de saisie
    question = st.chat_input(
        "Posez votre question sur la nutrition..."
    )

    if question:

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Recherche dans les documents et génération de la réponse..."
            ):

                try:

                    # Récupération de 10 passages au lieu de 5
                    response = requests.post(
                        f"{API_URL}/chat",
                        json={
                            "question": question,
                            "top_k": 10
                        },
                        timeout=320
                    )

                    response.raise_for_status()
                    data = response.json()

                    answer = data.get(
                        "answer",
                        "Aucune réponse générée."
                    )

                    sources = data.get("sources", [])

                    st.markdown(answer)

                    # Affichage des sources
                    if sources:

                        st.markdown("**Sources documentaires**")

                        for source in sources:

                            document_id = source.get(
                                "document_id", "Document"
                            )
                            title = source.get(
                                "title", "Titre indisponible"
                            )

                            with st.expander(
                                f"{document_id} — {title}"
                            ):

                                st.write(
                                    "Organisme :",
                                    source.get(
                                        "organization", "Non renseigné"
                                    )
                                )

                                page_number = source.get("page", -1)

                                st.write(
                                    "Page :",
                                    page_number
                                    if page_number != -1
                                    else "Non disponible"
                                )

                                source_url = source.get("source_url", "")

                                if source_url:
                                    st.markdown(
                                        f"[Consulter le document]({source_url})"
                                    )

                    else:
                        st.warning(
                            "Aucune source documentaire retournée."
                        )

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    })

                except requests.exceptions.Timeout:

                    st.error(
                        "Le serveur met trop de temps à répondre. "
                        "Veuillez réessayer."
                    )

                except requests.exceptions.ConnectionError:

                    st.error(
                        "Impossible de contacter FastAPI. "
                        "Vérifiez que le serveur est démarré."
                    )

                except requests.RequestException as error:

                    st.error(
                        f"Erreur lors de la communication avec l'API : {error}"
                    )

                except Exception as error:

                    st.error(f"Erreur inattendue : {error}")

    # Effacer la conversation
    if st.button("Effacer la conversation"):

        st.session_state.messages = []
        st.rerun()


# ============================================================
# PAGE STATISTIQUES
# ============================================================

elif page == "📊 Statistiques":

    st.header("Statistiques du corpus documentaire")

    try:

        # Récupération des statistiques de l'API
        response = requests.get(
            f"{API_URL}/stats",
            timeout=10
        )

        response.raise_for_status()
        stats = response.json()

        # Chargement des métadonnées
        metadata_path = ROOT / "data" / "metadata.json"

        with metadata_path.open("r", encoding="utf-8") as file:
            documents = json.load(file)

        if isinstance(documents, dict):
            documents = documents.get("documents", [])

        df = pd.DataFrame(documents)

        # Indicateurs principaux
        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Documents",
            len(df)
        )

        col2.metric(
            "Chunks indexés",
            stats["total_chunks"]
        )

        col3.metric(
            "Dimensions des vecteurs",
            stats["embedding_dimensions"]
        )

        st.divider()

        # Graphiques
        if not df.empty:

            category_col = next(
                (
                    column
                    for column in ["category", "categorie"]
                    if column in df.columns
                ),
                None
            )

            format_col = next(
                (
                    column
                    for column in ["format", "file_type", "type"]
                    if column in df.columns
                ),
                None
            )

            left, right = st.columns(2)

            # Documents par catégorie
            if category_col:

                with left:

                    st.subheader("Documents par catégorie")

                    counts = (
                        df[category_col]
                        .fillna("Non renseigné")
                        .value_counts()
                    )

                    fig = px.pie(
                        values=counts.values,
                        names=counts.index,
                        hole=0.4
                    )

                    fig.update_layout(
                        height=450,
                        legend_title="Catégories"
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

            # Documents par format
            if format_col:

                with right:

                    st.subheader("Documents par format")

                    counts = (
                        df[format_col]
                        .fillna("Non renseigné")
                        .value_counts()
                    )

                    fig = px.bar(
                        x=counts.index,
                        y=counts.values,
                        labels={
                            "x": "Format",
                            "y": "Nombre de documents"
                        },
                        text=counts.values
                    )

                    fig.update_layout(height=450)

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

            # Inventaire documentaire
            st.subheader("Inventaire documentaire")

            st.dataframe(
                df,
                use_container_width=True
            )

        else:

            st.warning(
                "Aucun document trouvé dans les métadonnées."
            )

        # Configuration technique
        st.divider()

        st.subheader("Configuration technique")

        st.write(
            "Modèle d'embedding :",
            stats["embedding_model"]
        )

        st.write(
            "Base vectorielle :",
            stats["collection"]
        )

        st.write(
            "Modèle génératif :",
            stats.get("llm_model", "qwen2.5:3b")
        )

    except requests.RequestException as error:

        st.error(
            f"Impossible de contacter l'API : {error}"
        )

        st.info(
            "Vérifiez que FastAPI est démarré."
        )

    except Exception as error:

        st.error(
            f"Impossible de charger les statistiques : {error}"
        )
