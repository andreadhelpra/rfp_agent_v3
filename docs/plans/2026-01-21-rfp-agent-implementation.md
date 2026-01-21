# RFP Agent Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Streamlit web app that auto-fills RFP Excel files by querying a Chroma vector database of past RFP responses using OpenAI.

**Architecture:** RAG pipeline with Chroma for vector storage, OpenAI for embeddings and generation. Streamlit provides file upload, column mapping, answer review, and export. Documents are chunked intelligently to preserve Q&A pairs.

**Tech Stack:** Python 3.11+, Streamlit, Chroma, OpenAI API, openpyxl, python-docx

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `src/__init__.py`
- Create: `src/knowledge_base/__init__.py`
- Create: `src/rfp_processor/__init__.py`
- Create: `src/generation/__init__.py`
- Create: `src/ui/__init__.py`
- Create: `tests/__init__.py`
- Create: `data/.gitkeep`

**Step 1: Create requirements.txt**

```txt
streamlit>=1.31.0
chromadb>=0.4.22
openai>=1.12.0
openpyxl>=3.1.2
python-docx>=1.1.0
python-dotenv>=1.0.0
pypdf>=4.0.0
pytest>=8.0.0
```

**Step 2: Create .env.example**

```
OPENAI_API_KEY=your_api_key_here
```

**Step 3: Create .gitignore**

```
.env
__pycache__/
*.pyc
.pytest_cache/
data/chroma_db/
*.egg-info/
dist/
build/
.streamlit/
```

**Step 4: Create directory structure and __init__.py files**

Create all `__init__.py` files as empty files and `data/.gitkeep` as empty.

**Step 5: Install dependencies**

Run: `pip install -r requirements.txt`
Expected: All packages install successfully

**Step 6: Commit**

```bash
git add -A
git commit -m "chore: project setup with dependencies and structure"
```

---

## Task 2: OpenAI Embeddings Module

**Files:**
- Create: `src/knowledge_base/embeddings.py`
- Create: `tests/test_embeddings.py`

**Step 1: Write the failing test**

```python
# tests/test_embeddings.py
import pytest
from unittest.mock import patch, MagicMock

def test_get_embedding_returns_list_of_floats():
    from src.knowledge_base.embeddings import get_embedding

    mock_response = MagicMock()
    mock_response.data = [MagicMock(embedding=[0.1, 0.2, 0.3])]

    with patch('src.knowledge_base.embeddings.client') as mock_client:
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

    with patch('src.knowledge_base.embeddings.client') as mock_client:
        mock_client.embeddings.create.return_value = mock_response
        result = get_embeddings_batch(["text1", "text2"])

    assert len(result) == 2
    assert result[0] == [0.1, 0.2]
    assert result[1] == [0.3, 0.4]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_embeddings.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/knowledge_base/embeddings.py
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

EMBEDDING_MODEL = "text-embedding-3-small"


def get_embedding(text: str) -> list[float]:
    """Get embedding for a single text."""
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text
    )
    return response.data[0].embedding


def get_embeddings_batch(texts: list[str]) -> list[list[float]]:
    """Get embeddings for multiple texts in a single API call."""
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts
    )
    return [item.embedding for item in response.data]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_embeddings.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/knowledge_base/embeddings.py tests/test_embeddings.py
git commit -m "feat: add OpenAI embeddings module"
```

---

## Task 3: Document Loader Module

**Files:**
- Create: `src/knowledge_base/document_loader.py`
- Create: `tests/test_document_loader.py`

**Step 1: Write the failing tests**

