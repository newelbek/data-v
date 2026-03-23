"""
cleaner.py – All cleaning & preparation tools.
Sections: Missing values, Duplicates, Data types, Categorical tools,
           Numeric / Outlier cleaning, Normalization, Column ops, Validation.
"""
import streamlit as st
import pandas as pd
import numpy as np
from scipy import stats as sp_stats


# ───────────────────────────── helpers ─────────────────────────────
def _log(msg: str, params: dict | None = None):
    """Append an entry to the transformation log."""
    import datetime
    entry = {
        "step": len(st.session_state.transformation_log) + 1,
        "operation": msg,
        "parameters": params or {},
        "timestamp": datetime.datetime.now().isoformat(),
    }
    st.session_state.transformation_log.append(entry)


def _snapshot():
    """Save a snapshot for undo."""
    st.session_state.undo_stack.append(st.session_state.current_df.copy())


# ─────────────────── 4.1  Missing Values ──────────────────────────
def missing_values_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.1 🩹 Missing Value Handler")

    null_info = df.isnull().sum()
    null_cols = null_info[null_info > 0].index.tolist()

    if not null_cols:
        st.success("No missing values detected! 🎉")
        return df

    # Show summary
    mv_summary = pd.DataFrame({
        "Column": null_cols,
        "Missing Count": [null_info[c] for c in null_cols],
        "Missing %": [(null_info[c] / len(df) * 100) for c in null_cols],
    }).round(2)
    st.dataframe(mv_summary, use_container_width=True, hide_index=True)

    selected_col = st.selectbox("Select column to handle:", null_cols, key="mv_col")

    action = st.selectbox(
        "Action:",
        ["Drop rows with missing values",
         "Drop column if missing > threshold",
         "Replace with constant",
         "Replace with mean (numeric)",
         "Replace with median (numeric)",
         "Replace with mode",
         "Forward fill",
         "Backward fill"],
        key="mv_action",
    )

    if action == "Drop column if missing > threshold":
        threshold = st.slider("Missing % threshold", 1, 100, 50, key="mv_thresh")

    if action == "Replace with constant":
        const_val = st.text_input("Constant value:", key="mv_const")

    if st.button("Apply Missing Value Fix", key="mv_apply"):
        _snapshot()
        before_count = len(df)

        if action == "Drop rows with missing values":
            df = df.dropna(subset=[selected_col])
            _log(f"Dropped rows with nulls in '{selected_col}'",
                 {"column": selected_col, "rows_removed": before_count - len(df)})

        elif action == "Drop column if missing > threshold":
            pct = df[selected_col].isnull().sum() / len(df) * 100
            if pct > threshold:
                df = df.drop(columns=[selected_col])
                _log(f"Dropped column '{selected_col}' (missing {pct:.1f}% > {threshold}%)",
                     {"column": selected_col, "threshold": threshold})
            else:
                st.info(f"Column '{selected_col}' has {pct:.1f}% missing, below threshold.")

        elif action == "Replace with constant":
            df[selected_col] = df[selected_col].fillna(const_val)
            _log(f"Filled nulls in '{selected_col}' with constant '{const_val}'",
                 {"column": selected_col, "value": const_val})

        elif action == "Replace with mean (numeric)":
            if pd.api.types.is_numeric_dtype(df[selected_col]):
                mean_val = df[selected_col].mean()
                df[selected_col] = df[selected_col].fillna(mean_val)
                _log(f"Filled nulls in '{selected_col}' with mean ({mean_val:.3f})",
                     {"column": selected_col, "value": round(mean_val, 3)})
            else:
                st.error("Column is not numeric. Choose another action.")

        elif action == "Replace with median (numeric)":
            if pd.api.types.is_numeric_dtype(df[selected_col]):
                med_val = df[selected_col].median()
                df[selected_col] = df[selected_col].fillna(med_val)
                _log(f"Filled nulls in '{selected_col}' with median ({med_val:.3f})",
                     {"column": selected_col, "value": round(med_val, 3)})
            else:
                st.error("Column is not numeric. Choose another action.")

        elif action == "Replace with mode":
            mode_val = df[selected_col].mode().iloc[0]
            df[selected_col] = df[selected_col].fillna(mode_val)
            _log(f"Filled nulls in '{selected_col}' with mode ('{mode_val}')",
                 {"column": selected_col, "value": str(mode_val)})

        elif action == "Forward fill":
            df[selected_col] = df[selected_col].ffill()
            _log(f"Forward-filled nulls in '{selected_col}'", {"column": selected_col})

        elif action == "Backward fill":
            df[selected_col] = df[selected_col].bfill()
            _log(f"Backward-filled nulls in '{selected_col}'", {"column": selected_col})

        st.success(f"✅ Applied: {action}")
        st.session_state.current_df = df
        st.rerun()

    return df


