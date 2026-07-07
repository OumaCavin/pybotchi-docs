"""
PDF Processing Module

Handles extraction of text content from PDF files.

Author: Cavin Otieno
"""

from io import BytesIO
from typing import List, Dict, Any
from pypdf import PdfReader


def process_pdf_file(file_stream: BytesIO) -> List[Dict[str, Any]]:
    """
    Extract text content from a PDF file stream.

    This function reads a PDF from an in-memory stream and extracts
    text from each page, returning a structured list of page data.

    Args:
        file_stream: In-memory BytesIO stream containing PDF data

    Returns:
        List of dictionaries, each containing page number and extracted text
    """
    reader = PdfReader(file_stream)
    extracted_data = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        clean_text = text.replace("\n", " ").replace("  ", " ").strip()
        extracted_data.append({
            "page": i + 1,
            "text": clean_text,
            "metadata": {"source": "in-memory-stream"}
        })

    return extracted_data


def get_total_pages(file_stream: BytesIO) -> int:
    """
    Get the total number of pages in a PDF file.

    Args:
        file_stream: In-memory BytesIO stream containing PDF data

    Returns:
        Total page count as an integer
    """
    reader = PdfReader(file_stream)
    return len(reader.pages)