```python
# tests/test_document_loader.py
import pytest
from pathlib import Path
import tempfile
from openpyxl import Workbook
from docx import Document


def test_load_excel_extracts_text_chunks():
    from src.knowledge_base.document_loader import load_excel

    # Create test Excel file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['B1'] = 'Answer'
        ws['A2'] = 'What is your company name?'
        ws['B2'] = 'Our company is Acme Corp.'
        wb.save(f.name)

        chunks = load_excel(f.name)

    assert len(chunks) > 0
    assert any('Acme Corp' in chunk['text'] for chunk in chunks)
    assert all('source' in chunk for chunk in chunks)


def test_load_docx_extracts_paragraphs():
    from src.knowledge_base.document_loader import load_docx

    with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as f:
        doc = Document()
        doc.add_paragraph('This is a test paragraph.')
        doc.add_paragraph('This is another paragraph.')
        doc.save(f.name)

        chunks = load_docx(f.name)

    assert len(chunks) > 0
    assert any('test paragraph' in chunk['text'] for chunk in chunks)


def test_chunk_text_respects_max_size():
    from src.knowledge_base.document_loader import chunk_text

    long_text = "word " * 1000  # Long text
    chunks = chunk_text(long_text, max_chunk_size=500, overlap=50)

    assert all(len(chunk) <= 550 for chunk in chunks)  # Allow some overflow for word boundaries
    assert len(chunks) > 1
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_document_loader.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/knowledge_base/document_loader.py
from pathlib import Path
from openpyxl import load_workbook
from docx import Document
import pypdf


def chunk_text(text: str, max_chunk_size: int = 1000, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks."""
    if len(text) <= max_chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chunk_size

        # Try to break at a sentence or word boundary
        if end < len(text):
            # Look for sentence end
            for sep in ['. ', '.\n', '\n\n', '\n', ' ']:
                last_sep = text[start:end].rfind(sep)
                if last_sep > max_chunk_size // 2:
                    end = start + last_sep + len(sep)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap

    return chunks


def load_excel(file_path: str) -> list[dict]:
    """Load Excel file and extract text chunks with Q&A pair detection."""
    wb = load_workbook(file_path, data_only=True)
    chunks = []
    source = Path(file_path).name

    for sheet in wb.worksheets:
        rows_text = []
        for row in sheet.iter_rows(values_only=True):
            row_values = [str(cell) if cell is not None else '' for cell in row]
            row_text = ' | '.join(v for v in row_values if v.strip())
            if row_text.strip():
                rows_text.append(row_text)

        # Combine rows into chunks
        full_text = '\n'.join(rows_text)
        for chunk in chunk_text(full_text):
            chunks.append({
                'text': chunk,
                'source': source,
                'sheet': sheet.title
            })

    return chunks


def load_docx(file_path: str) -> list[dict]:
    """Load Word document and extract text chunks."""
    doc = Document(file_path)
    source = Path(file_path).name

    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    full_text = '\n\n'.join(paragraphs)

    chunks = []
    for chunk in chunk_text(full_text):
        chunks.append({
            'text': chunk,
            'source': source
        })

    return chunks


def load_pdf(file_path: str) -> list[dict]:
    """Load PDF and extract text chunks."""
    reader = pypdf.PdfReader(file_path)
    source = Path(file_path).name

    full_text = ''
    for page in reader.pages:
        full_text += page.extract_text() + '\n'

    chunks = []
    for chunk in chunk_text(full_text):
        chunks.append({
            'text': chunk,
            'source': source
        })

    return chunks


def load_document(file_path: str) -> list[dict]:
    """Load any supported document type."""
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == '.xlsx' or suffix == '.xls':
        return load_excel(file_path)
    elif suffix == '.docx':
        return load_docx(file_path)
    elif suffix == '.pdf':
        return load_pdf(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_document_loader.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/knowledge_base/document_loader.py tests/test_document_loader.py
git commit -m "feat: add document loader with chunking support"
```

---

## Task 4: Chroma Store Module

**Files:**
- Create: `src/knowledge_base/chroma_store.py`
- Create: `tests/test_chroma_store.py`

**Step 1: Write the failing tests**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_chroma_store.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_chroma_store.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/knowledge_base/chroma_store.py tests/test_chroma_store.py
git commit -m "feat: add Chroma vector store with CRUD operations"
```

---

## Task 5: Excel Parser Module

**Files:**
- Create: `src/rfp_processor/excel_parser.py`
- Create: `tests/test_excel_parser.py`

**Step 1: Write the failing tests**

```python
# tests/test_excel_parser.py
import pytest
import tempfile
from openpyxl import Workbook


def test_parse_excel_returns_dataframe_like_structure():
    from src.rfp_processor.excel_parser import parse_excel

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['B1'] = 'Answer'
        ws['C1'] = 'Comment'
        ws['A2'] = 'What is X?'
        ws['B2'] = ''
        ws['C2'] = ''
        wb.save(f.name)

        result = parse_excel(f.name)

    assert 'headers' in result
    assert 'rows' in result
    assert 'sheet_names' in result
    assert len(result['rows']) >= 1


def test_get_preview_returns_limited_rows():
    from src.rfp_processor.excel_parser import parse_excel, get_preview

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        wb = Workbook()
        ws = wb.active
        for i in range(1, 51):
            ws[f'A{i}'] = f'Question {i}'
        wb.save(f.name)

        data = parse_excel(f.name)
        preview = get_preview(data, max_rows=10)

    assert len(preview['rows']) == 10


def test_get_column_letters():
    from src.rfp_processor.excel_parser import get_column_letters

    letters = get_column_letters(5)
    assert letters == ['A', 'B', 'C', 'D', 'E']
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_excel_parser.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/rfp_processor/excel_parser.py
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from pathlib import Path


