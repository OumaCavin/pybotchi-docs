"""
Unit Tests for File Processor

Author: Cavin Otieno
"""

import pytest
from io import BytesIO
from app.file_processor import FileProcessor


class TestFileProcessor:
    """Test cases for FileProcessor."""

    def test_get_file_type_pdf(self):
        """Test detecting PDF files."""
        assert FileProcessor.get_file_type("document.pdf") == "pdf"
        assert FileProcessor.get_file_type("DOCUMENT.PDF") == "pdf"

    def test_get_file_type_word(self):
        """Test detecting Word files."""
        assert FileProcessor.get_file_type("document.docx") == "word"
        assert FileProcessor.get_file_type("DOCUMENT.DOCX") == "word"

    def test_get_file_type_excel(self):
        """Test detecting Excel files."""
        assert FileProcessor.get_file_type("spreadsheet.xlsx") == "excel"
        assert FileProcessor.get_file_type("spreadsheet.xls") == "excel"

    def test_get_file_type_csv(self):
        """Test detecting CSV files."""
        assert FileProcessor.get_file_type("data.csv") == "csv"

    def test_get_file_type_text(self):
        """Test detecting text files."""
        assert FileProcessor.get_file_type("readme.txt") == "text"
        assert FileProcessor.get_file_type("notes.md") == "text"
        assert FileProcessor.get_file_type("config.json") == "text"

    def test_get_file_type_unsupported(self):
        """Test detecting unsupported files."""
        assert FileProcessor.get_file_type("image.png") is None
        assert FileProcessor.get_file_type("video.mp4") is None
        assert FileProcessor.get_file_type("archive.zip") is None

    def test_is_supported(self):
        """Test is_supported method."""
        assert FileProcessor.is_supported("doc.pdf") is True
        assert FileProcessor.is_supported("doc.docx") is True
        assert FileProcessor.is_supported("doc.xlsx") is True
        assert FileProcessor.is_supported("doc.csv") is True
        assert FileProcessor.is_supported("doc.txt") is True
        assert FileProcessor.is_supported("doc.png") is False

    def test_supported_types(self):
        """Test that all expected types are supported."""
        expected = {".pdf", ".docx", ".xlsx", ".xls", ".csv", ".txt", ".md", ".json"}
        actual = set(FileProcessor.SUPPORTED_TYPES.keys())

        assert expected.issubset(actual)

    def test_process_unsupported_file(self):
        """Test processing an unsupported file type."""
        result = FileProcessor.process_file(
            BytesIO(b"some content"),
            "image.png"
        )

        assert result.success is False
        assert "Unsupported" in result.error_message

    def test_process_text_file(self):
        """Test processing a text file."""
        content = b"Hello, this is a test file."
        result = FileProcessor.process_file(
            BytesIO(content),
            "readme.txt"
        )

        assert result.success is True
        assert result.file_type == "text"
        assert "Hello" in result.content

    def test_process_csv_file(self):
        """Test processing a CSV file."""
        content = b"name,age,city\nJohn,30,NYC\nJane,25,LA"
        result = FileProcessor.process_file(
            BytesIO(content),
            "people.csv"
        )

        assert result.success is True
        assert result.file_type == "csv"
        assert "John" in result.content
        assert "Jane" in result.content

    def test_process_pdf_invalid(self):
        """Test processing an invalid PDF."""
        result = FileProcessor.process_file(
            BytesIO(b"This is not a PDF"),
            "fake.pdf"
        )

        assert result.success is False
