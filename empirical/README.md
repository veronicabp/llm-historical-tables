# Empirical exercise

Run the commands below from the repository root in the StataSE Command window. The launcher uses `data/LLM-data` by default, the same data link as the Python analysis. It expects the directory that contains `data/empirics` and `data/methods_paper`. It saves the figure and regression exports under `~/Dropbox (Personal)/Apps/Overleaf/Hist LLM RR2`.

## County vehicle-registration figure

```stata
ssc install gtools
do empirical/main.do figure
```

The figure reads `data/empirics/output/autospopall_wide_upd2.dta` and `data/empirics/output/state_autos.dta` under `LLM-data`. It writes `vehpcounty.png` and `vehpcounty.pdf` to the Overleaf `Figures` folder. The scatter uses random jitter, so the exact pixel positions can vary across exports.

## Regression tables

```stata
ssc install ftools
ssc install reghdfe
ssc install estout
do empirical/main.do tables
```

This target uses `data/empirics/output/autospopall_wide_r1.dta` and `data/empirics/input/tx_correction.csv`. It writes `newemp_1a.tex`, `newemp_1b.tex`, and the Texas sensitivity result `newemp_1a_tx.tex` to the Overleaf `Tables` folder. The manuscript's `Tables/newemp_1.tex` combines the persistence estimates in Panel A1, the Texas sensitivity in Panel A2, and the population estimates in Panel B.

Use `do empirical/main.do all` to run the figure and the regression tables in one call. To point Stata at a different copy of the data tree, pass the path to `LLM-data` after the target.

```stata
do empirical/main.do all "/path/to/LLM-data"
```

## Rebuild the regression panel

```stata
ssc install statastates
do empirical/main.do rebuild
do empirical/main.do tables
```

The rebuild starts from `data/methods_paper/yhat/gemini6/_aggregated_outputs/compare_y_yhat_fold1-100.csv` and uses the prepared `data/empirics/tmp/countypops_nhgis.dta` and `data/empirics/output/state_autos.dta`. It applies the county geography rules, reshapes the registrations, and merges population data. It replaces `histdatacounty_r1.dta` and `autodatawide_r1.dta` under `data/empirics/tmp/` and `autospopall_wide_r1.dta` under `data/empirics/output/`. The figure uses the separately archived `autospopall_wide_upd2.dta` panel.
