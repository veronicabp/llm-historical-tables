# %%
from scipy.spatial.distance import cdist
from scipy.optimize import linear_sum_assignment
import numpy as np
from src.utils import *

data_folder = "data/LLM-data/data"


def get_counts(df, groupby=["index", "state", "filename", "field"]):
    return (
        df.groupby(groupby)["county"]
        .count()
        .reset_index()
        .sort_values(by="county", ascending=False)
    )


def array_distance(a, b, type="dictionary"):

    if type == "euclidean":
        # Identify indices where both arrays have valid (non-NaN) entries
        valid = (~np.isnan(a)) & (~np.isnan(b))
        n_valid = np.sum(valid)

        if n_valid == 0:
            # No overlapping valid elements
            return np.inf

        # Compute the squared differences over valid indices
        diff = a[valid] - b[valid]
        squared_diff = diff**2
        sum_squared_diff = np.sum(squared_diff)
        distance = np.sqrt(sum_squared_diff)

        return distance
    if type == "dictionary":
        # Convert numbers to strings (integer part only)
        tot_diff = 0
        for i in range(len(a)):
            if not np.isnan(a[i]) and not np.isnan(b[i]):
                tot_diff += textdistance.damerau_levenshtein(str(a[i]), str(b[i]))
        return tot_diff


def match_arrays(list_a, list_b):
    """
    Match arrays from list_a to arrays in list_b using the linear sum assignment algorithm.
    """
    m = len(list_a)
    n = len(list_b)
    D = np.zeros((m, n))

    # Compute the cost matrix
    for i in range(m):
        for j in range(n):
            D[i, j] = array_distance(list_a[i], list_b[j])

    # Use the linear sum assignment algorithm
    row_ind, col_ind = linear_sum_assignment(D)

    # Extract the matched pairs
    matches = []
    for i, j in zip(row_ind, col_ind):
        if np.isfinite(D[i, j]):
            matches.append((i, j))
    return matches


