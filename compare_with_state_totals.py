import pandas as pd

from src.evaluate.finalize import get_best_fit, get_best_fit_pct, get_state_totals
from src.utils import get_fips, get_population


VEHICLE_FIELDS = [
    "Automobiles",
    "Trucks",
    "Buses",
    "Totals",
    "Automobiles And Trucks",
    "Automobiles And Buses",
]
GROUPED_FIELDS = {
    "Automobiles And Buses": "Automobiles",
    "Automobiles Fee Paid": "Automobiles",
    "Totals Fee Paid": "Totals",
    "Automobiles And Trucks": "Totals",
}
CITY_FIPS = [2900038000, 3600051000]
CHICAGO_COOK_FIPS = [1700014000, 1700014001]


def compare_state_totals(df, main_path, state_totals, population):
    """Compare Gold Standard and LLM labels using the same extracted totals."""
    df = df.dropna(subset="value_yhat").rename(columns={"field_yhat": "field"})
    cell_keys = ["fips", "year", "field", "id_state_table"]
    df = df.drop_duplicates(subset=cell_keys)

    # Exclude separately reported cities and combine Chicago and Cook County.
    df["fips"] = df["fips"].astype(int)
    df = df[~df["fips"].isin(CITY_FIPS)].copy()
    df.loc[df["fips"].isin(CHICAGO_COOK_FIPS), "fips"] = 17031
    df = df.groupby(cell_keys, as_index=False).agg(
        value_yhat=("value_yhat", "sum"),
        state=("state", "first"),
        field_y=("field_y", "first"),
    )
    df = df.sort_values(by=["id_state_table", "field", "fips", "year"])

    # Keep state-field-year totals with at least 95% of counties represented.
    df["num_counties"] = df.groupby(
        ["state", "field", "field_y", "year", "id_state_table"]
    )["value_yhat"].transform("count")
    counties = get_fips(main_path)
    counties["fips"] = counties["fips"].astype(int)
    counties = counties[~counties["fips"].isin(CITY_FIPS + CHICAGO_COOK_FIPS)]
    county_counts = counties.groupby("state")["fips"].count().rename("tot_num_counties")
    df = df.merge(county_counts, on="state", how="left")
    pct_missing = 1 - df["num_counties"] / df["tot_num_counties"]
    df = df[pct_missing.between(0, 0.05)].copy()

    # Scale extracted counts by the share of state population covered.
    population = population.merge(counties[["fips"]], on="fips", how="inner")
    state_pop = population.groupby(["statefp", "year"])["ipop"].transform("sum")
    population["pop_sh"] = population["ipop"] / state_pop
    df = df.merge(population, on=["fips", "year"], how="left")
    population_share = df.groupby(["id_state_table", "field", "state", "year"])[
        "pop_sh"
    ].transform("sum")
    df["value_yhat"] = df["value_yhat"] / population_share

    llm = df.groupby(
        ["id_state_table", "state", "field", "field_y", "year"], as_index=False
    )["value_yhat"].sum()
    state_totals = state_totals.pivot(
        index=["year", "state"], columns="field", values="value"
    ).reset_index()
    state_totals = state_totals.rename(
        columns={
            "automobiles": "Automobiles",
            "total": "Totals",
            "trucks": "Trucks",
            "buses": "Buses",
        }
    )
    llm = llm.merge(
        state_totals[["year", "state", "Automobiles", "Trucks", "Buses", "Totals"]],
        on=["state", "year"],
        how="left",
    )
    llm = llm.sort_values(by=["field", "id_state_table", "state", "year"])
    llm["Automobiles And Trucks"] = llm["Automobiles"] + llm["Trucks"].fillna(0)
    llm["Automobiles And Buses"] = llm["Automobiles"] + llm["Buses"].fillna(0)

    for field in VEHICLE_FIELDS:
        llm[f"pct_{field}"] = llm["value_yhat"] / llm[field]
    llm["best_fit"] = llm.apply(get_best_fit, axis=1, vehicle_cols=VEHICLE_FIELDS)
    llm["best_fit_pct"] = llm.apply(
        get_best_fit_pct, axis=1, vehicle_cols=VEHICLE_FIELDS
    )

    gold = llm.assign(field=llm["field_y"])
    for totals in (gold, llm):
        totals["match"] = (totals["field"] == totals["best_fit"]).astype(int)
        totals["field2"] = totals["field"].replace(GROUPED_FIELDS)
        totals["best_fit2"] = totals["best_fit"].replace(GROUPED_FIELDS)
        totals["match2"] = (totals["field2"] == totals["best_fit2"]).astype(int)
    return gold, llm


def main():
    main_path = "data/LLM-data/data/methods_paper"
    idx = "gemini6"
    start_fold = 1
    end_fold = 100
    df = pd.read_csv(
        f"{main_path}/yhat/{idx}/_aggregated_outputs/compare_y_yhat_fold{start_fold}-{end_fold}.csv"
    )
    gold, llm = compare_state_totals(df, main_path, get_state_totals(), get_population())

    for state, state_df in llm.groupby("state", sort=False):
        print(f"\n\n{state}\n{'=' * len(state)}")
        for row in state_df.drop_duplicates(subset=["field", "year"]).itertuples():
            print(
                f">{row.field} ({row.year}): "
                f"{row.best_fit.title()} ({row.best_fit_pct:.2f})"
            )

    for totals in (llm, gold):
        print(
            f"Share of matches: {totals['match'].mean():.2%} "
            f"({totals['match'].sum()}/{len(totals)})"
        )
        print(
            f"Share of matches (after grouping): {totals['match2'].mean():.2%} "
            f"({totals['match2'].sum()}/{len(totals)})"
        )


if __name__ == "__main__":
    main()
