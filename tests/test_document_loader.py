# tests/test_document_loader.py
import pytest
from pathlib import Path
import tempfile
from openpyxl import Workbook
from docx import Document


def test_load_excel_extracts_text_chunks():
    from src.knowledge_base.document_loader import load_excel

    # Create test Excel file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['B1'] = 'Answer'
        ws['A2'] = 'What is your company name?'
        ws['B2'] = 'Our company is Acme Corp.'
        wb.save(f.name)

        chunks = load_excel(f.name)

    assert len(chunks) > 0
    assert any('Acme Corp' in chunk['text'] for chunk in chunks)
    assert all('source' in chunk for chunk in chunks)


def test_load_docx_extracts_paragraphs():
    from src.knowledge_base.document_loader import load_docx

    with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
        doc = Document()
        doc.add_paragraph('This is a test paragraph.')
        doc.add_paragraph('This is another paragraph.')
        doc.save(f.name)

        chunks = load_docx(f.name)

    assert len(chunks) > 0
    assert any('test paragraph' in chunk['text'] for chunk in chunks)


def test_chunk_text_respects_max_size():
    from src.knowledge_base.document_loader import chunk_text

    long_text = "word " * 1000  # Long text
    chunks = chunk_text(long_text, max_chunk_size=500, overlap=50)

    assert all(len(chunk) <= 550 for chunk in chunks)  # Allow some overflow for word boundaries
    assert len(chunks) > 1
