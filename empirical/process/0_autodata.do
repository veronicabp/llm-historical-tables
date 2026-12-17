** for initial version
*import delim using "$dta/data/methods_paper/results/merged_results_20250310.csv", clear
** for Hist LLM Revision
import delim using "$dta/data/methods_paper/yhat/gemini6/_aggregated_outputs/compare_y_yhat_fold1-100.csv", clear

** checking fields
tab field_raw
tab field_y
tab field_yhat
tab field_raw field_y
tab year state 
format fips %10.0f

** field alignment
tab field_raw
di r(r)

gen strong_align=(field_y==field_yhat) if !mi(field_yhat)
sum strong_align

tab field_y if strong_align==1 & !mi(field_yhat)

tab field_y
tab field_yhat


* Cook IL 1958 and 1959 is missing?

bys state county year: egen nfields = count(year)

order id_state_table state_name county fips year field_raw field_y field_yhat value_y value_yhat, first
compress

**** Fields

tab field_y field_yhat

**** Cleaning, NYC
sort state county field_raw year

*browse if inlist(fips, 36005, 36047, 36061, 36081, 36085, 3600051000)

preserve
	keep if year<=1929 & inlist(fips, 36005, 36047, 36061, 36081, 36085, 3600051000)

	sort state field_raw year county 
	
	* check
	bys year field_raw: egen nobs = count(year)
	* should = 5 for all, stop if not
	
	collapse (sum) value_y value_yhat totalco=table_num (firstnm) field_y field_yhat table_name table_num id_state_table, by(state_name field_raw year)
	drop if totalco!=5
	drop totalco
	gen county = "New York City"
	gen fips = 36999
	
	tempfile nyc
	save "`nyc'"
restore

drop if year<=1929 & inlist(fips, 36005, 36047, 36061, 36081, 36085, 3600051000)
append using "`nyc'"	

replace county="New York City" if fips==36061
replace fips=36999 if fips==3600051000 | fips==36061

sort state county field_y year

* remove remaining duplicates
// drop if index==404 & id_state_table==403 & fips==36999 & filename=="1957-1958_Counties_Part2" & year==1957
// drop if index==406 & id_state_table==405 & fips==36999 & filename=="1958-1959_Counties_Part2" & year==1958
// drop if index==408 & id_state_table==407 & fips==36999 & filename=="1959-1960_Counties_Part2" & year==1959
// sort state county field year

*** Cleaning Chicago (Create Cook County 58-9, ignore others for this project)
browse if inlist(fips, 1700014000, 1700014001, 1700014002)

drop if table_name=="Chicago-1914-1924" // not possible to recover county-level numbers
drop if table_name=="Chicago-1930-1959" & year<1944 // not possible to recover county-level numbers

preserve
	keep if inlist(fips, 1700014000, 1700014002)
	collapse (sum) value_y value_yhat totalco=table_num (firstnm) field_y field_yhat table_name table_num id_state_table, by(state_name field_raw year)
	gen fips=17031
	gen county = "Cook"
	
	tempfile outchi1
	save "`outchi1'"
restore 

drop if inlist(fips, 1700014000, 1700014002)
append using "`outchi1'"	
sort state county field_y year

// drop if filename=="Chicago-1930-1959" | filename=="Chicago-1914-1924" // not possible to recover county-level numbers
//
// tempfile outchi1 
// preserve
// 	keep if inlist(fips, 1700014000, 1700014001)
// 	replace fips=17031
// 	collapse (sum) value_*, by(index id_state_table state fips field year filename vintage best_fit_pct field_corrected matched_with_state_totals) 
//	
// 	replace value_y = value_llm
// 	replace value_gemini = .
// 	gen county = "Cook"
// 	save "`outchi1'"
// restore

// drop if inlist(fips, 1700014000, 1700014001, 1700014002)
// append using "`outchi1'"


*older blotted
// replace fips = 17999 if fips==1700014000
// replace county = "City of Chicago" if fips==17999
//
// tempfile outchi1 outchi2
// preserve
// 	keep if inlist(fips, 1700014002)
// 	replace fips=17998
// 	save "`outchi1'"
// restore
//	
// preserve
// 	replace fips=17998 if inlist(fips, 17043, 1700014001)
// 	keep if fips==17998
//	
// 	collapse (sum) value_*, by(index id_state_table state fips field year filename)
//	
// 	append using "`outchi1'"
//	
// 	replace value_y = . if llms_agree==""
// 	replace value_gemini = . if llms_agree==""
//	
// 	replace county="Cook (Excluding Chicago) & DuPage"
//	
// 	save "`outchi2'"
// restore


**** Cleaning KC
preserve	
	keep if inlist(fips, 29095, 2900038000) 

	*drop if value_llm != value_y & !mi(value_y)
	*duplicates report fips year field
	*collapse (mean) value_*, by(state fips year field)
	
	gen nobs=1
	
	sort year county field_yhat
	collapse (sum) value_* nobs (firstnm) field_raw field_y field_yhat, by(state_name year table_name table_num)

	drop if nobs!=2
	drop nobs
	
	gen county = "Jackson County (incl. Kansas City)"
	gen fips =  29095
	tempfile kc
	save "`kc'"
restore

drop if inlist(fips, 29095, 2900038000)
append using "`kc'"

sort state county field_y year

**** misc edits

**** save
compress
save "$dta/data/empirics/tmp/histdatacounty_r1.dta", replace

