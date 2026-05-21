import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from mem0.embeddings.gemini import GeminiEmbedding
from app.core.config import get_settings

settings = get_settings()

config = {
    "api_key": settings.gemini_api_key,
    "model": settings.embedding_model,
}
embedder = GeminiEmbedding(config)
res = embedder.embed("Hello world")
print("Mem0 Gemini embedder model name:", embedder.model_name)
print("Mem0 Gemini embedding length:", len(res))
