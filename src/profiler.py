"""
profiler.py – Data profiling: shape, dtypes, summary stats, missing values, duplicates.
"""
import streamlit as st
import pandas as pd


def render_overview(df: pd.DataFrame):
    """Display the full data overview panel."""

    # --- Shape ---
    rows, cols = df.shape
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Rows", f"{rows:,}")
    col2.metric("Columns", f"{cols:,}")
    col3.metric("Duplicates", f"{df.duplicated().sum():,}")
    col4.metric("Total Missing", f"{df.isnull().sum().sum():,}")

    st.markdown("---")

    # --- Column info ---
    st.subheader("📋 Column Information")
    col_info = pd.DataFrame({
        "Column": df.columns,
        "Dtype": df.dtypes.astype(str).values,
        "Non-Null Count": df.notnull().sum().values,
        "Null Count": df.isnull().sum().values,
        "Null %": (df.isnull().sum().values / len(df) * 100).round(2),
        "Unique Values": df.nunique().values,
    })
    st.dataframe(col_info, use_container_width=True, hide_index=True)

    st.markdown("---")

    # --- Summary statistics (numeric) ---
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    if numeric_cols:
        st.subheader("📊 Numeric Summary Statistics")
        st.dataframe(df[numeric_cols].describe().T.round(3), use_container_width=True)

    # --- Summary statistics (categorical) ---
    cat_cols = df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()
    if cat_cols:
        st.subheader("📝 Categorical Summary Statistics")
        cat_summary = pd.DataFrame({
            "Column": cat_cols,
            "Unique": [df[c].nunique() for c in cat_cols],
            "Top Value": [df[c].mode().iloc[0] if not df[c].mode().empty else "N/A" for c in cat_cols],
            "Top Frequency": [df[c].value_counts().iloc[0] if not df[c].value_counts().empty else 0 for c in cat_cols],
        })
        st.dataframe(cat_summary, use_container_width=True, hide_index=True)

    st.markdown("---")

    # --- Data preview ---
    st.subheader("🔍 Data Preview")
    preview_rows = st.slider("Number of rows to preview", 5, min(100, len(df)), 10)
    st.dataframe(df.head(preview_rows), use_container_width=True)
