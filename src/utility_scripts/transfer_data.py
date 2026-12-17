import pandas as pd
import os
import re
import shutil
from pathlib import Path
from tqdm import tqdm
from src.utils import get_dirs


def increment_match(match):
    """
    For files that end with _{n}.csv, where n is a number, the number is off by 1 (counters starts at 0 instead of 1)
    """
    number = int(match.group(1))
    incremented_number = number + 1
    return f"Part{incremented_number}"


def move_data_from_full_to_methods(path):
    # Ensure required directories exist
    Path(path).mkdir(parents=True, exist_ok=True)

    dir_from = f"{path}/full_data"
    dir_to = f"{path}/methods_paper"

    # List all CSV files in the directory and its subdirectories
    v_y = [str(file) for file in Path(f"{dir_from}/y").rglob("*.csv")]
    # print(v_y)

    # Create a DataFrame
    df_move = pd.DataFrame({"y_from": v_y})

    # Mutate jpeg_from
    for tag in ["jpg", "json"]:
        df_move[f"{tag}_from"] = df_move["y_from"].apply(
            lambda x: re.sub(r"(?<=_)(\d{1,2})(?=\.csv$)", increment_match, x)
            .replace("/y/", f"/{tag}/")
            .replace(".csv", f".{tag}")
        )

    # Filter existing jpeg files
    df_move = df_move[df_move["jpg_from"].apply(lambda x: Path(x).exists())]

    # Mutate directory paths and file paths
    for tag in ["y", "jpg", "json"]:
        df_move[f"dir_{tag}_to"] = df_move[f"{tag}_from"].apply(
            lambda x: re.sub(
                f"{dir_from}", dir_to, re.match(r"(.*)(?=/[^/]+$)", x).group()
            )
        )

    df_move["filepath_y_to"] = df_move["y_from"].apply(
        lambda x: re.sub(
            f"{dir_from}",
            dir_to,
            re.sub(r"(?<=_)(\d{1,2})(?=\.csv$)", increment_match, x),
        )
    )
    for tag in ["jpg", "json"]:
        df_move[f"filepath_{tag}_to"] = df_move[f"{tag}_from"].apply(
            lambda x: re.sub(f"{dir_from}", dir_to, x)
        )

    # print(df_move)

    # Create distinct directories
    df_dirs = df_move[["dir_y_to", "dir_jpg_to", "dir_json_to"]].drop_duplicates()

    # Create directories
    for index, row in tqdm(df_dirs.iterrows()):
        for tag in ["y", "jpg", "json"]:
            Path(row[f"dir_{tag}_to"]).mkdir(parents=True, exist_ok=True)

    # Copy files
    for index, row in tqdm(df_move.iterrows()):
        for tag in ["y", "jpg", "json"]:
            shutil.copy(row[f"{tag}_from"], row[f"filepath_{tag}_to"])
        # print(f"Copied {index + 1} out of {len(df_move)}")


# Move data without conditioning on y tables
def move_data_from_full_to_methods_update(path):
    # Ensure required directories exist
    Path(path).mkdir(parents=True, exist_ok=True)

    dir_from = f"{path}/full_data"
    dir_to = f"{path}/methods_paper"

    # List all CSV files in the directory and its subdirectories
    jpg_files = []
    for state, folder_path in get_dirs(f"{dir_from}/jpg"):
        for subfolder_name, subfolder_path in get_dirs(folder_path):
            if subfolder_name in ["counties", "years"]:
                jpg_files.extend(
                    [str(file) for file in Path(subfolder_path).rglob("*.jpg")]
                )

    # Create a DataFrame
    df_move = pd.DataFrame({"jpg_from": jpg_files})

    # Mutate jpeg_from
    for tag in ["json"]:
        df_move[f"{tag}_from"] = df_move["jpg_from"].apply(
            lambda x: re.sub(r"(?<=_)(\d{1,2})(?=\.jpg$)", increment_match, x)
            .replace("/jpg/", f"/{tag}/")
            .replace(".jpg", f".{tag}")
        )

    # Filter existing jpeg files
    df_move = df_move[df_move["jpg_from"].apply(lambda x: Path(x).exists())]

    # Mutate directory paths and file paths
    for tag in ["jpg", "json"]:
        df_move[f"dir_{tag}_to"] = df_move[f"{tag}_from"].apply(
            lambda x: re.sub(
                f"{dir_from}", dir_to, re.match(r"(.*)(?=/[^/]+$)", x).group()
            )
        )

    for tag in ["jpg", "json"]:
        df_move[f"filepath_{tag}_to"] = df_move[f"{tag}_from"].apply(
            lambda x: re.sub(f"{dir_from}", dir_to, x)
        )

    # Create distinct directories
    df_dirs = df_move[["dir_jpg_to", "dir_json_to"]].drop_duplicates()

    # Create directories
    for index, row in tqdm(df_dirs.iterrows()):
        for tag in ["jpg", "json"]:
            Path(row[f"dir_{tag}_to"]).mkdir(parents=True, exist_ok=True)

    # Copy files
    for index, row in tqdm(df_move.iterrows()):
        for tag in ["jpg", "json"]:
            if os.path.isfile(row[f"filepath_{tag}_to"]):
                print(f"File already exists: {row[f"filepath_{tag}_to"]}")
                continue
            shutil.copy(row[f"{tag}_from"], row[f"filepath_{tag}_to"])
            print(f"--> Copied {row[f"filepath_{tag}_to"]}")