def parse_excel(file_path: str, sheet_name: str = None) -> dict:
    """Parse Excel file and return structured data."""
    wb = load_workbook(file_path, data_only=True)

    if sheet_name:
        ws = wb[sheet_name]
    else:
        ws = wb.active

    # Get all data
    rows = []
    headers = []
    max_col = 0

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        # Find actual max column (not None)
        row_data = list(row)
        while row_data and row_data[-1] is None:
            row_data.pop()

        if row_data:
            max_col = max(max_col, len(row_data))

        if row_idx == 1:
            headers = [str(cell) if cell else f'Column {i+1}' for i, cell in enumerate(row_data)]

        rows.append({
            'row_number': row_idx,
            'cells': [str(cell) if cell is not None else '' for cell in row_data]
        })

    return {
        'headers': headers,
        'rows': rows,
        'sheet_names': wb.sheetnames,
        'active_sheet': ws.title,
        'max_columns': max_col,
        'file_path': str(file_path)
    }


def get_preview(data: dict, max_rows: int = 20) -> dict:
    """Get a preview of the parsed data with limited rows."""
    return {
        **data,
        'rows': data['rows'][:max_rows]
    }


def get_column_letters(count: int) -> list[str]:
    """Get column letters for given count (A, B, C, ...)."""
    return [get_column_letter(i) for i in range(1, count + 1)]


def get_rows_for_processing(data: dict, skip_rows: list[int] = None) -> list[dict]:
    """Get rows ready for processing, optionally skipping specified rows."""
    skip_rows = skip_rows or []
    return [
        row for row in data['rows']
        if row['row_number'] not in skip_rows
    ]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_excel_parser.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/rfp_processor/excel_parser.py tests/test_excel_parser.py
git commit -m "feat: add Excel parser module"
```

---

## Task 6: Column Mapper Module

**Files:**
- Create: `src/rfp_processor/column_mapper.py`
- Create: `tests/test_column_mapper.py`

**Step 1: Write the failing tests**

```python
# tests/test_column_mapper.py
import pytest
import json
import tempfile
from pathlib import Path


def test_detect_columns_returns_mapping():
    from src.rfp_processor.column_mapper import detect_columns
    from unittest.mock import patch, MagicMock

    data = {
        'headers': ['Question', 'Response', 'Comments'],
        'rows': [
            {'row_number': 1, 'cells': ['Question', 'Response', 'Comments']},
            {'row_number': 2, 'cells': ['What is X?', '', '']},
        ],
        'max_columns': 3
    }

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='{"question_col": 0, "answer_col": 1, "comment_col": 2, "skip_rows": [1]}'))]

    with patch('src.rfp_processor.column_mapper.client') as mock_client:
        mock_client.chat.completions.create.return_value = mock_response
        result = detect_columns(data)

    assert 'question_col' in result
    assert 'answer_col' in result
    assert 'comment_col' in result


def test_save_and_load_mapping():
    from src.rfp_processor.column_mapper import save_mapping, load_mapping

    with tempfile.TemporaryDirectory() as tmpdir:
        mapping = {
            'question_col': 0,
            'answer_col': 1,
            'comment_col': 2,
            'skip_rows': [1]
        }

        save_mapping('test_profile', mapping, tmpdir)
        loaded = load_mapping('test_profile', tmpdir)

    assert loaded == mapping