# ─────────────────── 4.2  Duplicates ──────────────────────────────
def duplicates_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.2 🔁 Duplicate Handler")

    dup_mode = st.radio("Detect duplicates by:", ["Full row", "Subset of columns"], key="dup_mode", horizontal=True)

    if dup_mode == "Subset of columns":
        subset_cols = st.multiselect("Select key columns:", df.columns.tolist(), key="dup_subset")
    else:
        subset_cols = None

    dup_count = df.duplicated(subset=subset_cols).sum()
    st.metric("Duplicate rows found", dup_count)

    if dup_count > 0:
        with st.expander("👀 Show duplicate groups"):
            if subset_cols:
                dups = df[df.duplicated(subset=subset_cols, keep=False)]
            else:
                dups = df[df.duplicated(keep=False)]
            st.dataframe(dups, use_container_width=True)

        keep = st.selectbox("Keep:", ["first", "last"], key="dup_keep")

        if st.button("Remove Duplicates", key="dup_apply"):
            _snapshot()
            df = df.drop_duplicates(subset=subset_cols, keep=keep)
            removed = dup_count
            _log(f"Removed {removed} duplicates (keep={keep})",
                 {"subset": subset_cols, "keep": keep, "removed": int(removed)})
            st.success(f"✅ Removed {removed} duplicate rows.")
            st.session_state.current_df = df
            st.rerun()
    else:
        st.success("No duplicates found! 🎉")

    return df


# ─────────────────── 4.3  Data Types & Parsing ────────────────────
def datatypes_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.3 🔄 Data Type Conversion & Parsing")

    selected_col = st.selectbox("Select column:", df.columns.tolist(), key="dt_col")
    st.caption(f"Current dtype: **{df[selected_col].dtype}**")
    st.dataframe(df[[selected_col]].head(10), use_container_width=True, hide_index=True)

    action = st.selectbox(
        "Convert to:",
        ["numeric (coerce errors)", "category", "datetime (auto-parse)", "datetime (custom format)", "string",
         "Clean dirty numeric (remove $, commas, spaces)"],
        key="dt_action",
    )

    custom_fmt = ""
    if action == "datetime (custom format)":
        custom_fmt = st.text_input("Date format (e.g. %Y-%m-%d):", "%Y-%m-%d", key="dt_fmt")

    if st.button("Apply Type Conversion", key="dt_apply"):
        _snapshot()
        try:
            if action == "numeric (coerce errors)":
                df[selected_col] = pd.to_numeric(df[selected_col], errors="coerce")
            elif action == "category":
                df[selected_col] = df[selected_col].astype("category")
            elif action == "datetime (auto-parse)":
                df[selected_col] = pd.to_datetime(df[selected_col], errors="coerce")
            elif action == "datetime (custom format)":
                df[selected_col] = pd.to_datetime(df[selected_col], format=custom_fmt, errors="coerce")
            elif action == "string":
                df[selected_col] = df[selected_col].astype(str)
            elif action.startswith("Clean dirty numeric"):
                df[selected_col] = (
                    df[selected_col]
                    .astype(str)
                    .str.replace(r"[$,€£\s]", "", regex=True)
                    .replace(["", "nan", "None"], np.nan)
                )
                df[selected_col] = pd.to_numeric(df[selected_col], errors="coerce")

            _log(f"Converted '{selected_col}' → {action}", {"column": selected_col, "action": action})
            st.success(f"✅ '{selected_col}' converted successfully!")
            st.session_state.current_df = df
            st.rerun()
        except Exception as e:
            st.error(f"❌ Conversion failed: {e}")

    return df


