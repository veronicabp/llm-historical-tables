# %%
import argparse

from src.evaluate.compare_with_state_totals import compare_state_totals
from src.evaluate.finalize import get_state_totals
from src.libs import *
from src.utils import *


def log(x):
    return np.where(x > 0, np.log(x), np.nan)


DATA_FOLDER = Path(__file__).resolve().parent / "data/LLM-data/data"
OVERLEAF_TABLES = Path.home() / "Dropbox (Personal)/Apps/Overleaf/Hist LLM RR2/Tables"


def construct_llm_metrics(
    df,
    y_col="y",
    yhat_col="y_hat",
    table_col="id_state_table",
    rtol=0.0,
    atol=0.0,
):
    d = df[[y_col, yhat_col, table_col]].copy()

    # Work only with rows where true value exists
    d = d[d[y_col].notna()].copy()

    y = pd.to_numeric(d[y_col], errors="coerce")
    y_hat = pd.to_numeric(d[yhat_col], errors="coerce")

    valid_y = y.notna()
    y = y[valid_y]
    y_hat = y_hat[valid_y]

    n_cells = len(y)

    missing = y_hat.isna()
    observed = ~missing

    # Incorrect among non-missing predictions
    incorrect = pd.Series(False, index=y.index)
    incorrect.loc[observed] = ~np.isclose(
        y_hat.loc[observed],
        y.loc[observed],
        rtol=rtol,
        atol=atol,
    )

    missing_rate = 100 * missing.mean()
    incorrect_rate = 100 * incorrect.mean()
    total_error_rate = missing_rate + incorrect_rate

    # Numeric errors only where y_hat exists
    y_obs = y.loc[observed]
    yhat_obs = y_hat.loc[observed]
    err = yhat_obs - y_obs

    mean_error = err.mean()
    mean_abs_error = err.abs().mean()

    # Percentage errors exclude y = 0
    pct_mask = y_obs != 0
    pct_err = err.loc[pct_mask] / y_obs.loc[pct_mask]

    mean_error_pct = 100 * pct_err.mean()
    mean_abs_error_pct = 100 * pct_err.abs().mean()

    # R^2 on non-missing predictions
    ssr = ((y_obs - yhat_obs) ** 2).sum()
    tss = ((y_obs - y_obs.mean()) ** 2).sum()
    r2 = 100 * (1 - ssr / tss) if tss > 0 else np.nan

    n_tables = d.loc[valid_y, table_col].nunique()

    rows = [
        ("Total Error Rate (%)", total_error_rate),
        ("Missing Output (%)", missing_rate),
        ("Incorrect Output (%)", incorrect_rate),
        ("Mean Error (Units)", mean_error),
        (r"Mean Abs.\ Error (Units)", mean_abs_error),
        ("Mean Percentage Error (%)", mean_error_pct),
        (r"Mean Abs.\ Percentage Error (%)", mean_abs_error_pct),
        (r"$R^2$ (True vs.\ LLM Values) (%)", r2),
        (r"Num.\ of Cells", n_cells),
        (r"Num.\ of Tables", n_tables),
    ]

    return pd.DataFrame(rows, columns=["Metric", "Value"])


