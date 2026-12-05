
import os
import io
import tempfile
import requests

from PIL import Image
from dotenv import load_dotenv
from gradio_client import Client
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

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
    if not HF_TOKEN:
        return {
            "status": "failed",
            "message": "Hugging Face token is not configured."
        }

    response = requests.get(
        "https://huggingface.co/api/whoami-v2",
        headers={"Authorization": f"Bearer {HF_TOKEN}"},
        timeout=20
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


def validate_image(image_bytes):
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.verify()
        return True
    except Exception:
        return False


@app.post("/virtual-tryon")
async def virtual_tryon(
    person_image: UploadFile = File(...),
    clothing_image: UploadFile = File(...)
):
    person_bytes = await person_image.read()
    clothing_bytes = await clothing_image.read()

    if not validate_image(person_bytes):
        raise HTTPException(
            status_code=400,
            detail="Invalid person image."
        )

    if not validate_image(clothing_bytes):
        raise HTTPException(
            status_code=400,
            detail="Invalid clothing image."
        )

    try:
        # Save uploaded images temporarily
        with tempfile.TemporaryDirectory() as temp_dir:
            person_path = os.path.join(temp_dir, "person.png")
            clothing_path = os.path.join(temp_dir, "clothing.png")

            with Image.open(io.BytesIO(person_bytes)) as image:
                image.convert("RGB").save(person_path)

            with Image.open(io.BytesIO(clothing_bytes)) as image:
                image.convert("RGB").save(clothing_path)

            # Connect to IDM-VTON AI model
            client = Client("yisol/IDM-VTON")

            # Run AI Virtual Try-On
            result = await run_in_threadpool(
                client.predict,
                {
                    "background": person_path,
                    "layers": [],
                    "composite": person_path
                },
                clothing_path,
                "clothing garment",
                True,
                False,
                30,
                42,
                api_name="/tryon"
            )

        # Get generated image
        output_path = result[0]

        if isinstance(output_path, dict):
            output_path = output_path.get("path")

        if not output_path or not os.path.isfile(output_path):
            raise Exception("AI model did not return a valid image.")

        return FileResponse(
            output_path,
            media_type="image/png",
            filename="stylemirror-tryon.png"
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Virtual Try-On failed: {str(error)}"
        )
