*use "$dta/data/empirics/tmp/histdatacounty_upd2.dta", clear // V1 of paper
use "$dta/data/empirics/tmp/histdatacounty_r1.dta", clear // R1 draft

* drop post 1962, not using here
drop if year>=1962

replace field_y = strtrim(field_y)
replace field_yhat = strtrim(field_yhat)
replace field_raw = strtrim(field_raw)

* manage <12 month files
* mostly done in prior step
* here, mainly just:
*  -  files on non-calendar years
*  -  multi-year reports with truncated final year
// fre file_format, all
// gen myflag = strpos(file_format, "Months")!=0
// browse if myflag==1
// drop myflag


** Task A: Clean within field_raw

duplicates tag fips year field_raw, gen(dtag)
tab dtag
drop dtag

* Pass 0
* For potential duplicates, keep those that have both value_y and value_yhat
duplicates tag fips year field_raw, gen(dtag0)
egen dup_id0 = group(fips year field_raw dtag0)

gen both_counter = !mi(value_y)+!mi(value_yhat)
bys dup_id0: egen both_counter_max = max(both_counter)
drop if dtag0!=0 & both_counter_max==2 & both_counter!=2

drop dtag0 dup_id0 both_counter both_counter_max

* Pass 1
* For potential duplicates by field_raw, if (field_y, field_yhat, value_y, value_yhat) are the same, keep first observation (sort alphabetically by table_name)
duplicates tag fips year field_raw, gen(dtag1)
tab dtag1
egen dup_id1 = group(fips year field_raw dtag1)
bys dup_id1 (table_name): gen counter=_n

gen tracker = 0
sum dtag1
foreach nc of numlist 2/`r(max)' {
	replace tracker = tracker+1 if (field_y[_n]!=field_y[_n-1]) & counter==`nc' & dtag1!=0
	replace tracker = tracker+1 if (field_yhat[_n]!=field_yhat[_n-1]) & counter==`nc' & dtag1!=0
	replace tracker = tracker+1 if (value_y[_n]!=value_y[_n-1]) & counter==`nc' & dtag1!=0
	replace tracker = tracker+1 if (value_yhat[_n]!=value_yhat[_n-1]) & counter==`nc' & dtag1!=0
}

bys dup_id1: egen tracker_max = max(tracker)
drop if tracker_max==0 & counter!=1 & dtag1!=0

drop dtag1 dup_id1 counter tracker tracker_max

** Task B: XXXXX

* Pass 2
* Collapse observations among consistent fields
duplicates tag fips year field_raw field_y field_yhat, gen(dtag2)
tab dtag2
egen dup_id2 = group(fips year field_raw field_y field_yhat dtag2), missing

collapse (mean) value_*, by(dup_id2 state_name county fips year field_raw field_y field_yhat)

drop dup_id2

* Pass 3
* If field_y and field_yhat disagree within group, keep the one with which field_yhat is closer to value_raw

duplicates tag fips year field_raw, gen(dtag3)
tab dtag3
drop if strpos(field_raw, substr(field_yhat,1,4))!=0 & dtag3!=0

drop dtag3

duplicates tag fips year field_raw, gen(dtag_check) // all removed now
drop dtag_check

** Task 4
* many of the duplicates by dtag_yhat are also duplicated by dtag_y and have the same numbers
* Here: If within duplicates field_y=field_yhat and value_y=value_yhat, randomly discard one (somewhat like Pass 1)

duplicates tag fips year field_y field_yhat value_y value_yhat, gen(dtag4)
tab dtag4
egen dup_id4 = group(fips year field_y field_yhat value_y value_yhat)
egen tag4 = tag(dup_id4)

drop if tag4==0

drop dup_id4 tag4

** Task 5
* If field_y=field_yhat, collapse values by taking mean
duplicates tag fips year field_y field_yhat, gen(dtag5)
tab dtag5
egen dup_id5 = group(fips year field_y field_yhat)

collapse (mean) value* (firstnm) field_raw, by(dup_id5 fips year field_y field_yhat state_name county)

drop dup_id5

** Task 6
* Remaining dtag_yhats are CA early 1950s which has unique structure
duplicates tag fips year field_yhat, gen(dtag_yhat)
tab dtag_yhat

preserve
	keep if dtag_yhat==1 
	collapse (sum) value*, by(fips year field_yhat state_name county)
	gen field_y = field_yhat
	gen field_raw = field_yhat
	tempfile caadj
	save "`caadj'"
