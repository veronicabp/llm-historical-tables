from src.libs import *

prompt_dict = {"counties": "County-Sort", "years": "Year-Sort"}

cols_to_keep = [
    "Automobiles",
    "Automobiles And Trucks",
    "Automobiles And Buses",
    "Automobiles Fee Paid",
    "Automobiles Fee Exempt",
    "Totals Fee Paid",
    "Totals Fee Exempt",
    "Totals",
    "Trucks",
    "Trailers",
    "Owners",
]
valid_columns = [
    "Automobiles",
    "Automobiles And Trucks",
    "Automobiles And Buses",
    "Total Vehicles Registered",
    "Trucks",
    "Trailers",
    "Motorcycles",
    "Buses",
]


def clean_string(s):
    return (
        s.strip()
        .title()
        .replace(",", "")
        .replace(".", "")
        .replace("(", "")
        .replace(")", "")
    )


# Create Folders
def make_folder_paths(path):
    # Create train folder
    train_f = os.path.join(path, "train")

    # Create subfolders
    csv_f = os.path.join(train_f, "csv")
    jpg_f = os.path.join(train_f, "jpg")
    y_f = os.path.join(train_f, "y")
    yhat_f = os.path.join(train_f, "yhat")
    to_process_f = os.path.join(train_f, "tables_to_process")

    # Create data folder
    data_f = copy.copy(path)

    return train_f, csv_f, jpg_f, y_f, yhat_f, data_f, to_process_f


def get_population(pop_file="data/LLM-data/data/other/nhgis_nominal_county.csv"):
    pop = pd.read_csv(pop_file)
    pop["fips"] = pop["statefp"] * 1000 + pop["countyfp"]
    pop.drop(pop[pop.ipop.isna()].index, inplace=True)
    return pop[["statefp", "fips", "year", "ipop"]]


def get_states_and_filenames(csv_folder):
    data = []

    # Process materials
    for state_folder in sorted(os.listdir(csv_folder)):
        folder_path = os.path.join(csv_folder, state_folder)
        if not os.path.isdir(folder_path):
            continue

        for file in sorted(os.listdir(folder_path)):
            if file.endswith(".csv"):
                data.append(
                    {
                        "state": state_folder,
                        "file": file,
                        "directory": folder_path,
                        "full_path": f"{folder_path}/{file}",
                    }
                )

    # Create DataFrame
    df = pd.DataFrame(data)
    return df


# Save API Metrics
def save_api_metrics(file_path, message, max_tokens=None):
    data = {
        "message_id": [message.id],
        "stop_reason": [message.stop_reason],
        "input_tokens": [message.usage.input_tokens],
        "output_tokens": [message.usage.output_tokens],
        "max_tokens": [max_tokens],
    }
    df_api_metrics = pd.DataFrame(data)
    df_api_metrics.to_csv(file_path, index=False)


def save_run_info(output_folder, output_name, text):
    api_folder = f"{output_folder}/api"
    os.makedirs(api_folder, exist_ok=True)
    # Save prompt in api folder as a text file
    with open(f"{api_folder}/{output_name}.txt", "w") as f:
        f.write(text)


def sample_tables_to_process(main_path, idx, all_tables=False, n=10, seed=303):
    path = f"{main_path}/train/y"
    # Get all tables in the folder
    tables = get_states_and_filenames(path)
    # Sample n rows with a seed
    if not all_tables:
        tables = tables.sample(n, random_state=seed)
    df_out = tables[["state", "file"]]
    df_out = (
        df_out.sort_values(by=["state", "file"])
        .reset_index(drop=True)
        .reset_index(drop=False)
    )
    filename_out = f"{main_path}/train/tables_to_process/tables_to_process_{idx}.csv"
    if os.path.exists(filename_out):
        print(f"File already exists ({filename_out})")
    else:
        print(f"Created file: {filename_out}")
        df_out.to_csv(filename_out, index=False)
        print(df_out)

    return None


def get_text(result, blocks_map):
    text = ""
    if "Relationships" in result:
        for relationship in result["Relationships"]:
            if relationship["Type"] == "CHILD":
                for child_id in relationship["Ids"]:
                    word = blocks_map[child_id]
                    if word["BlockType"] == "WORD":
                        text += word["Text"] + " "
                    elif word["BlockType"] == "CELL":
                        text += get_text(word, blocks_map) + " "
    return text.strip()