def test_list_saved_mappings():
    from src.rfp_processor.column_mapper import save_mapping, list_mappings

    with tempfile.TemporaryDirectory() as tmpdir:
        save_mapping('profile1', {'question_col': 0}, tmpdir)
        save_mapping('profile2', {'question_col': 1}, tmpdir)

        mappings = list_mappings(tmpdir)

    assert 'profile1' in mappings
    assert 'profile2' in mappings
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_column_mapper.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/rfp_processor/column_mapper.py
import os
import json
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MAPPINGS_DIR = "data/mappings"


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

    response = client.chat.completions.create(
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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_column_mapper.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/rfp_processor/column_mapper.py tests/test_column_mapper.py
git commit -m "feat: add AI-assisted column mapper with profile storage"
```

---

## Task 7: Excel Writer Module

**Files:**
- Create: `src/rfp_processor/excel_writer.py`
- Create: `tests/test_excel_writer.py`

**Step 1: Write the failing tests**

```python
# tests/test_excel_writer.py
import pytest
import tempfile
from openpyxl import Workbook, load_workbook


def test_write_answers_to_excel():
    from src.rfp_processor.excel_writer import write_answers

    # Create source file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as src:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['B1'] = 'Answer'
        ws['C1'] = 'Comment'
        ws['A2'] = 'What is X?'
        ws['B2'] = ''
        ws['C2'] = ''
        wb.save(src.name)

        # Answers to write
        answers = [
            {'row': 2, 'answer': 'X is a variable.', 'comment': 'Clear and concise.'}
        ]

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as dest:
            write_answers(
                source_path=src.name,
                dest_path=dest.name,
                answers=answers,
                answer_col=1,  # B
                comment_col=2  # C
            )

            # Verify
            result_wb = load_workbook(dest.name)
            result_ws = result_wb.active

            assert result_ws['B2'].value == 'X is a variable.'
            assert result_ws['C2'].value == 'Clear and concise.'


def test_write_preserves_formatting():
    from src.rfp_processor.excel_writer import write_answers
    from openpyxl.styles import Font

    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as src:
        wb = Workbook()
        ws = wb.active
        ws['A1'] = 'Question'
        ws['A1'].font = Font(bold=True)
        ws['A2'] = 'Test?'
        wb.save(src.name)

        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as dest:
            write_answers(src.name, dest.name, [], 1, None)

            result_wb = load_workbook(dest.name)
            assert result_wb.active['A1'].font.bold == True
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_excel_writer.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/rfp_processor/excel_writer.py
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import shutil


def write_answers(
    source_path: str,
    dest_path: str,
    answers: list[dict],
    answer_col: int,
    comment_col: int = None,
    sheet_name: str = None
) -> None:
    """Write answers back to Excel file, preserving formatting.

    Args:
        source_path: Path to original Excel file
        dest_path: Path for output file
        answers: List of dicts with 'row', 'answer', and optionally 'comment'
        answer_col: 0-based column index for answers
        comment_col: 0-based column index for comments (optional)
        sheet_name: Name of sheet to modify (default: active sheet)
    """
    # Copy the source file to preserve formatting
    shutil.copy2(source_path, dest_path)

    # Open and modify
    wb = load_workbook(dest_path)
    ws = wb[sheet_name] if sheet_name else wb.active

    answer_letter = get_column_letter(answer_col + 1)
    comment_letter = get_column_letter(comment_col + 1) if comment_col is not None else None

    for answer_data in answers:
        row = answer_data['row']

        # Write answer
        if 'answer' in answer_data and answer_data['answer']:
            ws[f'{answer_letter}{row}'] = answer_data['answer']

        # Write comment
        if comment_letter and 'comment' in answer_data and answer_data['comment']:
            ws[f'{comment_letter}{row}'] = answer_data['comment']

    wb.save(dest_path)
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_excel_writer.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/rfp_processor/excel_writer.py tests/test_excel_writer.py
git commit -m "feat: add Excel writer with formatting preservation"
```

---

## Task 8: Prompts Module

**Files:**
- Create: `src/generation/prompts.py`
- Create: `tests/test_prompts.py`

**Step 1: Write the failing tests**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_prompts.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_prompts.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/generation/prompts.py tests/test_prompts.py
git commit -m "feat: add prompt templates for answer and comment generation"
```

---

## Task 9: Answer Generator Module

**Files:**
- Create: `src/generation/answer_generator.py`
- Create: `tests/test_answer_generator.py`

**Step 1: Write the failing tests**

```python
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

    with patch('src.generation.answer_generator.chroma_store') as mock_store:
        with patch('src.generation.answer_generator.client') as mock_client:
            mock_store.query.return_value = mock_query_results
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

    with patch('src.generation.answer_generator.chroma_store') as mock_store:
        with patch('src.generation.answer_generator.client') as mock_client:
            mock_store.query.return_value = []
            mock_client.chat.completions.create.return_value = mock_response

            result = generate_answer('What is X?')

    assert result['confidence'] == 'low'
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_answer_generator.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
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

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
chroma_store = None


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
    response = client.chat.completions.create(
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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_answer_generator.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/generation/answer_generator.py tests/test_answer_generator.py
git commit -m "feat: add RAG-powered answer generator"
```

---

## Task 10: Comment Generator Module

**Files:**
- Create: `src/generation/comment_generator.py`
- Create: `tests/test_comment_generator.py`

**Step 1: Write the failing tests**

```python
# tests/test_comment_generator.py
import pytest
from unittest.mock import patch, MagicMock


def test_generate_comment_returns_text():
    from src.generation.comment_generator import generate_comment

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content='Our proven track record demonstrates excellence.'))]

    with patch('src.generation.comment_generator.client') as mock_client:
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_comment_generator.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write minimal implementation**

```python
# src/generation/comment_generator.py
import os
from openai import OpenAI
from dotenv import load_dotenv

from src.generation.prompts import build_comment_prompt, get_system_prompt_comment

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def generate_comment(question: str, answer: str) -> str:
    """Generate a persuasive comment based on the question and answer.

    Returns:
        A brief, client-focused comment highlighting value/differentiators.
    """
    if not answer or not answer.strip():
        return ''

    prompt = build_comment_prompt(question, answer)

    response = client.chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=[
            {"role": "system", "content": get_system_prompt_comment()},
            {"role": "user", "content": prompt}
        ],
        temperature=0.5,
        max_tokens=150
    )

    return response.choices[0].message.content.strip()
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_comment_generator.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add src/generation/comment_generator.py tests/test_comment_generator.py
git commit -m "feat: add persuasive comment generator"
```

---

## Task 11: Knowledge Base UI Tab

**Files:**
- Create: `src/ui/knowledge_base_tab.py`

**Step 1: Write the implementation**

```python
# src/ui/knowledge_base_tab.py
import streamlit as st
from src.knowledge_base.chroma_store import ChromaStore
from src.knowledge_base.document_loader import load_document


