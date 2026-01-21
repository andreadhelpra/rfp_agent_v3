# RFP Response Automation Tool - Design Document

## Overview

A web-based tool that automates filling out RFP (Request for Proposal) Excel files by querying a knowledge base of previous RFP responses and generating answers using AI.

## Problem Statement

RFPs often contain repetitive questions that have been answered in previous proposals. Manually searching through past responses is time-consuming. This tool automates the process by:
1. Maintaining a searchable knowledge base of past RFP responses
2. Automatically identifying questions and answer columns in new RFPs
3. Generating contextually relevant answers from past responses
4. Producing persuasive comments that highlight value/differentiators

## Tech Stack

| Component | Technology |
|-----------|------------|
| Web UI | Streamlit |
| Vector Database | Chroma (local) |
| LLM | OpenAI GPT-4 |
| Embeddings | OpenAI text-embedding-3-small |
| Excel Processing | openpyxl |
| Word Processing | python-docx |
| Python Version | 3.11+ |

## Architecture

### High-Level Components

**1. Knowledge Base Manager**
- Upload and manage previous RFP documents (Excel, docx, PDF)
- Documents are chunked and embedded using OpenAI's embedding model
- Stored in a local Chroma vector database
- View, search, and delete documents from the knowledge base

**2. RFP Processor**
- Upload a new RFP Excel file plus any supporting docx documents
- AI analyzes the spreadsheet structure and proposes column mappings
- Review and adjust the mapping, optionally save for reuse
- Supporting docx files classified as "context" or "instructions"

**3. Answer Generator & Review**
- For each question, query vector database for relevant past answers
- Generate detailed answer and persuasive comment
- Display all answers in an editable table
- Export to Excel with original formatting preserved

## User Workflow

### Step 1: Build Knowledge Base (one-time setup, then ongoing)
- Navigate to "Knowledge Base" tab
- Upload previous RFP responses (Excel files with Q&A, Word docs, PDFs)
- System extracts text, chunks intelligently (keeping Q&A pairs together)
- Each chunk embedded and stored with metadata (source file, date, section)
- View indexed documents, delete outdated ones as needed

### Step 2: Start a New RFP
- Navigate to "Process RFP" tab
- Upload the RFP Excel file
- Optionally upload supporting docx files
- Tag each docx as "Context" (background info) or "Instructions" (style guidance)

### Step 3: Map Columns
- System displays spreadsheet preview (first 10-20 rows)
- AI proposes column mapping (Questions, Answers, Comments)
- Confirm or adjust using dropdowns
- Specify rows to skip (headers, instruction rows)
- Optionally save mapping profile for similar future RFPs

### Step 4: Generate & Review
- Click "Generate Answers"
- Progress bar shows processing status
- Results in editable table: Question | Answer | Comment
- Click any cell to edit inline
- "Regenerate" button per row for fresh attempts

### Step 5: Export
- Click "Export" to download filled Excel file
- Original formatting preserved, only answer/comment cells updated

## Answer Generation Logic

### Retrieval (RAG Pipeline)
- Question embedded using OpenAI text-embedding-3-small
- Query Chroma for top 5 most similar chunks
- Retrieved chunks include source metadata for citations
- Supporting "Context" docx content also searched

### Answer Generation
GPT-4 prompt includes:
- Current question
- Retrieved context chunks (past answers, relevant docs)
- Instructions from tagged docx files
- System prompt: "You are an RFP response expert..."

Generates detailed, accurate answer based on retrieved context. If no relevant context found, flags as "low confidence."

### Comment Generation
Separate prompt focused on persuasive writing:
- Takes generated answer as input
- Produces concise, client-focused statement
- Highlights differentiators and strengths
- Professional and confident tone, avoids fluff

### Confidence Scoring
- Each answer gets High/Medium/Low confidence indicator
- Based on retrieval similarity scores and context availability
- Low-confidence answers highlighted in yellow for review

## Project Structure

```
rfp_agent_v3/
├── app.py                     # Streamlit entry point
├── requirements.txt           # Python dependencies
├── .env.example               # Template for API keys
│
├── src/
│   ├── __init__.py
│   ├── knowledge_base/
│   │   ├── __init__.py
│   │   ├── embeddings.py      # OpenAI embedding functions
│   │   ├── chroma_store.py    # Chroma DB operations
│   │   └── document_loader.py # Parse Excel, docx, PDF into chunks
│   │
│   ├── rfp_processor/
│   │   ├── __init__.py
│   │   ├── excel_parser.py    # Read Excel, detect structure
│   │   ├── column_mapper.py   # AI-assisted column detection
│   │   └── excel_writer.py    # Write answers back to Excel
│   │
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── answer_generator.py   # RAG + GPT-4 for answers
│   │   ├── comment_generator.py  # Persuasive comment generation
│   │   └── prompts.py            # System prompts and templates
│   │
│   └── ui/
│       ├── __init__.py
│       ├── knowledge_base_tab.py  # KB management UI
│       ├── process_rfp_tab.py     # RFP upload & mapping UI
│       └── review_tab.py          # Answer review & export UI
│
├── data/
│   └── chroma_db/             # Chroma persistent storage
│
└── tests/
    └── ...                    # Unit tests
```

## Error Handling

### Empty or Malformed Files
- Validate uploads before processing
- Clear messages: "Excel file has no data rows" or "Could not parse Word document"

### No Relevant Context Found
- Vector search returns low-similarity results (below threshold)
- Answer marked "Low Confidence" with note
- User can edit manually or add context and retry

### API Failures
- Rate limits/timeouts: automatic retry with exponential backoff (3 attempts)
- Clear error for invalid/missing API key
- Progress shows which question failed, allows "Retry Failed"

### Large RFPs
- Process questions in batches
- Show progress: "Processing question 15 of 87..."
- Allow cancellation mid-process

### Column Mapping Edge Cases
- Merged cells: detect and warn, ask for manual mapping
- Multiple sheets: let user select which sheet
- Hidden columns: ignore by default, option to include

## Data Persistence

- Chroma DB stored locally in `data/chroma_db/`
- Saved column mappings in JSON file
- No sensitive data leaves machine except via OpenAI API calls

## Future Enhancements (Out of Scope for V1)

- Support for additional LLM providers (Anthropic, local models)
- Team collaboration features
- Answer templates and style presets
- Integration with document management systems
- Batch processing multiple RFPs