def get_blocks_map(blocks):
    blocks_map = {}
    for block in blocks:
        blocks_map[block["Id"]] = block
    return blocks_map


def additional_tables_to_process(main_path, idx, n=10, seed=303):
    path = f"{main_path}/train/y"
    # Get all tables in the folder
    tables = get_states_and_filenames(path)

    filename_out = f"{main_path}/train/tables_to_process/tables_to_process_{idx}.csv"

    if os.path.exists(filename_out):
        df_out = pd.read_csv(filename_out)
        remaining = n - df_out.shape[0]
        if remaining > 0:
            additional_tables = tables.loc[
                ~tables["file"].isin(df_out["file"]), ["state", "file"]
            ]
            additional_tables = additional_tables.sample(remaining, random_state=seed)
            df_out = (
                pd.concat([df_out, additional_tables])
                .drop(["index"], axis=1)
                .reset_index(drop=True)
                .reset_index(drop=False)
            )
            df_out.to_csv(filename_out, index=False)
            print(f"Added additional tables to: {filename_out}")
            print(df_out)
        else:
            print(f"No additional tables needed for {filename_out}")
    else:
        print(f"File does not exist: {filename_out}")

    return None


def format_prompt(
    prompt_to_format,
    prompt_for_parts_to_format,
    id_part,
    state_folder,
    filename,
    df_to_process,
    i,
    yhat_folder,
):

    if id_part == 1:
        prompt = prompt_to_format.format(
            filename=f"{state_folder} {filename}", additional_instructions=""
        )
    else:
        first_part_row = df_to_process.loc[
            (df_to_process["state"] == state_folder)
            & (df_to_process["table_name"] == df_to_process.loc[i, "table_name"])
            & (df_to_process["id_part"] == 1)
        ]
        first_part_row["state"].values[0]
        filepath_part1 = f"{yhat_folder}/{first_part_row['state'].values[0]}/{first_part_row['table_part_name'].values[0]}/yhat_{first_part_row['table_part_name'].values[0]}.csv"
        with open(filepath_part1, "r") as file:
            part_1_headers = file.readline().strip()
        prompt_for_parts = prompt_for_parts_to_format.format(
            id_part=id_part, headers=part_1_headers
        )
        prompt = prompt_to_format.format(
            filename=f"{state_folder} {filename}",
            additional_instructions=prompt_for_parts,
        )

    return prompt


def all_empty(row):
    for elem in row:
        if elem:
            return False
    return True


def remove_empty(row):
    for i in range(len(row)):
        if row[-1 - i] != "":
            break
    if i > 0:
        return row[:-i]
    else:
        return row


def read_yhat_tables(path_out, filename, prefix="yhat_"):
    file_names = get_filenames(path_out, filetype="csv", prefix=f"{prefix}{filename}.*")
    tables = [
        pd.read_csv(file, engine="python", on_bad_lines="skip", index_col=False)
        for file in file_names
    ]
    return tables


def read_y_tables(filepath_y, keep_corrected=False):
    tables = []
    with open(filepath_y, "r") as f:
        reader = csv.reader(f)
        for i, row in enumerate(reader):
            if all_empty(row):
                continue
            if re.search(r"Table \d+", row[0]):
                if i > 0:
                    tables.append(pd.DataFrame(data, columns=cols))
                cols_corrected = remove_empty(next(reader))
                cols_original = remove_empty(next(reader))

                cols = cols_corrected if keep_corrected else cols_original
                data = []
                continue

            row = row[: len(cols)]

            for i in range(len(cols) - len(row)):
                row.append("")

            data.append(row)

    tables.append(pd.DataFrame(data, columns=cols))

    return tables


def get_county_column_idx(df):
    for i, col in enumerate(df.columns[:2]):
        col = col.lower()
        if col == "geography" or "count" in col or "parish" in col or "area" in col:
            return i
    return None


