import os
from dotenv import load_dotenv
from google import genai

workspace_root = "d:\\1.University\\DATN"
dotenv_path = os.path.join(workspace_root, ".env")
load_dotenv(dotenv_path)

api_key = os.getenv("GEMINI_API_KEY")
print(f"Using API Key: {api_key[:10]}...{api_key[-5:] if api_key else ''}")

client = genai.Client(api_key=api_key)
print("Listing models:")
for m in client.models.list():
    if "embed" in m.name:
        print(f"- Name: {m.name}")
        print(f"  Metadata: {m}")

