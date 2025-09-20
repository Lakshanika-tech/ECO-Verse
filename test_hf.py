# test_hf.py — quick connectivity + token test for Hugging Face
import os, requests
from dotenv import load_dotenv

load_dotenv()                      # ensure .env is read
token = os.getenv("HF_API_KEY")
print("DEBUG: HF_API_KEY present? ", bool(token))

headers = {"Authorization": f"Bearer {token}"} if token else {}
url = "https://api-inference.huggingface.co/models/gpt2"

try:
    r = requests.post(url, headers=headers, json={"inputs": "Hello world"}, timeout=30)
    print("HTTP status:", r.status_code)
    print("Response (first 1000 chars):")
    print(r.text[:1000])
except Exception as e:
    print("EXCEPTION:", repr(e))