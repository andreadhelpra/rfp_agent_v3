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
