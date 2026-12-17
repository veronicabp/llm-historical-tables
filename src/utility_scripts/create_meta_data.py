from src.utils import *
from pathlib import Path


# Function to create directories if they do not exist
def ensure_dir(file_path):
    directory = os.path.dirname(file_path)
    if not os.path.exists(directory):
        os.makedirs(directory)


def is_relevant_file(filepath, cols_to_keep):
    p = Path(filepath)

    # Skip missing / directories / Dropbox "online-only" placeholders (often 0 bytes)
    try:
        if (not p.is_file()) or (p.stat().st_size == 0):
            return False
    except OSError:
        # e.g., broken symlink, permission weirdness, etc.
        return False

    # Now do the expensive read, but guard it too
    if filepath.endswith(".csv"):
        try:
            tables = read_y_tables(str(p), keep_corrected=True)
        except Exception:
            return False

        has_col = False
        valid_first_col = False

        for table in tables:
            if len(table.columns) == 0:
                continue

            if table.columns[0] in ["Counties", "County", "Year"]:
                valid_first_col = True

            for col in table.columns:
                col = str(col).split(";")[0]
                if col in cols_to_keep:
                    has_col = True

        return valid_first_col and has_col

    elif filepath.endswith(".jpg"):
        return True
    else:
        return False


# Define paths
def create_meta_table(path_data, cols_to_keep, filename_meta_table="meta_table.csv"):
    path = f"{path_data}/methods_paper"

    # Load file paths
    filepaths = [str(file) for file in Path(f"{path}/y").rglob("*.csv")]

    # Create initial DataFrame
    df_files = pd.DataFrame({"filepath_y": filepaths})

    # Mutate DataFrame
    df_files["filepath_jpg"] = (
        df_files["filepath_y"]
        .str.replace(r".csv", r".jpg", regex=True)
        .replace("/y/", "/jpg/", regex=True)
    )
    df_files["table_part_name"] = df_files["filepath_y"].str.extract(r"((?<=/)[^/]+$)")
    df_files["table_part_name"] = df_files["table_part_name"].str.replace(
        r"\.csv", "", regex=True
    )
    df_files["state"] = df_files["filepath_y"].str.extract(r"/([A-Z]{2})/")
    df_files["table_name"] = df_files["table_part_name"].str.replace(
        r"_Part\d{1,2}", "", regex=True
    )
    # Extract part number using regex if it exists, if not set to 1
    df_files["table_part_number"] = (
        df_files["table_part_name"]
        .str.extract(r"_Part(\d{1,2})")[0]
        .fillna(1)
        .astype(int)
    )

    df_files["dir_jpeg"] = f"{path}/jpg"
    df_files["dir_y"] = f"{path}/y"
    df_files["table_sort"] = df_files["filepath_y"].str.extract(r"([^/]+)(?=/[^/]*$)")

    # Eliminate irrelevant tables
    df_files["relevant"] = df_files.apply(
        lambda row: is_relevant_file(row.filepath_y, cols_to_keep), axis=1
    )
    df_files = df_files[df_files.relevant]
    df_files = df_files[df_files.table_sort.isin(["counties", "years"])]

    df_files = df_files.sort_values(by=["state", "table_name", "table_part_number"])
    df_files = df_files.reset_index(drop=True)

    df_files["id_row"] = df_files.index + 1
    df_files["dir_data"] = path

    # Set seed and create folds
    random.seed(303)
    df_folds = df_files[["state", "table_name"]].drop_duplicates()
    df_folds["num_pad"] = df_folds.apply(lambda row: len(str(len(df_folds))), axis=1)
    df_folds["id_state_table"] = df_folds.index.to_series().apply(
        lambda x: str(x + 1).zfill(int(df_folds["num_pad"].max()))
    )

    df_folds = df_folds.sample(frac=1).reset_index(drop=True)
    df_folds["id_fold_100"] = df_folds.index % 100 + 1
    df_folds["id_fold_10"] = df_folds["id_fold_100"].apply(
        lambda x: (
            1 if x in range(1, 11) else 10 if x in range(91, 101) else (x + 9) // 10
        )
    )

    # Merge
    df_out = df_files.merge(df_folds, on=["state", "table_name"])
    df_out["id_part"] = df_out.groupby("id_state_table").cumcount() + 1
    df_out["num_pad"] = df_out.groupby("id_state_table")["id_part"].transform(
        lambda x: len(str(x.max()))
    )
    df_out["id_state_table_part"] = df_out.apply(
        lambda row: f"{row['id_state_table']}_{str(row['id_part']).zfill(int(row['num_pad']))}",
        axis=1,
    )
    df_out["num_parts"] = df_out.groupby("id_state_table")["id_part"].transform("count")

    # Output to CSV
    filename_out = f"{path}/meta/{filename_meta_table}"
    ensure_dir(filename_out)
    df_out.to_csv(filename_out, index=False)

    print(f"Created meta table: {filename_out}")


