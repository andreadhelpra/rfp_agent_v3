# tests/test_column_mapper.py
import pytest
import json
import tempfile
from pathlib import Path


def test_detect_columns_returns_mapping():
    from src.rfp_processor.column_mapper import detect_columns
    from unittest.mock import patch, MagicMock

    data = {
        'headers': ['Question', 'Response', 'Comments'],
        'rows': [
            {'row_number': 1, 'cells': ['Question', 'Response', 'Comments']},
            {'row_number': 2, 'cells': ['What is X?', '', '']},
        ],
        'max_columns': 3
    }

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='{"question_col": 0, "answer_col": 1, "comment_col": 2, "skip_rows": [1]}'))]

    with patch('src.rfp_processor.column_mapper._get_client') as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response
        result = detect_columns(data)

    assert 'question_col' in result
    assert 'answer_col' in result
    assert 'comment_col' in result


def test_save_and_load_mapping():
    from src.rfp_processor.column_mapper import save_mapping, load_mapping

    with tempfile.TemporaryDirectory() as tmpdir:
        mapping = {
            'question_col': 0,
            'answer_col': 1,
            'comment_col': 2,
            'skip_rows': [1]
        }

        save_mapping('test_profile', mapping, tmpdir)
        loaded = load_mapping('test_profile', tmpdir)

    assert loaded == mapping


def test_list_saved_mappings():
    from src.rfp_processor.column_mapper import save_mapping, list_mappings

    with tempfile.TemporaryDirectory() as tmpdir:
        save_mapping('profile1', {'question_col': 0}, tmpdir)
        save_mapping('profile2', {'question_col': 1}, tmpdir)

        mappings = list_mappings(tmpdir)

    assert 'profile1' in mappings
    assert 'profile2' in mappings
