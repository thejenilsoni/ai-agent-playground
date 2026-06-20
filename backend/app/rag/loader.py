"""Document loaders for different file types."""

from typing import Any


async def load_document(file_path: str, file_type: str) -> str:
    """Load text content from a document file.

    Supported types: pdf, txt, md, url
    """
    match file_type:
        case "pdf":
            return await _load_pdf(file_path)
        case "txt" | "md":
            return await _load_text(file_path)
        case "url":
            return await _load_url(file_path)
        case _:
            raise ValueError(f"Unsupported file type: {file_type}")


async def _load_pdf(file_path: str) -> str:
    """Load text from a PDF file."""
    try:
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        return "\n\n".join(texts)
    except ImportError:
        raise ValueError("pypdf not installed. Install with: pip install pypdf")
    except Exception as e:
        raise ValueError(f"Failed to load PDF: {e}")


async def _load_text(file_path: str) -> str:
    """Load text from a plain text file."""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


async def _load_url(url: str) -> str:
    """Load text content from a URL."""
    try:
        import httpx
        from bs4 import BeautifulSoup

        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            response = await client.get(url)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Remove script and style elements
        for element in soup(["script", "style", "nav", "footer", "header"]):
            element.decompose()

        # Get text
        text = soup.get_text(separator="\n", strip=True)
        return text
    except Exception as e:
        raise ValueError(f"Failed to load URL: {e}")
