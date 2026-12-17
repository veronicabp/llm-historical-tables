from src.utils import *


def compile_y_tables(
    df_to_process,
    yhat_folder,
    main_path,
    path_output,
    output_file_name,
    cols_to_keep,
):
    data = {
        "index": [],
        "id_state_table": [],
        "table_name": [],
        "state": [],
        "filename": [],
        "field": [],
        "field_raw": [],
        "col_num": [],
        "county": [],
        "start_date": [],
        "end_date": [],
        "years_covered": [],
        "value": [],
    }

    for i in tqdm(range(df_to_process.shape[0])):

        state_folder = df_to_process["state"][i]
        filename = df_to_process["table_part_name"][i]
        filepath_y = df_to_process["filepath_y"][i]
        id_state_table = df_to_process["id_state_table"][i]
        file_id = df_to_process["id_row"][i]
        table_sort = df_to_process["table_sort"][i]
        table_name = df_to_process["table_name"][i]

        path_out = f"{yhat_folder}/{state_folder}/{filename}/"
        y_tables = read_y_tables(filepath_y, keep_corrected=True)
        y_tables_raw = read_y_tables(filepath_y, keep_corrected=False)

        # print("\n\n")
        # print(path_out)

        for tab_num, table in enumerate(y_tables):

            table = process_y_table(table, table_sort=table_sort)

            id_col = "Geography" if table_sort == "counties" else "Date"
            if id_col not in table.columns:
                print(f"XXX {id_col} is not one of the columns in the dataframe.")
                continue

            table = table[~table[id_col].isna()]

            for col_idx, col in enumerate(table.columns):

                col_dict = parse_column_header(col)
                field = col_dict["field"]

                field_raw = (
                    parse_column_header(y_tables_raw[tab_num].columns[col_idx])["field"]
                    .strip()
                    .title()
                )

                if field not in cols_to_keep:
                    continue

                for row in table[id_col].tolist():
                    cell = table[table[id_col] == row][col]
                    if len(cell) > 1:
                        print(f"XXX Multiple rows with the row header: {row}")
                        continue

                    cell = cell.item()

                    # Try to convert date to datetime:
                    if table_sort != "counties":
                        date = row
                    elif "date" in col_dict:
                        date = col_dict["date"]
                    elif "year" in col_dict:
                        date = col_dict["year"]
                    else:
                        date = get_date_from_filename(filename)

                    start_date, end_date, years_covered = process_date(date)

                    if table_sort == "counties":
                        county = row
                    elif "geography" in col_dict:
                        county = col_dict["geography"]
                    elif "county" in col_dict:
                        county = col_dict["county"]
                    else:
                        county = None

                    if state_folder == "MS":
                        print(f"{date}, {county}: {cell}")

                    data["index"].append(file_id)
                    data["id_state_table"].append(id_state_table)
                    data["state"].append(state_folder)
                    data["table_name"].append(table_name)
                    data["filename"].append(filename)
                    data["field"].append(field)
                    data["field_raw"].append(field_raw)
                    data["col_num"].append(col_idx)
                    data["county"].append(county)
                    data["start_date"].append(start_date)
                    data["end_date"].append(end_date)
                    data["years_covered"].append(years_covered)
                    data["value"].append(cell)

    df = pd.DataFrame(data)
    # print(df.head())

    # Merge in FIPS codes
    df = merge_fips(df, main_path)

    outfile = Path(path_output) / output_file_name
    df.to_csv(outfile, index=False)