def construct_error_only_metrics(
    df,
    y_col="y",
    yhat_col="y_hat",
    table_col="id_state_table",
    rtol=0.0,
    atol=0.0,
):
    cols = [y_col, yhat_col, table_col]

    d = df[cols].copy()

    y = pd.to_numeric(d[y_col], errors="coerce")
    y_hat = pd.to_numeric(d[yhat_col], errors="coerce")

    valid = y.notna() & y_hat.notna()

    correct = pd.Series(False, index=d.index)
    correct.loc[valid] = np.isclose(
        y_hat.loc[valid],
        y.loc[valid],
        rtol=rtol,
        atol=atol,
    )

    error_only = valid & ~correct

    d_err = d.loc[error_only].copy()
    y_err = y.loc[error_only]
    yhat_err = y_hat.loc[error_only]

    n_cells = len(d_err)

    err = yhat_err - y_err
    abs_err = err.abs()

    # Percentage errors: exclude zero denominators
    pct_mask = y_err != 0
    pct_err = 100 * err.loc[pct_mask] / y_err.loc[pct_mask]
    abs_pct_err = pct_err.abs()

    # R^2 on the error-only sample
    ssr = ((y_err - yhat_err) ** 2).sum()
    tss = ((y_err - y_err.mean()) ** 2).sum()
    r2 = 100 * (1 - ssr / tss) if tss > 0 else np.nan

    n_tables = d_err[table_col].nunique()

    rows = [
        ("Mean Error (Units)", err.mean()),
        (r"Mean Abs.\ Error (Units)", abs_err.mean()),
        ("Median Error (Units)", err.median()),
        (r"Median Abs.\ Error (Units)", abs_err.median()),
        ("Mean Error (%)", pct_err.mean()),
        (r"Mean Abs.\ Percentage Error (%)", abs_pct_err.mean()),
        ("Median Percentage Error (%)", pct_err.median()),
        (r"Median Abs.\ Percentage Error (%)", abs_pct_err.median()),
        (r"75th Percentile Abs.\ Error (%)", abs_pct_err.quantile(0.75)),
        (r"95th Percentile Abs.\ Error (%)", abs_pct_err.quantile(0.95)),
        (r"$R^2$ (True vs.\ LLM Values) (%)", r2),
        (r"Num.\ of Cells", n_cells),
        (r"Num.\ of Tables", n_tables),
    ]

    return pd.DataFrame(rows, columns=["Metric", "Value"])


def strip_empty(l):
    for i in range(len(l)):
        if not l[-1]:
            l = l[:-1]
        else:
            return l
    return l


def is_integer_like(s):
    try:
        # Convert to float and check if it's an integer
        return float(s).is_integer()
    except ValueError:
        # If conversion fails, it's not a number
        return False


def num_valid_cols(df):

    valid_cols = 0
    for col in df.columns:
        non_numeric = False

        for cell in df[col]:
            cell = cell.replace(",", "")
            if cell.strip() and not (type(cell) == int or is_integer_like(cell)):
                non_numeric = True
                # print(f"Cell not numeric: {cell}")

        if not non_numeric:
            valid_cols += 1

    return valid_cols


def read_textract_tables(filepath):

    tables = []
    extra_cells_list = []

    # Check if file exists
    if not os.path.exists(filepath):
        print(f"File not found: {filepath}")
        return tables, extra_cells_list

    with open(filepath, "r") as f:
        reader = csv.reader(f)
        for i, row in enumerate(reader):
            if len(row) == 0 or all_empty(row):
                continue
            if re.search(r"Table_\d+", row[0]):
                if i > 0:
                    tables.append(pd.DataFrame(data, columns=cols))
                    extra_cells_list.append(extra_cells)

                cols = []
                while all_empty(cols):
                    cols = next(reader)
                    if len(cols) > 0:
                        cols = remove_empty(cols)

                data = []
                extra_cells = False
                continue

            elif i == 0:
                data = []
                cols = []
                extra_cells = False
                break

            if len(strip_empty(row)) > len(strip_empty(cols)):
                extra_cells = True

            row = row[: len(cols)]

            for i in range(len(cols) - len(row)):
                row.append("")

            data.append(row)

    tables.append(pd.DataFrame(data, columns=cols))
    extra_cells_list.append(extra_cells)

    return tables, extra_cells_list


def count_valid_textract_tables(folder_path, df_to_process):
    num_valid = 0
    for i, group in df_to_process.groupby(["id_state_table"]):
        state_folder = group["state"].iloc[0]
        table_sort = group["table_sort"].iloc[0]

        is_valid = True

        for j, row in group.iterrows():
            filename = row["table_part_name"]

            textract_file_path = os.path.join(
                folder_path, state_folder, table_sort, f"{filename}.csv"
            )

            tables, extra_cells_list = read_textract_tables(textract_file_path)

            for i, table in enumerate(tables):
                valid_cols = num_valid_cols(table)
                if valid_cols > 0 and not extra_cells_list[i] and len(table) > 0:
                    continue
                else:
                    is_valid = False
                    break
        if is_valid:
            num_valid += 1

    return num_valid


