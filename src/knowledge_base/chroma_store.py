# src/knowledge_base/chroma_store.py
import chromadb
from chromadb.config import Settings
from pathlib import Path
import uuid

from src.knowledge_base.embeddings import get_embedding, get_embeddings_batch


class ChromaStore:
    def __init__(self, persist_directory: str = "data/chroma_db"):
        self.persist_directory = persist_directory
        Path(persist_directory).mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="rfp_knowledge_base",
            metadata={"hnsw:space": "cosine"}
        )

    def add_documents(self, documents: list[dict]) -> None:
        """Add documents to the vector store."""
        if not documents:
            return

        texts = [doc['text'] for doc in documents]
        embeddings = get_embeddings_batch(texts)

        ids = [str(uuid.uuid4()) for _ in documents]
        metadatas = [
            {k: v for k, v in doc.items() if k != 'text'}
            for doc in documents
        ]

        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )

    def query(self, query_text: str, n_results: int = 5) -> list[dict]:
        """Query the vector store for similar documents."""
        query_embedding = get_embedding(query_text)

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )

        output = []
        for i in range(len(results['ids'][0])):
            output.append({
                'text': results['documents'][0][i],
                'source': results['metadatas'][0][i].get('source', 'unknown'),
                'distance': results['distances'][0][i],
                **results['metadatas'][0][i]
            })

        return output

    def list_sources(self) -> list[str]:
        """List all unique source documents in the store."""
        all_metadata = self.collection.get(include=["metadatas"])
        sources = set()
        for meta in all_metadata['metadatas']:
            if 'source' in meta:
                sources.add(meta['source'])
        return list(sources)

    def delete_by_source(self, source: str) -> None:
        """Delete all chunks from a specific source document."""
        self.collection.delete(where={"source": source})

    def get_document_count(self) -> int:
        """Get total number of chunks in the store."""
        return self.collection.count()
