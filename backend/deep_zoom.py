
import os
import io
import cv2
import numpy as np

from PIL import Image, ImageOps


# FSRCNN model configuration
MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "models",
    "FSRCNN_x2.pb"
)

TILE_SIZE = 256
OVERLAP = 1
UPSCALE_FACTOR = 6


def upscale_image(image):
    """
    Generate 6x output:
    Stage 1: FSRCNN 2x
    Stage 2: FSRCNN 2x
    Stage 3: Lanczos 1.5x
    """

    if not os.path.isfile(MODEL_PATH):
        raise FileNotFoundError(
            f"FSRCNN model not found: {MODEL_PATH}"
        )

    sr = cv2.dnn_superres.DnnSuperResImpl_create()
    sr.readModel(MODEL_PATH)
    sr.setModel("fsrcnn", 2)

    # First FSRCNN 2x stage
    stage_one = sr.upsample(image)

    # Second FSRCNN 2x stage
    stage_two = sr.upsample(stage_one)

    # Final 1.5x resizing to achieve exact 6x dimensions
    original_height, original_width = image.shape[:2]

    target_width = original_width * UPSCALE_FACTOR
    target_height = original_height * UPSCALE_FACTOR

    result = cv2.resize(
        stage_two,
        (target_width, target_height),
        interpolation=cv2.INTER_LANCZOS4
    )

    return result


def create_deep_zoom(image_bytes, output_dir):
    """
    Preserve original image, generate 6x enhanced image,
    and create multi-resolution image tiles.
    """

    os.makedirs(output_dir, exist_ok=True)

    # Open original image
    with Image.open(
        io.BytesIO(image_bytes)
    ) as source:

        original = ImageOps.exif_transpose(source).convert("RGB")

    original_width, original_height = original.size

    # Preserve original image
    original_path = os.path.join(
        output_dir,
        "original.png"
    )

    original.save(
        original_path,
        format="PNG"
    )

    # Convert image to OpenCV format
    image_array = np.array(original)

    image_bgr = cv2.cvtColor(
        image_array,
        cv2.COLOR_RGB2BGR
    )

    # Generate 6x enhanced image
    enhanced_bgr = upscale_image(image_bgr)

    enhanced_rgb = cv2.cvtColor(
        enhanced_bgr,
        cv2.COLOR_BGR2RGB
    )

    enhanced = Image.fromarray(enhanced_rgb)

    enhanced_path = os.path.join(
        output_dir,
        "enhanced.png"
    )

    enhanced.save(
        enhanced_path,
        format="PNG"
    )

    # Create image pyramid
    pyramid_dir = os.path.join(
        output_dir,
        "tiles"
    )

    os.makedirs(
        pyramid_dir,
        exist_ok=True
    )

    levels = []
    current = enhanced
    level_number = 0

    while True:

        level_dir = os.path.join(
            pyramid_dir,
            str(level_number)
        )

        os.makedirs(
            level_dir,
            exist_ok=True
        )

        width, height = current.size

        columns = (
            width + TILE_SIZE - 1
        ) // TILE_SIZE

        rows = (
            height + TILE_SIZE - 1
        ) // TILE_SIZE

        # Generate image tiles
        for row in range(rows):

            for column in range(columns):

                left = column * TILE_SIZE
                top = row * TILE_SIZE

                right = min(
                    left + TILE_SIZE + OVERLAP,
                    width
                )

                bottom = min(
                    top + TILE_SIZE + OVERLAP,
                    height
                )

                tile = current.crop(
                    (left, top, right, bottom)
                )

                tile.save(
                    os.path.join(
                        level_dir,
                        f"{column}_{row}.jpg"
                    ),
                    quality=95
                )

        levels.append({
            "level": level_number,
            "width": width,
            "height": height,
            "columns": columns,
            "rows": rows
        })

        if width <= TILE_SIZE and height <= TILE_SIZE:
            break

        # Generate next lower-resolution pyramid level
        new_width = max(1, width // 2)
        new_height = max(1, height // 2)

        current = current.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS
        )

        level_number += 1

    return {
        "original_width": original_width,
        "original_height": original_height,
        "enhanced_width": enhanced.width,
        "enhanced_height": enhanced.height,
        "upscale_factor": UPSCALE_FACTOR,
        "method": "FSRCNN 2x + FSRCNN 2x + Lanczos 1.5x",
        "tile_size": TILE_SIZE,
        "total_levels": len(levels),
        "levels": levels,
        "original_file": original_path,
        "enhanced_file": enhanced_path,
        "tiles_directory": pyramid_dir
    }
