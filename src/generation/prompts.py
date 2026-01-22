# src/generation/prompts.py

SYSTEM_PROMPT_ANSWER = """You are an expert RFP response writer. Your task is to answer RFP questions based on provided context from previous successful responses.

Guidelines:
- Be accurate and factual, only using information from the provided context
- Be professional and clear in your writing
- If the context doesn't contain relevant information, indicate this clearly
- Match the tone and style of the provided context
- Be concise but complete"""

SYSTEM_PROMPT_COMMENT = """You are an expert RFP response writer specializing in persuasive, client-focused communication.

Your task is to write a brief comment that:
- Highlights key differentiators and strengths
- Uses confident, professional language
- Is concise (1-2 sentences)
- Focuses on value to the client
- Avoids fluff and marketing speak - stay substantive"""


def build_answer_prompt(
    question: str,
    context_chunks: list[dict],
    instructions: str = None
) -> str:
    """Build the prompt for answer generation."""
    prompt_parts = []

    # Add context
    if context_chunks:
        prompt_parts.append("## Relevant Context from Previous Responses\n")
        for i, chunk in enumerate(context_chunks, 1):
            source = chunk.get('source', 'Unknown')
            prompt_parts.append(f"### Source {i}: {source}\n{chunk['text']}\n")
    else:
        prompt_parts.append("## Context\nNo directly relevant previous responses found. Answer based on general best practices or indicate that specific information is not available.\n")

    # Add instructions if provided
    if instructions:
        prompt_parts.append(f"## Special Instructions\n{instructions}\n")

    # Add question
    prompt_parts.append(f"## Question to Answer\n{question}\n")
    prompt_parts.append("## Your Answer\nProvide a clear, professional answer based on the context above:")

    return "\n".join(prompt_parts)


def build_comment_prompt(question: str, answer: str) -> str:
    """Build the prompt for comment generation."""
    return f"""Based on the following RFP question and answer, write a brief persuasive comment that highlights our strengths and value.

## Question
{question}

## Answer
{answer}

## Your Comment
Write 1-2 sentences that are confident, client-focused, and highlight key differentiators:"""


def get_system_prompt_answer() -> str:
    """Get the system prompt for answer generation."""
    return SYSTEM_PROMPT_ANSWER


def get_system_prompt_comment() -> str:
    """Get the system prompt for comment generation."""
    return SYSTEM_PROMPT_COMMENT
