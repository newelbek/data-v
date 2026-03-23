"""
app.py – Main Streamlit application: AI-Assisted Data Wrangler & Visualizer.
Supports: Upload (CSV/Excel/JSON/Google Sheets), Profiling, Cleaning Studio,
           Visualization Builder, Export & Report, LLM Assistant.
"""
import streamlit as st
import pandas as pd
import json

# ── Local modules ──
from src.dataloader import upload_ui
from src.profiler import render_overview
from src.cleaner import (
    missing_values_ui,
    duplicates_ui,
    datatypes_ui,
    categorical_ui,
    numeric_cleaning_ui,
    scaling_ui,
    column_ops_ui,
    validation_ui,
)
from src.visualizer import render_visualization_builder
from src.exporter import render_export_page
from src.llm_helper import render_llm_assistant

# ──────────────────────── Page Config ─────────────────────────────
st.set_page_config(
    page_title="Data Wrangler & Visualizer Pro",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────── Custom CSS ──────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}
.stApp {
    background: linear-gradient(135deg, #0e1117 0%, #1a1a2e 50%, #16213e 100%);
}
.main-title {
    background: linear-gradient(135deg, #FF6B6B, #4ECDC4, #45B7D1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    font-size: 2.8rem;
    font-weight: 800;
    text-align: center;
    margin-bottom: 0;
    letter-spacing: -1px;
}
.sub-title {
    color: #718096;
    font-size: 1.1rem;
    text-align: center;
    margin-top: 0;
    margin-bottom: 1.5rem;
}
div[data-testid="stMetric"] {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 12px 16px;
}
div[data-testid="stMetric"] label {
    color: #A0AEC0 !important;
}
.block-container {
    padding-top: 1.5rem !important;
}
section[data-testid="stSidebar"] {
    background: rgba(14, 17, 23, 0.95);
    border-right: 1px solid rgba(255,255,255,0.08);
}
/* Transformation log styling */
.log-entry {
    background: rgba(255,255,255,0.03);
    border-left: 3px solid #4ECDC4;
    padding: 8px 12px;
    margin-bottom: 6px;
    border-radius: 0 8px 8px 0;
    font-size: 0.85rem;
}
</style>
""", unsafe_allow_html=True)

# ──────────────────── Session State Init ──────────────────────────
def initialize_session_state():
    defaults = {
        "raw_df": None,
        "current_df": None,
        "transformation_log": [],
        "undo_stack": [],
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


# ─────────────────── Transformation Log Sidebar ──────────────────
def render_log_sidebar():
    """Show the transformation log + undo in sidebar."""
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📜 Transformation Log")
    log = st.session_state.transformation_log

    if not log:
        st.sidebar.caption("No transformations yet.")
    else:
        for entry in log:
            st.sidebar.markdown(
                f'<div class="log-entry">#{entry["step"]} {entry["operation"]}</div>',
                unsafe_allow_html=True,
            )

        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button("↩️ Undo Last", key="undo_btn"):
                if st.session_state.undo_stack:
                    st.session_state.current_df = st.session_state.undo_stack.pop()
                    st.session_state.transformation_log.pop()
                    st.rerun()
                else:
                    st.sidebar.warning("Nothing to undo.")
        with col2:
            if st.button("🗑️ Reset All", key="reset_transforms_btn"):
                st.session_state.current_df = st.session_state.raw_df.copy()
                st.session_state.transformation_log = []
                st.session_state.undo_stack = []
                st.rerun()


# ──────────────────────── MAIN ────────────────────────────────────
def main():
    initialize_session_state()

    # Header
    st.markdown('<p class="main-title">Data Wrangler & Visualizer ✨</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title">AI-Assisted Data Preparation Studio</p>', unsafe_allow_html=True)

    # Sidebar nav
    st.sidebar.title("🧭 Navigation")

    pages = [
        "📤 A. Upload & Overview",
        "🧹 B. Cleaning Studio",
        "📊 C. Visualization Builder",
        "📦 D. Export & Report",
        "🤖 LLM Assistant",
    ]
    selection = st.sidebar.radio("Go to", pages, label_visibility="collapsed")

    # Reset session
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Reset Entire Session", type="primary", key="reset_session"):
        st.session_state.clear()
        st.rerun()

    # Show transformation log in sidebar
    render_log_sidebar()

    # ────────────── PAGE A: Upload & Overview ─────────────────
    if selection == pages[0]:
        st.header("📤 Upload & Overview")
        st.markdown("Upload your dataset or connect a public Google Sheet to get started.")

        df = upload_ui()

        if df is not None:
            # Store in session state
            if st.session_state.raw_df is None or st.button("🔄 Replace current dataset with this one"):
                st.session_state.raw_df = df.copy()
                st.session_state.current_df = df.copy()
                st.session_state.transformation_log = []
                st.session_state.undo_stack = []

        if st.session_state.current_df is not None:
            render_overview(st.session_state.current_df)
        else:
            st.info("👆 Upload a file above to see the data overview.")

    # ────────────── PAGE B: Cleaning Studio ───────────────────
    elif selection == pages[1]:
        st.header("🧹 Cleaning & Preparation Studio")

        if st.session_state.current_df is None:
            st.warning("⚠️ Please upload a dataset in **Page A** first.")
            return

        df = st.session_state.current_df

        # Show current state
        st.caption(f"Working dataset: **{df.shape[0]:,}** rows × **{df.shape[1]}** columns")

        tool = st.selectbox(
            "Select a cleaning tool:",
            [
                "4.1 Missing Values",
                "4.2 Duplicates",
                "4.3 Data Types & Parsing",
                "4.4 Categorical Data Tools",
                "4.5 Numeric Cleaning & Outliers",
                "4.6 Normalization / Scaling",
                "4.7 Column Operations",
                "4.8 Data Validation Rules",
            ],
            key="cleaning_tool_select",
        )

        st.markdown("---")

        if tool == "4.1 Missing Values":
            missing_values_ui(df)
        elif tool == "4.2 Duplicates":
            duplicates_ui(df)
        elif tool == "4.3 Data Types & Parsing":
            datatypes_ui(df)
        elif tool == "4.4 Categorical Data Tools":
            categorical_ui(df)
        elif tool == "4.5 Numeric Cleaning & Outliers":
            numeric_cleaning_ui(df)
        elif tool == "4.6 Normalization / Scaling":
            scaling_ui(df)
        elif tool == "4.7 Column Operations":
            column_ops_ui(df)
        elif tool == "4.8 Data Validation Rules":
            validation_ui(df)

        # Show current data preview
        st.markdown("---")
        st.subheader("🔍 Current Data Preview")
        st.dataframe(st.session_state.current_df.head(20), use_container_width=True)

    # ────────────── PAGE C: Visualization Builder ─────────────
    elif selection == pages[2]:
        st.header("📊 Visualization Builder")

        if st.session_state.current_df is None:
            st.warning("⚠️ Please upload a dataset in **Page A** first.")
            return

        render_visualization_builder(st.session_state.current_df)

    # ────────────── PAGE D: Export & Report ───────────────────
    elif selection == pages[3]:
        st.header("📦 Export & Report")

        if st.session_state.current_df is None:
            st.warning("⚠️ Please upload a dataset in **Page A** first.")
            return

        render_export_page(st.session_state.current_df)

    # ────────────── LLM Assistant ─────────────────────────────
    elif selection == pages[4]:
        st.header("🤖 AI Assistant")

        if st.session_state.current_df is None:
            st.warning("⚠️ Please upload a dataset in **Page A** first.")
            return

        render_llm_assistant(st.session_state.current_df)


if __name__ == "__main__":
    main()
