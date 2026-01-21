# tests/test_embeddings.py
import pytest
from unittest.mock import patch, MagicMock


def test_get_embedding_returns_list_of_floats():
    from src.knowledge_base.embeddings import get_embedding

    mock_response = MagicMock()
    mock_response.data = [MagicMock(embedding=[0.1, 0.2, 0.3])]

    with patch('src.knowledge_base.embeddings._get_client') as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.embeddings.create.return_value = mock_response
        result = get_embedding("test text")

    assert isinstance(result, list)
    assert all(isinstance(x, float) for x in result)
    assert result == [0.1, 0.2, 0.3]


def test_get_embeddings_batch_returns_list_of_lists():
    from src.knowledge_base.embeddings import get_embeddings_batch

    mock_response = MagicMock()
    mock_response.data = [
        MagicMock(embedding=[0.1, 0.2]),
        MagicMock(embedding=[0.3, 0.4])
    ]

    with patch('src.knowledge_base.embeddings._get_client') as mock_get_client:
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.embeddings.create.return_value = mock_response
        result = get_embeddings_batch(["text1", "text2"])

    assert len(result) == 2
    assert result[0] == [0.1, 0.2]
    assert result[1] == [0.3, 0.4]
