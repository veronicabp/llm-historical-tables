from src.utils import *
from src.process.process_tables import *


def claude_simple_prompt(
    prompt, model="claude-3-opus-20240229", max_tokens=10_000, temperature=0
):
    client = anthropic.Anthropic()
    message = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[{"role": "user", "content": [{"type": "text", "text": prompt}]}],
    )
    return message


def convert_list_to_string(l):
    return [str(elem) for elem in l]


def safe_parse_llm_dict(text: str) -> dict:
    if text is None:
        raise ValueError("LLM output is None")

    s = text.strip()

    # 1) If the model wrapped it in ```...```, extract the inside
    m = re.search(r"```(?:python)?\s*(.*?)\s*```", s, flags=re.S | re.I)
    if m:
        s = m.group(1).strip()

    # 2) Fallback: grab the first {...} block
    i, j = s.find("{"), s.rfind("}")
    if i != -1 and j != -1 and j > i:
        s = s[i : j + 1].strip()

    # 3) Parse as python literal, then JSON as backup
    try:
        obj = ast.literal_eval(s)
    except Exception:
        try:
            obj = json.loads(s)
        except Exception as e:
            raise ValueError(f"Could not parse LLM dict. Cleaned text was:\n{s}") from e

    if not isinstance(obj, dict):
        raise ValueError(
            f"LLM output parsed to {type(obj)}, expected dict. Cleaned text was:\n{s}"
        )

    return obj


def get_year(col_dict, table_name):
    if "date" in col_dict:
        date = col_dict["date"]
    elif "year" in col_dict:
        date = col_dict["year"]
    else:
        date = get_date_from_filename(table_name)

    if date == "Total":
        return None

    start, date, length = process_date(date)

    if (length is not None) and (length < 0.95 or length > 1):
        return None

    if date is None:
        date = get_date_from_filename(table_name)
        date = process_date(date)[1]
        if date is None:
            return None

    year = date[-4:]
    return year


def match_columns(
    df_yhat,
    main_path,
    idx,
    output_folder,
    state_folder,
    table_name,
    table_num,
    model,
    table_sort,
    sub_df_to_process,
    align_with_y=False,
):

    if align_with_y:
        # Extract expected fields from y tables for each year
        valid_columns_dict = {}
        for file in sub_df_to_process["filepath_y"].unique():
            y_tables = read_y_tables(file, keep_corrected=False)
            y_tables_corrected = read_y_tables(file, keep_corrected=True)
            for i, table in enumerate(y_tables):
                for j, col in enumerate(table.columns):
                    col_dict = parse_column_header(col)
                    field = clean_string(col_dict["field"])
                    corrected_field = (
                        parse_column_header(y_tables_corrected[i].columns[j])["field"]
                        .strip()
                        .title()
                    )

                    year = get_year(col_dict, table_name)
                    if year is None:
                        continue

                    if corrected_field in cols_to_keep:
                        if year in valid_columns_dict:
                            valid_columns_dict[year].add(field)
                        else:
                            valid_columns_dict[year] = {field}

        vehicle_cols_dict = {}
        for header in df_yhat.columns:
            col_dict = parse_column_header(header)
            if "type" in col_dict and col_dict["type"] == "Vehicle":
                field = clean_string(col_dict["field"])
                year = get_year(col_dict, table_name)
                if year is None:
                    continue
                if year in vehicle_cols_dict:
                    vehicle_cols_dict[year].add(field)
                else:
                    vehicle_cols_dict[year] = {field}

        for year in vehicle_cols_dict.keys():
            vehicle_cols = vehicle_cols_dict[year]
            vehicle_cols -= {""}

            # Keep only non-overlapping columns
            valid_columns = (
                valid_columns_dict[year] if year in valid_columns_dict else set()
            )
            vehicle_cols_final = vehicle_cols - valid_columns
            valid_columns_final = valid_columns - vehicle_cols

            cols_yhat = " | ".join([f"'{col}'" for col in vehicle_cols_final])
            cols_y = " | ".join([f"'{col}'" for col in valid_columns_final])

            # Compare fields with expected fields
            if len(vehicle_cols_final) > 0 and len(valid_columns_final) > 0:
                # print("Vehicle Cols:", vehicle_cols)
                prompt = retrieve_prompt(idx, main_path, "Prompt Columns").format(
                    cols_yhat=cols_yhat, cols_y=cols_y
                )
                # pretty_print_prompt(prompt)
                save_run_info(
                    output_folder,
                    f"columns_prompt_{table_name}_Table{table_num}_{year}",
                    prompt,
                )

                message = claude_simple_prompt(prompt, model=model)
                output = message.content[0].text
                # print(output)
                save_run_info(
                    output_folder,
                    f"columns_output_{table_name}_Table{table_num}_{year}",
                    output,
                )

                dict_cols = safe_parse_llm_dict(output)  # Convert string to dictionary
                new_cols = dict()
                for col in df_yhat.columns:
                    new_col = clean_string(col)
                    col_dict = parse_column_header(col)

                    year_ = get_year(col_dict, table_name)

                    if year_ != year:
                        continue

                    # Replace fields
                    for vehicle in vehicle_cols_final:
                        if vehicle in new_col:
                            if "NoCorrespondingColumn" not in dict_cols[vehicle]:
                                new_col = new_col.replace(
                                    f"Field: {vehicle};",
                                    f"Field: {dict_cols[vehicle]};",
                                )

                    new_cols[col] = new_col

                df_yhat.rename(columns=new_cols, inplace=True)

    # If there are counties in the headers, compare them with expected counties
    if table_sort == "years":
        yhat_counties = set(
            [
                parse_column_header(header)["geography"]
                for header in df_yhat.columns
                if "geography" in parse_column_header(header)
            ]
        )
        dict_counties = match_counties_get_dict(
            yhat_counties,
            main_path,
            idx,
            output_folder,
            state_folder,
            table_name,
            table_num,
            model,
        )

        new_cols = dict()
        for col in df_yhat.columns:
            new_col = col
            col_dict = parse_column_header(col)

            for county in yhat_counties:
                if county in col:
                    if county in dict_counties and dict_counties[county] != None:
                        new_col = new_col.replace(
                            f"Geography: {county};",
                            f"Geography: {dict_counties[county]};",
                        )

            new_cols[col] = clean_string(new_col)

        df_yhat.rename(columns=new_cols, inplace=True)

    return df_yhat