def edit_table(df):
    # Strip columns and counties of whitespace and apostrophes
    df.columns = df.columns.map(str.strip)
    df.columns = df.columns.str.replace("'", "", regex=False)
    df.columns = df.columns.str.replace('"', "", regex=False)
    df = df.apply(lambda x: x.map(str.strip) if isinstance(x, str) else x)

    if "Geography" in df.columns:
        df["Geography"] = df["Geography"].apply(
            lambda x: x.replace("'", "") if isinstance(x, str) else x
        )

    # If a column is repeated, relabel future columns with a .1, .2, etc.
    indicator = 1
    for i, col in enumerate(df.columns):
        if col in df.columns[:i]:
            new_cols = df.columns.tolist()
            new_cols[i] = f"{col}.{indicator}"
            df.columns = new_cols
            indicator += 1

    # Remove cases where county is missing
    counties_idx = get_county_column_idx(df)
    if counties_idx != None:
        counties_col = df.columns[counties_idx]
        df = df[(df[counties_col] != "") & (~df[counties_col].isna())]

        # Remove duplicate counties -- don't know how to interpret these
        df = df.drop_duplicates(subset=counties_col, keep=False)

    return df


def process_y_table(y_table, table_sort="counties"):
    if table_sort == "counties":
        y_table.rename(
            columns={
                col: "Geography"
                for col in [
                    "Counties",
                    "County",
                    "Parish",
                    "Parishes",
                    "City",
                    "Cities",
                ]
            },
            inplace=True,
        )
        y_table.rename(
            columns={col: col.replace("Year:", "Date:") for col in y_table.columns},
            inplace=True,
        )

    if table_sort == "years":
        y_table.rename(
            columns={col: "Date" for col in ["Year", "Years"]},
            inplace=True,
        )

    return edit_table(y_table)


def get_filenames(output_folder, filetype="jpg", prefix=""):

    table_files = []
    for root, dirs, files in os.walk(output_folder):
        for file in files:
            if re.search(rf"{prefix}.*.{filetype}", file):
                table_files.append(os.path.join(root, file))

    return sorted(table_files)


def list_to_comma_separated_string(items):
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def get_tables_to_combine(
    annotated_jpg,
    table_nums,
    main_path,
    idx,
    yhat_folder,
    state_folder,
    file_name,
    model,
):
    prompt = retrieve_prompt(idx, main_path, prompt_col="Multiple Tables")

    num_tables = num2words(len(table_nums))
    table_list = list_to_comma_separated_string([f"Table {n}" for n in table_nums])

    prompt = prompt.format(num_tables=num_tables, table_list=table_list)
    save_claude_output(
        yhat_folder, state_folder, file_name, f"combine_cols_prompt_{file_name}", prompt
    )
    print(f"Prompt:\n{prompt}")

    client = anthropic.Anthropic()
    message = client.messages.create(
        model=model,
        max_tokens=4000,
        temperature=0,
        system=prompt,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": f"{encode_image(annotated_jpg)}",
                        },
                    }
                ],
            }
        ],
    )

    text = message.content[0].text.replace("Table", "")
    print("Output:", text)
    save_claude_output(
        yhat_folder, state_folder, file_name, f"combine_cols_output_{file_name}", text
    )

    l_text = re.search(r"\[.*\]", text)
    l = ast.literal_eval(l_text.group()) if l_text else []

    return l


def get_headers(file):
    with open(file, "r") as file:
        part_1_headers = file.readline().strip()
    return part_1_headers


# Load prompt
def retrieve_prompt(idx, path, prompt_col="Prompt"):
    prompt_file = f"{path}/meta/runs_and_prompts.csv"
    prompts = pd.read_csv(prompt_file)

    prompt = (
        prompts[prompts["Code"] == idx][prompt_col]
        .fillna("")
        .item()
        .replace("\\n", "\n")
    )
    return prompt

    # Function to encode the image


def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


# Re-run if tables seem like they have issues
def problematic_table(table_file):
    problematic_table = False

    # Check if rows have different lengths
    num_rows = 1
    with open(table_file, "r") as f:
        reader = csv.reader(f)
        num_cols = len(next(reader))

        for row in reader:
            num_rows += 1
            if len(row) == 0 or row[0] == "":
                continue

            if len(row) != num_cols:
                problematic_table = True

    if num_rows <= 5:
        problematic_table = False

    # # If the table is very big, mark it as problematic
    # if num_cols>10:
    #     problematic_table = True

    return problematic_table


