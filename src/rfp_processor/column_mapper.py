# src/rfp_processor/column_mapper.py
import os
import json
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

MAPPINGS_DIR = "data/mappings"

# Lazy initialization of client
client = None


def _get_client():
    """Get or create the OpenAI client."""
    global client
    if client is None:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    return client


def detect_columns(data: dict) -> dict:
    """Use AI to detect question, answer, and comment columns."""
    # Build a preview of the data for the AI
    preview_rows = data['rows'][:10]
    preview_text = "Headers: " + " | ".join(data['headers']) + "\n\n"
    for row in preview_rows:
        preview_text += f"Row {row['row_number']}: " + " | ".join(row['cells']) + "\n"

    prompt = f"""Analyze this spreadsheet preview and identify which columns contain:
1. Questions (the RFP questions to be answered)
2. Answers (where responses should be filled in - usually empty)
3. Comments (optional column for additional comments - usually empty)

Also identify which rows should be skipped (headers, instructions, etc.)

Spreadsheet preview:
{preview_text}

Respond with JSON only:
{{"question_col": <0-based index>, "answer_col": <0-based index>, "comment_col": <0-based index or null>, "skip_rows": [<list of row numbers to skip>], "confidence": "high"|"medium"|"low", "reasoning": "<brief explanation>"}}
"""

    response = _get_client().chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )

    result = json.loads(response.choices[0].message.content)
    return result


def save_mapping(profile_name: str, mapping: dict, directory: str = MAPPINGS_DIR) -> None:
    """Save a column mapping profile for reuse."""
    Path(directory).mkdir(parents=True, exist_ok=True)
    file_path = Path(directory) / f"{profile_name}.json"
    with open(file_path, 'w') as f:
        json.dump(mapping, f, indent=2)


def load_mapping(profile_name: str, directory: str = MAPPINGS_DIR) -> dict:
    """Load a saved column mapping profile."""
    file_path = Path(directory) / f"{profile_name}.json"
    with open(file_path, 'r') as f:
        return json.load(f)


def list_mappings(directory: str = MAPPINGS_DIR) -> list[str]:
    """List all saved mapping profiles."""
    path = Path(directory)
    if not path.exists():
        return []
    return [f.stem for f in path.glob("*.json")]


def delete_mapping(profile_name: str, directory: str = MAPPINGS_DIR) -> None:
    """Delete a saved mapping profile."""
    file_path = Path(directory) / f"{profile_name}.json"
    if file_path.exists():
        file_path.unlink()
