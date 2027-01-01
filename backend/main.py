
import os
import io
import tempfile
import requests
import cv2
import numpy as np
import shutil
import zipfile

from PIL import Image, ImageOps
from dotenv import load_dotenv
from gradio_client import Client, handle_file
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from starlette.background import BackgroundTask

from backend.deep_zoom import create_deep_zoom


# Environment Configuration
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))
HF_TOKEN = os.getenv("HF_TOKEN")


app = FastAPI(
    title="StyleMirror AI",
    description="AI Virtual Try-On and Advanced Image Processing",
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


# Validate uploaded images
def validate_image(image_bytes):
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.verify()
        return True
    except Exception:
        return False


# Advanced Image Processing
def process_image(image_bytes, output_path):

    with Image.open(io.BytesIO(image_bytes)) as image:

        image = ImageOps.exif_transpose(image)
        original_width, original_height = image.size
        image = image.convert("RGB")

        rgb_image = np.array(image)

        bgr_image = cv2.cvtColor(
            rgb_image,
            cv2.COLOR_RGB2BGR
        )

        gray = cv2.cvtColor(
            bgr_image,
            cv2.COLOR_BGR2GRAY
        )

        blur_score = cv2.Laplacian(
            gray,
            cv2.CV_64F
        ).var()

        smooth = cv2.GaussianBlur(
            gray,
            (3, 3),
            0
        )

        residual = (
            gray.astype(np.float32)
            - smooth.astype(np.float32)
        )

        noise_median = np.median(residual)

        noise_level = np.median(
            np.abs(residual - noise_median)
        ) / 0.6745

        if noise_level > 8:
            processed = cv2.bilateralFilter(
                bgr_image,
                5,
                25,
                25
            )
        else:
            processed = bgr_image

        blurred = cv2.GaussianBlur(
            processed,
            (0, 0),
            1.0
        )

        sharpened = cv2.addWeighted(
            processed,
            1.15,
            blurred,
            -0.15,
            0
        )

        final_image = cv2.cvtColor(
            sharpened,
            cv2.COLOR_BGR2RGB
        )

        final_pil = Image.fromarray(final_image)

        final_pil.save(
            output_path,
            format="PNG",
            optimize=True
        )

        return {
            "width": original_width,
            "height": original_height,
            "blur_score": round(float(blur_score), 2),
            "noise_level": round(float(noise_level), 2)
        }


# Image Quality Testing API
@app.post("/image-quality")
async def image_quality(image: UploadFile = File(...)):

    image_bytes = await image.read()

    if not validate_image(image_bytes):
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    try:
        with tempfile.TemporaryDirectory() as temp_dir:

            output_path = os.path.join(
                temp_dir,
                "processed_image.png"
            )

            quality = process_image(
                image_bytes,
                output_path
            )

            return {
                "status": "success",
                "filename": image.filename,
                "original_width": quality["width"],
                "original_height": quality["height"],
                "blur_score": quality["blur_score"],
                "noise_level": quality["noise_level"],
                "processed_format": "PNG"
            }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Image processing failed: {str(error)}"
        )


# Virtual Try-On API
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
        with tempfile.TemporaryDirectory() as temp_dir:

            person_path = os.path.join(
                temp_dir,
                "person.png"
            )

            clothing_path = os.path.join(
                temp_dir,
                "clothing.png"
            )

            process_image(
                person_bytes,
                person_path
            )

            process_image(
                clothing_bytes,
                clothing_path
            )

            client = Client("yisol/IDM-VTON")

            result = await run_in_threadpool(
                client.predict,
                {
                    "background": handle_file(person_path),
                    "layers": [],
                    "composite": None
                },
                handle_file(clothing_path),
                "shirt",
                True,
                False,
                30,
                42,
                api_name="/tryon"
            )

        output_path = result[0]

        if isinstance(output_path, dict):
            output_path = output_path.get("path")

        if not output_path or not os.path.isfile(output_path):
            raise Exception(
                "AI model did not return a valid image."
            )

        return FileResponse(
            output_path,
            media_type="image/png",
            filename="stylemirror-tryon.png"
        )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Virtual Try-On failed: {str(error)}"
        )


# Deep Zoom Image Processing API
@app.post("/deep-zoom")
async def deep_zoom(image: UploadFile = File(...)):

    image_bytes = await image.read()

    if not validate_image(image_bytes):
        raise HTTPException(
            status_code=400,
            detail="Invalid image file."
        )

    temp_dir = tempfile.mkdtemp(
        prefix="stylemirror_deepzoom_"
    )

    try:
        output_dir = os.path.join(
            temp_dir,
            "deep_zoom"
        )

        result = await run_in_threadpool(
            create_deep_zoom,
            image_bytes,
            output_dir
        )

        zip_path = os.path.join(
            temp_dir,
            "stylemirror-deep-zoom.zip"
        )

        with zipfile.ZipFile(
            zip_path,
            "w",
            zipfile.ZIP_DEFLATED
        ) as archive:

            for root, directories, files in os.walk(output_dir):
                for filename in files:
                    file_path = os.path.join(root, filename)

                    archive_name = os.path.relpath(
                        file_path,
                        output_dir
                    )

                    archive.write(
                        file_path,
                        archive_name
                    )

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename="stylemirror-deep-zoom.zip",
            background=BackgroundTask(
                shutil.rmtree,
                temp_dir,
                ignore_errors=True
            )
        )

    except Exception as error:
        shutil.rmtree(
            temp_dir,
            ignore_errors=True
        )

        raise HTTPException(
            status_code=500,
            detail=f"Deep Zoom processing failed: {str(error)}"
        )
