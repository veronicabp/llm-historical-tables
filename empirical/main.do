clear
set more off
args task data_root

if "`task'" == "" local task "all"
if !inlist("`task'", "all", "figure", "tables", "rebuild") {
    display as error "Usage: do empirical/main.do [all|figure|tables|rebuild] [LLM-data path]"
    exit 198
}

capture confirm file "empirical/main.do"
if _rc {
    display as error "Run this do-file from the repository root."
    exit 601
}
global git "`c(pwd)'"
if `"`data_root'"' == "" local data_root "$git/data/LLM-data"
global dta `"`data_root'"'
local user_home : environment HOME
global overleaf "`user_home'/Dropbox (Personal)/Apps/Overleaf/Hist LLM RR2"

local dependencies ""
if inlist("`task'", "all", "figure") local dependencies "`dependencies' gcollapse"
if inlist("`task'", "all", "tables") local dependencies "`dependencies' ftools reghdfe esttab eststo"
if "`task'" == "rebuild" local dependencies "statastates"
foreach command of local dependencies {
    capture which `command'
    if _rc {
        display as error "Stata command `command' is required. See empirical/README.md."
        exit 199
    }
}

if "`task'" == "rebuild" {
    * Reuse the prepared population and FHWA data to rebuild the revised panel.
    confirm file "$dta/data/empirics/tmp/countypops_nhgis.dta"
    confirm file "$dta/data/empirics/output/state_autos.dta"
    do "$git/empirical/process/0_autodata.do"
    do "$git/empirical/process/1_org_reshape_auto.do"
    do "$git/empirical/process/2_mergepop.do"
}

if inlist("`task'", "all", "figure") {
    capture mkdir "$overleaf/Figures"
    do "$git/empirical/functions/graphing.do"
    do "$git/empirical/analyze/make_empfig.do"
}

if inlist("`task'", "all", "tables") {
    capture mkdir "$overleaf/Tables"
    do "$git/empirical/analyze/comp_pipelines_upd.do"
}