def merge_dfs_with_duplicates(
    df1, df2, id_vars, file_id_vars, suffix_x="_x", suffix_y="_y"
):
    # For trucks and trailers, merge on exact vars
    tt_1 = df1[df1.field.isin(["Trucks", "Trailers"])].copy()
    tt_2 = df2[df2.field.isin(["Trucks", "Trailers"])].copy()

    tt = tt_1.merge(
        tt_2, on=id_vars + ["field"], how="outer", suffixes=(suffix_x, suffix_y)
    )

    # For automobiles and totals, pick best match
    df1 = df1[~df1.field.isin(["Trucks", "Trailers"])].copy()
    df2 = df2[~df2.field.isin(["Trucks", "Trailers"])].copy()

    df1_dup = df1[df1.duplicated(id_vars, keep=False)]
    df2_dup = df2[df2.duplicated(id_vars, keep=False)]

    df1_groups = df1_dup[file_id_vars].drop_duplicates()
    df2_groups = df2_dup[file_id_vars].drop_duplicates()
    groups = pd.concat([df1_groups, df2_groups]).drop_duplicates()

    # Filter the DataFrame
    df1_nondup = df1.merge(groups, on=file_id_vars, how="outer", indicator=True)
    df1_nondup = df1_nondup[df1_nondup._merge == "left_only"].drop(columns="_merge")

    df2_nondup = df2.merge(groups, on=file_id_vars, how="outer", indicator=True)
    df2_nondup = df2_nondup[df2_nondup._merge == "left_only"].drop(columns="_merge")

    matched_dfs = []
    for i, row in groups.iterrows():
        # print(f"\n\n{row.state} {row.filename}")

        df1_sub = df1[(df1.state == row.state) & (df1.filename == row.filename)].copy()
        df2_sub = df2[(df2.state == row.state) & (df2.filename == row.filename)].copy()

        df1_fields = df1_sub.field.unique()
        df2_fields = df2_sub.field.unique()

        if len(df1_fields) == 0:
            matched_dfs.append(df2_sub)
            continue

        if len(df2_fields) == 0:
            matched_dfs.append(df1_sub)
            continue

        df1_pivot = (
            df1_sub.pivot(index=id_vars, columns="field", values=f"value{suffix_x}")
            .reset_index()
            .rename(columns={field: f"{field}{suffix_x}" for field in df1_fields})
        )
        df2_pivot = (
            df2_sub.pivot(index=id_vars, columns="field", values=f"value{suffix_y}")
            .reset_index()
            .rename(columns={field: f"{field}{suffix_y}" for field in df2_fields})
        )

        match_df = df1_pivot.merge(df2_pivot, on=id_vars)
        if len(match_df) == 0:
            print(f"XXX {row.state} {row.filename}: NO MATCH")
            matched_dfs.append(df1_sub)
            matched_dfs.append(df2_sub)
            continue

        df1_arrays = []
        for field in df1_fields:
            # arr = np.log(match_df[f"{field}{suffix_x}"].to_numpy())
            arr = match_df[f"{field}{suffix_x}"].to_numpy()
            df1_arrays.append(arr)

        df2_arrays = []
        for field in df2_fields:
            # arr = np.log(match_df[f"{field}{suffix_y}"].to_numpy())
            arr = match_df[f"{field}{suffix_y}"].to_numpy()
            df2_arrays.append(arr)

        matches = match_arrays(df1_arrays, df2_arrays)
        corresponding_fields = {df1_fields[i]: df2_fields[j] for i, j in matches}

        for key in corresponding_fields:
            if corresponding_fields[key] != key:
                print(
                    f"YYY {row.state} {row.filename}: {key} matched to {corresponding_fields[key]}"
                )

        def match_labels(x):
            if x in corresponding_fields:
                return corresponding_fields[x]
            elif x in corresponding_fields.values():
                return f"{x} (UNMATCHED)"
            else:
                return x

        df1_sub["field"] = df1_sub["field"].apply(lambda x: match_labels(x))

        # Check that there's no duplicates -- there shouldn't be
        if len(df1_sub[df1_sub[id_vars + ["field"]].duplicated()]) > 0:
            print(
                f"XXX {row.state} {row.filename}: There's duplicates after fixing fields."
            )

        match = df1_sub.merge(
            df2_sub, on=id_vars + ["field"], how="outer", suffixes=(suffix_x, suffix_y)
        )
        matched_dfs.append(match)

    matched_nondup = df1_nondup.merge(
        df2_nondup, on=id_vars, how="outer", suffixes=(suffix_x, suffix_y)
    )
    matched_nondup["field"] = matched_nondup[f"field{suffix_x}"].fillna(
        matched_nondup[f"field{suffix_y}"]
    )
    matched_nondup.drop(columns=[f"field{suffix_x}", f"field{suffix_y}"], inplace=True)

    matched = pd.concat([tt, matched_nondup] + matched_dfs)
    return matched.reset_index(drop=True)


def clean_df(df):
    # Drop partial and missing years
    df.drop(df[df.years_covered != 1].index, inplace=True)

    if "year" not in df.columns:
        df["year"] = pd.to_datetime(df.end_date, format="%d-%m-%Y").dt.year

    # Drop missing data
    df["value"] = pd.to_numeric(
        df["value"].astype(str).str.replace(",", "").str.replace(" ", ""),
        errors="coerce",
    )
    df.drop(df[df.value.isna()].index, inplace=True)

    return df


