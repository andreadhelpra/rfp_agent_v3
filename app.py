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
