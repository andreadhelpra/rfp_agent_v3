# tests/test_excel_writer.py
import pytest
import tempfile
from openpyxl import Workbook, load_workbook


def test_write_answers_to_excel():
    from src.rfp_processor.excel_writer import write_answers

    # Create source file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as src:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['B1'] = 'Answer'
        ws['C1'] = 'Comment'
        ws['A2'] = 'What is X?'
        ws['B2'] = ''
        ws['C2'] = ''
        wb.save(src.name)

        # Answers to write
        answers = [
            {'row': 2, 'answer': 'X is a variable.', 'comment': 'Clear and concise.'}
        ]

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as dest:
            write_answers(
                source_path=src.name,
                dest_path=dest.name,
                answers=answers,
                answer_col=1,  # B
                comment_col=2  # C
            )

            # Verify
            result_wb = load_workbook(dest.name)
            result_ws = result_wb.active

            assert result_ws['B2'].value == 'X is a variable.'
            assert result_ws['C2'].value == 'Clear and concise.'


def test_write_preserves_formatting():
    from src.rfp_processor.excel_writer import write_answers
    from openpyxl.styles import Font

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as src:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['A1'].font = Font(bold=True)
        ws['A2'] = 'Test?'
        wb.save(src.name)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as dest:
            write_answers(src.name, dest.name, [], 1, None)

            result_wb = load_workbook(dest.name)
            assert result_wb.active['A1'].font.bold == True
