import os
from dotenv import load_dotenv
from google import genai

workspace_root = "d:\\1.University\\DATN"
dotenv_path = os.path.join(workspace_root, ".env")
load_dotenv(dotenv_path)

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

response = client.models.embed_content(
    model="models/gemini-embedding-2",
    contents="Hello World"
)
vector = response.embeddings[0].values
print(f"Vector dimension for models/gemini-embedding-2: {len(vector)}")
