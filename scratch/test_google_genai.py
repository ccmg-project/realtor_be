import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

from google import genai
from google.genai import types
from app.core.config import get_settings

settings = get_settings()
print("Gemini API Key exists:", bool(settings.gemini_api_key))

client = genai.Client(api_key=settings.gemini_api_key)

try:
    response = client.models.embed_content(
        model=settings.embedding_model,
        contents="Hello world",
        config=types.EmbedContentConfig(output_dimensionality=768)
    )
    vector = response.embeddings[0].values
    print("Embedding length with google-genai and output_dimensionality=768:", len(vector))
    print("First 5 values:", vector[:5])
except Exception as e:
    print("Error calling google-genai:", e)