# ─────────────────── 4.4  Categorical Tools ──────────────────────
def categorical_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.4 🏷️ Categorical Data Tools")

    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    if not cat_cols:
        st.info("No categorical columns detected.")
        return df

    selected_col = st.selectbox("Select categorical column:", cat_cols, key="cat_col")

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Standardize", "Map / Replace", "Group Rare", "One-Hot Encode"]
    )

    with tab1:
        st.markdown("**Trim whitespace & change case**")
        case_opt = st.selectbox("Case:", ["lowercase", "UPPERCASE", "Title Case"], key="cat_case")
        if st.button("Apply Standardize", key="cat_std_apply"):
            _snapshot()
            df[selected_col] = df[selected_col].astype(str).str.strip()
            if case_opt == "lowercase":
                df[selected_col] = df[selected_col].str.lower()
            elif case_opt == "UPPERCASE":
                df[selected_col] = df[selected_col].str.upper()
            else:
                df[selected_col] = df[selected_col].str.title()
            _log(f"Standardized '{selected_col}' to {case_opt}", {"column": selected_col, "case": case_opt})
            st.success("✅ Applied!")
            st.session_state.current_df = df
            st.rerun()

    with tab2:
        st.markdown("**Value mapping / replacement**")
        unique_vals = df[selected_col].dropna().unique().tolist()
        st.caption(f"Current unique values ({len(unique_vals)}): {unique_vals[:20]}")

        mapping_text = st.text_area(
            "Enter mappings (one per line, format: old_value → new_value):",
            placeholder="Electronics → Tech\nClothing → Apparel",
            key="cat_map_text",
        )
        unmatched_action = st.selectbox("Unmatched values:", ["Keep unchanged", "Set to 'Other'"], key="cat_unmatched")

        if st.button("Apply Mapping", key="cat_map_apply"):
            _snapshot()
            mapping = {}
            for line in mapping_text.strip().split("\n"):
                if "→" in line:
                    parts = line.split("→")
                elif "->" in line:
                    parts = line.split("->")
                else:
                    continue
                if len(parts) == 2:
                    mapping[parts[0].strip()] = parts[1].strip()

            if mapping:
                df[selected_col] = df[selected_col].replace(mapping)
                if unmatched_action == "Set to 'Other'":
                    new_vals = set(mapping.values())
                    df.loc[~df[selected_col].isin(new_vals), selected_col] = "Other"
                _log(f"Applied mapping to '{selected_col}'", {"column": selected_col, "mapping": mapping})
                st.success("✅ Mapping applied!")
                st.session_state.current_df = df
                st.rerun()
            else:
                st.warning("No valid mappings found. Use format: old → new")

    with tab3:
        st.markdown("**Group rare categories into 'Other'**")
        freq_threshold = st.slider("Minimum frequency count:", 1, 100, 10, key="cat_freq")
        vc = df[selected_col].value_counts()
        rare = vc[vc < freq_threshold].index.tolist()
        st.caption(f"Categories below threshold: {rare[:20]}")

        if st.button("Group Rare Categories", key="cat_rare_apply"):
            _snapshot()
            df.loc[df[selected_col].isin(rare), selected_col] = "Other"
            _log(f"Grouped {len(rare)} rare categories in '{selected_col}' into 'Other'",
                 {"column": selected_col, "threshold": freq_threshold, "grouped": rare})
            st.success(f"✅ Grouped {len(rare)} rare categories into 'Other'.")
            st.session_state.current_df = df
            st.rerun()

    with tab4:
        st.markdown("**One-Hot Encoding**")
        if st.button("Apply One-Hot Encoding", key="cat_ohe_apply"):
            _snapshot()
            dummies = pd.get_dummies(df[selected_col], prefix=selected_col)
            df = pd.concat([df.drop(columns=[selected_col]), dummies], axis=1)
            _log(f"One-hot encoded '{selected_col}'", {"column": selected_col, "new_cols": dummies.columns.tolist()})
            st.success("✅ One-hot encoding applied!")
            st.session_state.current_df = df
            st.rerun()

    return df


