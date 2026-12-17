# %%
from libs import *
from utils import all_empty, remove_empty

np.random.seed(303)

tabs_to_sample = 10
cells_to_sample = 10

data_folder = "data/LLM-data/data"
main_path = f"{data_folder}/methods_paper"

df_meta = pd.read_csv(f"{main_path}/meta/meta_table.csv")

# Sample tables
df_tables = df_meta.sample(tabs_to_sample)

output_data = {
    "csv_filepath": [],
    "jpg_filepath": [],
    "row_name": [],
    "column_name": [],
    "expected_value": [],
    "true_value": [],
}
for i, meta_row in df_tables.iterrows():
    tables = []
    with open(meta_row["filepath_y"], "r") as f:
        reader = csv.reader(f)
        for i, row in enumerate(reader):
            if all_empty(row):
                continue
            if re.search(r"Table \d+", row[0]):
                if i > 0:
                    tables.append(pd.DataFrame(data, columns=cols))
                cols_corrected = remove_empty(next(reader))
                cols_original = remove_empty(next(reader))

                cols = cols_corrected

                data = [cols_original[: len(cols)]]
                continue

            row = row[: len(cols)]

            for i in range(len(cols) - len(row)):
                row.append("")

            data.append(row)

    tables.append(pd.DataFrame(data, columns=cols))

    # Keep automobile/totals columns
    y_table = tables[0]
    y_table = y_table[
        [y_table.columns[0]]
        + [c for c in y_table.columns if c.split(";")[0] in ["Automobiles", "Totals"]]
    ]

    num_rows = y_table.shape[0] - 1
    num_columns = y_table.shape[1] - 1

    # Randomly sample cells

    sampled_cells = np.random.choice(
        num_rows * num_columns,
        np.min([cells_to_sample, num_rows * num_columns]),
        replace=True,
    )
    rows, cols = np.unravel_index(sampled_cells, (num_rows, num_columns))
    coords = list(zip(rows, cols))

    for i, j in coords:
        i = i + 1
        j = j + 1
        output_data["csv_filepath"].append(meta_row["filepath_y"])
        output_data["jpg_filepath"].append(meta_row["filepath_jpg"])
        output_data["row_name"].append(y_table.iloc[i, 0])
        output_data["column_name"].append(y_table.iloc[0, j])
        output_data["expected_value"].append(y_table.iloc[i, j])
        output_data["true_value"].append("")

df_output = pd.DataFrame(output_data)
df_output.to_csv(
    "data/LLM-data/data/methods_paper/review/manual_check.csv", index=False
)
# %%