restore

drop if dtag_yhat==1
drop if (state_name=="California" & inrange(year, 1951, 1954) & (field_yhat=="Totals Fee Exempt" | field_yhat=="Totals Fee Paid"))

append using "`caadj'"

sort fips year field_yhat

* Remaining dtag_y are MO 1920/30s which has multiple obs -> collapse and call total
duplicates tag fips year field_y, gen(dtag_y)
tab dtag_y

preserve
	keep if dtag_y==1
	collapse (mean) value*, by(fips year field_y state_name county)
	gen field_yhat = field_y
	gen field_raw = field_y
	tempfile moadj
	save "`moadj'"
restore

drop if dtag_y==1
append using "`moadj'"

sort fips year field_yhat

drop dtag_y dtag_yhat


duplicates tag fips year field_y, gen(dtag_y)
tab dtag_y
duplicates tag fips year field_yhat, gen(dtag_yhat)
tab dtag_yhat

drop dtag_y dtag_yhat

**************
** Harmonization

tab field_y if field_y==field_yhat

/*       	
               field_y |      Freq.     Percent        Cum.
-----------------------+-----------------------------------
           Automobiles |     17,774       46.68       46.68
 Automobiles And Buses |        501        1.32       48.00
Automobiles And Trucks |      1,453        3.82       51.81
                Totals |     18,348       48.19      100.00
-----------------------+-----------------------------------
				 Total |     38,076      100.00
*/

tab field_yhat field_y if field_y!=field_yhat
tab state year if field_y!=field_yhat

replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Owner"
replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Owners"
replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Regular Number"
replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Totals Cars"
replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Regular Number"
replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Totals Cars Including Exempts"
replace field_yhat="Totals" if field_y!=field_yhat & field_yhat=="Totals Licenses Motor Vehicles"

replace field_y="Automobiles" if field_y=="Automobiles Fee Paid"

tab field_yhat field_y 

* harmonize clean

foreach f of varlist field_y field_yhat {
	replace `f' = "Autos" if `f'=="Automobiles"
	replace `f' = "AutosBuses" if `f'=="Automobiles And Buses"
	replace `f' = "AutosTrucks" if `f'=="Automobiles And Trucks"
}
/*
                      |                   field_y
           field_yhat | Automob..  Automob..  Automob..     Totals |     Total
----------------------+--------------------------------------------+----------
          Automobiles |    18,300          0          0      2,056 |    20,356 
Automobiles And Buses |         0        501          0          0 |       501 
Automobiles And Tru.. |         0          0      1,453         85 |     1,538 
               Totals |       793          0         64     18,521 |    19,378 
----------------------+--------------------------------------------+----------
                Total |    19,093        501      1,517     20,662 |    41,773 
*/
		
drop field_raw

** Correct for Nebraska-specific dual readings
replace field_yhat="Autos" if year==1934 & state_name=="Nebraska"
replace field_yhat="Autos" if year==1936 & state_name=="Nebraska" & field_y=="Autos"
replace field_yhat="Autos" if year==1939 & state_name=="Nebraska" & field_y=="Autos"

* resolve remaining differences in field naming

tab field_yhat field_y if field_y!=field_yhat
tab field_yhat if field_y!=field_yhat
tab field_y if field_y!=field_yhat
tab state year if field_y!=field_yhat

replace field_yhat="Totals" if state_name=="Arizona" & field_yhat=="AutosTrucks" // match to y (AutosTrucks -> Totals in 2_*)
replace field_y=field_yhat if state_name=="Arizona" & inlist(year, 1918, 1919) // match to yhat (trust validation/field assignment for yhat more)

replace field_y=field_yhat if state_name=="Arkansas" & field_y!=field_yhat // match to yhat (trust validation/field assignment for yhat more)

replace field_y=field_yhat if state_name=="Colorado" & field_y!=field_yhat & year<=1933 // match to yhat (trust validation/field assignment for yhat more)

replace field_y=field_yhat if state_name=="Louisiana" & field_y!=field_yhat & year==1927 // match to yhat (trust validation/field assignment for yhat more)