# ─────────────────── 4.5  Numeric / Outlier Cleaning ─────────────
def numeric_cleaning_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.5 📐 Numeric Cleaning & Outlier Detection")

    num_cols = df.select_dtypes(include="number").columns.tolist()
    if not num_cols:
        st.info("No numeric columns found.")
        return df

    selected_col = st.selectbox("Select numeric column:", num_cols, key="out_col")

    method = st.radio("Detection method:", ["IQR", "Z-score"], key="out_method", horizontal=True)

    col1, col2 = st.columns(2)
    if method == "IQR":
        q1 = df[selected_col].quantile(0.25)
        q3 = df[selected_col].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outliers = df[(df[selected_col] < lower) | (df[selected_col] > upper)]
    else:
        z_threshold = st.slider("Z-score threshold:", 1.0, 5.0, 3.0, 0.5, key="out_z")
        z_scores = np.abs(sp_stats.zscore(df[selected_col].dropna()))
        z_full = pd.Series(np.nan, index=df.index)
        z_full[df[selected_col].dropna().index] = z_scores
        outliers = df[z_full > z_threshold]

    col1.metric("Outliers found", len(outliers))
    col2.metric("% of data", f"{len(outliers)/len(df)*100:.2f}%")

    if len(outliers) > 0:
        with st.expander("👀 Preview outlier rows"):
            st.dataframe(outliers, use_container_width=True)

    action = st.selectbox(
        "Action:",
        ["Do nothing", "Remove outlier rows", "Cap / Winsorize at quantiles"],
        key="out_action",
    )

    if action == "Cap / Winsorize at quantiles":
        lower_q = st.number_input("Lower quantile", 0.0, 0.5, 0.05, 0.01, key="out_lq")
        upper_q = st.number_input("Upper quantile", 0.5, 1.0, 0.95, 0.01, key="out_uq")

    if action != "Do nothing" and st.button("Apply Outlier Fix", key="out_apply"):
        _snapshot()
        if action == "Remove outlier rows":
            before = len(df)
            df = df.drop(outliers.index)
            _log(f"Removed {before - len(df)} outlier rows from '{selected_col}'",
                 {"column": selected_col, "method": method, "removed": before - len(df)})
        elif action == "Cap / Winsorize at quantiles":
            lo = df[selected_col].quantile(lower_q)
            hi = df[selected_col].quantile(upper_q)
            capped = df[selected_col].clip(lo, hi)
            changed = (df[selected_col] != capped).sum()
            df[selected_col] = capped
            _log(f"Capped '{selected_col}' at [{lo:.2f}, {hi:.2f}]",
                 {"column": selected_col, "lower": round(lo, 2), "upper": round(hi, 2), "values_capped": int(changed)})

        st.success(f"✅ {action} applied.")
        st.session_state.current_df = df
        st.rerun()

    return df


# ─────────────────── 4.6  Normalization / Scaling ────────────────
def scaling_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.6 📏 Normalization & Scaling")

    num_cols = df.select_dtypes(include="number").columns.tolist()
    if not num_cols:
        st.info("No numeric columns found.")
        return df

    selected_cols = st.multiselect("Select columns to scale:", num_cols, key="scale_cols")
    method = st.selectbox("Scaling method:", ["Min-Max Scaling", "Z-score Standardization"], key="scale_method")

    if selected_cols:
        st.markdown("**Before scaling (stats):**")
        st.dataframe(df[selected_cols].describe().T[["mean", "std", "min", "max"]].round(3), use_container_width=True)

        if st.button("Apply Scaling", key="scale_apply"):
            _snapshot()
            for c in selected_cols:
                if method == "Min-Max Scaling":
                    mn, mx = df[c].min(), df[c].max()
                    if mx - mn != 0:
                        df[c] = (df[c] - mn) / (mx - mn)
                else:
                    mean, std = df[c].mean(), df[c].std()
                    if std != 0:
                        df[c] = (df[c] - mean) / std

            _log(f"Applied {method} to columns {selected_cols}",
                 {"columns": selected_cols, "method": method})
            st.success(f"✅ {method} applied!")
            st.session_state.current_df = df

            st.markdown("**After scaling (stats):**")
            st.dataframe(df[selected_cols].describe().T[["mean", "std", "min", "max"]].round(3), use_container_width=True)
            st.rerun()

    return df


