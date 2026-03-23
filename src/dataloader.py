"""
dataloader.py – Upload logic for CSV, Excel, JSON, and Google Sheets.
"""
import streamlit as st
import pandas as pd
import io
import json


@st.cache_data(show_spinner="Loading dataset…")
def load_csv(file) -> pd.DataFrame:
    return pd.read_csv(file)


@st.cache_data(show_spinner="Loading dataset…")
def load_excel(file) -> pd.DataFrame:
    return pd.read_excel(file, engine="openpyxl")


@st.cache_data(show_spinner="Loading dataset…")
def load_json(file) -> pd.DataFrame:
    raw = file.read()
    data = json.loads(raw)
    if isinstance(data, list):
        return pd.DataFrame(data)
    elif isinstance(data, dict):
        return pd.DataFrame(data)
    else:
        raise ValueError("Unsupported JSON structure")


def load_google_sheet(url: str) -> pd.DataFrame:
    """Load a *public* Google Sheet by converting its URL to CSV export."""
    try:
        if "/edit" in url:
            csv_url = url.split("/edit")[0] + "/export?format=csv"
        elif "/pubhtml" in url:
            csv_url = url.split("/pubhtml")[0] + "/export?format=csv"
        else:
            csv_url = url + "/export?format=csv"
        df = pd.read_csv(csv_url)
        return df
    except Exception as e:
        raise ValueError(f"Could not load Google Sheet. Make sure it is public. Error: {e}")


def upload_ui():
    """Render the upload section and return a DataFrame or None."""
    st.subheader("📂 Upload Your Dataset")

    upload_method = st.radio(
        "Choose upload method:",
        ["File Upload (CSV / Excel / JSON)", "Google Sheets URL"],
        horizontal=True,
    )

    df = None

    if upload_method == "File Upload (CSV / Excel / JSON)":
        uploaded_file = st.file_uploader(
            "Drag & drop or browse",
            type=["csv", "xlsx", "xls", "json"],
            help="Supported formats: .csv, .xlsx, .json",
        )
        if uploaded_file is not None:
            try:
                name = uploaded_file.name.lower()
                if name.endswith(".csv"):
                    df = load_csv(uploaded_file)
                elif name.endswith((".xlsx", ".xls")):
                    df = load_excel(uploaded_file)
                elif name.endswith(".json"):
                    df = load_json(uploaded_file)
                st.success(f"✅ Loaded **{uploaded_file.name}** successfully!")
            except Exception as e:
                st.error(f"❌ Failed to load file: {e}")
    else:
        sheet_url = st.text_input(
            "Paste the public Google Sheets URL:",
            placeholder="https://docs.google.com/spreadsheets/d/…",
        )
        if sheet_url:
            try:
                df = load_google_sheet(sheet_url)
                st.success("✅ Google Sheet loaded successfully!")
            except Exception as e:
                st.error(str(e))

    return df