def read_yhat_table(filepath):

    data = []
    extra_cells = False
    with open(filepath, "r") as f:
        reader = csv.reader(f)

        for i, row in enumerate(reader):
            if len(row) == 0 or all_empty(row):
                continue
            if i == 0:
                cols = row
                continue
            if len(strip_empty(row)) > len(strip_empty(cols)):
                extra_cells = True

            row = row[: len(cols)]

            for i in range(len(cols) - len(row)):
                row.append("")

            data.append(row)

    return pd.DataFrame(data, columns=cols), extra_cells


def count_valid_yhat_tables(folder_path, df_to_process):
    num_valid = 0
    for i, group in df_to_process.groupby(["id_state_table"]):
        state_folder = group["state"].iloc[0]
        table_sort = group["table_sort"].iloc[0]

        is_valid = True

        for j, row in group.iterrows():
            filename = row["table_part_name"]
            path_out = os.path.join(folder_path, state_folder, filename)
            file_paths = Path(path_out).glob(f"yhat_aligned_{filename}*.csv")

            for i, filepath in enumerate(file_paths):
                table, extra_cells = read_yhat_table(filepath)
                valid_cols = num_valid_cols(table)
                if valid_cols > 0 and not extra_cells and len(table) > 0:
                    continue
                else:
                    is_valid = False
                    break
        if is_valid:
            num_valid += 1
        else:
            print(
                f"Invalid yhat table for id_state_table {group['id_state_table'].iloc[0]}"
            )
            print(
                f">Num valid cols: {valid_cols}, Extra cells: {extra_cells}, Num rows: {len(table)}"
            )

    return num_valid


def format_table_value(value, decimals=2):
    return "--" if pd.isna(value) else f"{value:,.{decimals}f}"


def render_metrics_table(metrics, group_starts=(), indent=(), percent_rows=()):
    lines = [r"\begin{tabular}{lr}", r"\toprule", r"Metric & Value \\", r"\midrule"]
    for label, value in metrics.itertuples(index=False, name=None):
        if label in group_starts:
            lines.append(r"\addlinespace")
        prefix = r"\quad " if label in indent else ""
        suffix = r"\%" if label in percent_rows else ""
        latex_label = label.replace("%", r"\%")
        decimals = 0 if label in (r"Num.\ of Cells", r"Num.\ of Tables") else 2
        lines.append(
            f"{prefix}{latex_label} & {format_table_value(value, decimals)}{suffix}"
            + r" \\"
        )
    lines.extend([r"\bottomrule", r"\end{tabular}"])
    return "\n".join(lines) + "\n"


def render_performance_table(df):
    metrics = construct_llm_metrics(df, y_col="value_y", yhat_col="value_yhat")
    return render_metrics_table(
        metrics,
        group_starts=(
            "Mean Error (Units)",
            "Mean Percentage Error (%)",
            r"$R^2$ (True vs.\ LLM Values) (%)",
            r"Num.\ of Cells",
        ),
        indent=("Missing Output (%)", "Incorrect Output (%)"),
    )


