from langchain_core.embeddings import Embeddings
from langchain_voyageai import VoyageAIEmbeddings

from assay.core.config import get_settings

EMBEDDING_DIMENSIONS = 1024


def get_embeddings() -> Embeddings:
    settings = get_settings()
    if settings.voyage_api_key is None:
        raise RuntimeError("VOYAGE_API_KEY is not set in backend/.env")
    return VoyageAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.voyage_api_key,
        output_dimension=EMBEDDING_DIMENSIONS,
    )