def match_counties_get_dict(
    yhat_counties,
    main_path,
    idx,
    output_folder,
    state_folder,
    table_name,
    table_num,
    model,
):
    # Exclude cases that are perfect matches
    counties_list = load_county_names(main_path, state=state_folder)
    yhat_counties_unmatched = list(set(yhat_counties) - set(counties_list))
    y_counties_unmatched = list(set(counties_list) - set(yhat_counties)) + ["Total"]

    if len(yhat_counties_unmatched) == 0:
        print("All counties are already matched.")
        return dict()

    str_counties_yhat = " | ".join(
        [f"'{county}'" for county in yhat_counties_unmatched]
    )
    str_counties_y = " | ".join([f"'{county}'" for county in y_counties_unmatched])

    prompt = retrieve_prompt(idx, main_path, "Prompt Counties").format(
        str_counties_yhat=str_counties_yhat, str_counties_y=str_counties_y
    )
    # pretty_print_prompt(prompt)
    save_run_info(
        output_folder,
        f"counties_prompt_{table_name}_Table{table_num}",
        prompt,
    )

    message = claude_simple_prompt(prompt, model=model)
    output = message.content[0].text
    # print(output)
    save_run_info(
        output_folder,
        f"counties_output_{table_name}_yhat_Table{table_num}",
        output,
    )

    save_api_metrics(
        f"{output_folder}/api/counties_metrics_{table_name}_Table{table_num}.csv",
        message,
    )

    dict_counties = safe_parse_llm_dict(output)

    return dict_counties


def match_counties(
    df_yhat,
    main_path,
    idx,
    output_folder,
    state_folder,
    table_name,
    tab_num,
    model,
):
    counties_idx = get_county_column_idx(df_yhat)
    if counties_idx == None or not ptypes.is_string_dtype(
        df_yhat[df_yhat.columns[counties_idx]]
    ):
        print("XXX Table does not have a county column.")
        return df_yhat

    counties_col = df_yhat.columns[counties_idx]
    df_yhat[counties_col] = df_yhat[counties_col].str.title()
    yhat_counties = df_yhat[counties_col].to_list()

    dict_counties = match_counties_get_dict(
        yhat_counties,
        main_path,
        idx,
        output_folder,
        state_folder,
        table_name,
        tab_num,
        model,
    )

    df_yhat[counties_col] = [
        (
            dict_counties[elem]
            if (elem in dict_counties and dict_counties[elem] != None)
            else elem
        )
        for elem in df_yhat[counties_col]
    ]
    return df_yhat