# Create meta table, not conditioning on y tables
def create_meta_table_update(
    path_data, cols_to_keep, filename_meta_table="meta_table.csv"
):
    path = f"{path_data}/methods_paper"

    # Load file paths
    filepaths = [str(file) for file in Path(f"{path}/jpg").rglob("*.jpg")]

    # Create initial DataFrame
    df_files = pd.DataFrame({"filepath_jpg": filepaths})

    df_files["table_part_name"] = df_files["filepath_jpg"].str.extract(
        r"((?<=/)[^/]+$)"
    )
    df_files["table_part_name"] = df_files["table_part_name"].str.replace(
        r"\.jpg", "", regex=True
    )
    df_files["state"] = df_files["filepath_jpg"].str.extract(r"/([A-Z]{2})/")
    df_files["table_name"] = df_files["table_part_name"].str.replace(
        r"_Part\d{1,2}", "", regex=True
    )
    # Extract part number using regex if it exists, if not set to 1
    df_files["table_part_number"] = (
        df_files["table_part_name"]
        .str.extract(r"_Part(\d{1,2})")[0]
        .fillna(1)
        .astype(int)
    )

    df_files["dir_jpeg"] = f"{path}/jpg"
    df_files["table_sort"] = df_files["filepath_jpg"].str.extract(r"([^/]+)(?=/[^/]*$)")

    # Eliminate irrelevant tables
    df_files["relevant"] = df_files.apply(
        lambda row: is_relevant_file(row.filepath_jpg, cols_to_keep), axis=1
    )
    df_files = df_files[df_files.relevant]
    df_files = df_files[df_files.table_sort.isin(["counties", "years"])]

    df_files = df_files.sort_values(by=["state", "table_name", "table_part_number"])
    df_files = df_files.reset_index(drop=True)

    df_files["id_row"] = df_files.index + 1
    df_files["dir_data"] = path

    # Set seed and create folds
    random.seed(303)
    df_folds = df_files[["state", "table_name"]].drop_duplicates()
    df_folds["num_pad"] = df_folds.apply(lambda row: len(str(len(df_folds))), axis=1)
    df_folds["id_state_table"] = df_folds.index.to_series().apply(
        lambda x: str(x + 1).zfill(int(df_folds["num_pad"].max()))
    )

    df_folds = df_folds.sample(frac=1).reset_index(drop=True)
    df_folds["id_fold_100"] = df_folds.index % 100 + 1
    df_folds["id_fold_10"] = df_folds["id_fold_100"].apply(
        lambda x: (
            1 if x in range(1, 11) else 10 if x in range(91, 101) else (x + 9) // 10
        )
    )

    # Merge
    df_out = df_files.merge(df_folds, on=["state", "table_name"])
    df_out["id_part"] = df_out.groupby("id_state_table").cumcount() + 1
    df_out["num_pad"] = df_out.groupby("id_state_table")["id_part"].transform(
        lambda x: len(str(x.max()))
    )
    df_out["id_state_table_part"] = df_out.apply(
        lambda row: f"{row['id_state_table']}_{str(row['id_part']).zfill(int(row['num_pad']))}",
        axis=1,
    )
    df_out["num_parts"] = df_out.groupby("id_state_table")["id_part"].transform("count")

    # Output to CSV
    filename_out = f"{path}/meta/{filename_meta_table}"
    ensure_dir(filename_out)
    df_out.to_csv(filename_out, index=False)

    print(f"Created meta table: {filename_out}")
