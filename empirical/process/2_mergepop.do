*************
* Merge Data
use "$dta/data/empirics/tmp/countypops_nhgis.dta", clear
rename state state_name
format fips %10.0f
//replace fips=12026 if fips==12025

merge 1:1 fips year using "$dta/data/empirics/tmp/autodatawide_r1.dta"

sort fips year
drop if state_name=="Alaska"
browse if _merge==2
* contents:
* - western states before 1920

*keep if _merge==3
drop if _merge==2
drop _merge

gen state_fip = statefp
replace state_fip = statefip if mi(state_fip)

drop statefp statefip

merge m:1 state_fip year using "$dta/data/empirics/output/state_autos.dta"
drop _merge

sort fips year
drop totpc

foreach v of varlist totalpop automobiles buses trucks total motorcycles {
	rename `v' st_`v'
}

************* 
* Clean and Homogenize Columns

gen y_autos2 = ytrue_Autos
gen yllm_autos2 = yllm_Autos

gen y_total3 = ytrue_Totals 
gen yllm_total3 = yllm_Totals

replace y_total3 = ytrue_AutosTrucks if mi(y_total3)
replace yllm_total3 = yllm_AutosTrucks if mi(yllm_total3)

replace y_total3 = ytrue_AutosBuses if mi(y_total3)
replace yllm_total3 = yllm_AutosBuses if mi(yllm_total3)

* DC is special (uses state totals for MV201 for gold standard)
replace y_autos2 = st_automobiles if state_fip==11
replace y_total3 = st_automobile + st_trucks if state_fip==11

* correct known issues (legacy)
foreach v of varlist y_autos2 y_total3 yllm_autos2 yllm_total3 {
	replace `v' = . if state_fip==5 & year==1936 // this is a partial year
	replace `v' = . if state_fip==39 & year==1959 // these are just fees
}


* make per capita measures
foreach v of varlist y_total3 y_autos2 yllm_total3 yllm_autos2 {
	gen pc_`v' = `v'/popi
}

drop if year>1961

xtset fips year
sort fips year

gen flag_y = (y_total3 < y_autos2 & !mi(y_total3) & !mi(y_autos2))
gen flag_llm = (yllm_total3 < yllm_autos2 & !mi(yllm_total3) & !mi(yllm_autos2))
	// numbers are nearly identical
drop flag_*