def get_corresponding_tables(
    yhat_tables, y_tables, main_path, idx, yhat_folder, state_folder, file_name, model
):

    matching_y_tables = []
    yhat_tables_corrected = []
    tab_nums = []

    for yhat_num, df_yhat in enumerate(yhat_tables):

        # Exculde cases where y-hat doesn't have a counties/parishes column in the first or second place
        counties_idx = get_county_column_idx(df_yhat)
        if counties_idx == None:
            print("XXX Table does not have a county column.")
            continue

        print(f"\n\nFinding match for yhat table {yhat_num}.")

        # Iterate through each table and match counties/columns
        matched_y_tables = []
        for y_num, df_y in enumerate(y_tables):

            county_dict = match_counties(
                df_yhat,
                df_y,
                main_path,
                idx,
                yhat_folder,
                state_folder,
                file_name,
                yhat_num + 1,
                y_num + 1,
                model,
                counties_idx=counties_idx,
            )
            county_dict_no_none = {
                k: county_dict[k] for k in county_dict if county_dict[k] != None
            }

            matched_y_tables.append((y_num, county_dict_no_none))

        # Sort by length to get best first
        matched_y_tables = sorted(
            matched_y_tables, key=lambda x: len(x[1]), reverse=True
        )

        for y_num, county_dict in matched_y_tables:
            print(f"y-tab {y_num}: matched {len(county_dict)}")

        # If best match is bad, continue
        best_match = matched_y_tables[0][1]
        if (
            len(df_yhat) == 0
            or len(best_match) == 1
            or len(best_match) / len(df_yhat) <= 0.2
        ):
            print("--> No match -- table should not be processed.")
            continue

        # Otherwise, iterate in order of match quality
        else:
            print("Finding best match:")
            df_y_match = pd.DataFrame({"Counties": []})
            for y_num, county_dict in matched_y_tables:

                if len(county_dict) == 0:
                    continue

                missing_counties = [
                    c
                    for c in df_yhat.iloc[:, counties_idx]
                    if c not in df_y_match.iloc[:, 0].to_list()
                ]
                if (
                    len(missing_counties) == 0
                ):  # If we've already matched all the counties, we're done
                    print("Matched all counties.")
                    break

                # Check if there's a different dataframe with about the same number of counties matched, but with a better column match
                best_match = True
                for y_num2, county_dict2 in matched_y_tables[y_num + 1 :]:
                    if (
                        len(set(county_dict.keys()) & set(county_dict2.keys()))
                        / len(county_dict)
                        > 0.8
                    ):
                        best_col_match = get_best_col_match(
                            df_yhat.columns,
                            y_tables[y_num].columns,
                            y_tables[y_num2].columns,
                            main_path,
                            idx,
                            yhat_folder,
                            state_folder,
                            file_name,
                            yhat_num + 1,
                            y_num + 1,
                            y_num2 + 1,
                            model,
                        )
                        if best_col_match != 1:
                            print(
                                f">> {y_num} is not the best y match for this table based on columns. Continuing."
                            )
                            best_match = False
                            break
                if not best_match:
                    continue

                # Restrict dictionary to counties which still have not been matched
                county_dict = {
                    k: county_dict[k] for k in county_dict if k in missing_counties
                }

                new_df = y_tables[y_num]
                matching_cols = (
                    [col for col in new_df.columns if col in df_y_match.columns]
                    if len(df_y_match.columns) > 1
                    else new_df.columns
                )

                if (
                    len(matching_cols) > 1
                    and len(county_dict) / len(df_yhat) > 0.2
                    and len(set(missing_counties) & set(county_dict.keys())) > 1
                ):
                    df_y_match = pd.concat([df_y_match, new_df[matching_cols]])
                    df_yhat[df_yhat.columns[counties_idx]] = (
                        df_yhat.iloc[:, counties_idx]
                        .map(county_dict)
                        .fillna(df_yhat.iloc[:, counties_idx])
                    )

                    print(f">> Appending {y_num} to best match.")

            # Restrict to matched columns
            df_y_match = df_y_match[
                df_y_match[df_y_match.columns[0]].isin(
                    df_yhat.iloc[:, counties_idx].to_list()
                )
            ]

        matching_y_tables.append(df_y_match)
        yhat_tables_corrected.append(df_yhat)
        tab_nums.append(yhat_num + 1)

    return yhat_tables_corrected, matching_y_tables, tab_nums


def align_yhat(
    main_path,
    idx,
    output_folder,
    state_folder,
    table_name,
    model,
    sub_df_to_process,
    align_with_y=False,
):
    dotenv.load_dotenv()

    num_tables = len(list(output_folder.glob(f"yhat_{table_name}*.csv")))
    yhat_tables = {
        num: pd.read_csv(output_folder / f"yhat_{table_name}_Table{num}.csv")
        for num in range(1, num_tables + 1)
        if (output_folder / f"yhat_{table_name}_Table{num}.csv").exists()
    }

    table_sort = sub_df_to_process["table_sort"].unique()
    if len(table_sort) != 1:
        raise ValueError("Multiple table sorts found for this table.")
    table_sort = table_sort[0]

    for tab_num in yhat_tables:
        filepath_out_yhat = (
            f"{output_folder}/yhat_aligned_{table_name}_Table{tab_num}.csv"
        )

        if os.path.exists(filepath_out_yhat):
            print(f"-->Alignment file already exists. Skipping.")
            continue

        df_yhat = yhat_tables[tab_num]

        print(f"-->Aligning Table {tab_num} ({state_folder} - {table_name})")

        # Align columns to y-table
        df_yhat = match_columns(
            df_yhat,
            main_path,
            idx,
            output_folder,
            state_folder,
            table_name,
            tab_num,
            model,
            table_sort,
            sub_df_to_process,
            align_with_y=align_with_y,
        )

        # Align rows
        if table_sort == "counties":
            df_yhat = match_counties(
                df_yhat,
                main_path,
                idx,
                output_folder,
                state_folder,
                table_name,
                tab_num,
                model,
            )

        # Save
        df_yhat.to_csv(filepath_out_yhat, index=False)
