# src/rfp_processor/excel_parser.py
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from pathlib import Path


def parse_excel(file_path: str, sheet_name: str = None) -> dict:
    """Parse Excel file and return structured data."""
    wb = load_workbook(file_path, data_only=True)

    if sheet_name:
        ws = wb[sheet_name]
    else:
        ws = wb.active

    # Get all data
    rows = []
    headers = []
    max_col = 0

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        # Find actual max column (not None)
        row_data = list(row)
        while row_data and row_data[-1] is None:
            row_data.pop()

        if row_data:
            max_col = max(max_col, len(row_data))

        if row_idx == 1:
            headers = [str(cell) if cell else f'Column {i+1}' for i, cell in enumerate(row_data)]

        rows.append({
            'row_number': row_idx,
            'cells': [str(cell) if cell is not None else '' for cell in row_data]
        })

    return {
        'headers': headers,
        'rows': rows,
        'sheet_names': wb.sheetnames,
        'active_sheet': ws.title,
        'max_columns': max_col,
        'file_path': str(file_path)
    }


def get_preview(data: dict, max_rows: int = 20) -> dict:
    """Get a preview of the parsed data with limited rows."""
    return {
        **data,
        'rows': data['rows'][:max_rows]
    }


def get_column_letters(count: int) -> list[str]:
    """Get column letters for given count (A, B, C, ...)."""
    return [get_column_letter(i) for i in range(1, count + 1)]


def get_rows_for_processing(data: dict, skip_rows: list[int] = None) -> list[dict]:
    """Get rows ready for processing, optionally skipping specified rows."""
    skip_rows = skip_rows or []
    return [
        row for row in data['rows']
        if row['row_number'] not in skip_rows
    ]