// * total1 is total as reported by corrected fieldname
// * total2 is total as reported by fieldname
// * total3 is
// * - total2 less trailers, if trailers are reported
// * - then total2
// * - then (autos or autosbusses + trucks) if both are present
// * - then (autostrucks)
// * auto1 is auto as reported by corrected fieldname
// * auto2 is auto as reported by fieldname
// * then, enforce rule total>auto
//
// gen yllm_total1 =.
// gen yllm_total2 =.
// gen yllm_total3 =.
// gen yllm_auto1 	=.
// gen yllm_auto2 	=.
// gen y_total1 	=.
// gen y_total2 	=.
// gen y_total3 	=.
// gen y_auto1 	=.
// gen y_auto2 	=.
//
// * 
//
// foreach v of newlist o2_totals o1c_autostrucks o1a_autos {
// 	replace y_total1 	= ytrue_TOTAL_`v' if !mi(ytrue_TOTAL_`v') & mi(y_total1)
// 	replace yllm_total1 = yllm_TOTAL_`v' if !mi(yllm_TOTAL_`v') & mi(yllm_total1)
// }
//
// foreach v of newlist TOTAL AUTO NONE {
// 	replace y_total2 	= ytrue_`v'_o2_totals if !mi(ytrue_`v'_o2_totals) & mi(y_total2)
// 	replace yllm_total2 = yllm_`v'_o2_totals  if !mi(yllm_`v'_o2_totals) & mi(yllm_total2)
// }
//
// replace y_total3 = y_total2 - ytrue_NONE_o3_trailers if !mi(ytrue_NONE_o3_trailers) & !mi(y_total2) & mi(y_total3)
// replace y_total3 = y_total2 if !mi(y_total2) & mi(y_total3)
// replace y_total3 = ytrue_AUTO_o1a_autos + ytrue_NONE_o1d_trucks if !mi(ytrue_AUTO_o1a_autos) & !mi(ytrue_NONE_o1d_trucks) & mi(y_total3)
// replace y_total3 = ytrue_AUTO_o1b_autosbuses + ytrue_NONE_o1d_trucks if !mi(ytrue_AUTO_o1b_autosbuses) & !mi(ytrue_NONE_o1d_trucks) & mi(y_total3)
// replace y_total3 = ytrue_NONE_o1a_autos + ytrue_NONE_o1d_trucks if !mi(ytrue_NONE_o1a_autos) & !mi(ytrue_NONE_o1d_trucks) & mi(y_total3)
// replace y_total3 = ytrue_TOTAL_o1c_autostrucks if !mi(ytrue_TOTAL_o1c_autostrucks) & mi(y_total3)
//
// replace yllm_total3 = yllm_total2 - yllm_NONE_o3_trailers if !mi(yllm_NONE_o3_trailers) & !mi(yllm_total2) & (yllm_total2>yllm_NONE_o3_trailers) & mi(yllm_total3)
// replace yllm_total3 = yllm_total2 if !mi(yllm_total2) & mi(yllm_total3)
// replace yllm_total3 = yllm_AUTO_o1a_autos + yllm_NONE_o1d_trucks if !mi(yllm_AUTO_o1a_autos) & !mi(yllm_NONE_o1d_trucks) & mi(yllm_total3)
// replace yllm_total3 = yllm_AUTO_o1b_autosbuses + yllm_NONE_o1d_trucks if !mi(yllm_AUTO_o1b_autosbuses) & !mi(yllm_NONE_o1d_trucks) & mi(yllm_total3)
// replace yllm_total3 = yllm_NONE_o1a_autos + yllm_NONE_o1d_trucks if !mi(yllm_NONE_o1a_autos) & !mi(yllm_NONE_o1d_trucks) & mi(yllm_total3)
// replace yllm_total3 = yllm_TOTAL_o1c_autostrucks if !mi(yllm_TOTAL_o1c_autostrucks) & mi(yllm_total3)
//
// foreach v of newlist o1a_autos o1b_autosbuses o1c_autostrucks o2_totals {
// 	replace y_auto1 = ytrue_AUTO_`v' if !mi(ytrue_AUTO_`v') & mi(y_auto1)
// 	replace yllm_auto1 = yllm_AUTO_`v' if !mi(yllm_AUTO_`v') & mi(yllm_auto1)
// }
//
// foreach v of newlist TOTAL AUTO NONE {
// 	replace y_auto2 	= ytrue_`v'_o1a_autos if !mi(ytrue_`v'_o1a_autos) & mi(y_auto2)
// 	replace yllm_auto2 	= yllm_`v'_o1a_autos if !mi(yllm_`v'_o1a_autos) & mi(yllm_auto2)
// }
//
// * DC is special (uses state totals for MV201 for gold standard)
// replace y_total1 = st_total if state_fip==11
// replace y_total2 = st_automobile + st_trucks if state_fip==11
// replace y_total3 = st_automobile + st_trucks if state_fip==11
// replace y_auto1 = st_automobiles if state_fip==11
// replace y_auto2 = st_automobiles if state_fip==11
//
// * correct known issues
// foreach v of varlist y_* yllm_total1 yllm_total2 yllm_total3 yllm_auto1 yllm_auto2 {
// 	replace `v' = . if state_fip==5 & year==1936 // this is a partial year
// 	replace `v' = . if state_fip==39 & year==1959 // these are just fees
// }
//
// * ENFORCE total>auto
// replace yllm_total1 = yllm_auto2 if yllm_total1<yllm_auto2 & !mi(yllm_total1) & !mi(yllm_auto2)
// replace yllm_total2 = yllm_auto2 if yllm_total2<yllm_auto2 & !mi(yllm_total2) & !mi(yllm_auto2)
// replace yllm_total3 = yllm_auto2 if yllm_total3<yllm_auto2 & !mi(yllm_total3) & !mi(yllm_auto2)
//
// replace yllm_auto1 = yllm_total3 if yllm_auto1>yllm_total3 & !mi(yllm_auto1) & !mi(yllm_total3)
// replace yllm_auto2 = yllm_total3 if yllm_auto2>yllm_total3 & !mi(yllm_auto2) & !mi(yllm_total3)
//
//
// * make per capita measures
// foreach v of varlist y_total1 y_total2 y_total3 y_auto1 y_auto2 yllm_total1 yllm_total2 yllm_total3 yllm_auto1 yllm_auto2 {
// 	gen pc_`v' = `v'/popi
// }
//
// drop if year>1961
//
// xtset fips year
// sort fips year

***********
* Additional cleaning

sum pc_*, d

browse if (pc_y_total3>1 & !mi(pc_y_total3))
browse if (pc_yllm_total3>1 & !mi(pc_yllm_total3))