def render_alignment_table(df, main_path, data_folder):
    state_totals = get_state_totals(data_folder / "other/fhwa/mv201.xls")
    population = get_population(data_folder / "other/nhgis_nominal_county.csv")
    gold_totals, llm_totals = compare_state_totals(
        df, main_path, state_totals, population
    )

    # The paper measures header coincidence over all gold-standard cells.
    gold_cells = df[df["value_y"].notna()]
    gold_headers = set(gold_cells["field_y"].dropna())
    llm_headers = set(gold_cells["field_yhat"].dropna())
    n_raw_headers = gold_cells["field_raw"].nunique()

    gold_row = [
        n_raw_headers,
        gold_cells["field_y"].nunique(dropna=False),
        100 * gold_cells["field_y"].isna().mean(),
        100 * gold_totals["match2"].mean(),
    ]
    llm_row = [
        n_raw_headers,
        gold_cells["field_yhat"].nunique(dropna=False),
        100 * gold_cells["field_yhat"].isna().mean(),
        100 * llm_totals["match2"].mean(),
    ]

    for label, totals in [("Gold standard", gold_totals), ("LLM", llm_totals)]:
        print(
            f"{label} state total coincidence: {totals['match2'].mean():.2%} "
            f"({totals['match2'].sum()}/{len(totals)})"
        )

    lines = [
        r"\begin{tabular}{lcccc}",
        r"\toprule",
        r" & Unique & Unique & \% of Cells & Coincidence \\",
        r" & Headers & Headers & w/ St.\ Header & of Fields \\",
        r" & Unst. & St. & $=$ ``None'' & w/ State Totals \\",
        r" & (1) & (2) & (3) & (4) \\",
        r"\midrule",
        r"\multicolumn{4}{l}{\textbf{A. Coincidence with State Totals}} \\",
    ]
    for label, row in [("Gold Standard", gold_row), ("LLM Data", llm_row)]:
        headers = [format_table_value(value, decimals=0) for value in row[:2]]
        rates = [format_table_value(value) + r"\%" for value in row[2:]]
        lines.append(r"\quad " + label + " & " + " & ".join(headers + rates) + r" \\")

    common = format_table_value(len(gold_headers & llm_headers))
    exact_match = gold_cells["field_y"].eq(gold_cells["field_yhat"])
    coincidence = format_table_value(100 * exact_match.mean())
    lines.extend(
        [
            r"\addlinespace",
            r"\hline",
            r"\multicolumn{4}{l}{\textbf{B. Coincidence across Datasets}} \\",
            rf"\quad Common Unique Headers & \multicolumn{{4}}{{c}}{{{common}}} \\",
            rf"\quad Header Coincidence & \multicolumn{{4}}{{c}}{{{coincidence}\%}} \\",
            r"\bottomrule",
            r"\end{tabular}",
        ]
    )
    return "\n".join(lines) + "\n"


def write_tables(tables, output_folders):
    for folder in output_folders:
        for name, latex in tables.items():
            (folder / name).write_text(latex, encoding="utf-8")


# %% Estimate cost
def estimate_cost(df_meta, run_folder):
    tables_to_process = df_meta[
        ["state", "table_name", "id_state_table"]
    ].drop_duplicates()
    input_cost = 2 / 1e6
    output_cost = 12 / 1e6
    cost = 0

    for row in tqdm(
        tables_to_process.itertuples(index=False), total=len(tables_to_process)
    ):
        table_name = row.table_name
        response_file = (
            run_folder / row.state / table_name / f"response_{table_name}.json"
        )
        if response_file.exists():
            with response_file.open() as f:
                usage = json.load(f)["usage_metadata"]
            input_tokens = usage["prompt_token_count"]
            output_tokens = usage.get("candidate_token_count", 0) + usage.get(
                "thoughts_token_count", 0
            )
            cost += input_cost * input_tokens + output_cost * output_tokens

    print(f"Estimated total cost: ${cost:.2f}")