def render_knowledge_base_tab():
    """Render the Knowledge Base management tab."""
    st.header("Knowledge Base Management")

    # Initialize store
    if 'kb_store' not in st.session_state:
        st.session_state.kb_store = ChromaStore()

    store = st.session_state.kb_store

    # Upload section
    st.subheader("Upload Documents")
    uploaded_files = st.file_uploader(
        "Upload previous RFP responses (Excel, Word, PDF)",
        type=['xlsx', 'xls', 'docx', 'pdf'],
        accept_multiple_files=True,
        key='kb_uploader'
    )

    if uploaded_files:
        if st.button("Process and Add to Knowledge Base", key='kb_process'):
            progress = st.progress(0)
            status = st.empty()

            for i, file in enumerate(uploaded_files):
                status.text(f"Processing {file.name}...")

                # Save temporarily
                import tempfile
                import os

                with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.name)[1]) as tmp:
                    tmp.write(file.read())
                    tmp_path = tmp.name

                try:
                    # Load and chunk document
                    chunks = load_document(tmp_path)

                    # Add source filename to chunks
                    for chunk in chunks:
                        chunk['source'] = file.name

                    # Add to store
                    store.add_documents(chunks)
                    st.success(f"Added {len(chunks)} chunks from {file.name}")

                except Exception as e:
                    st.error(f"Error processing {file.name}: {str(e)}")

                finally:
                    os.unlink(tmp_path)

                progress.progress((i + 1) / len(uploaded_files))

            status.text("Done!")

    # Current documents section
    st.subheader("Current Documents")
    sources = store.list_sources()

    if sources:
        st.write(f"**{len(sources)} documents** in knowledge base ({store.get_document_count()} chunks total)")

        for source in sorted(sources):
            col1, col2 = st.columns([4, 1])
            col1.write(f"📄 {source}")
            if col2.button("Delete", key=f"del_{source}"):
                store.delete_by_source(source)
                st.rerun()
    else:
        st.info("No documents in knowledge base yet. Upload some documents above.")

    # Search test section
    st.subheader("Test Search")
    test_query = st.text_input("Test a search query:", key='kb_test_query')

    if test_query:
        results = store.query(test_query, n_results=3)
        if results:
            for i, result in enumerate(results, 1):
                with st.expander(f"Result {i} (from {result['source']})"):
                    st.write(result['text'])
                    st.caption(f"Distance: {result.get('distance', 'N/A'):.4f}")
        else:
            st.write("No results found.")
```

**Step 2: Commit**

```bash
git add src/ui/knowledge_base_tab.py
git commit -m "feat: add knowledge base management UI tab"
```

---

## Task 12: Process RFP UI Tab

**Files:**
- Create: `src/ui/process_rfp_tab.py`

**Step 1: Write the implementation**

```python
# src/ui/process_rfp_tab.py
import streamlit as st
import tempfile
import os
from src.rfp_processor.excel_parser import parse_excel, get_preview, get_column_letters
from src.rfp_processor.column_mapper import detect_columns, save_mapping, load_mapping, list_mappings
from src.knowledge_base.document_loader import load_docx