replace field_y=field_yhat if state_name=="Missouri" & field_y!=field_yhat & year<=1920 // match to yhat (trust validation/field assignment for yhat more)
replace field_yhat="Totals" if fips==29510 & year==1924 // St. Louis City specific issue

replace field_yhat="Totals" if state_name=="New York" & field_yhat=="AutosTrucks" // match to y (AutosTrucks -> Totals in 2_*)

replace field_yhat="Totals" if state_name=="Texas" & (year==1929 | year==1930) // consistency within state

** prep/execute formating shift

preserve 
	keep field_yhat
	duplicates drop field_yhat, force
	rename field_yhat field_combo
	tempfile fields
	save "`fields'"
restore

cross using "`fields'"

gen y = .
gen yhat = .

foreach f in Autos AutosBuses AutosTrucks Totals {
	replace y = value_y if field_combo=="`f'" & field_y=="`f'"
	replace yhat = value_yhat if field_combo=="`f'" & field_yhat=="`f'"
}

drop field_y field_yhat value_y value_yhat
drop if y==. & yhat==.

sort fips year field_combo

rename y ytrue_
rename yhat yllm_


reshape wide y*_, i(state_name county fips year) j(field_combo) string

compress
save "$dta/data/empirics/tmp/autodatawide_r1.dta", replace
clear


** Older

// ** Passes 0-1A don't rely on value_*
//
// * Pass 0A
// * Duplicates -> prioritize consistency within state
// local ndrop = 100
// while `ndrop'>0 {
// 	duplicates tag fips year field value_*, gen(dtag0)
// 	egen dup_id0 = group(county fips year field dtag0)
//
// 	gcollapse (count) nvintage = vintage, by(vintage) merge
// 	*tab nvintage
// 	bys dup_id0: egen max_nvintage = max(nvintage)
// 	drop if dtag0!=0 & nvintage!=max_nvintage 
// 	local ndrop = `r(N_drop)'
// 	di `ndrop'
// 	drop nvintage max_nvintage dup_id0 dtag0
// }
//
// * Pass 1
// * Same as Pass 1, but ignoring values
// duplicates tag fips year field, gen(dtag1)
// egen dup_id1 = group(county fips year field dtag1)
//
// gcollapse (count) nvintage = vintage, by(vintage) merge
// tab nvintage
// bys dup_id1: egen max_nvintage = max(nvintage)
// drop if dtag1!=0 & nvintage!=max_nvintage 
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop nvintage max_nvintage dup_id1 dtag1
//
// * Pass 2
// * If there are duplicates, prioritize those that CAN BE matched to state totals (but don't prioritze better matches)
// duplicates tag fips year field, gen(dtag2)
// tab dtag2
// egen dup_id2 = group(county fips year field dtag2)
//
// replace matched_with_state_total = "NA" if matched_with_state_total==""
// gen matchedistrue = (matched_with_state_total=="True") if dtag2!=0
// bys dup_id2: egen maxtrue = max(matchedistrue) if dtag2!=0
// drop if matchedistrue==0 & maxtrue==1 & dtag2!=0
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop matchedistrue maxtrue dup_id2 dtag2
//
// * Pass 3
// * Remove mostly duplicated observations that have fewest missing of any value_*
// duplicates tag fips year field, gen(dtag3)
// tab dtag
// egen dup_id3 = group(county fips year field dtag3)
//
// egen valmiss = rowmiss(value_*)
// bys dup_id3: egen minmiss_dup_id3 = min(valmiss)
// drop if valmiss!=0 & minmiss_dup_id3==0 & dtag3!=0 // doesn't drop if there's not a row with no missing values_*
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop valmiss minmiss_dup_id3 dup_id3 dtag3
//
// * Pass 4
// * Drop if llms don't agree but for an alternative line they do
// duplicates tag fips year field, gen(dtag4)
// tab dtag
// egen dup_id4 = group(county fips year field dtag4)
//
// gen llmtrue = (llms_agree=="True") if dtag4!=0
// bys dup_id4: egen minllm_dup_id4 = min(llmtrue)
// bys dup_id4: egen maxllm_dup_id4 = max(llmtrue)
// drop if llmtrue==0 & minllm_dup_id4==0 & maxllm_dup_id4==1 // only drop if there's a clearly better choice
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop llmtrue minllm_dup_id4 maxllm_dup_id4 dup_id4 dtag4
//
// * Pass 5
// * next, keep the line that is results in state estimates closest to total, if state total can be calculated
// duplicates tag fips year field, gen(dtag5)
// tab dtag5
// egen dup_id5 = group(county fips year field dtag5)
//
// gen stdiff = abs(best_fit_pct-1) if dtag5!=0
// bys dup_id5: egen minstdiff_dup_id5 = min(stdiff)
// drop if stdiff!=minstdiff_dup_id5 & dtag5!=0
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop stdiff minstdiff_dup_id5 dup_id5 dtag5
//
// * Pass 6
// * For duplicates, keep value per capita that is closer to state total value pc
// duplicates tag fips year field, gen(dtag6)
// tab dtag6
// merge m:1 fips year using "$dta/data/empirics/tmp/countypops_nhgis.dta", keepusing(popi)
// drop if _merge==2
// tab _merge dtag6
// drop _merge
//
// gen valpc = value_llm/popi
// egen dup_id6 = group(county fips year field dtag6)
// egen fyr = group(field year)
// bys fyr: egen medvalpc = median(valpc)
//
// gen diff = abs(valpc - medvalpc) if dtag6!=0
// bys dup_id6: egen mindiff = min(diff) if dtag6!=0
// drop if diff!=mindiff & dtag6!=0
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop diff mindiff dup_id6 dtag6 popi valpc fyr medvalpc
//
//
// * Pass 7
// * Amongst duplicates, drop if no value_y but there is another reading with a value_y
// duplicates tag fips year field, gen(dtag7)
// tab dtag7
// egen dup_id7 = group(county fips year field dtag7)
//
// gen isvaly = !mi(value_y) if dtag7!=0
// bys dup_id7: egen maxisvaly = max(isvaly) if dtag7!=0
// drop if isvaly==0 & maxisvaly==7 & dtag7!=0
// local ndrop = `r(N_drop)'
// di `ndrop'
// drop isvaly maxisvaly dup_id7 dtag7
//
//
//
//
//
// * Pass 10
// * Randomly drop identical remainders (accounting only for value_llm)
// duplicates tag fips year field value_llm, gen(dtag10)
// tab dtag10
// egen dup_id10 = group(county fips year field value_llm dtag10)
// bys dup_id10 (index id_state_table): keep if _n==1 | mi(dup_id10)  // arbitrarily keep one with lower index, id_state_table
// drop dup_id10 dtag10







