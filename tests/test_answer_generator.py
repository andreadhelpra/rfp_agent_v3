# tests/test_answer_generator.py
import pytest
from unittest.mock import patch, MagicMock


def test_generate_answer_returns_text_and_confidence():
    from src.generation.answer_generator import generate_answer

    mock_query_results = [
        {'text': 'Our company has 10 years experience.', 'source': 'about.docx', 'distance': 0.1}
    ]

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='We have extensive experience.'))]

    with patch('src.generation.answer_generator.get_store') as mock_get_store:
        with patch('src.generation.answer_generator._get_client') as mock_get_client:
            mock_store = MagicMock()
            mock_get_store.return_value = mock_store
            mock_store.query.return_value = mock_query_results

            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            mock_client.chat.completions.create.return_value = mock_response

            result = generate_answer('What is your experience?')

    assert 'answer' in result
    assert 'confidence' in result
    assert 'sources' in result
    assert result['answer'] == 'We have extensive experience.'


def test_generate_answer_low_confidence_when_no_context():
    from src.generation.answer_generator import generate_answer

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='Unable to find specific information.'))]

    with patch('src.generation.answer_generator.get_store') as mock_get_store:
        with patch('src.generation.answer_generator._get_client') as mock_get_client:
            mock_store = MagicMock()
            mock_get_store.return_value = mock_store
            mock_store.query.return_value = []

            mock_client = MagicMock()
            mock_get_client.return_value = mock_client
            mock_client.chat.completions.create.return_value = mock_response

            result = generate_answer('What is X?')

    assert result['confidence'] == 'low'
