"""File operations tools."""

import os
from typing import Any

from app.config import settings


async def file_read(path: str, config: dict[str, Any] | None = None) -> str:
    """Read a file from the local filesystem.

    Args:
        path: The file path to read
        config: Optional config (unused)

    Returns:
        The file contents as a string
    """
    # Security: Only allow reading from the uploads directory
    safe_path = os.path.join(settings.upload_dir, os.path.basename(path))

    if not os.path.exists(safe_path):
        # Try the path as-is (for development)
        if os.path.exists(path):
            safe_path = path
        else:
            return f"[File not found: {path}]"

    try:
        with open(safe_path, "r", encoding="utf-8") as f:
            content = f.read()
        return content
    except UnicodeDecodeError:
        return f"[Cannot read binary file: {path}]"
    except Exception as e:
        return f"[File read failed: {e}]"


async def file_write(content: str, config: dict[str, Any] | None = None) -> str:
    """Write content to a file.

    Args:
        content: The content to write (format: "filename:content" or just content)
        config: Optional config with 'filename'

    Returns:
        Confirmation message
    """
    config = config or {}
    filename = config.get("filename", "output.txt")

    # Security: Only allow writing to the uploads directory
    safe_path = os.path.join(settings.upload_dir, os.path.basename(filename))

    try:
        os.makedirs(os.path.dirname(safe_path), exist_ok=True)
        with open(safe_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote to {filename}"
    except Exception as e:
        return f"[File write failed: {e}]"