def render_process_rfp_tab():
    """Render the RFP processing tab."""
    st.header("Process RFP")

    # Initialize session state
    if 'rfp_data' not in st.session_state:
        st.session_state.rfp_data = None
    if 'column_mapping' not in st.session_state:
        st.session_state.column_mapping = None
    if 'instructions' not in st.session_state:
        st.session_state.instructions = None
    if 'rfp_file_path' not in st.session_state:
        st.session_state.rfp_file_path = None

    # Step 1: Upload RFP
    st.subheader("1. Upload RFP Excel File")
    rfp_file = st.file_uploader(
        "Upload the RFP Excel file to fill out",
        type=['xlsx', 'xls'],
        key='rfp_uploader'
    )

    if rfp_file:
        # Save temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp:
            tmp.write(rfp_file.read())
            st.session_state.rfp_file_path = tmp.name

        # Parse Excel
        st.session_state.rfp_data = parse_excel(st.session_state.rfp_file_path)
        st.success(f"Loaded {rfp_file.name}")

    # Step 2: Upload supporting docs (optional)
    st.subheader("2. Upload Supporting Documents (Optional)")
    support_files = st.file_uploader(
        "Upload supporting Word documents",
        type=['docx'],
        accept_multiple_files=True,
        key='support_uploader'
    )

    instructions_text = ""
    if support_files:
        for file in support_files:
            doc_type = st.selectbox(
                f"Type for {file.name}:",
                ["Instructions", "Context"],
                key=f"type_{file.name}"
            )

            if doc_type == "Instructions":
                with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp:
                    tmp.write(file.read())
                    chunks = load_docx(tmp.name)
                    instructions_text += "\n".join(c['text'] for c in chunks) + "\n"
                    os.unlink(tmp.name)

        st.session_state.instructions = instructions_text if instructions_text else None

    # Step 3: Column mapping
    if st.session_state.rfp_data:
        st.subheader("3. Configure Column Mapping")

        data = st.session_state.rfp_data
        preview = get_preview(data, max_rows=15)

        # Show preview
        st.write("**Preview of uploaded file:**")

        # Build a simple table view
        if preview['rows']:
            col_letters = get_column_letters(data['max_columns'])

            # Display as dataframe-like table
            table_data = []
            for row in preview['rows']:
                row_dict = {'Row': row['row_number']}
                for i, cell in enumerate(row['cells']):
                    if i < len(col_letters):
                        row_dict[col_letters[i]] = cell[:50] + '...' if len(cell) > 50 else cell
                table_data.append(row_dict)

            st.dataframe(table_data, use_container_width=True)

        # Load saved mapping option
        saved_mappings = list_mappings()
        col1, col2 = st.columns(2)

        with col1:
            if saved_mappings:
                selected_mapping = st.selectbox(
                    "Load saved mapping:",
                    ["(None)"] + saved_mappings,
                    key='load_mapping'
                )
                if selected_mapping != "(None)":
                    st.session_state.column_mapping = load_mapping(selected_mapping)

        with col2:
            if st.button("Auto-detect columns", key='auto_detect'):
                with st.spinner("Analyzing spreadsheet structure..."):
                    try:
                        mapping = detect_columns(data)
                        st.session_state.column_mapping = mapping
                        st.success(f"Detected mapping (confidence: {mapping.get('confidence', 'unknown')})")
                        if mapping.get('reasoning'):
                            st.caption(mapping['reasoning'])
                    except Exception as e:
                        st.error(f"Error detecting columns: {str(e)}")

        # Manual mapping controls
        st.write("**Column mapping:**")
        col_options = ["(None)"] + get_column_letters(data['max_columns'])

        col1, col2, col3 = st.columns(3)

        current = st.session_state.column_mapping or {}

        with col1:
            q_default = current.get('question_col', 0)
            q_idx = st.selectbox(
                "Question column:",
                range(len(col_options)),
                index=q_default + 1 if isinstance(q_default, int) else 0,
                format_func=lambda x: col_options[x],
                key='q_col'
            )

        with col2:
            a_default = current.get('answer_col', 1)
            a_idx = st.selectbox(
                "Answer column:",
                range(len(col_options)),
                index=a_default + 1 if isinstance(a_default, int) else 0,
                format_func=lambda x: col_options[x],
                key='a_col'
            )

        with col3:
            c_default = current.get('comment_col')
            c_idx = st.selectbox(
                "Comment column:",
                range(len(col_options)),
                index=c_default + 1 if c_default is not None else 0,
                format_func=lambda x: col_options[x],
                key='c_col'
            )

        # Skip rows
        skip_default = current.get('skip_rows', [1])
        skip_rows = st.text_input(
            "Rows to skip (comma-separated):",
            value=','.join(map(str, skip_default)),
            key='skip_rows'
        )

        # Update mapping
        st.session_state.column_mapping = {
            'question_col': q_idx - 1 if q_idx > 0 else None,
            'answer_col': a_idx - 1 if a_idx > 0 else None,
            'comment_col': c_idx - 1 if c_idx > 0 else None,
            'skip_rows': [int(x.strip()) for x in skip_rows.split(',') if x.strip().isdigit()]
        }

        # Save mapping option
        save_name = st.text_input("Save this mapping as:", key='save_mapping_name')
        if save_name and st.button("Save mapping", key='save_mapping_btn'):
            save_mapping(save_name, st.session_state.column_mapping)
            st.success(f"Mapping saved as '{save_name}'")

        # Proceed button
        st.divider()
        if st.button("Generate Answers", key='generate_btn', type='primary'):
            mapping = st.session_state.column_mapping
            if mapping.get('question_col') is None or mapping.get('answer_col') is None:
                st.error("Please select question and answer columns.")
            else:
                st.session_state.ready_to_generate = True
                st.session_state.page = 'review'
                st.rerun()
