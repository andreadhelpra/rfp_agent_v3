# src/generation/answer_generator.py
import os
from openai import OpenAI
from dotenv import load_dotenv

from src.knowledge_base.chroma_store import ChromaStore
from src.generation.prompts import (
    build_answer_prompt,
    get_system_prompt_answer
)

load_dotenv()

# Lazy initialization of client and store
client = None
chroma_store = None


def _get_client():
    """Get or create the OpenAI client."""
    global client
    if client is None:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return client


def get_store() -> ChromaStore:
    """Get or create the Chroma store singleton."""
    global chroma_store
    if chroma_store is None:
        chroma_store = ChromaStore()
    return chroma_store


def set_store(store: ChromaStore) -> None:
    """Set the Chroma store (for testing)."""
    global chroma_store
    chroma_store = store


def calculate_confidence(context_chunks: list[dict]) -> str:
    """Calculate confidence based on retrieved context."""
    if not context_chunks:
        return 'low'

    # Check distances (lower is better for cosine similarity in Chroma)
    avg_distance = sum(c.get('distance', 1.0) for c in context_chunks) / len(context_chunks)

    if avg_distance < 0.3:
        return 'high'
    elif avg_distance < 0.5:
        return 'medium'
    else:
        return 'low'


def generate_answer(
    question: str,
    instructions: str = None,
    n_context: int = 5,
    store: ChromaStore = None
) -> dict:
    """Generate an answer for an RFP question.

    Returns:
        dict with keys: answer, confidence, sources
    """
    store = store or get_store()

    # Retrieve relevant context
    context_chunks = store.query(question, n_results=n_context)

    # Calculate confidence
    confidence = calculate_confidence(context_chunks)

    # Build prompt
    prompt = build_answer_prompt(question, context_chunks, instructions)

    # Generate answer
    response = _get_client().chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[
            {"role": "system", "content": get_system_prompt_answer()},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )

    answer = response.choices[0].message.content

    # Extract sources
    sources = list(set(c.get('source', 'Unknown') for c in context_chunks))

    return {
        'answer': answer,
        'confidence': confidence,
        'sources': sources,
        'context_chunks': context_chunks
    }
