import streamlit as st
from datetime import datetime
from io import BytesIO
from reportlab.pdfgen import canvas

import auth
import db_utils
from fact_checker import FactChecker
from pdf_export import generate_fact_check_pdf

# --- Initialize database ---
db_utils.init_db()

# --- Page Config ---
st.set_page_config(
    page_title="AI Fake News Detector",
    page_icon="🔍",
    layout="wide"
)

# --- Sidebar Configuration ---
with st.sidebar:
    
    st.header("Configuration")

    api_base = st.text_input(
        "API Base URL",
        value="http://localhost:1234/v1",
        help="LM Studio running Qwen2.5 endpoint"
    )

    model_option = st.selectbox(
        "Select Model",
        ["qwen1.5-1.8b-chat"],
        index=0
    )

# --- Fact Check Page ---
def show_fact_check_page():
    st.markdown("""
        This app uses a local Qwen2.5 model to verify the accuracy of news claims.
        Enter your statement below to get a fact-check report based on web evidence.
    """)

    user_input = st.text_area("🔎 Enter news or statement to verify:", height=200)

    if st.button("Verify"):
        if not user_input.strip():
            st.warning("Please enter a statement.")
            return

        with st.spinner("Verifying..."):
            temperature = 0.7
            max_tokens = 1024
            checker = FactChecker(api_base, model_option, temperature, max_tokens)

            try:
                result = checker.check_claim(user_input)

            except Exception as e:
                st.error(f"Error during fact check: {str(e)}")
                return

        if not isinstance(result, dict):
            st.error("Unexpected response format from fact checker.")
            return

        st.subheader("✅ Result")
        st.write("**Claim:**", result.get('claim', 'N/A'))
        st.write("**Verdict:**", result.get('verdict', 'N/A'))
        st.write("**Reasoning:**", result.get('reasoning', 'N/A'))

        evidence = result.get('evidence', [])
        st.write("**Evidence:**")
        if isinstance(evidence, list) and evidence:
            for i, e in enumerate(evidence):
                st.markdown(f"**[{i+1}]** {e.get('text', 'No text available')}")
                st.markdown(f"Source: {e.get('source', 'N/A')}")
                if 'similarity' in e:
                    st.markdown(f"Similarity: {e['similarity']:.2f}")
                st.markdown("---")
        else:
            st.info("No evidence found.")

# --- History Page ---
def show_history_page():
    st.header("History")
    st.write("Your previous fact checks:")

    items_per_page = 5
    total_items = db_utils.count_user_history(st.session_state.user_id)
    if 'history_page' not in st.session_state:
        st.session_state.history_page = 0

    total_pages = (total_items + items_per_page - 1) // items_per_page

    if total_pages > 1:
        col1, col2, col3 = st.columns([1, 3, 1])
        with col1:
            if st.button("Previous", disabled=(st.session_state.history_page == 0)):
                st.session_state.history_page -= 1
                st.rerun()
        with col2:
            st.write(f"Page {st.session_state.history_page + 1} of {total_pages}")
        with col3:
            if st.button("Next", disabled=(st.session_state.history_page == total_pages - 1)):
                st.session_state.history_page += 1
                st.rerun()

    history_items = db_utils.get_user_history(
        st.session_state.user_id,
        limit=items_per_page,
        offset=st.session_state.history_page * items_per_page
    )

    if not history_items:
        st.info("No history found.")
        return

    for item in history_items:
        with st.container():
            st.subheader(f"{item['claim'][:100]}..." if len(item['claim']) > 100 else item['claim'])

            verdict = item['verdict'].upper()
            emoji = "✅" if verdict == "TRUE" else "❌" if verdict == "FALSE" else "⚠️" if verdict == "PARTIALLY TRUE" else "❓"
            st.write(f"Verdict: {emoji} {verdict}")
            st.write(f"Time: {item['created_at']}")

            if st.button("View Details", key=f"view_{item['id']}"):
                st.session_state.current_history_id = item['id']
                st.session_state.page = 'details'
                st.rerun()

            st.divider()

# --- Detail View ---
def show_history_detail_page():
    if st.session_state.current_history_id is None:
        st.error("No history selected.")
        return

    history_item = db_utils.get_history_by_id(st.session_state.current_history_id)
    if not history_item:
        st.error("Record not found.")
        return

    if st.button("Back to History"):
        st.session_state.page = 'history'
        st.rerun()

    st.header("Fact Check Details")
    st.write("Original Text:", history_item['original_text'])
    st.write("🔍 Claim:", history_item['claim'])

    st.write("🔗 Evidence:")
    for j, chunk in enumerate(history_item['evidence']):
        st.markdown(f"**[{j+1}]:**")
        st.markdown(chunk['text'])
        st.markdown(f"Source: {chunk['source']}")
        if 'similarity' in chunk:
            st.markdown(f"Similarity: {chunk['similarity']:.2f}")
        st.markdown("---")

    verdict = history_item['verdict'].upper()
    emoji = "✅" if verdict == "TRUE" else "❌" if verdict == "FALSE" else "⚠️" if verdict == "PARTIALLY TRUE" else "❓"
    st.subheader(f"{emoji} Verdict: {verdict}")
    st.write("Reasoning:", history_item['reasoning'])

    st.divider()
    st.subheader("📄 Export Report")

    try:
        pdf_data = generate_fact_check_pdf(history_item)
        current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"Fact_Check_Report_{current_time}.pdf"

        import base64
        pdf_b64 = base64.b64encode(pdf_data).decode()
        href = f"""
        <a href="data:application/pdf;base64,{pdf_b64}"
        download="{filename}" target="_blank"
        style="padding:0.5em 1em; background-color:#4CAF50; color:white; text-decoration:none; border-radius:4px;">
        Download PDF
        </a>
        """
        st.markdown(href, unsafe_allow_html=True)

    except Exception as e:
        st.error(f"PDF export error: {str(e)}")

# --- Page Control ---
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'current_history_id' not in st.session_state:
    st.session_state.current_history_id = None

# --- Authenticated View ---
is_authenticated = auth.show_auth_ui()

if is_authenticated:
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        st.title("AI Fake News Detector")
    with col2:
        if st.button("Home"):
            st.session_state.page = 'home'
            st.rerun()
    with col3:
        if st.button("History"):
            st.session_state.page = 'history'
            st.rerun()
    with col4:
        if st.button("Logout"):
            auth.logout()
            st.rerun()

    st.write(f"Logged in as: {st.session_state.username}")

    if st.session_state.page == 'home':
        show_fact_check_page()
    elif st.session_state.page == 'history':
        show_history_page()
    elif st.session_state.page == 'details':
        show_history_detail_page()
