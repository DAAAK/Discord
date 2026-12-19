from pathlib import Path
import tempfile
import uuid

from PIL import Image


def save_temp_png(canvas: Image.Image, user_id: int) -> Path:

    temp_path = Path(tempfile.gettempdir()) / f"rank_{user_id}_{uuid.uuid4()}.png"

    canvas.convert("RGB").save(temp_path, "PNG")

    return temp_path
