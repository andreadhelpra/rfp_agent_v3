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
