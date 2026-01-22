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
