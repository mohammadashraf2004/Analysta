import os
from pathlib import Path

from fastapi import UploadFile

from app.config import settings

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def validate_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Upload a .csv or .xlsx file.")
    return ext


async def save_upload_file(dataset_id: str, upload_file: UploadFile) -> str:
    """
    Saves an uploaded file to local disk under STORAGE_DIR/<dataset_id>/<filename>
    and returns the path. In production, replace this with an S3/GCS upload and
    return the object key or a signed URL instead of a local path.
    """
    ext = validate_extension(upload_file.filename)
    dataset_dir = Path(settings.storage_dir) / dataset_id
    dataset_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dataset_dir / f"data{ext}"

    max_bytes = settings.max_upload_mb * 1024 * 1024
    total = 0
    with open(dest_path, "wb") as out:
        while chunk := await upload_file.read(1024 * 1024):
            total += len(chunk)
            if total > max_bytes:
                out.close()
                os.remove(dest_path)
                raise ValueError(f"File exceeds the {settings.max_upload_mb}MB upload limit.")
            out.write(chunk)

    return str(dest_path)
