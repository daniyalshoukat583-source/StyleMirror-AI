
import os
from fastapi import FastAPI
from dotenv import load_dotenv
import requests

# Load environment variables
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

HF_TOKEN = os.getenv("HF_TOKEN")

app = FastAPI(
    title="StyleMirror AI",
    description="AI-powered Virtual Try-On and Fashion Designer",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to StyleMirror AI Backend!",
        "status": "Running"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/config-check")
def config_check():
    return {
        "huggingface_token_configured": bool(HF_TOKEN)
    }

@app.get("/hf-check")
def hf_check():
    response = requests.get(
        "https://huggingface.co/api/whoami-v2",
        headers={"Authorization": f"Bearer {HF_TOKEN}"}
    )

    if response.status_code == 200:
        return {
            "status": "success",
            "message": "Hugging Face connected successfully!"
        }

    return {
        "status": "failed",
        "error_code": response.status_code
    }