def compile_output(
    tables_to_process,
    main_path,
    yhat_folder,
    path_output,
    output_file_name="compiled_data.csv",
):

    data = {
        "id_state_table": [],
        "id_fold_100": [],
        "state": [],
        "table_name": [],
        "table_num": [],
        "col_num": [],
        "field": [],
        "field_raw": [],
        "county": [],
        "start_date": [],
        "end_date": [],
        "years_covered": [],
        "value": [],
    }

    for i in tqdm(range(tables_to_process.shape[0])):
        state_folder = tables_to_process["state"][i]
        table_name = tables_to_process["table_name"][i]
        table_sort = tables_to_process["table_sort"][i]
        id_state_table = tables_to_process["id_state_table"][i]
        fold_id = tables_to_process["id_fold_100"][i]

        path_out = Path(f"{yhat_folder}/{state_folder}/{table_name}/")

        num_tables = len(list(path_out.glob(f"yhat_aligned_{table_name}*.csv")))
        yhat_tables = {
            num: pd.read_csv(path_out / f"yhat_aligned_{table_name}_Table{num}.csv")
            for num in range(1, num_tables + 1)
            if (path_out / f"yhat_aligned_{table_name}_Table{num}.csv").exists()
        }
        yhat_unaligned_tables = {
            num: pd.read_csv(path_out / f"yhat_{table_name}_Table{num}.csv")
            for num in range(1, num_tables + 1)
            if (path_out / f"yhat_{table_name}_Table{num}.csv").exists()
        }
        # print("\n\n")
        # print(path_out)

        for tab_num in yhat_tables:
            table = yhat_tables[tab_num]

            id_col = "Geography" if table_sort == "counties" else "Date"

            if id_col not in table.columns and table_sort == "counties":
                for col in [
                    "Counties",
                    "County",
                    "Parish",
                    "Parishes",
                    "City",
                    "Cities",
                ]:
                    if col in table.columns:
                        id_col = col
                        break

            if id_col not in table.columns:
                print(f"XXX {id_col} is not one of the columns in the dataframe.")
                continue

            table = table[~table[id_col].isna()]

            # # Flag columns that have the same name
            # for col in table.columns:
            #     match = re.search(r"\.\d$", col)
            #     if match:
            #         field = parse_column_header(col)["field_standardized"]
            #         new_col = col.replace(match.group(), "")
            #         new_col = new_col.replace(field, f"{field}{match.group()}")
            #         table.rename(columns={col: new_col}, inplace=True)

            # # If a column is repeated, drop
            # table = table.loc[:, ~table.columns.duplicated()]

            for col_idx, col in enumerate(table.columns):

                try:
                    col_unaligned = re.sub(
                        r"\.\d$", "", yhat_unaligned_tables[tab_num].columns[col_idx]
                    )
                except:
                    print(
                        f"Error processing column {col} in table {table_name}, state {state_folder}. Skipping."
                    )
                    continue
                col_dict = parse_column_header(col)
                col_dict_unaligned = parse_column_header(col_unaligned)

                # If it's not a vehicle column, skip
                if (
                    col_dict["field"] == id_col
                    or "type" not in col_dict
                    or col_dict["type"] != "Vehicle"
                ):
                    continue

                # Extract field from header
                field_raw = col_dict["field"].strip().title()
                if "field_standardized" in col_dict_unaligned:
                    field = col_dict_unaligned["field_standardized"].strip().title()
                else:
                    field = field_raw

                field = re.sub(r"\.\d$", "", field)

                # print(table)
                for row in table[id_col].tolist():
                    cell = table[table[id_col] == row][col]
                    if len(cell) > 1:
                        # print(f"XXX Multiple rows with the row header: {row}")
                        continue

                    cell = cell.item()

                    # Try to convert date to datetime:
                    if "date" in col_dict_unaligned and table_sort == "counties":
                        date = col_dict_unaligned["date"]
                    elif table_sort == "years":
                        date = row

                    if date == "Total":
                        continue

                    start_date, end_date, years_covered = process_date(date)
                    if end_date is None:
                        date = get_date_from_filename(table_name)
                        start_date, end_date, years_covered = process_date(date)

                    county = row if table_sort == "counties" else col_dict["geography"]

                    data["id_state_table"].append(id_state_table)
                    data["id_fold_100"].append(fold_id)
                    data["state"].append(state_folder)
                    data["table_name"].append(table_name)
                    data["table_num"].append(tab_num)
                    data["col_num"].append(col_idx)
                    data["field"].append(field)
                    data["field_raw"].append(field_raw)
                    data["county"].append(county)
                    data["start_date"].append(start_date)
                    data["end_date"].append(end_date)
                    data["years_covered"].append(years_covered)
                    data["value"].append(cell)

    df = pd.DataFrame(data)

    # Merge in FIPS codes
    df = merge_fips(df, main_path)

    # Correct fields
    corrected_fileds_file = os.path.join(yhat_folder, "field_corrections.csv")
    if os.path.exists(corrected_fileds_file):
        corrected_fields = pd.read_csv(corrected_fileds_file)
        df = df.merge(
            corrected_fields,
            on=["id_state_table", "field_raw"],
            how="left",
            suffixes=("", "_corrected"),
        )
        df["field"] = np.where(
            df["field_corrected"].notna(), df["field_corrected"], df["field"]
        )
        df = df.drop(columns=["field_corrected"])

    outfile = Path(path_output) / output_file_name

    df["end_date"] = pd.to_datetime(df["end_date"])
    df["year"] = df["end_date"].dt.year
    df["value"] = df["value"].fillna(0)
    df["value_str"] = (
        df["value"]
        .astype(str)
        .str.replace("*", "")
        .str.replace("†", "")
        .str.replace("-", "")
        .str.replace("−", "")
        .str.replace(" ", "")
        .str.strip()
    )
    df["value"] = pd.to_numeric(df["value_str"], errors="coerce")

    df.to_csv(outfile, index=False)

    return df
