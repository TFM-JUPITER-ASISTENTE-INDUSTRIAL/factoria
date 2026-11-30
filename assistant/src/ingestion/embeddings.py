from collections.abc import Callable

from langchain_openai import OpenAIEmbeddings

from src.config.settings import AssistantSettings

# Recibe una lista de textos y devuelve un vector por cada uno, en el mismo orden.
Embedder = Callable[[list[str]], list[list[float]]]


def openai_embedder(settings: AssistantSettings) -> Embedder:
    """Vectorizador real: llama a la API de embeddings de OpenAI."""
    if not settings.openai_api_key:
        raise ValueError("Falta OPENAI_API_KEY en el entorno o en el archivo .env")
    client = OpenAIEmbeddings(model=settings.embedding_model, api_key=settings.openai_api_key)
    return client.embed_documents