def finalize_yhat_data(data_folder, idx="gemini1", start_fold=1, end_fold=100):

    main_path = f"{data_folder}/methods_paper"
    yhat = clean_df(
        pd.read_csv(
            os.path.join(
                main_path,
                "yhat",
                idx,
                "_aggregated_outputs",
                f"compiled_yhat_fold{start_fold}-{end_fold}.csv",
            )
        )
    )
    yhat["field_raw"] = yhat["field_raw"].apply(clean_string)
    yhat["field"] = np.where(
        yhat["field"].str.lower() == "nan", yhat["field_raw"], yhat["field"]
    )
    yhat["field"] = yhat["field"].str.replace("Total Vehicles Registered", "Totals")

    # Set singulars as plural
    for col in ["Automobile", "Truck", "Motorcycle", "Total"]:
        yhat["field"] = yhat["field"].str.replace(col + " ", col + "s ")

    # Drop duplicates, since there is no way to match
    n = len(yhat)
    yhat = yhat.sort_values(by=["id_state_table", "fips", "year", "field_raw"])
    yhat = yhat.drop_duplicates(
        subset=["id_state_table", "fips", "year", "field_raw"], keep="first"
    ).copy()
    print(f"Dropped {n - len(yhat)} duplicates from yhat")

    # Merge y data with yhat data
    y = clean_df(
        pd.read_csv(
            os.path.join(
                main_path,
                "yhat",
                idx,
                "_aggregated_outputs",
                f"compiled_y_fold{start_fold}-{end_fold}.csv",
            )
        )
    )
    y["field_raw"] = y["field_raw"].apply(clean_string)
    n = len(y)
    y = y[y["field"].isin(cols_to_keep)]
    y = y.drop_duplicates(
        subset=["id_state_table", "fips", "year", "field"], keep="first"
    ).copy()
    y = y.drop_duplicates(
        subset=["id_state_table", "fips", "year", "field_raw"], keep="first"
    ).copy()
    print(f"Dropped {n - len(y)} duplicates from y")

    y_cols = [
        "id_state_table",
        "table_name",
        "state",
        "state_name",
        "county",
        "fips",
        "year",
        "field_raw",
        "field",
        "value",
    ]
    yhat_cols = [
        "id_state_table",
        "table_num",
        "fips",
        "year",
        "field_raw",
        "field",
        "value",
    ]

    df = y[y_cols].merge(
        yhat[yhat_cols],
        on=["id_state_table", "fips", "year", "field_raw"],
        how="left",
        indicator=True,
        suffixes=("_y", "_yhat"),
    )

    print(f"Merged {len(df)} rows")
    print(f"Num matches: {len(df[df['_merge'] == 'both'])}")
    print(f"Num y only: {len(df[df['_merge'] == 'left_only'])}")

    return df


def get_state_totals(file_path="data/LLM-data/data/other/fhwa/mv201.xls"):
    sheet_dataframes = pd.read_excel(
        file_path, sheet_name=None, header=[5, 7, 8]
    )  # Read multi-level header rows (row 6, 8, 9)
    merged_df = None

    for i, (sheet_name, df) in enumerate(sheet_dataframes.items()):
        if i == len(sheet_dataframes) - 1:
            break

        # Combine multi-level headers into single string
        df.columns = [
            " ".join(
                [
                    str(level).strip().replace("2/", "").replace(r"\n", "")
                    for level in col
                    if str(level) != "nan"
                ]
            )
            for col in df.columns
        ]

        df.rename(columns={df.columns[0]: "year"}, inplace=True)
        df.drop(columns=df.columns[1], inplace=True)
        df["year"] = pd.to_numeric(df["year"], errors="coerce")
        df.drop(df[df.year.isna()].index, inplace=True)

        if merged_df is None:
            merged_df = df  # Start with the first sheet
        else:
            merged_df = pd.merge(
                merged_df, df, on="year", how="outer"
            )  # Merge on 'Year'

    merged_df.columns = [
        col.replace("- ", "")
        .replace("AUTOBUSES", "BUSES")
        .replace("TRUCKS TOTAL", "TOTAL")
        .replace("TRUCKS ", "TRUCKS")
        for col in merged_df.columns
    ]

    long_df = merged_df.melt(
        id_vars=["year"], var_name="State_VehicleType", value_name="value"
    )

    # Split the combined "State_VehicleType" column into "State" and "Vehicle Type"
    long_df[["state_name", "field"]] = long_df["State_VehicleType"].str.extract(
        r"^(.*) (AUTOMOBILES|BUSES|TRUCKS|TOTAL|MOTORCYCLES)$"
    )

    long_df.drop(long_df[long_df.state_name == "SUMMARY"].index, inplace=True)
    long_df["field"] = long_df["field"].str.lower()
    long_df["state"] = long_df.state_name.apply(
        lambda x: us.states.lookup(x).abbr if x != "DISTRICT OF COLUMBIA" else "DC"
    )

    long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")

    return long_df[["year", "state", "field", "value"]]


def get_best_fit(row, vehicle_cols):
    best_fit = min(vehicle_cols, key=lambda x: abs(row[f"pct_{x}"] - 1))
    return best_fit


def get_best_fit_pct(row, vehicle_cols):
    best_fit = get_best_fit(row, vehicle_cols)
    return row[f"pct_{best_fit}"]