def load_headers_from_part1(
    id_part, state_folder, filename, df_to_process, yhat_folder, idx, path
):

    prompt = retrieve_prompt(idx, path, prompt_col="Prompt for Parts")

    if id_part == 1:
        return ""
    else:
        first_part_row = df_to_process.loc[
            (df_to_process["state"] == state_folder)
            & (df_to_process["table_name"] == re.sub(r"_Part\d+", "", filename))
            & (df_to_process["id_part"] == 1)
        ]
        filepath_part1 = f"{yhat_folder}/{first_part_row['state'].values[0]}/{first_part_row['table_part_name'].values[0]}/yhat_{first_part_row['table_part_name'].values[0]}_Table1.csv"
        if os.path.exists(filepath_part1):
            with open(filepath_part1, "r") as file:
                part_1_headers = file.readline().strip()
            return prompt.format(headers=part_1_headers)
        else:
            return ""


def get_date_from_filename(s):
    match = re.findall(r"\d{4}", s)
    if match:
        return match[-1]
    else:
        return None


def process_date(s):
    s = str(s)

    if s.lower() == "total":
        return None, None, None

    if re.search(r"^\d{4}$", s):
        # print("YYY Single Year")
        return f"01-01-{s}", f"31-12-{s}", 1

    match = re.search(r"(\d{4})\s+\((\d+)\s+months\)", s)
    if match:
        # print("YYY Partial Year")
        year = int(match.group(1))
        months = int(match.group(2))
        return f"01-01-{year}", f"01-{str(months).zfill(2)}-{year}", months / 12

    date_range_regex = r"(\d{4}(?:-|/)\d{2}(?:-|/)\d{2})|(\d{1,2}(?:-|/)\d{1,2}(?:-|/)\d{4})|(\d{4}-(?:\d{1,2}-\d{1,2}))"
    if re.search(date_range_regex, s):
        matches = re.findall(date_range_regex, s)
        dates = [parse(match) for group in matches for match in group if match]

        d0 = np.min(dates)
        d1 = np.max(dates)

        if len(dates) == 1:
            return d0.strftime("%d-%m-%Y"), d0.strftime("%d-%m-%Y"), None

        return (
            d0.strftime("%d-%m-%Y"),
            d1.strftime("%d-%m-%Y"),
            np.round((d1 - d0).days / 365, 2),
        )

    match = re.search(r"(\d{4})-(\d{2}|\d{4})", s)
    if match:
        y1 = match.group(1)
        y2 = match.group(2)
        # print("YYY Year Range")
        if int(y1[-2:]) - int(y2[-2:]) == 1:
            return f"01-01-{y1}", f"01-01-{y1[:2]+y2[-2:]}", 1

    return None, None, None


def parse_column_header(col):
    s = col.split(";")
    d = {"field": s[0].strip()}
    for elem in s:
        for cat in [
            "Field",
            "Type",
            "Date",
            "Year",
            "Geography",
            "County",
            "Field_Standardized",
        ]:
            if elem.strip().startswith(f"{cat}:"):
                d[cat.lower()] = elem.replace(f"{cat}:", "").strip()
    return d


def restrict_to_full_years(headers):
    output = []
    for header in headers:
        field, year = parse_column_header(header)
        if not year or year.isnumeric():
            output.append(header)
    return output


def get_auto_headers(filepath_y, cols_to_keep=["Automobiles", "Totals"]):
    """
    Function to get headers which belong to automobiles or total vehicles columns
    """

    y_tables_original = read_y_tables(filepath_y, keep_corrected=False)
    y_tables_corrected = read_y_tables(filepath_y, keep_corrected=True)

    output = {}
    for i, table in enumerate(y_tables_corrected):
        for j, col in enumerate(table.columns):
            var = col.split(";")[0].strip()
            if var in cols_to_keep:
                original_col = y_tables_original[i].columns[j].strip()
                output[original_col] = var

    return output


def pretty_print_prompt(prompt):
    print(prompt.replace("\\n", "\n").replace("{", "{{").replace("}", "}}"))


