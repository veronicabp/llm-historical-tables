

** values in this data were created by an RA
clear
tempfile validdata
import delim using "/Users/yggdrasil/Dropbox/Data_Projects/RA_Sandbox_MDH/validate_autogold/manual_check_enum_test.csv"
rename true_value gs_ra_check
destring gs_ra_check, i(",") replace
drop v6
rename v7 entrynote
save "`validdata'"

** values in this data are from our gold standard
import delim using "/Users/yggdrasil/Dropbox/Data_Projects/Auto Registrations/LLM-data/data/goldstandard_val/manual_check_enum_key.csv", clear
drop true_value
rename expected_value gs_baseline
merge 1:1 number using "`validdata'", keepusing(gs_ra_check entrynote)
drop _merge

** make tests
gen datacheck = (gs_baseline==gs_ra_check)
gen absdev = abs(gs_baseline-gs_ra_check)
gen relabsdev = absdev/gs_ra_check

sum datacheck absdev relabsdev


** case-by-case analysis of gs_baseline!=gs_ra_check:
browse if gs_baseline!=gs_ra_check
* number 58: RA mistakenly input the number for Laurel county rather than Larue county
* number 60: RA mistakenly input the 1946 number rather than the 1945 number