# ─────────────────── 4.7  Column Operations ─────────────────────
def column_ops_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.7 🛠️ Column Operations")

    tab1, tab2, tab3, tab4 = st.tabs(["Rename", "Drop", "New Column (Formula)", "Bin Column"])

    with tab1:
        col_to_rename = st.selectbox("Column to rename:", df.columns.tolist(), key="ren_col")
        new_name = st.text_input("New name:", key="ren_new")
        if new_name and st.button("Rename", key="ren_apply"):
            _snapshot()
            df = df.rename(columns={col_to_rename: new_name})
            _log(f"Renamed '{col_to_rename}' → '{new_name}'",
                 {"old": col_to_rename, "new": new_name})
            st.success(f"✅ Renamed to '{new_name}'")
            st.session_state.current_df = df
            st.rerun()

    with tab2:
        cols_to_drop = st.multiselect("Columns to drop:", df.columns.tolist(), key="drop_cols")
        if cols_to_drop and st.button("Drop Selected", key="drop_apply"):
            _snapshot()
            df = df.drop(columns=cols_to_drop)
            _log(f"Dropped columns: {cols_to_drop}", {"columns": cols_to_drop})
            st.success(f"✅ Dropped {len(cols_to_drop)} column(s)")
            st.session_state.current_df = df
            st.rerun()

    with tab3:
        st.markdown("Create a new column using a formula. Use column names as variables.")
        st.caption("Examples: `Price / Quantity`, `log(Price)`, `Rating - Rating.mean()`")
        new_col_name = st.text_input("New column name:", key="formula_name")
        formula = st.text_input("Formula:", placeholder="Price / Quantity", key="formula_expr")
        if new_col_name and formula and st.button("Create Column", key="formula_apply"):
            _snapshot()
            try:
                # Build a safe local dict of column references
                local_vars = {c: df[c] for c in df.columns}
                local_vars["np"] = np
                local_vars["log"] = np.log
                local_vars["sqrt"] = np.sqrt
                local_vars["abs"] = np.abs
                df[new_col_name] = eval(formula, {"__builtins__": {}}, local_vars)
                _log(f"Created column '{new_col_name}' = {formula}",
                     {"column": new_col_name, "formula": formula})
                st.success(f"✅ Column '{new_col_name}' created!")
                st.session_state.current_df = df
                st.rerun()
            except Exception as e:
                st.error(f"❌ Formula error: {e}")

    with tab4:
        st.markdown("**Bin a numeric column into categories**")
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if num_cols:
            bin_col = st.selectbox("Column to bin:", num_cols, key="bin_col")
            bin_method = st.radio("Method:", ["Equal-width", "Quantile"], key="bin_method", horizontal=True)
            n_bins = st.slider("Number of bins:", 2, 20, 5, key="bin_n")
            bin_col_name = st.text_input("Name for binned column:", f"{bin_col}_binned", key="bin_name")

            if st.button("Create Bins", key="bin_apply"):
                _snapshot()
                try:
                    if bin_method == "Equal-width":
                        df[bin_col_name] = pd.cut(df[bin_col], bins=n_bins)
                    else:
                        df[bin_col_name] = pd.qcut(df[bin_col], q=n_bins, duplicates="drop")
                    _log(f"Binned '{bin_col}' into {n_bins} {bin_method} bins → '{bin_col_name}'",
                         {"column": bin_col, "method": bin_method, "bins": n_bins})
                    st.success(f"✅ Created binned column '{bin_col_name}'")
                    st.session_state.current_df = df
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Binning error: {e}")

    return df


# ─────────────────── 4.8  Data Validation Rules ──────────────────
def validation_ui(df: pd.DataFrame) -> pd.DataFrame:
    st.subheader("4.8 ✅ Data Validation Rules")

    tab1, tab2, tab3 = st.tabs(["Numeric Range", "Allowed Categories", "Non-Null Constraint"])

    violations = pd.DataFrame()

    with tab1:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        if num_cols:
            val_col = st.selectbox("Column:", num_cols, key="val_num_col")
            val_min = st.number_input("Min allowed:", value=float(df[val_col].min()) if not df[val_col].isna().all() else 0.0, key="val_min")
            val_max = st.number_input("Max allowed:", value=float(df[val_col].max()) if not df[val_col].isna().all() else 100.0, key="val_max")
            if st.button("Check Range", key="val_range_check"):
                mask = (df[val_col] < val_min) | (df[val_col] > val_max)
                violations = df[mask]
                st.warning(f"⚠️ {len(violations)} rows violate range [{val_min}, {val_max}]")
                if len(violations) > 0:
                    st.dataframe(violations, use_container_width=True)

    with tab2:
        cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
        if cat_cols:
            val_cat_col = st.selectbox("Column:", cat_cols, key="val_cat_col")
            allowed = st.text_input("Allowed values (comma-separated):", key="val_allowed")
            if allowed and st.button("Check Categories", key="val_cat_check"):
                allowed_list = [v.strip() for v in allowed.split(",")]
                mask = ~df[val_cat_col].isin(allowed_list) & df[val_cat_col].notna()
                violations = df[mask]
                st.warning(f"⚠️ {len(violations)} rows have disallowed categories")
                if len(violations) > 0:
                    st.dataframe(violations, use_container_width=True)

    with tab3:
        nn_cols = st.multiselect("Columns that must NOT be null:", df.columns.tolist(), key="val_nn_cols")
        if nn_cols and st.button("Check Non-Null", key="val_nn_check"):
            mask = df[nn_cols].isnull().any(axis=1)
            violations = df[mask]
            st.warning(f"⚠️ {len(violations)} rows have nulls in required columns")
            if len(violations) > 0:
                st.dataframe(violations, use_container_width=True)

    # Export violations
    if len(violations) > 0:
        csv = violations.to_csv(index=False).encode("utf-8")
        st.download_button("📥 Download Violations CSV", csv, "violations.csv", "text/csv", key="val_export")

    return df
