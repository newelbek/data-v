"""
exporter.py – Export cleaned dataset, transformation report, and recipe.
"""
import streamlit as st
import pandas as pd
import json
import datetime
import io


def render_export_page(df: pd.DataFrame):
    """Export cleaned data, transformation report, and JSON recipe."""

    st.subheader("📦 Export Cleaned Dataset")

    col1, col2 = st.columns(2)
    with col1:
        csv_data = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download CSV",
            csv_data,
            file_name="cleaned_dataset.csv",
            mime="text/csv",
            key="export_csv",
        )
    with col2:
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="CleanedData")
        st.download_button(
            "📥 Download Excel",
            buffer.getvalue(),
            file_name="cleaned_dataset.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="export_xlsx",
        )

    st.markdown("---")

    # ── Transformation Report ──
    st.subheader("📝 Transformation Report")
    log = st.session_state.get("transformation_log", [])

    if log:
        report_lines = []
        report_lines.append("=" * 60)
        report_lines.append("  DATA WRANGLING TRANSFORMATION REPORT")
        report_lines.append(f"  Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_lines.append("=" * 60)
        report_lines.append("")
        for entry in log:
            report_lines.append(f"Step {entry['step']}: {entry['operation']}")
            report_lines.append(f"  Parameters: {json.dumps(entry['parameters'])}")
            report_lines.append(f"  Timestamp:  {entry['timestamp']}")
            report_lines.append("")
        report_lines.append("=" * 60)
        report_lines.append(f"Total transformations applied: {len(log)}")
        report_lines.append(f"Final dataset shape: {df.shape[0]} rows × {df.shape[1]} columns")
        report_lines.append("=" * 60)
        report_text = "\n".join(report_lines)

        st.text_area("Report Preview:", report_text, height=300)
        st.download_button(
            "📥 Download Transformation Report (.txt)",
            report_text.encode("utf-8"),
            file_name="transformation_report.txt",
            mime="text/plain",
            key="export_report",
        )
    else:
        st.info("No transformations have been applied yet.")

    st.markdown("---")

    # ── JSON Recipe ──
    st.subheader("🧪 Reproducible Recipe (JSON)")
    if log:
        recipe = {
            "generated_at": datetime.datetime.now().isoformat(),
            "total_steps": len(log),
            "steps": log,
        }
        recipe_json = json.dumps(recipe, indent=2, default=str)
        st.json(recipe)
        st.download_button(
            "📥 Download JSON Recipe",
            recipe_json.encode("utf-8"),
            file_name="recipe.json",
            mime="application/json",
            key="export_recipe",
        )
    else:
        st.info("No recipe to export yet — apply some transformations first!")

    st.markdown("---")

    # ── Python Script Snippet (stretch) ──
    st.subheader("🐍 Python Replay Script (Bonus)")
    if log:
        script_lines = [
            "import pandas as pd",
            "import numpy as np",
            "",
            "# Load your dataset",
            'df = pd.read_csv("your_dataset.csv")',
            "",
            "# Replay transformations",
        ]
        for entry in log:
            script_lines.append(f"# Step {entry['step']}: {entry['operation']}")
            params = entry.get("parameters", {})
            op = entry["operation"].lower()

            if "dropped rows with nulls" in op:
                col = params.get("column", "")
                script_lines.append(f'df = df.dropna(subset=["{col}"])')
            elif "filled nulls" in op and "mean" in op:
                col = params.get("column", "")
                script_lines.append(f'df["{col}"] = df["{col}"].fillna(df["{col}"].mean())')
            elif "filled nulls" in op and "median" in op:
                col = params.get("column", "")
                script_lines.append(f'df["{col}"] = df["{col}"].fillna(df["{col}"].median())')
            elif "filled nulls" in op and "mode" in op:
                col = params.get("column", "")
                script_lines.append(f'df["{col}"] = df["{col}"].fillna(df["{col}"].mode().iloc[0])')
            elif "filled nulls" in op and "constant" in op:
                col = params.get("column", "")
                val = params.get("value", "")
                script_lines.append(f'df["{col}"] = df["{col}"].fillna("{val}")')
            elif "forward-filled" in op:
                col = params.get("column", "")
                script_lines.append(f'df["{col}"] = df["{col}"].ffill()')
            elif "backward-filled" in op:
                col = params.get("column", "")
                script_lines.append(f'df["{col}"] = df["{col}"].bfill()')
            elif "removed" in op and "duplicate" in op:
                keep = params.get("keep", "first")
                subset = params.get("subset")
                if subset:
                    script_lines.append(f'df = df.drop_duplicates(subset={subset}, keep="{keep}")')
                else:
                    script_lines.append(f'df = df.drop_duplicates(keep="{keep}")')
            elif "converted" in op:
                col = params.get("column", "")
                action = params.get("action", "")
                if "numeric" in action:
                    script_lines.append(f'df["{col}"] = pd.to_numeric(df["{col}"], errors="coerce")')
                elif "datetime" in action:
                    script_lines.append(f'df["{col}"] = pd.to_datetime(df["{col}"], errors="coerce")')
                elif "category" in action:
                    script_lines.append(f'df["{col}"] = df["{col}"].astype("category")')
                elif "dirty" in action.lower():
                    script_lines.append(f'df["{col}"] = df["{col}"].astype(str).str.replace(r"[$,€£\\s]", "", regex=True)')
                    script_lines.append(f'df["{col}"] = pd.to_numeric(df["{col}"], errors="coerce")')
            elif "standardized" in op:
                col = params.get("column", "")
                case = params.get("case", "lowercase")
                script_lines.append(f'df["{col}"] = df["{col}"].astype(str).str.strip()')
                if case == "lowercase":
                    script_lines.append(f'df["{col}"] = df["{col}"].str.lower()')
                elif case == "UPPERCASE":
                    script_lines.append(f'df["{col}"] = df["{col}"].str.upper()')
                else:
                    script_lines.append(f'df["{col}"] = df["{col}"].str.title()')
            elif "mapping" in op:
                col = params.get("column", "")
                mapping = params.get("mapping", {})
                script_lines.append(f'df["{col}"] = df["{col}"].replace({mapping})')
            elif "one-hot" in op:
                col = params.get("column", "")
                script_lines.append(f'df = pd.get_dummies(df, columns=["{col}"])')
            elif "removed" in op and "outlier" in op:
                col = params.get("column", "")
                script_lines.append(f'# Removed outlier rows from "{col}" (re-implement detection)')
            elif "capped" in op:
                col = params.get("column", "")
                lo = params.get("lower", 0)
                hi = params.get("upper", 100)
                script_lines.append(f'df["{col}"] = df["{col}"].clip({lo}, {hi})')
            elif "scaling" in op or "min-max" in op.lower() or "z-score" in op.lower():
                cols = params.get("columns", [])
                method = params.get("method", "")
                for c in cols:
                    if "min-max" in method.lower():
                        script_lines.append(f'df["{c}"] = (df["{c}"] - df["{c}"].min()) / (df["{c}"].max() - df["{c}"].min())')
                    else:
                        script_lines.append(f'df["{c}"] = (df["{c}"] - df["{c}"].mean()) / df["{c}"].std()')
            elif "renamed" in op:
                old = params.get("old", "")
                new = params.get("new", "")
                script_lines.append(f'df = df.rename(columns={{"{old}": "{new}"}})')
            elif "dropped columns" in op:
                cols = params.get("columns", [])
                script_lines.append(f'df = df.drop(columns={cols})')
            elif "created column" in op:
                col = params.get("column", "")
                formula = params.get("formula", "")
                script_lines.append(f'df["{col}"] = {formula}  # verify formula')
            elif "binned" in op:
                col = params.get("column", "")
                method = params.get("method", "Equal-width")
                bins = params.get("bins", 5)
                if method == "Equal-width":
                    script_lines.append(f'df["{col}_binned"] = pd.cut(df["{col}"], bins={bins})')
                else:
                    script_lines.append(f'df["{col}_binned"] = pd.qcut(df["{col}"], q={bins}, duplicates="drop")')
            elif "rare categories" in op:
                col = params.get("column", "")
                grouped = params.get("grouped", [])
                script_lines.append(f'df.loc[df["{col}"].isin({grouped}), "{col}"] = "Other"')
            elif "dropped column" in op:
                col = params.get("column", "")
                script_lines.append(f'df = df.drop(columns=["{col}"])')
            else:
                script_lines.append(f"# {entry['operation']} — implement manually")

            script_lines.append("")

        script_lines.append('print("Pipeline replayed successfully!")')
        script_lines.append(f'print(f"Final shape: {{df.shape}}")')
        script_lines.append('df.to_csv("replayed_output.csv", index=False)')

        script_text = "\n".join(script_lines)
        st.code(script_text, language="python")
        st.download_button(
            "📥 Download Python Script",
            script_text.encode("utf-8"),
            file_name="replay_pipeline.py",
            mime="text/x-python",
            key="export_script",
        )
