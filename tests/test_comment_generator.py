# tests/test_comment_generator.py
import pytest
from unittest.mock import patch, MagicMock


def test_generate_comment_returns_text():
    from src.generation.comment_generator import generate_comment

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='Our proven track record demonstrates excellence.'))]

    with patch('src.generation.comment_generator._get_client') as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.chat.completions.create.return_value = mock_response

        result = generate_comment(
            question='What is your experience?',
            answer='We have 10 years of experience in the industry.'
        )

    assert result == 'Our proven track record demonstrates excellence.'


def test_generate_comment_handles_empty_answer():
    from src.generation.comment_generator import generate_comment

    result = generate_comment(
        question='What is X?',
        answer=''
    )

    assert result == ''


def test_generate_comment_handles_whitespace_only_answer():
    from src.generation.comment_generator import generate_comment

    result = generate_comment(
        question='What is X?',
        answer='   '
    )

    assert result == ''