def load_geocodes(main_path):
    geocodes_file = f"{main_path}/geo/all-geocodes-v2019.csv"
    geocodes = pd.read_csv(geocodes_file, skiprows=4).rename(
        columns={
            "Area Name (including legal/statistical area description)": "name",
            "State Code (FIPS)": "state_fips",
            "County Code (FIPS)": "county_fips",
            "Place Code (FIPS)": "place_fips",
        }
    )

    # Concatenate to form the 5-digit FIPS code
    geocodes["fips"] = geocodes["state_fips"].astype(str).str.zfill(2) + geocodes[
        "county_fips"
    ].astype(str).str.zfill(3)

    # Identify cases where city is separate from county
    geocodes.loc[
        (
            geocodes.fips.isin(["24510", "29510", "51600", "51620", "51760", "51770"])
            & (geocodes["Summary Level"] == 50)
        ),
        "name",
    ] += " City"

    return geocodes


def log(x):
    return np.where(x > 0, np.log(x), np.nan)


def load_county_names(main_path, state="All"):
    counties = get_fips(main_path)

    if state != "All":
        if state == "DC":
            state_fips = 11
        else:
            state_fips = int(us.states.lookup(state).fips)

        counties.drop(counties[counties.state_fips != state_fips].index, inplace=True)
    return list(counties.county)


def get_fips(main_path):
    geocodes = load_geocodes(main_path)
    geocodes["name"] = geocodes["name"].apply(
        lambda x: x.replace("'", "") if isinstance(x, str) else x
    )

    states = geocodes[geocodes["Summary Level"] == 40][["state_fips", "name"]].rename(
        columns={"name": "state_name"}
    )
    states["state"] = states["state_name"].apply(
        lambda x: us.states.lookup(x).abbr if us.states.lookup(x) else None
    )
    states.loc[states.state_name == "District of Columbia", "state"] = "DC"

    counties = geocodes[geocodes["Summary Level"] == 50][
        ["state_fips", "county_fips", "fips", "name"]
    ].rename(columns={"name": "county"})
    geocodes.rename(columns={"name": "county"}, inplace=True)

    # Add in cases which don't appear in the initial data
    geocodes["fips"] = (
        geocodes["state_fips"].astype(str).str.zfill(2)
        + geocodes["county_fips"].astype(str).str.zfill(3)
        + geocodes["place_fips"].astype(str).str.zfill(5)
    )
    chicago = geocodes[
        (geocodes.state_fips == 17)
        & (geocodes.county_fips == 0)
        & (geocodes.place_fips == 14000)
    ].copy()
    cook_exc_chicago = chicago.copy()
    cook_exc_chicago["fips"] = "1700014001"
    cook_exc_chicago["county"] = "Cook Excluding Chicago"

    cook_exc_chicago_dupage = chicago.copy()
    cook_exc_chicago_dupage["fips"] = "1700014002"
    cook_exc_chicago_dupage["county"] = "Cook Excluding Chicago and DuPage"

    new_york = geocodes[
        (geocodes.state_fips == 36)
        & (geocodes.county_fips == 0)
        & (geocodes.place_fips == 51000)
    ].copy()
    new_york["county"] += " City"

    kansas_city = geocodes[
        (geocodes.state_fips == 29)
        & (geocodes.county_fips == 0)
        & (geocodes.place_fips == 38000)
    ].copy()
    kansas_city["county"] += " City"

    new_rows = pd.concat(
        [chicago, cook_exc_chicago, cook_exc_chicago_dupage, new_york, kansas_city]
    )[["state_fips", "county_fips", "fips", "county"]]
    counties = pd.concat([counties, new_rows])

    fips = counties.merge(states, on=["state_fips"])
    return fips


def merge_fips(df, main_path):
    fips = get_fips(main_path)

    # Merge
    df["COUNTY_UPPER"] = df.county.str.upper()
    fips["COUNTY_UPPER"] = fips.county.str.upper()
    df.drop(columns=["county"], inplace=True)

    df = df.merge(fips, on=["state", "COUNTY_UPPER"], how="inner")
    df.drop(columns=["COUNTY_UPPER"], inplace=True)

    # TO DO: Implement more sophisticated method, where unmatched counties are matched to similar ones (e.g. Kearney -> Kearny)

    return df


