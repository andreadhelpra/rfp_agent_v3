# tests/test_prompts.py
import pytest


def test_build_answer_prompt_includes_question():
    from src.generation.prompts import build_answer_prompt

    prompt = build_answer_prompt(
        question="What is your company's experience?",
        context_chunks=[{"text": "We have 10 years experience.", "source": "about.docx"}],
        instructions=None
    )

    assert "What is your company's experience?" in prompt
    assert "10 years experience" in prompt


def test_build_answer_prompt_includes_instructions():
    from src.generation.prompts import build_answer_prompt

    prompt = build_answer_prompt(
        question="What is X?",
        context_chunks=[],
        instructions="Keep answers under 100 words."
    )

    assert "under 100 words" in prompt


def test_build_comment_prompt_includes_answer():
    from src.generation.prompts import build_comment_prompt

    prompt = build_comment_prompt(
        question="What is X?",
        answer="X is our flagship product with advanced features."
    )

    assert "flagship product" in prompt
