"""
visualizer.py – Dynamic chart builder with matplotlib.
Supports: histogram, box plot, scatter, line, bar (grouped), heatmap.
"""
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")
import seaborn as sns


def render_visualization_builder(df: pd.DataFrame):
    """Main visualization builder UI."""
    st.subheader("📊 Chart Builder")

    all_cols = df.columns.tolist()
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()

    # Start with full copy; filters narrow it down
    filtered_df = df.copy()

    # ── Filters ──
    with st.expander("🔎 Apply Filters (optional)", expanded=False):
        # Categorical filter
        if cat_cols:
            filter_cat_col = st.selectbox("Filter by category:", ["None"] + cat_cols, key="viz_filt_cat")
            if filter_cat_col != "None":
                options = filtered_df[filter_cat_col].dropna().unique().tolist()
                selected = st.multiselect("Select values:", options, default=options, key="viz_filt_cat_vals")
                filtered_df = filtered_df[filtered_df[filter_cat_col].isin(selected)]

        # Numeric range filter
        if num_cols:
            filter_num_col = st.selectbox("Filter by numeric range:", ["None"] + num_cols, key="viz_filt_num")
            if filter_num_col != "None":
                mn = float(filtered_df[filter_num_col].min()) if not filtered_df[filter_num_col].isna().all() else 0.0
                mx = float(filtered_df[filter_num_col].max()) if not filtered_df[filter_num_col].isna().all() else 1.0
                rng = st.slider("Range:", mn, mx, (mn, mx), key="viz_filt_num_rng")
                filtered_df = filtered_df[
                    (filtered_df[filter_num_col] >= rng[0]) & (filtered_df[filter_num_col] <= rng[1])
                ]

        st.caption(f"Filtered dataset: {len(filtered_df):,} rows")

    st.markdown("---")

    # ── Chart config ──
    col1, col2 = st.columns(2)
    with col1:
        chart_type = st.selectbox(
            "Chart type:",
            ["Histogram", "Box Plot", "Scatter Plot", "Line Chart", "Bar Chart (grouped)", "Heatmap / Correlation"],
            key="viz_chart_type",
        )
    with col2:
        if chart_type in ["Scatter Plot", "Line Chart", "Bar Chart (grouped)"]:
            agg_func = st.selectbox("Aggregation:", ["None", "sum", "mean", "count", "median"], key="viz_agg")
        else:
            agg_func = "None"

    # Column selectors
    x_col, y_col, color_col = None, None, None
    bins = 30
    top_n = 10

    if chart_type == "Histogram":
        x_col = st.selectbox("Column:", num_cols if num_cols else all_cols, key="viz_x_hist")
        bins = st.slider("Bins:", 5, 100, 30, key="viz_bins")
    elif chart_type == "Box Plot":
        x_col = st.selectbox("Category (x):", ["None"] + cat_cols, key="viz_x_box")
        y_col = st.selectbox("Numeric (y):", num_cols, key="viz_y_box")
    elif chart_type == "Scatter Plot":
        x_col = st.selectbox("X axis:", num_cols, key="viz_x_scatter")
        y_col = st.selectbox("Y axis:", [c for c in num_cols if c != x_col] if len(num_cols) > 1 else num_cols, key="viz_y_scatter")
        color_col = st.selectbox("Color by:", ["None"] + cat_cols, key="viz_color_scatter")
    elif chart_type == "Line Chart":
        x_col = st.selectbox("X axis (datetime or numeric):", all_cols, key="viz_x_line")
        y_col = st.selectbox("Y axis:", num_cols, key="viz_y_line")
        color_col = st.selectbox("Group by:", ["None"] + cat_cols, key="viz_color_line")
    elif chart_type == "Bar Chart (grouped)":
        x_col = st.selectbox("Category (x):", cat_cols if cat_cols else all_cols, key="viz_x_bar")
        y_col = st.selectbox("Value (y):", num_cols, key="viz_y_bar")
        color_col = st.selectbox("Group by:", ["None"] + cat_cols, key="viz_color_bar")
        top_n = st.slider("Show Top N categories:", 3, 50, 10, key="viz_topn")

    # ── Draw ──
    if st.button("🎨 Generate Chart", key="viz_draw"):
        fig, ax = plt.subplots(figsize=(10, 6))
        plt.style.use("dark_background")
        fig.patch.set_facecolor("#0e1117")
        ax.set_facecolor("#0e1117")

        try:
            if chart_type == "Histogram":
                ax.hist(filtered_df[x_col].dropna(), bins=bins, color="#4ECDC4", edgecolor="#0e1117", alpha=0.85)
                ax.set_xlabel(x_col)
                ax.set_ylabel("Frequency")
                ax.set_title(f"Histogram of {x_col}", fontsize=14, fontweight="bold")

            elif chart_type == "Box Plot":
                if x_col != "None":
                    groups = filtered_df.groupby(x_col)[y_col].apply(list).to_dict()
                    labels = list(groups.keys())
                    data = list(groups.values())
                    bp = ax.boxplot(data, labels=labels, patch_artist=True)
                    colors = sns.color_palette("Set2", len(labels))
                    for patch, color in zip(bp["boxes"], colors):
                        patch.set_facecolor(color)
                else:
                    ax.boxplot(filtered_df[y_col].dropna(), patch_artist=True,
                               boxprops=dict(facecolor="#FF6B6B"))
                ax.set_ylabel(y_col)
                ax.set_title(f"Box Plot of {y_col}", fontsize=14, fontweight="bold")

            elif chart_type == "Scatter Plot":
                if color_col != "None":
                    for cat, group in filtered_df.groupby(color_col):
                        ax.scatter(group[x_col], group[y_col], label=str(cat), alpha=0.6, s=20)
                    ax.legend(title=color_col, fontsize=8)
                else:
                    ax.scatter(filtered_df[x_col], filtered_df[y_col], color="#4ECDC4", alpha=0.6, s=20)
                ax.set_xlabel(x_col)
                ax.set_ylabel(y_col)
                ax.set_title(f"{x_col} vs {y_col}", fontsize=14, fontweight="bold")

            elif chart_type == "Line Chart":
                plot_df = filtered_df.sort_values(x_col)
                if color_col != "None":
                    for cat, group in plot_df.groupby(color_col):
                        if agg_func != "None":
                            group = group.groupby(x_col)[y_col].agg(agg_func).reset_index()
                        ax.plot(group[x_col], group[y_col], label=str(cat), linewidth=1.5)
                    ax.legend(title=color_col, fontsize=8)
                else:
                    if agg_func != "None":
                        plot_df = plot_df.groupby(x_col)[y_col].agg(agg_func).reset_index()
                    ax.plot(plot_df[x_col], plot_df[y_col], color="#FF6B6B", linewidth=1.5)
                ax.set_xlabel(x_col)
                ax.set_ylabel(y_col)
                ax.set_title(f"Line: {y_col} over {x_col}", fontsize=14, fontweight="bold")

            elif chart_type == "Bar Chart (grouped)":
                if agg_func == "None":
                    agg_func_actual = "mean"
                else:
                    agg_func_actual = agg_func

                if color_col != "None":
                    piv = filtered_df.groupby([x_col, color_col])[y_col].agg(agg_func_actual).unstack(fill_value=0)
                    top_cats = filtered_df[x_col].value_counts().head(top_n).index
                    piv = piv.loc[piv.index.isin(top_cats)]
                    piv.plot(kind="bar", ax=ax, edgecolor="#0e1117")
                    ax.legend(title=color_col, fontsize=8)
                else:
                    agg_data = filtered_df.groupby(x_col)[y_col].agg(agg_func_actual)
                    top_cats = agg_data.nlargest(top_n)
                    top_cats.plot(kind="bar", ax=ax, color="#4ECDC4", edgecolor="#0e1117")
                ax.set_ylabel(f"{agg_func_actual}({y_col})")
                ax.set_title(f"Bar: {y_col} by {x_col} (top {top_n})", fontsize=14, fontweight="bold")
                plt.xticks(rotation=45, ha="right")

            elif chart_type == "Heatmap / Correlation":
                corr = filtered_df[num_cols].corr()
                im = ax.imshow(corr, cmap="RdYlGn", aspect="auto", vmin=-1, vmax=1)
                ax.set_xticks(range(len(num_cols)))
                ax.set_yticks(range(len(num_cols)))
                ax.set_xticklabels(num_cols, rotation=45, ha="right", fontsize=8)
                ax.set_yticklabels(num_cols, fontsize=8)
                for i in range(len(num_cols)):
                    for j in range(len(num_cols)):
                        ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center",
                                fontsize=7, color="black" if abs(corr.iloc[i, j]) < 0.5 else "white")
                fig.colorbar(im, ax=ax, shrink=0.8)
                ax.set_title("Correlation Matrix", fontsize=14, fontweight="bold")

            plt.tight_layout()
            st.pyplot(fig)
            plt.close(fig)

        except Exception as e:
            st.error(f"❌ Chart error: {e}")
            plt.close(fig)
