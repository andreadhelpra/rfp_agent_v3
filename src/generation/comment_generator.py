# src/generation/comment_generator.py
import os
from openai import OpenAI
from dotenv import load_dotenv

from src.generation.prompts import build_comment_prompt, get_system_prompt_comment

load_dotenv()

# Lazy initialization of client
client = None


def _get_client():
    """Get or create the OpenAI client."""
    global client
    if client is None:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return client


def generate_comment(question: str, answer: str) -> str:
    """Generate a persuasive comment based on the question and answer.

    Returns:
        A brief, client-focused comment highlighting value/differentiators.
    """
    if not answer or not answer.strip():
        return ''

    prompt = build_comment_prompt(question, answer)

    response = _get_client().chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[
            {"role": "system", "content": get_system_prompt_comment()},
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
        max_tokens=150
    )

    return response.choices[0].message.content.strip()
