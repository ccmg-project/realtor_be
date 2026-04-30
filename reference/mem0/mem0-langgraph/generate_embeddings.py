import os

from langchain_google_genai import GoogleGenerativeAIEmbeddings


_embeddings = GoogleGenerativeAIEmbeddings(model=os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2"))


async def generate_embeddings(strings: list[str]):
    return [_embeddings.embed_query(text) for text in strings]
