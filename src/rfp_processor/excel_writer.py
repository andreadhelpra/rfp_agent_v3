# src/rfp_processor/excel_writer.py
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import shutil


def write_answers(
    source_path: str,
    dest_path: str,
    answers: list[dict],
    answer_col: int,
    comment_col: int = None,
    sheet_name: str = None
) -> None:
    """Write answers back to Excel file, preserving formatting.

    Args:
        source_path: Path to original Excel file
        dest_path: Path for output file
        answers: List of dicts with 'row', 'answer', and optionally 'comment'
        answer_col: 0-based column index for answers
        comment_col: 0-based column index for comments (optional)
        sheet_name: Name of sheet to modify (default: active sheet)
    """
    # Copy the source file to preserve formatting
    shutil.copy2(source_path, dest_path)

    # Open and modify
    wb = load_workbook(dest_path)
    ws = wb[sheet_name] if sheet_name else wb.active

    answer_letter = get_column_letter(answer_col + 1)
    comment_letter = get_column_letter(comment_col + 1) if comment_col is not None else None

    for answer_data in answers:
        row = answer_data['row']

        # Write answer
        if 'answer' in answer_data and answer_data['answer']:
            ws[f'{answer_letter}{row}'] = answer_data['answer']

        # Write comment
        if comment_letter and 'comment' in answer_data and answer_data['comment']:
            ws[f'{comment_letter}{row}'] = answer_data['comment']

    wb.save(dest_path)
