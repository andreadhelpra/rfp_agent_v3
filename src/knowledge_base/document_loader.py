# src/knowledge_base/document_loader.py
from pathlib import Path
from openpyxl import load_workbook
from docx import Document
import pypdf


def chunk_text(text: str, max_chunk_size: int = 1000, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks."""
    if len(text) <= max_chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chunk_size

        # Try to break at a sentence or word boundary
        if end < len(text):
            # Look for sentence end
            for sep in ['. ', '.\n', '\n\n', '\n', ' ']:
                last_sep = text[start:end].rfind(sep)
                if last_sep > max_chunk_size // 2:
                    end = start + last_sep + len(sep)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap

    return chunks


def load_excel(file_path: str) -> list[dict]:
    """Load Excel file and extract text chunks with Q&A pair detection."""
    wb = load_workbook(file_path, data_only=True)
    chunks = []
    source = Path(file_path).name

    for sheet in wb.worksheets:
        rows_text = []
        for row in sheet.iter_rows(values_only=True):
            row_values = [str(cell) if cell is not None else '' for cell in row]
            row_text = ' | '.join(v for v in row_values if v.strip())
            if row_text.strip():
                rows_text.append(row_text)

        # Combine rows into chunks
        full_text = '\n'.join(rows_text)
        for chunk in chunk_text(full_text):
            chunks.append({
                'text': chunk,
                'source': source,
                'sheet': sheet.title
            })

    return chunks


def load_docx(file_path: str) -> list[dict]:
    """Load Word document and extract text chunks."""
    doc = Document(file_path)
    source = Path(file_path).name

    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    full_text = '\n\n'.join(paragraphs)

    chunks = []
    for chunk in chunk_text(full_text):
        chunks.append({
            'text': chunk,
            'source': source
        })

    return chunks


def load_pdf(file_path: str) -> list[dict]:
    """Load PDF and extract text chunks."""
    reader = pypdf.PdfReader(file_path)
    source = Path(file_path).name

    full_text = ''
    for page in reader.pages:
        full_text += page.extract_text() + '\n'

    chunks = []
    for chunk in chunk_text(full_text):
        chunks.append({
            'text': chunk,
            'source': source
        })

    return chunks


def load_document(file_path: str) -> list[dict]:
    """Load any supported document type."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == '.xlsx' or suffix == '.xls':
        return load_excel(file_path)
    elif suffix == '.docx':
        return load_docx(file_path)
    elif suffix == '.pdf':
        return load_pdf(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