// ***** Final Cleaning
// * rename field for ease of reshape
// gen 	fielda = "o1a_autos" if field=="Automobiles"
// replace fielda = "o1b_autosbuses" if field=="Automobiles And Buses"
// replace fielda = "o1c_autostrucks" if field=="Automobiles And Trucks"
// replace fielda = "o1d_trucks" if field=="Trucks"
// replace fielda = "o2_totals" if field=="Total Vehicles Registered"
// replace fielda = "o3_trailers" if field=="Trailers"
//
// * set up reorg
// drop index id_state_table field llms_agree pop_outlier_gemini-vintage matched_with_state_totals ///
// 		nfields best_fit_pct_inf firststyr 
//
// drop value_claude value_gemini best_fit_pct
//	
// gen field_combo = ""
//
// levelsof fielda, local(flds)
// foreach f of local flds {
// 	replace field_combo = "AUTO_`f'" if fielda=="`f'" & field_corrected=="Automobiles"
// 	replace field_combo = "TOTAL_`f'" if fielda=="`f'" & field_corrected=="Total Vehicles Registered"
// 	replace field_combo = "NONE_`f'" if fielda=="`f'" & field_corrected==""
// }
// drop fielda field_corrected		
// rename value_y ytrue_
// rename value_llm yllm_ 
//		
// reshape wide y*_, i(state county fips year) j(field_combo) string
//
// save "$dta/data/empirics/tmp/autodatawide.dta", replace
// clear