def count_file_characters(file):
    with open(file, "r", encoding="utf-8") as f:
        text = f.read()
        return len(text)


def count_characters(df_to_process, yhat_folder):

    input_chars = 0
    output_chars = 0
    for i in range(df_to_process.shape[0]):
        state_folder = df_to_process["state"][i]
        filename = df_to_process["table_part_name"][i]
        output_folder = f"{yhat_folder}/{state_folder}/{filename}"

        if not os.path.exists(output_folder):
            continue
        for file in os.listdir(output_folder):
            if file.startswith(f"yhat_{filename}") and file.endswith(".csv"):
                output_chars += count_file_characters(f"{output_folder}/{file}")

        if not os.path.exists(f"{output_folder}/api"):
            continue
        for file in os.listdir(f"{output_folder}/api"):
            if file.startswith(f"ocr_prompt_"):
                input_chars += count_file_characters(f"{output_folder}/api/{file}")

            if file.startswith("columns_output_") or file.startswith(
                "counties_output_"
            ):
                output_chars += count_file_characters(f"{output_folder}/api/{file}")

    return input_chars, output_chars


def count_tokens(df_to_process, yhat_folder):

    input_tokens = 0
    output_tokens = 0
    input_token_ratio = []
    output_token_ratio = []

    for i in range(df_to_process.shape[0]):
        state_folder = df_to_process["state"][i]
        filename = df_to_process["table_part_name"][i]
        output_folder = f"{yhat_folder}/{state_folder}/{filename}"

        if not os.path.exists(f"{output_folder}/api"):
            continue

        for file in os.listdir(f"{output_folder}/api"):
            if "metrics" in file:
                df = pd.read_csv(f"{output_folder}/api/{file}")
                input_tokens += df["input_tokens"].sum()
                output_tokens += df["output_tokens"].sum()

                if file.startswith("metrics_"):
                    table_file = f"{output_folder}/{file.replace('metrics_', 'yhat_')}"
                    output_chars = count_file_characters(table_file)

                    prompt_file = f"{output_folder}/api/{file.replace('metrics_', 'ocr_prompt_').replace('csv', 'txt')}"
                    input_chars = count_file_characters(prompt_file)

                    input_token_ratio.append(df["input_tokens"].sum() / input_chars)
                    output_token_ratio.append(df["output_tokens"].sum() / output_chars)

    return (
        input_tokens,
        output_tokens,
        np.mean(input_token_ratio),
        np.mean(output_token_ratio),
    )


def estimate_total_cost(main_path):
    cost_per_input_token = 3 / 1e6
    cost_per_output_token = 15 / 1e6

    df_to_process = pd.read_csv(f"{main_path}/meta/meta_table.csv").reset_index(
        drop=True
    )

    # Estimate tokens per character from claude3 run
    (
        input_tokens,
        output_tokens,
        input_token_to_char_ratio,
        output_token_to_char_ratio,
    ) = count_tokens(df_to_process, f"{main_path}/yhat/claude3")

    # Count total characters from claude1 run
    input_chars, output_chars = count_characters(
        df_to_process, f"{main_path}/yhat/claude1"
    )

    est_cost = (
        input_token_to_char_ratio * input_chars * cost_per_input_token
        + output_token_to_char_ratio * output_chars * cost_per_output_token
    )

    print(f"Estimated cost: {est_cost:.2f} USD")
    print(f"Estimated cost per table: {(est_cost / df_to_process.shape[0]):.3f} USD")
    print(
        f"Estimated cost per 1000 characters: {1000*(est_cost / (output_chars)):.3f} USD"
    )


def get_dirs(path):
    dir_names = []
    dir_paths = []
    for folder in sorted(os.listdir(path)):
        if os.path.isdir(os.path.join(path, folder)):
            dir_names.append(folder)
            dir_paths.append(os.path.join(path, folder))
    return zip(dir_names, dir_paths)


def get_files(path, extension="csv"):
    file_names = []
    file_paths = []
    for file in sorted(os.listdir(path)):
        if file.endswith(extension):
            file_names.append(file)
            file_paths.append(os.path.join(path, file))
    return zip(file_names, file_paths)
