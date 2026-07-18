"""
Multi-Format File Processor Module

Supports extraction of text content from various file formats:
- PDF (.pdf)
- Word documents (.docx)
- Excel spreadsheets (.xlsx, .xls)
- CSV files (.csv)
- Text files (.txt)

Author: Cavin Otieno
Email: cavin.otieno012@gmail.com
"""

from io import BytesIO, StringIO
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import csv


@dataclass
class FileExtractionResult:
    """Result of file extraction operation."""
    success: bool
    file_type: str
    content: str
    metadata: Dict[str, Any]
    error_message: Optional[str] = None


class FileProcessor:
    """
    Multi-format file processor for extracting text content from various file types.

    Supports:
    - PDF files (using pypdf)
    - Word documents (using python-docx)
    - Excel files (using openpyxl)
    - CSV files (native csv module)
    - Plain text files
    """

    # Supported file extensions and their types
    SUPPORTED_TYPES = {
        ".pdf": "pdf",
        ".docx": "word",
        ".xlsx": "excel",
        ".xls": "excel",
        ".csv": "csv",
        ".txt": "text",
        ".md": "text",
        ".json": "text"
    }

    @classmethod
    def get_file_type(cls, filename: str) -> Optional[str]:
        """
        Determine the file type from filename extension.

        Args:
            filename: The filename to check

        Returns:
            File type string or None if unsupported
        """
        import os
        ext = os.path.splitext(filename.lower())[1]
        return cls.SUPPORTED_TYPES.get(ext)

    @classmethod
    def is_supported(cls, filename: str) -> bool:
        """Check if a file type is supported."""
        return cls.get_file_type(filename) is not None

    @classmethod
    def process_file(cls, file_stream: BytesIO, filename: str) -> FileExtractionResult:
        """
        Process a file and extract its content.

        Args:
            file_stream: BytesIO stream containing file data
            file_stream: must be seekable

        Returns:
            FileExtractionResult with extracted content
        """
        file_type = cls.get_file_type(filename)

        if file_type is None:
            return FileExtractionResult(
                success=False,
                file_type="unknown",
                content="",
                metadata={},
                error_message=f"Unsupported file type: {filename}"
            )

        try:
            if file_type == "pdf":
                return cls._process_pdf(file_stream, filename)
            elif file_type == "word":
                return cls._process_word(file_stream, filename)
            elif file_type == "excel":
                return cls._process_excel(file_stream, filename)
            elif file_type == "csv":
                return cls._process_csv(file_stream, filename)
            elif file_type == "text":
                return cls._process_text(file_stream, filename)
            else:
                return FileExtractionResult(
                    success=False,
                    file_type=file_type,
                    content="",
                    metadata={},
                    error_message=f"Handler not implemented for: {file_type}"
                )
        except Exception as e:
            return FileExtractionResult(
                success=False,
                file_type=file_type,
                content="",
                metadata={},
                error_message=f"Processing failed: {str(e)}"
            )

    @staticmethod
    def _process_pdf(file_stream: BytesIO, filename: str) -> FileExtractionResult:
        """Process PDF file."""
        from pypdf import PdfReader

        file_stream.seek(0)
        reader = PdfReader(file_stream)

        pages = []
        for i, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
                pages.append(f"--- Page {i + 1} ---\n{text}")
            except Exception:
                pages.append(f"--- Page {i + 1} ---\n[Unable to extract text]")

        content = "\n\n".join(pages)
        metadata = {
            "pages": len(reader.pages),
            "is_encrypted": reader.is_encrypted
        }

        return FileExtractionResult(
            success=True,
            file_type="pdf",
            content=content,
            metadata=metadata
        )

    @staticmethod
    def _process_word(file_stream: BytesIO, filename: str) -> FileExtractionResult:
        """Process Word document."""
        try:
            from docx import Document
        except ImportError:
            return FileExtractionResult(
                success=False,
                file_type="word",
                content="",
                metadata={},
                error_message="python-docx not installed. Run: pip install python-docx"
            )

        file_stream.seek(0)
        doc = Document(file_stream)

        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)

        content = "\n\n".join(paragraphs)

        # Extract tables if present
        tables_content = []
        for i, table in enumerate(doc.tables):
            table_text = [f"Table {i + 1}:"]
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                if row_text:
                    table_text.append(row_text)
            tables_content.append("\n".join(table_text))

        if tables_content:
            content += "\n\n" + "\n\n".join(tables_content)

        metadata = {
            "paragraphs": len([p for p in doc.paragraphs if p.text.strip()]),
            "tables": len(doc.tables)
        }

        return FileExtractionResult(
            success=True,
            file_type="word",
            content=content,
            metadata=metadata
        )

    @staticmethod
    def _process_excel(file_stream: BytesIO, filename: str) -> FileExtractionResult:
        """Process Excel spreadsheet."""
        try:
            from openpyxl import load_workbook
        except ImportError:
            return FileExtractionResult(
                success=False,
                file_type="excel",
                content="",
                metadata={},
                error_message="openpyxl not installed. Run: pip install openpyxl"
            )

        file_stream.seek(0)
        wb = load_workbook(file_stream, data_only=True)

        all_content = []
        total_rows = 0

        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            all_content.append(f"=== Sheet: {sheet_name} ===")

            rows_data = []
            for row in sheet.iter_rows(values_only=True):
                # Filter out None values for display
                row_values = [str(cell) if cell is not None else "" for cell in row]
                if any(v for v in row_values):  # Only add non-empty rows
                    rows_data.append(" | ".join(row_values))
                    total_rows += 1

            if rows_data:
                all_content.append("\n".join(rows_data))
            all_content.append("")  # Empty line between sheets

        content = "\n".join(all_content)
        metadata = {
            "sheets": len(wb.sheetnames),
            "sheet_names": wb.sheetnames,
            "total_rows": total_rows
        }

        return FileExtractionResult(
            success=True,
            file_type="excel",
            content=content,
            metadata=metadata
        )

    @staticmethod
    def _process_csv(file_stream: BytesIO, filename: str) -> FileExtractionResult:
        """Process CSV file."""
        file_stream.seek(0)

        # Read raw bytes and decode
        raw_content = file_stream.read()
        try:
            text_content = raw_content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                text_content = raw_content.decode('latin-1')
            except Exception as e:
                return FileExtractionResult(
                    success=False,
                    file_type="csv",
                    content="",
                    metadata={},
                    error_message=f"Unable to decode CSV: {str(e)}"
                )

        # Parse CSV
        lines = text_content.strip().split('\n')
        row_count = len(lines) - 1 if lines else 0  # Exclude header

        # Format as readable table
        content = f"CSV Data ({row_count} rows):\n\n"
        content += text_content

        metadata = {
            "rows": row_count,
            "columns": len(lines[0].split(',')) if lines else 0
        }

        return FileExtractionResult(
            success=True,
            file_type="csv",
            content=content,
            metadata=metadata
        )

    @staticmethod
    def _process_text(file_stream: BytesIO, filename: str) -> FileExtractionResult:
        """Process plain text file."""
        file_stream.seek(0)
        raw_content = file_stream.read()

        try:
            content = raw_content.decode('utf-8')
        except UnicodeDecodeError:
            try:
                content = raw_content.decode('latin-1')
            except Exception:
                content = "[Unable to decode file content]"

        metadata = {
            "size_bytes": len(raw_content),
            "lines": len(content.split('\n'))
        }

        return FileExtractionResult(
            success=True,
            file_type="text",
            content=content,
            metadata=metadata
        )