# %% Scatter plots of y vs. y_hat
def plot_predictions(df, output_folder):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(log(df["value_y"]), log(df["value_yhat"]), alpha=0.5)

    # Plot line of perfect agreement
    min_val = min(log(df["value_y"].min()), log(df["value_yhat"].min()))
    max_val = max(log(df["value_y"].max()), log(df["value_yhat"].max()))
    ax.plot([min_val, max_val], [min_val, max_val], "r--")
    ax.set_xlabel("Log True Value (y)")
    ax.set_ylabel("Log LLM Predicted Value (yhat)")
    fig.savefig(output_folder / "scatter_logy_logyhat_fold1-100.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(df["value_y"], df["value_yhat"], alpha=0.5)
    min_val = min(df["value_y"].min(), df["value_yhat"].min())
    max_val = max(df["value_y"].max(), df["value_yhat"].max())
    ax.plot([min_val, max_val], [min_val, max_val], "r--")
    ax.set_xlabel("True Value (y)")
    ax.set_ylabel("LLM Predicted Value (yhat)")
    fig.savefig(output_folder / "scatter_y_yhat_fold1-100.png")
    plt.close(fig)


# %% Produce paper tables
def main(data_folder, overleaf_tables, tables_only=False):
    if not overleaf_tables.is_dir():
        raise FileNotFoundError(
            f"Overleaf Tables directory not found: {overleaf_tables}"
        )

    main_path = data_folder / "methods_paper"
    run_folder = main_path / "yhat/gemini6"
    output_folder = run_folder / "_aggregated_outputs"
    holdout_threshold = 20

    df_meta = pd.read_csv(main_path / "meta/meta_table.csv")
    df = pd.read_csv(output_folder / "compare_y_yhat_fold1-100.csv")
    df = df.merge(
        df_meta[["id_state_table", "id_fold_100"]].drop_duplicates(),
        on="id_state_table",
        how="left",
    )

    df_holdout = df[df.id_fold_100 > holdout_threshold].copy()
    df_meta = df_meta[
        df_meta["id_state_table"].isin(df["id_state_table"].unique())
    ].copy()
    holdout_meta = df_meta[df_meta["id_fold_100"] > holdout_threshold]
    n_tables = df_holdout["id_state_table"].nunique()

    match = df["_merge"].eq("both")
    has_match = match.groupby(df["id_state_table"]).transform("any")
    print(f"Cell match rate conditional on table match: {match[has_match].mean():.4f}")

    error_only = construct_error_only_metrics(
        df_holdout[df_holdout["_merge"].eq("both")],
        y_col="value_y",
        yhat_col="value_yhat",
    )
    textract_valid_count = count_valid_textract_tables(
        data_folder / "full_data/csv", holdout_meta
    )
    llm_valid_count = count_valid_yhat_tables(run_folder, holdout_meta)
    parsing_failures = pd.DataFrame(
        [
            ("LLM Failure", 100 * (1 - llm_valid_count / n_tables)),
            ("Textract Failure", 100 * (1 - textract_valid_count / n_tables)),
            (r"Num.\ of Tables", n_tables),
        ],
        columns=["Metric", "Value"],
    )

    development_file = "compare_y_yhat_fold1-20.csv"
    development_table = "llm_metrics_fold1-20.tex"
    paper_tables = {
        "overall_performance_test.tex": render_performance_table(df_holdout),
        "error_only_performance_test.tex": render_metrics_table(
            error_only,
            group_starts=(
                "Median Error (Units)",
                "Mean Error (%)",
                "Median Percentage Error (%)",
                r"75th Percentile Abs.\ Error (%)",
                r"$R^2$ (True vs.\ LLM Values) (%)",
                r"Num.\ of Cells",
            ),
        ),
        "textract_comparison.tex": render_metrics_table(
            parsing_failures,
            group_starts=(r"Num.\ of Tables",),
            percent_rows=("LLM Failure", "Textract Failure"),
        ),
        "alignment.tex": render_alignment_table(df, main_path, data_folder),
        development_table: render_performance_table(
            pd.read_csv(output_folder / development_file)
        ),
    }

    # Ablation results have the same filename in their own run folders.
    ablation_tables = {}
    for idx in ["ablation1", "ablation2"]:
        folder = main_path / "yhat" / idx / "_aggregated_outputs"
        ablation_tables[folder] = render_performance_table(
            pd.read_csv(folder / development_file)
        )

    write_tables(paper_tables, (output_folder, overleaf_tables))
    for folder, latex in ablation_tables.items():
        write_tables({development_table: latex}, (folder,))

    print(
        f"Exported {len(paper_tables)} paper tables to {output_folder} and {overleaf_tables}"
    )

    if not tables_only:
        estimate_cost(df_meta, run_folder)
        plot_predictions(df, output_folder)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export the Gemini 6 paper tables.")
    parser.add_argument("--data-folder", type=Path, default=DATA_FOLDER)
    parser.add_argument("--overleaf-tables", type=Path, default=OVERLEAF_TABLES)
    parser.add_argument(
        "--tables-only", action="store_true", help="Skip cost and scatter plots."
    )
    args = parser.parse_args()
    main(args.data_folder, args.overleaf_tables, args.tables_only)