def evaluate_yhat_labels(data_folder, idx="gemini1", start_fold=1, end_fold=100):
    main_path = f"{data_folder}/methods_paper"
    yhat = clean_df(
        pd.read_csv(
            os.path.join(
                main_path,
                "yhat",
                idx,
                "_aggregated_outputs",
                f"compiled_yhat_fold{start_fold}-{end_fold}.csv",
            )
        )
    )

    yhat = yhat[yhat["field"] != "Nan"].copy().dropna(subset=["field"])

    # Drop cases with duplicates
    yhat = yhat.drop_duplicates(
        subset=["id_state_table", "field", "fips", "year"], keep=False
    ).copy()

    yhat["num_counties"] = yhat.groupby(
        ["id_state_table", "table_num", "year", "field_raw"]
    )["fips"].transform("count")

    # Load state-county masterfile
    counties_master = get_fips(main_path)
    counties_master["fips"] = counties_master["fips"].astype(int)
    counties_master = counties_master[
        ~counties_master.fips.isin([2900038000, 3600051000, 1700014000, 1700014001])
    ]
    counties_count = (
        counties_master.groupby("state")["fips"]
        .count()
        .reset_index()
        .rename(columns={"fips": "tot_num_counties"})
    )

    yhat = yhat.merge(counties_count, on="state", how="left")
    yhat["pct_missing"] = 1 - yhat["num_counties"] / yhat["tot_num_counties"]

    # For now, keep only tables with less than 5% missing
    yhat_missing = yhat[yhat["pct_missing"] >= 0.05].copy()
    df = yhat[yhat["pct_missing"].between(0, 0.05)].copy()

    # Adjust for cases where a couple of counties are missing using population data
    pop = get_population()
    pop = pop.merge(counties_master[["fips"]], on="fips", how="inner")

    # Expand to 1900, using 1920 population for earlier years
    pop["tot_pop"] = pop.groupby(["statefp", "year"])["ipop"].transform("sum")
    pop["pop_sh"] = pop["ipop"] / pop["tot_pop"]

    df = df.merge(pop, on=["fips", "year"], how="left")

    # Adjust shares
    df["tot_pop_sh"] = df.groupby(["id_state_table", "field_raw", "state", "year"])[
        "pop_sh"
    ].transform("sum")
    df["value_unadj"] = df["value"]
    df["value"] = df["value"] / df["tot_pop_sh"]

    df_agg = (
        df.groupby(["id_state_table", "state", "field_raw", "field", "year"])["value"]
        .sum()
        .reset_index()
    )

    state_totals = get_state_totals()
    state_totals["field"] = state_totals["field"].str.title()
    state_totals = state_totals.pivot(
        index=["year", "state"], columns="field", values=f"value"
    ).reset_index()[
        ["year", "state", "Automobiles", "Trucks", "Buses", "Motorcycles", "Total"]
    ]
    state_totals["Automobiles And Buses"] = (
        state_totals["Automobiles"] + state_totals["Buses"]
    )
    state_totals["Automobiles And Trucks"] = (
        state_totals["Automobiles"] + state_totals["Trucks"]
    )
    state_totals = state_totals.rename(columns={"Total": "Total Vehicles Registered"})

    df_agg = df_agg.merge(state_totals, on=["state", "year"], how="left")
    df_agg.sort_values(by=["field", "id_state_table", "state", "year"], inplace=True)

    vehicle_cols = [
        "Automobiles",
        "Trucks",
        # "Buses",
        "Motorcycles",
        "Total Vehicles Registered",
        "Automobiles And Buses",
        "Automobiles And Trucks",
    ]
    for col in vehicle_cols:
        df_agg[f"pct_{col}"] = df_agg["value"] / df_agg[col]

    df_agg["best_fit"] = df_agg.apply(get_best_fit, axis=1, vehicle_cols=vehicle_cols)
    df_agg["best_fit_pct"] = df_agg.apply(
        get_best_fit_pct, axis=1, vehicle_cols=vehicle_cols
    )

    df_agg = df_agg[df_agg["field"].isin(vehicle_cols)].copy()

    # Print number of matches
    print(
        f"Share matched: {len(df_agg[df_agg['best_fit']==df_agg['field']])/len(df_agg)}"
    )

    # Combine similar categories
    for col in ["field", "best_fit"]:
        df_agg[col] = np.select(
            [
                df_agg[col] == "Automobiles And Buses",
                df_agg[col] == "Automobiles And Trucks",
            ],
            [
                "Automobiles",
                "Total Vehicles Registered",
            ],
            df_agg[col],
        )

    print(
        f"Share matched, less restrictive: {len(df_agg[df_agg['best_fit']==df_agg['field']])/len(df_agg)}"
    )

    return df_agg


# %%
