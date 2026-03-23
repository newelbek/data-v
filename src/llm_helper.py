"""
llm_helper.py – Optional LLM assistant integration (OpenAI-compatible).
Features: natural language cleaning commands, chart suggestions,
           code snippet generation, data dictionary.
"""
import streamlit as st
import json

# Try to import openai; if not available, we degrade gracefully
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


def _get_client(api_key: str):
    return OpenAI(api_key=api_key)


def _build_data_context(df) -> str:
    """Build a short data summary for the LLM."""
    info_lines = [
        f"Dataset shape: {df.shape[0]} rows × {df.shape[1]} columns",
        f"Columns: {', '.join(df.columns.tolist())}",
        f"Dtypes: {dict(df.dtypes.astype(str))}",
        f"Missing values: {dict(df.isnull().sum())}",
        f"Sample rows (first 3):\n{df.head(3).to_string()}",
    ]
    return "\n".join(info_lines)


def _ask_llm(client, model: str, system_prompt: str, user_msg: str) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
        temperature=0.3,
        max_tokens=1500,
    )
    return response.choices[0].message.content


def render_llm_assistant(df):
    """Render the LLM assistant page."""

    st.subheader("🤖 AI-Powered Data Assistant")

    # Toggle
    enabled = st.toggle("Enable AI Assistant", value=False, key="llm_toggle")

    if not enabled:
        st.info("Toggle the switch above to enable the AI assistant. All core features work without it.")
        return

    if not HAS_OPENAI:
        st.error("The `openai` package is not installed. Please run `pip install openai`.")
        return

    st.warning("⚠️ AI outputs may be imperfect. Always verify suggestions before applying them.")

    # API key input
    api_key = st.text_input("OpenAI API Key:", type="password", key="llm_api_key")
    model = st.selectbox("Model:", ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"], key="llm_model")

    if not api_key:
        st.info("Enter your API key to proceed.")
        return

    client = _get_client(api_key)
    data_context = _build_data_context(df)

    tab1, tab2, tab3, tab4 = st.tabs([
        "💬 Natural Language Cleaning",
        "📊 Chart Suggestions",
        "🐍 Code Generator",
        "📖 Data Dictionary",
    ])

    with tab1:
        st.markdown("Describe what you want to do in plain English:")
        user_cmd = st.text_area(
            "Your instruction:",
            placeholder="Replace nulls in Price with median and standardize Category casing to lowercase",
            key="llm_nl_cmd",
        )
        if user_cmd and st.button("Get Suggestions", key="llm_nl_go"):
            with st.spinner("Thinking…"):
                system_prompt = (
                    "You are a data cleaning assistant. Given a dataset description and a user instruction, "
                    "suggest the exact pandas operations to perform. Output a numbered list of operations with "
                    "the column names and parameter values. Be specific and precise. "
                    "Also output the equivalent pandas Python code.\n\n"
                    f"Dataset info:\n{data_context}"
                )
                result = _ask_llm(client, model, system_prompt, user_cmd)
            st.markdown("### Suggested Operations")
            st.markdown(result)
            st.info("Review the suggestions above, then apply them manually in the Cleaning Studio.")

    with tab2:
        if st.button("Suggest Visualizations", key="llm_chart_go"):
            with st.spinner("Analyzing columns…"):
                system_prompt = (
                    "You are a data visualization advisor. Given the dataset description below, "
                    "suggest 3-5 useful visualizations. For each, specify: chart type, x column, "
                    "y column (if applicable), color/group column (if applicable), and why it's useful. "
                    "Format as a numbered list.\n\n"
                    f"Dataset info:\n{data_context}"
                )
                result = _ask_llm(client, model, system_prompt, "What are the best visualizations for this data?")
            st.markdown("### Recommended Charts")
            st.markdown(result)

    with tab3:
        st.markdown("Generate pandas code for your transformation pipeline:")
        code_request = st.text_area(
            "What code do you need?",
            placeholder="Create a script that loads the data, fills missing values, removes duplicates, and exports",
            key="llm_code_req",
        )
        if code_request and st.button("Generate Code", key="llm_code_go"):
            with st.spinner("Generating…"):
                system_prompt = (
                    "You are a Python code generator specializing in pandas data wrangling. "
                    "Generate clean, well-commented Python code based on the user request. "
                    "Use the actual column names from the dataset. Output only the code block.\n\n"
                    f"Dataset info:\n{data_context}"
                )
                result = _ask_llm(client, model, system_prompt, code_request)
            st.markdown("### Generated Code")
            st.markdown(result)

    with tab4:
        if st.button("Generate Data Dictionary", key="llm_dict_go"):
            with st.spinner("Analyzing columns…"):
                system_prompt = (
                    "You are a data analyst. Given the dataset description below, generate a data dictionary. "
                    "For each column, infer: likely meaning/description, data quality issues (if any), "
                    "and suggested cleaning actions. Format as a markdown table.\n\n"
                    f"Dataset info:\n{data_context}"
                )
                result = _ask_llm(client, model, system_prompt, "Generate a data dictionary for this dataset.")
            st.markdown("### Data Dictionary")
            st.markdown(result)
