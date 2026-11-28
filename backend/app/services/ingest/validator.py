"""File validation, sanitization, and security checks."""

import hashlib
import os
import re
import zipfile
from pathlib import Path
from typing import List, Tuple
from fastapi import HTTPException, UploadFile
from backend.app.core.config import settings
from backend.app.core.logging import logger

# Magic byte signatures
MAGIC_BYTES = {
    "pdf": [b"%PDF-"],
    "zip_docx": [b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"],
}


def sanitize_filename(filename: str) -> str:
    """Sanitizes filename against path traversal and dangerous characters."""
    # Strip any directory components
    base = os.path.basename(filename)
    # Remove null bytes
    base = base.replace("\0", "")
    # Keep only alphanumeric, hyphens, underscores, dots, and spaces
    clean = re.sub(r"[^a-zA-Z0-9_\-\. ]", "_", base).strip()
    if not clean:
        clean = "unnamed_cv"
    return clean


def compute_sha256(data: bytes) -> str:
    """Computes SHA-256 hash hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def detect_file_type(header: bytes, filename: str) -> str:
    """Detects and verifies file type using magic bytes and extension."""
    ext = Path(filename).suffix.lower()
    
    # Check PDF
    if any(header.startswith(sig) for sig in MAGIC_BYTES["pdf"]):
        if ext == ".pdf":
            return "pdf"
        return "pdf"

    # Check ZIP / DOCX
    if any(header.startswith(sig) for sig in MAGIC_BYTES["zip_docx"]):
        if ext == ".docx":
            return "docx"
        if ext == ".zip":
            return "zip"
        # If extension is ambiguous, check if it's a docx or generic zip
        return "docx" if ext == ".docx" else "zip"

    raise ValueError(f"Unsupported file format or invalid magic bytes for {filename}")


def validate_file_bytes(data: bytes, filename: str) -> Tuple[str, str]:
    """Validates file size, magic bytes, and returns (file_type, sha256_hash)."""
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if len(data) > max_bytes:
        raise ValueError(
            f"File {filename} exceeds maximum size of {settings.MAX_FILE_SIZE_MB} MB"
        )
    if len(data) == 0:
        raise ValueError(f"File {filename} is empty")

    file_type = detect_file_type(data[:16], filename)
    file_hash = compute_sha256(data)
    return file_type, file_hash


def safe_extract_zip(
    zip_bytes: bytes,
    target_dir: Path,
    max_files: int = 300,
) -> List[Tuple[str, Path, str]]:
    """Safely extracts a ZIP archive preventing Zip Slip attacks.
    
    Returns a list of tuples: (original_filename, saved_path, file_hash).
    """
    import io

    extracted_files: List[Tuple[str, Path, str]] = []
    target_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        namelist = z.namelist()
        if len(namelist) > max_files:
            raise ValueError(
                f"ZIP contains {len(namelist)} items, exceeding maximum limit of {max_files}"
            )

        target_dir_resolved = target_dir.resolve()

        for member in z.infolist():
            if member.is_dir():
                continue

            # Security check: Zip Slip prevention
            dest_path = (target_dir / member.filename).resolve()
            if not str(dest_path).startswith(str(target_dir_resolved)):
                logger.warning(f"Zip slip attempt detected: {member.filename}")
                continue

            # Check extension
            ext = dest_path.suffix.lower()
            if ext not in [".pdf", ".docx"]:
                continue

            content = z.read(member)
            if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
                continue

            clean_name = sanitize_filename(dest_path.name)
            final_path = target_dir / clean_name

            # Avoid overwrite if duplicate filename inside zip
            counter = 1
            while final_path.exists():
                stem = Path(clean_name).stem
                suffix = Path(clean_name).suffix
                final_path = target_dir / f"{stem}_{counter}{suffix}"
                counter += 1

            final_path.parent.mkdir(parents=True, exist_ok=True)
            with open(final_path, "wb") as f:
                f.write(content)

            file_hash = compute_sha256(content)
            extracted_files.append((dest_path.name, final_path, file_hash))

    return extracted_files