/*

**** OLDER "HIGHER-TOUCH" CLEANING ****

* corrections 
// tab field year if state=="SC" & filename=="1955-1960_Counties"
// replace field="Automobiles And Buses" if state=="SC" & filename=="1955-1960_Counties"
// replace field="Automobiles And Buses" if state=="SC" & filename=="1950-1954_Counties"



* rename field for ease of reshape
gen 	fielda = "o1a_autos" if field=="Automobiles"
replace fielda = "o1b_autosbuses" if field=="Automobiles And Buses"
replace fielda = "o1c_autostrucks" if field=="Automobiles And Trucks"
replace fielda = "o1d_trucks" if field=="Trucks"
replace fielda = "o2_totals" if field=="Total Vehicles Registered"
replace fielda = "o3_trailers" if field=="Trailers"

** Careful Resolution of Duplicate Observations
/* first four passes only drop if there are alternative rows that strictly
	dominate candidate duplicated rows	
 * the next pass distinguishes based on which value_llm is closer to value_y
 * last pass distinguishes based on state totals
*/

* first, remove obs with multiple identical value_*
duplicates tag fips year fielda value_*, gen(dtag1)
egen dup_id1 = group(county fips year fielda dtag1)
bys dup_id1 (index id_state_table): keep if _n==1 // arbitrarily keep one with lower index, id_state_table

* next, remove mostly duplicated observations that have any missing value_*
duplicates tag fips year fielda, gen(dtag2)
egen dup_id2 = group(county fips year fielda dtag2)
egen valmiss = rowmiss(value_*)
bys dup_id2: egen minmiss_dup_id2 = min(valmiss)
drop if valmiss!=0 & minmiss_dup_id2==0 // doesn't drop if there's not a row with no missing values_*

* next, drop if value_llm!=value_y and neither is missing
duplicates tag fips year fielda, gen(dtag3)
egen dup_id3 = group(county fips year fielda dtag3)
gen todrop = (value_llm!=value_y) if dtag3!=0
bys dup_id3: egen mindrop_dup_id3 = min(todrop)
bys dup_id3: egen maxdrop_dup_id3 = max(todrop)
drop if todrop==1 & mindrop_dup_id3==0 & maxdrop_dup_id3==1 // only drop if there's a clearly better choice

* next, drop if llms don't agree but for an alternative line they do
duplicates tag fips year fielda, gen(dtag4)
egen dup_id4 = group(county fips year fielda dtag4)
gen llmtrue = (llms_agree=="True") if dtag4!=0
bys dup_id4: egen minllm_dup_id4 = min(llmtrue)
bys dup_id4: egen maxllm_dup_id4 = max(llmtrue)
drop if llmtrue==0 & minllm_dup_id4==0 & maxllm_dup_id4==1 // only drop if there's a clearly better choice

* next, keep the line that is results value_llm closest to value_y
duplicates tag fips year fielda, gen(dtag5)
egen dup_id5 = group(county fips year fielda dtag5)
gen abs_diff = abs(value_y-value_llm) if dtag5!=0
bys dup_id5: egen mindiff_dup_id5 = min(abs_diff)
drop if abs_diff!=mindiff_dup_id5 & dtag5!=0

* next, keep the line that is results in state estimates closest to total
duplicates tag fips year fielda, gen(dtag6)
egen dup_id6 = group(county fips year fielda dtag6)
gen stdiff = abs(best_fit_pct-1) if dtag5!=0
bys dup_id6: egen minstdiff_dup_id6 = min(stdiff)
drop if stdiff!=minstdiff_dup_id6 & dtag6!=0

* final check
duplicates tag fips year fielda, gen(dtag7)

tab field_corrected fielda
tab fielda if mi(field_corrected)

* set up reorg
drop index id_state_table field llms_agree pop_outlier_gemini-vintage matched_with_state_totals ///
		nfields best_fit_pct_inf firststyr dtag1-dtag7

drop value_claude value_gemini best_fit_pct
	
gen field_combo = ""

levelsof fielda, local(flds)
foreach f of local flds {
	replace field_combo = "AUTO_`f'" if fielda=="`f'" & field_corrected=="Automobiles"
	replace field_combo = "TOTAL_`f'" if fielda=="`f'" & field_corrected=="Total Vehicles Registered"
	replace field_combo = "NONE_`f'" if fielda=="`f'" & field_corrected==""
}
drop fielda field_corrected		
rename value_y ytrue_
rename value_llm yllm_ 
		
reshape wide y*_, i(state county fips year) j(field_combo) string

save "$dta/data/empirics/tmp/autodatawide.dta", replace
clear

*/
