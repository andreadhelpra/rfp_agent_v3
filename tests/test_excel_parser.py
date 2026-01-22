# tests/test_excel_parser.py
import pytest
import tempfile
from openpyxl import Workbook


def test_parse_excel_returns_dataframe_like_structure():
    from src.rfp_processor.excel_parser import parse_excel

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['B1'] = 'Answer'
        ws['C1'] = 'Comment'
        ws['A2'] = 'What is X?'
        ws['B2'] = ''
        ws['C2'] = ''
        wb.save(f.name)

        result = parse_excel(f.name)

    assert 'headers' in result
    assert 'rows' in result
    assert 'sheet_names' in result
    assert len(result['rows']) >= 1


def test_get_preview_returns_limited_rows():
    from src.rfp_processor.excel_parser import parse_excel, get_preview

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        wb = Workbook()
        ws = wb.active
        for i in range(1, 51):
            ws[f'A{i}'] = f'Question {i}'
        wb.save(f.name)

        data = parse_excel(f.name)
        preview = get_preview(data, max_rows=10)

    assert len(preview['rows']) == 10


def test_get_column_letters():
    from src.rfp_processor.excel_parser import get_column_letters

    letters = get_column_letters(5)
    assert letters == ['A', 'B', 'C', 'D', 'E']
