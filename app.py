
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
METADATA_PATH = ROOT / "data" / "metadata.json"
CHUNKS_PATH = ROOT / "data" / "processed" / "chunks_400.jsonl"

st.set_page_config(
    page_title="NeuroLex-RAG",
    page_icon="🧠",
    layout="wide"
)


# ============================================================
# CHARGEMENT DES DONNEES
# ============================================================

@st.cache_data
def load_metadata():
    with METADATA_PATH.open("r", encoding="utf-8") as file:
        documents = json.load(file)

    if isinstance(documents, dict):
        documents = documents.get("documents", [])

    return pd.DataFrame(documents)


@st.cache_data
def load_chunks():
    if not CHUNKS_PATH.exists():
        return pd.DataFrame()

    return pd.read_json(
        CHUNKS_PATH,
        lines=True,
        encoding="utf-8"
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
        [
            "💬 Chatbot",
            "📊 Statistiques",
            "📈 Analyse"
        ]
    )

    st.divider()

    st.markdown("**Technologies**")
    st.write("• FastAPI")
    st.write("• ChromaDB")
    st.write("• Sentence Transformers")
    st.write("• Ollama / Qwen 2.5:3B")
    st.write("• Streamlit / Plotly")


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

    if st.button("Effacer la conversation"):
        st.session_state.messages = []
        st.rerun()


# ============================================================
# PAGE STATISTIQUES
# ============================================================

elif page == "📊 Statistiques":

    st.header("Statistiques du corpus documentaire")

    try:
        response = requests.get(
            f"{API_URL}/stats",
            timeout=10
        )

        response.raise_for_status()
        stats = response.json()

        df = load_metadata()

        col1, col2, col3 = st.columns(3)

        col1.metric("Documents", len(df))
        col2.metric("Chunks indexés", stats["total_chunks"])
        col3.metric(
            "Dimensions des vecteurs",
            stats["embedding_dimensions"]
        )

        st.divider()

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

                    fig.update_layout(height=450)

                    st.plotly_chart(
                        fig,
                        use_container_width=True
                    )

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

            st.subheader("Inventaire documentaire")

            st.dataframe(
                df,
                use_container_width=True
            )

        else:
            st.warning(
                "Aucun document trouvé dans les métadonnées."
            )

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
        st.error(f"Impossible de contacter l'API : {error}")
        st.info("Vérifiez que FastAPI est démarré.")

    except Exception as error:
        st.error(
            f"Impossible de charger les statistiques : {error}"
        )


# ============================================================
# PAGE ANALYSE
# ============================================================

elif page == "📈 Analyse":

    st.header("Analyse du corpus documentaire")

    st.write(
        "Cette page permet d'explorer la composition du corpus "
        "et la répartition des passages indexés."
    )

    try:
        documents = load_metadata()
        chunks = load_chunks()

        if documents.empty:
            st.warning("Aucun document disponible.")
            st.stop()

        if chunks.empty:
            st.warning(
                "Le fichier chunks_400.jsonl est introuvable ou vide."
            )
            st.stop()

        st.subheader("1. Répartition des documents par format")

        if "format" in documents.columns:

            format_counts = (
                documents["format"]
                .fillna("Non renseigné")
                .value_counts()
                .reset_index()
            )

            format_counts.columns = ["Format", "Nombre de documents"]

            fig_format = px.pie(
                format_counts,
                names="Format",
                values="Nombre de documents",
                hole=0.45,
                title="Répartition PDF / HTML"
            )

            st.plotly_chart(
                fig_format,
                use_container_width=True
            )

        st.divider()

        st.subheader("2. Répartition des documents par organisme")

        if "organization" in documents.columns:

            organization_counts = (
                documents["organization"]
                .fillna("Non renseigné")
                .value_counts()
                .reset_index()
            )

            organization_counts.columns = [
                "Organisme",
                "Nombre de documents"
            ]

            fig_org = px.bar(
                organization_counts,
                x="Organisme",
                y="Nombre de documents",
                color="Organisme",
                text="Nombre de documents",
                title="Documents par organisme source"
            )

            fig_org.update_layout(
                height=450,
                showlegend=False
            )

            st.plotly_chart(
                fig_org,
                use_container_width=True
            )

        st.divider()

        st.subheader("3. Nombre de chunks par document")

        if "document_id" in chunks.columns:

            chunk_counts = (
                chunks.groupby("document_id")
                .size()
                .reset_index(name="Nombre de chunks")
            )

            if "id" in documents.columns:
                chunk_counts = chunk_counts.merge(
                    documents[["id", "title"]],
                    left_on="document_id",
                    right_on="id",
                    how="left"
                )

                chunk_counts["Document"] = (
                    chunk_counts["document_id"]
                    + " — "
                    + chunk_counts["title"].fillna("")
                )

            else:
                chunk_counts["Document"] = chunk_counts["document_id"]

            chunk_counts = chunk_counts.sort_values(
                "Nombre de chunks",
                ascending=False
            )

            fig_chunks = px.bar(
                chunk_counts,
                x="Document",
                y="Nombre de chunks",
                text="Nombre de chunks",
                title="Volume de passages par document"
            )

            fig_chunks.update_layout(
                height=550,
                xaxis_tickangle=-45
            )

            st.plotly_chart(
                fig_chunks,
                use_container_width=True
            )

        st.divider()

        st.subheader("Indicateurs de l'analyse")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Documents analysés",
            len(documents)
        )

        col2.metric(
            "Chunks analysés",
            len(chunks)
        )

        col3.metric(
            "Organismes sources",
            documents["organization"].nunique()
            if "organization" in documents.columns
            else "Non disponible"
        )

        st.caption(
            "Les graphiques sont générés à partir des métadonnées "
            "et du fichier de chunks du corpus."
        )

    except Exception as error:
        st.error(f"Erreur pendant l'analyse du corpus : {error}")