```

**Step 2: Commit**

```bash
git add src/ui/process_rfp_tab.py
git commit -m "feat: add RFP processing UI tab with column mapping"
```

---

## Task 13: Review Tab UI

**Files:**
- Create: `src/ui/review_tab.py`

**Step 1: Write the implementation**

```python
# src/ui/review_tab.py
import streamlit as st
import tempfile
from src.knowledge_base.chroma_store import ChromaStore
from src.generation.answer_generator import generate_answer, set_store
from src.generation.comment_generator import generate_comment
from src.rfp_processor.excel_writer import write_answers


def render_review_tab():
    """Render the answer review and export tab."""
    st.header("Review & Export")

    # Check if ready to generate
    if not st.session_state.get('ready_to_generate'):
        st.info("Please upload and configure an RFP in the 'Process RFP' tab first.")
        return

    data = st.session_state.rfp_data
    mapping = st.session_state.column_mapping
    instructions = st.session_state.instructions

    # Initialize answers in session state
    if 'generated_answers' not in st.session_state:
        st.session_state.generated_answers = None

    # Generate answers if not done yet
    if st.session_state.generated_answers is None:
        if 'kb_store' not in st.session_state:
            st.session_state.kb_store = ChromaStore()

        set_store(st.session_state.kb_store)

        # Get rows to process
        skip_rows = set(mapping.get('skip_rows', []))
        q_col = mapping['question_col']

        rows_to_process = [
            row for row in data['rows']
            if row['row_number'] not in skip_rows
            and len(row['cells']) > q_col
            and row['cells'][q_col].strip()
        ]

        if not rows_to_process:
            st.warning("No questions found to process.")
            return

        st.write(f"Generating answers for {len(rows_to_process)} questions...")
        progress = st.progress(0)
        status = st.empty()

        answers = []
        for i, row in enumerate(rows_to_process):
            question = row['cells'][q_col]
            status.text(f"Processing: {question[:50]}...")

            try:
                # Generate answer
                result = generate_answer(question, instructions=instructions)

                # Generate comment
                comment = generate_comment(question, result['answer'])

                answers.append({
                    'row': row['row_number'],
                    'question': question,
                    'answer': result['answer'],
                    'comment': comment,
                    'confidence': result['confidence'],
                    'sources': result['sources']
                })
            except Exception as e:
                answers.append({
                    'row': row['row_number'],
                    'question': question,
                    'answer': f"Error: {str(e)}",
                    'comment': '',
                    'confidence': 'error',
                    'sources': []
                })

            progress.progress((i + 1) / len(rows_to_process))

        status.text("Done!")
        st.session_state.generated_answers = answers
        st.rerun()

    # Display answers for review
    answers = st.session_state.generated_answers

    st.write(f"**{len(answers)} answers generated.** Review and edit below:")

    # Confidence legend
    st.caption("🟢 High confidence | 🟡 Medium confidence | 🔴 Low confidence")

    for i, ans in enumerate(answers):
        confidence_icon = {'high': '🟢', 'medium': '🟡', 'low': '🔴', 'error': '❌'}.get(ans['confidence'], '⚪')

        with st.expander(f"{confidence_icon} Row {ans['row']}: {ans['question'][:60]}...", expanded=ans['confidence'] in ['low', 'error']):
            # Editable answer
            new_answer = st.text_area(
                "Answer:",
                value=ans['answer'],
                height=150,
                key=f"answer_{i}"
            )
            answers[i]['answer'] = new_answer

            # Editable comment
            new_comment = st.text_area(
                "Comment:",
                value=ans['comment'],
                height=80,
                key=f"comment_{i}"
            )
            answers[i]['comment'] = new_comment

            # Show sources
            if ans['sources']:
                st.caption(f"Sources: {', '.join(ans['sources'])}")

            # Regenerate button
            col1, col2 = st.columns([1, 4])
            if col1.button("Regenerate", key=f"regen_{i}"):
                with st.spinner("Regenerating..."):
                    result = generate_answer(ans['question'], instructions=instructions)
                    comment = generate_comment(ans['question'], result['answer'])
                    answers[i]['answer'] = result['answer']
                    answers[i]['comment'] = comment
                    answers[i]['confidence'] = result['confidence']
                    answers[i]['sources'] = result['sources']
                    st.rerun()

    # Export section
    st.divider()
    st.subheader("Export")

    if st.button("Export to Excel", type='primary', key='export_btn'):
        with st.spinner("Writing to Excel..."):
            # Create output file
            output_file = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')

            write_answers(
                source_path=st.session_state.rfp_file_path,
                dest_path=output_file.name,
                answers=answers,
                answer_col=mapping['answer_col'],
                comment_col=mapping.get('comment_col')
            )

            # Offer download
            with open(output_file.name, 'rb') as f:
                st.download_button(
                    label="Download Filled RFP",
                    data=f.read(),
                    file_name="rfp_filled.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        st.success("Export complete! Click above to download.")

    # Reset button
    if st.button("Start Over", key='reset_btn'):
        for key in ['rfp_data', 'column_mapping', 'instructions', 'rfp_file_path', 'generated_answers', 'ready_to_generate']:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()
```

**Step 2: Commit**

```bash
git add src/ui/review_tab.py
git commit -m "feat: add answer review and export UI tab"
```

---

## Task 14: Main App Entry Point

**Files:**
- Create: `app.py`

**Step 1: Write the implementation**

```python
# app.py
import streamlit as st

st.set_page_config(
    page_title="RFP Response Agent",
    page_icon="📄",
    layout="wide"
)

from src.ui.knowledge_base_tab import render_knowledge_base_tab
from src.ui.process_rfp_tab import render_process_rfp_tab
from src.ui.review_tab import render_review_tab


def main():
    st.title("📄 RFP Response Agent")
    st.caption("Automatically fill RFP responses using your knowledge base")

    # Check for API key
    import os
    from dotenv import load_dotenv
    load_dotenv()

    if not os.getenv("OPENAI_API_KEY"):
        st.error("⚠️ OpenAI API key not found. Please create a `.env` file with your `OPENAI_API_KEY`.")
        st.code("OPENAI_API_KEY=sk-your-key-here", language="bash")
        st.stop()

    # Navigation tabs
    tab1, tab2, tab3 = st.tabs(["📚 Knowledge Base", "📝 Process RFP", "✅ Review & Export"])

    with tab1:
        render_knowledge_base_tab()

    with tab2:
        render_process_rfp_tab()

    with tab3:
        render_review_tab()


if __name__ == "__main__":
    main()
```

**Step 2: Run the app to verify it works**

Run: `streamlit run app.py`
Expected: Browser opens with the app, showing three tabs

**Step 3: Commit**

```bash
git add app.py
git commit -m "feat: add main Streamlit app entry point"
```

---

## Task 15: Final Integration Test

**Step 1: Create a test RFP Excel file manually or via script**

Create a simple test file with questions in column A, empty answers in column B.

**Step 2: End-to-end test**

1. Start the app: `streamlit run app.py`
2. Go to Knowledge Base tab, upload a sample document
3. Go to Process RFP tab, upload test Excel, configure mapping
4. Go to Review tab, verify answers are generated
5. Export and verify the Excel file has answers filled in

**Step 3: Final commit**

```bash
git add -A
git commit -m "chore: complete RFP agent v1 implementation"
```

---

## Summary

This plan builds the RFP Agent in 15 tasks:

| Task | Component | Description |
|------|-----------|-------------|
| 1 | Setup | Project structure, dependencies |
| 2 | Embeddings | OpenAI embedding functions |
| 3 | Document Loader | Parse Excel, docx, PDF with chunking |
| 4 | Chroma Store | Vector database CRUD operations |
| 5 | Excel Parser | Read and preview Excel structure |
| 6 | Column Mapper | AI-assisted column detection |
| 7 | Excel Writer | Write answers preserving formatting |
| 8 | Prompts | Prompt templates for generation |
| 9 | Answer Generator | RAG pipeline for answers |
| 10 | Comment Generator | Persuasive comment generation |
| 11 | KB UI | Knowledge base management tab |
| 12 | Process UI | RFP upload and mapping tab |
| 13 | Review UI | Answer review and export tab |
| 14 | Main App | Streamlit entry point |
| 15 | Integration | End-to-end testing |