* check
twoway (scatter pc_y_total3 year, jitter(1) msiz(tiny)) || ///
		(lpoly pc_y_total3 year [aw=popi], bw(0.5)), ///
		ytitle("Reg Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
		yline(0, lc(gs8) lp(solid) lw(thin)) ///
		legend(pos(6) row(1) order(1 "County-Year Observations" 2 "Pop-Weighted Average"))

twoway (scatter pc_y_total3 year if year<=1922, jitter(1) msiz(tiny)) || ///
		(lpoly pc_y_total3 year if year<=1922 [aw=popi], bw(0.5)), ///
		ytitle("Reg Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
		yline(0, lc(gs8) lp(solid) lw(thin)) ///
		legend(pos(6) row(1) order(1 "County-Year Observations" 2 "Pop-Weighted Average"))

* check
twoway (scatter pc_yllm_total3 year, jitter(1) msiz(tiny)) || ///
		(lpoly pc_yllm_total3 year [aw=popi], bw(0.5)), ///
		ytitle("Reg Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
		yline(0, lc(gs8) lp(solid) lw(thin)) ///
		legend(pos(6) row(1) order(1 "County-Year Observations" 2 "Pop-Weighted Average"))

scatter pc_yllm_total3 pc_y_total3
pwcorr pc_yllm_total3 pc_y_total3
pwcorr pc_yllm_total3 pc_y_total3 if pc_yllm_total3 < 1.5

foreach v of varlist y_total3 y_autos2 yllm_total3 yllm_autos2 {
	replace pc_`v' = . if pc_`v'>1.5
}
		
scatter pc_yllm_total3 pc_y_total3
pwcorr pc_*

sum pc_*, d
	
gen pop1920_temp = popi if year==1920
bys fips: egen pop1920 = mean(pop1920_temp) 
drop pop1920_temp

gen pop1930_temp = popi if year==1930
bys fips: egen pop1930 = mean(pop1930_temp) 
drop pop1930_temp

bys fips: egen ncount_tot = count(pc_yllm_total3)
bys fips: egen ncount_autos = count(pc_yllm_autos2)

tab state_name if ncount_tot>=8
tab state_name if ncount_autos>=10

browse if ncount_tot>=10
browse if ncount_autos>=10

statastates, fips(state_fip)
drop _merge

rename state_abbrev state


compress
save "$dta/data/empirics/output/autospopall_wide_r1.dta", replace
clear		


//
//
//
// * Remove trailers from totals
// tab year state_fip if !mi(yllm_NONE_o3_trailers) |  !mi(ytrue_NONE_o3_trailers) 
//
// replace yllm_total = yllm_TOTAL_o2_totals - yllm_NONE_o3_trailers if state_fip==4
// replace y_total = ytrue_TOTAL_o2_totals - ytrue_NONE_o3_trailers if state_fip==4
//
// replace yllm_total = yllm_TOTAL_o2_totals - yllm_NONE_o3_trailers if state_fip==5
// replace ytrue_total = ytrue_TOTAL_o2_totals - ytrue_NONE_o3_trailers if state_fip==5
//
// replace yllm_total = yllm_TOTAL_o2_totals - yllm_NONE_o3_trailers if state_fip==6
// replace ytrue_total = ytrue_TOTAL_o2_totals - ytrue_NONE_o3_trailers if state_fip==6
//
// replace yllm_total = yllm_TOTAL_o2_totals - yllm_NONE_o3_trailers if state_fip==17
// replace ytrue_total = ytrue_TOTAL_o2_totals - ytrue_NONE_o3_trailers if state_fip==17
//
// replace yllm_total = yllm_TOTAL_o2_totals - yllm_NONE_o3_trailers if state_fip==31
// replace ytrue_total = ytrue_TOTAL_o2_totals - ytrue_NONE_o3_trailers if state_fip==31
//
// sum these for totals if both are present: yllm_AUTO_o1a_autos ytrue_AUTO_o1a_autos yllm_NONE_o1d_trucks ytrue_NONE_o1d_trucks (e.g., ID)
//
// * 
// replace yllm_total = yllm_TOTAL_o2_totals if mi(yllm_total)
// replace y_total = ytrue_TOTAL_o2_totals if mi(ytrue_total)
//
// gcollapse (sum) test1_llm=yllm_total test1_true=ytrue_total test1_popi=popi, by(state_fip year) merge cw
//
// foreach v of varlist test1_* {
// 	replace `v'=. if `v'==0
// }
//
// gen test1_valid = inrange(test1_popi/st_totalpop, 0.9,1.1)
//
// gen test1_testL = test1_llm/st_total if test1_valid==1
// gen test1_testT = test1_true/st_total if test1_valid==1
//
// tab state_fip year if !inrange(test1_testL, 0.85, 1.15) & !mi(test1_testL)
// browse if !inrange(test1_testL, 0.85, 1.15) & !mi(test1_testL)
//
// tab state_fip year if !inrange(test1_testT, 0.85, 1.15) & !mi(test1_testT)
// browse if !inrange(test1_testT, 0.85, 1.15) & !mi(test1_testL)
//
// foreach v of varlist yll* ytru* {
// 	replace `v' = . if state_fip==5 & year==1936 // this is a partial year
// 	replace `v' = . if state_fip==39 & year==1959 // these are just fees
// }
//
// * others DC (taken care of above) and WY (legitimate discrepency w MV201)
// drop test1_*
//
//
// browse if test_llm1!=. | test_true1!=.
// *HERE HERE





*
// 
// gen totvehpc = value_llmtotals/popi
// gen autopc = value_llmautos/popi 
//
// browse if statefp==31
// // drop if inlist(filename, "1940_Counties_Part1", "1941_Counties_Part1", "1941_Counties_Part2") & statefp==31 // sometimes this captured reg fees
// // drop if mod(value,1)!=0 
// //drop if fips==36121 & year==1946 // translated value, this is westchester
//
// browse if statefp==39 & (totvehpc!=. | autopc!=.)
// foreach v of varlist value_* totvehpc autopc {
// 	replace `v'=. if statefp==39 & year==1959 // this doc (OH) is just fees
// }
//
// drop if fips==16083 & inrange(year, 1959, 1961) // Twin Falls Co Idaho
//
// browse if totvehpc >1 & !mi(totvehpc)
// replace totvehpc = . if totvehpc>1.25
// replace autopc = . if autopc>1.25
// *drop if totvehpc>1.25 & !mi(totvehpc)
//
// drop if year>1961
//
// *drop if autopc>totvehpc & !mi(totvehpc) & !mi(autopc)
//
// *xtset fips year
// sort fips year

***********
* Additional cleaning
//
// * check
// twoway (scatter totvehpc year, jitter(1) msiz(tiny)) || ///
// 		(lpoly totvehpc year [aw=popi], bw(0.5)), ///
// 		ytitle("Reg Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
// 		yline(0, lc(gs8) lp(solid) lw(thin)) ///
// 		legend(pos(6) row(1) order(1 "County-Year Observations" 2 "Pop-Weighted Average"))
//
// twoway (scatter totvehpc year if year<=1922, jitter(1) msiz(tiny)) || ///
// 		(lpoly totvehpc year if year<=1922 [aw=popi], bw(0.5)), ///
// 		ytitle("Reg Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
// 		yline(0, lc(gs8) lp(solid) lw(thin)) ///
// 		legend(pos(6) row(1) order(1 "County-Year Observations" 2 "Pop-Weighted Average"))
//
//		
// gen pop1920_temp = popi if year==1920
// bys fips: egen pop1920 = mean(pop1920_temp) 
// drop pop1920_temp
//
// gen pop1930_temp = popi if year==1930
// bys fips: egen pop1930 = mean(pop1930_temp) 
// drop pop1930_temp
//
// *drop if statefp==45 & year==1953
//
// // twoway (scatter totvehpc year if statefp==45, jitter(1) msiz(tiny)) || ///
// // 		(lpoly totvehpc year if statefp==45 [aw=popi], bw(0.5)), ///
// // 		ytitle("Reg Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
// // 		yline(0, lc(gs8) lp(solid) lw(thin)) ///
// // 		legend(pos(6) row(1) order(1 "County-Year Observations" 2 "Pop-Weighted Average"))
//
// bys fips: egen ncount_tot = count(totvehpc)
// bys fips: egen ncount_auto = count(autopc)
//
// tab state if ncount_tot>=8
// tab state if ncount_auto>=10
//
// browse if ncount_tot>=10
// browse if ncount_auto>=10
//
//
// save "$dta/data/empirics/output/autospopall_wide_upd2.dta", replace
//		
**** final merge
// merge m:1 fips using "$dta/data/empirics/tmp/popsvehs2000"
// drop if _merge==2
//
// drop pop
// rename veh veh2000
// rename vehpc vehpc2000
//
// // unique year, by(fips) gen(n_t)
// // bys fips: egen n_t1 = mean(n_t)
// // gegen mean_y = mean(totvehpc) [aw=popi], by(year)
//
// compress
// save "$dta/data/empirics/output/autospopall.dta", replace

