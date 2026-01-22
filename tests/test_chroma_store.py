# tests/test_chroma_store.py
import pytest
import tempfile
import shutil
from pathlib import Path


@pytest.fixture
def temp_db_path():
    path = tempfile.mkdtemp()
    yield path
    shutil.rmtree(path)


def test_add_documents_and_query(temp_db_path):
    from src.knowledge_base.chroma_store import ChromaStore
    from unittest.mock import patch

    # Mock embeddings
    with patch('src.knowledge_base.chroma_store.get_embeddings_batch') as mock_embed_batch:
        with patch('src.knowledge_base.chroma_store.get_embedding') as mock_embed:
            mock_embed_batch.return_value = [[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]]
            mock_embed.return_value = [0.1, 0.2, 0.3]

            store = ChromaStore(persist_directory=temp_db_path)

            docs = [
                {'text': 'Our company was founded in 2010.', 'source': 'about.docx'},
                {'text': 'We have 500 employees worldwide.', 'source': 'about.docx'}
            ]
            store.add_documents(docs)

            results = store.query('When was the company founded?', n_results=1)

    assert len(results) == 1
    assert 'founded' in results[0]['text'].lower() or '2010' in results[0]['text']


def test_list_sources(temp_db_path):
    from src.knowledge_base.chroma_store import ChromaStore
    from unittest.mock import patch

    with patch('src.knowledge_base.chroma_store.get_embeddings_batch') as mock_embed:
        mock_embed.return_value = [[0.1, 0.2], [0.3, 0.4]]

        store = ChromaStore(persist_directory=temp_db_path)
        docs = [
            {'text': 'Test 1', 'source': 'doc1.docx'},
            {'text': 'Test 2', 'source': 'doc2.xlsx'}
        ]
        store.add_documents(docs)

        sources = store.list_sources()

    assert 'doc1.docx' in sources
    assert 'doc2.xlsx' in sources


def test_delete_by_source(temp_db_path):
    from src.knowledge_base.chroma_store import ChromaStore
    from unittest.mock import patch

    with patch('src.knowledge_base.chroma_store.get_embeddings_batch') as mock_embed_batch:
        with patch('src.knowledge_base.chroma_store.get_embedding') as mock_embed:
            mock_embed_batch.return_value = [[0.1, 0.2], [0.3, 0.4]]
            mock_embed.return_value = [0.1, 0.2]

            store = ChromaStore(persist_directory=temp_db_path)
            docs = [
                {'text': 'Keep this', 'source': 'keep.docx'},
                {'text': 'Delete this', 'source': 'delete.docx'}
            ]
            store.add_documents(docs)
            store.delete_by_source('delete.docx')

            sources = store.list_sources()

    assert 'keep.docx' in sources
    assert 'delete.docx' not in sources
