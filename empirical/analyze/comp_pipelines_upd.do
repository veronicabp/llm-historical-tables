*synthetic

use "$dta/data/empirics/output/autospopall_wide_r1.dta", clear
drop if year<1900
xtset fips year

** Texas Correction a la R2
tempfile tex_corr
preserve
	import delim "$dta/data/empirics/input/tx_correction.csv", clear
	drop countyname2
	save "`tex_corr'"
restore
	
merge 1:1 fips year using "`tex_corr'"	
drop if _merge==2
drop _merge

** Basic Variable Creation and sample alignment
gen totvehpc = pc_yllm_total3
gen ltotvehpc = ln(totvehpc)
gen totvehpc_y = pc_y_total3
gen ltotvehpc_y = ln(totvehpc_y)

gen totvehpc_tx = yllm_manual_total3/popi
replace totvehpc_tx = totvehpc if mi(totvehpc_tx)
gen ltotvehpc_tx = ln(totvehpc_tx)

* this aligns sample! (but throws away valuable data)
replace ltotvehpc = . if mi(ltotvehpc_y)
replace ltotvehpc_y = . if mi(ltotvehpc)

* Additional variables for exercises
gen lpopi = ln(popi)

drop pop1920 pop1930

foreach y of numlist 1900(10)1960 {
	gen pop`y'_temp = popi if year==`y'
	bys fips: egen pop`y' = mean(pop`y'_temp) 
	drop pop`y'_temp
}

gen bigcnty = (popi>=50000) if !mi(popi)

xtset fips year

* Reorganize for comparitive regs

drop if mi(fips)

rename ltotvehpc 		lvpc_llm
rename ltotvehpc_y 		lvpc_yGS

reshape long lvpc_, i(fips year) j(outcome) s
rename lvpc_ lvpc

egen ytype = group(outcome)
egen fips_ytype = group(fips ytype)
egen fips_year = group(fips year)

/*
1 llm
2 yGS 
*/


xtset fips_ytype year

* 1930-1920 comparison
tab state year if inlist(year, 1919, 1920, 1921, 1929, 1930, 1931) & !mi(lvpc) & ytype==1

* 1940-1930 comparison
tab state year if inlist(year, 1929, 1930, 1931, 1939, 1940, 1941) & !mi(lvpc) & ytype==1

* 1950-1940 comparison
tab state year if inlist(year, 1939, 1940, 1941, 1949, 1950, 1951) & !mi(lvpc) & ytype==1

* 1960-1950 comparison
tab state year if inlist(year, 1949, 1950, 1951, 1959, 1960, 1961) & !mi(lvpc) & ytype==1

*************
** TABLE 1 PANEL A **
** Persistence, straight data **

est clear
capture drop samp? samp?_temp
local i = 1

foreach j of numlist 1(1)4 {
preserve
	
	if `j'==1 {
		keep if (state_fip==8  & inlist(year, 1919, 1930)) | ///
				(state_fip==20 & inlist(year, 1919, 1929)) | ///
				(state_fip==29 & inlist(year, 1921, 1931)) | ///
				(state_fip==36 & inlist(year, 1920, 1930)) | ///
				(state_fip==48 & inlist(year, 1919, 1929)) 
		
		gen 	ybw = 0 if inrange(year, 1919, 1921)
		replace ybw = 1 if inrange(year, 1929, 1931)
	}
	else if `j'==2 {
		keep if (state_fip==16 & inlist(year, 1931, 1941)) | ///
				(state_fip==29 & inlist(year, 1930, 1940)) | ///
				(state_fip==34 & inlist(year, 1930, 1940)) | ///
				(state_fip==36 & inlist(year, 1929, 1939)) | ///
				(state_fip==48 & inlist(year, 1930, 1940)) | ///
				(state_fip==55 & inlist(year, 1930, 1940)) 
		
		gen 	ybw = 0 if inrange(year, 1929, 1931)
		replace ybw = 1 if inrange(year, 1939, 1941)
	}
	else if `j'==3 {
		keep if (state_fip==4  & inlist(year, 1940, 1950)) | ///
				(state_fip==16 & inlist(year, 1941, 1951)) | ///
				(state_fip==31 & inlist(year, 1939, 1949)) | ///
				(state_fip==36 & inlist(year, 1939, 1949)) | ///
				(state_fip==48 & inlist(year, 1940, 1950)) | ///
				(state_fip==55 & inlist(year, 1940, 1950)) 
		
		gen 	ybw = 0 if inrange(year, 1939, 1941)
		replace ybw = 1 if inrange(year, 1949, 1951)
	}
	else if `j'==4 {
		keep if (state_fip==6  & inlist(year, 1949, 1959)) | ///
				(state_fip==8  & inlist(year, 1951, 1961)) | ///
				(state_fip==16 & inlist(year, 1949, 1959)) | ///
				(state_fip==36 & inlist(year, 1950, 1960)) | ///
				(state_fip==45 & inlist(year, 1950, 1960)) | ///
				(state_fip==48 & inlist(year, 1950, 1960)) 
		
		gen 	ybw = 0 if inrange(year, 1949, 1951)
		replace ybw = 1 if inrange(year, 1959, 1961)
	}
	
	
	xtset fips_ytype ybw 
	
	sort fips_ytype ybw 
	quietly reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,1), a(state_fip#ytype) cl(fips)
	gen samp1_temp = (e(sample)==1)
	bys fips_year: egen samp1 = max(samp1_temp) if !mi(samp1_temp)
	 tab state if e(sample)==1
	
	sort fips_ytype ybw 
	quietly reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,2), a(state_fip#ytype) cl(fips)
	gen samp2_temp = (e(sample)==1)
	bys fips_year: egen samp2 = max(samp2_temp) if !mi(samp2_temp)
	 tab state if e(sample)==1
	
	sort fips_ytype ybw
	eststo e`i': reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,1) & samp1==1 & samp2==1, a(state_fip#ytype) cl(fips)
	local i = `i'+1
	eststo e`i': reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,2) & samp1==1 & samp2==1, a(state_fip#ytype) cl(fips)
	
	sort fips_ytype ybw
	quietly reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,1,2) & samp1==1 & samp2==1, a(state_fip#ytype) cl(fips)
	
	test _b[1.ytype#cL1.lvpc]=_b[2.ytype#cL1.lvpc]
	estadd sca rp = r(p), r : e`i'
	drop samp? samp?_temp
	local i = `i'+1
restore
}	

esttab e*, replace ///
		cells(b(star fmt(%9.3f)) se(par)) stats(r2 rp N, fmt(%9.3f %9.3f %9.0g)) legend starlevels(+ 0.10 * 0.05 ** 0.01) ///
		drop(_cons) substitute(\_ _) noconstant
		
esttab e* using "$overleaf/Tables/newemp_1a.tex", booktabs replace ///
		cells(b(star fmt(%9.3f)) se(par)) stats(r2 rp N, fmt(%9.3f %9.3f %9.0g)) legend starlevels(+ 0.10 * 0.05 ** 0.01) ///
		drop(_cons) substitute(\_ _) noconstant

** Texas Correction

est clear
capture drop samp? samp?_temp
local i = 1

foreach j of numlist 1 {
	
preserve
	
	if `j'==1 {
		keep if (state_fip==8  & inlist(year, 1919, 1930)) | ///
				(state_fip==20 & inlist(year, 1919, 1929)) | ///
				(state_fip==29 & inlist(year, 1921, 1931)) | ///
				(state_fip==36 & inlist(year, 1920, 1930)) | ///
				(state_fip==48 & inlist(year, 1919, 1929)) 
		
		gen 	ybw = 0 if inrange(year, 1919, 1921)
		replace ybw = 1 if inrange(year, 1929, 1931)
	}
	
	replace lvpc = ltotvehpc_tx if outcome=="llm"
	
	xtset fips_ytype ybw 
	
	sort fips_ytype ybw 
	quietly reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,1), a(state_fip#ytype) cl(fips)
	gen samp1_temp = (e(sample)==1)
	bys fips_year: egen samp1 = max(samp1_temp) if !mi(samp1_temp)
	 tab state if e(sample)==1
	
	sort fips_ytype ybw 
	quietly reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,2), a(state_fip#ytype) cl(fips)
	gen samp2_temp = (e(sample)==1)
	bys fips_year: egen samp2 = max(samp2_temp) if !mi(samp2_temp)
	 tab state if e(sample)==1
	
	sort fips_ytype ybw
	eststo e`i': reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,1) & samp1==1 & samp2==1, a(state_fip#ytype) cl(fips)
	local i = `i'+1
	eststo e`i': reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,2) & samp1==1 & samp2==1, a(state_fip#ytype) cl(fips)
	
	sort fips_ytype ybw
	quietly reghdfe lvpc c.L1.lvpc#i.ytype if ybw==1 & inlist(ytype,1,2) & samp1==1 & samp2==1, a(state_fip#ytype) cl(fips)
	
	test _b[1.ytype#cL1.lvpc]=_b[2.ytype#cL1.lvpc]
	estadd sca rp = r(p), r : e`i'
	drop samp? samp?_temp
	local i = `i'+1
restore
}

esttab e*, replace ///
		cells(b(star fmt(%9.3f)) se(par)) stats(r2 rp N, fmt(%9.3f %9.3f %9.0g)) legend starlevels(+ 0.10 * 0.05 ** 0.01) ///
		drop(_cons) substitute(\_ _) noconstant

esttab e* using "$overleaf/Tables/newemp_1a_tx.tex", booktabs replace ///
		cells(b(star fmt(%9.3f)) se(par)) stats(r2 rp N, fmt(%9.3f %9.3f %9.0g)) legend starlevels(+ 0.10 * 0.05 ** 0.01) ///
		drop(_cons) substitute(\_ _) noconstant
		
** TABLE 1 PANEL B **
** Growth and Vehicles **

* size elasticity
est clear
capture drop samp? samp?_temp
local i = 1
foreach y of numlist 1930(10)1960 {
	
	local yl10 = `y'-10
	
	sort fips_ytype year
	quietly reghdfe lvpc c.lpopi#i.ytype if inrange(year, `yl10', `y') & pop`yl10'<50000 & inlist(ytype,1), a(fips#ytype year#state_fip#ytype) cl(fips)
	gen samp1_temp = (e(sample)==1)
	bys fips_year: egen samp1 = max(samp1_temp) if !mi(samp1_temp)
	
	sort fips_ytype year
	quietly reghdfe lvpc c.lpopi#i.ytype if inrange(year, `yl10', `y') & pop`yl10'<50000 & inlist(ytype,2), a(fips#ytype year#state_fip#ytype) cl(fips)
	gen samp2_temp = (e(sample)==1)
	bys fips_year: egen samp2 = max(samp2_temp) if !mi(samp2_temp)

	sort fips_ytype year
	eststo e`i': reghdfe lvpc c.lpopi#i.ytype if inrange(year, `yl10', `y') & pop`yl10'<50000 & inlist(ytype,1), a(fips#ytype year#state_fip#ytype) cl(fips)
	local i = `i'+1
	eststo e`i': reghdfe lvpc c.lpopi#i.ytype if inrange(year, `yl10', `y') & pop`yl10'<50000 & inlist(ytype,2), a(fips#ytype year#state_fip#ytype) cl(fips)
	
	sort fips_ytype year
	quietly reghdfe lvpc c.lpopi#i.ytype if inrange(year, `yl10', `y') & pop`yl10'<50000 & inlist(ytype,1,2) & samp1==1 & samp2==1, a(fips#ytype year#state_fip#ytype) cluster(fips)
	test _b[c.lpopi#1.ytype]=_b[c.lpopi#2.ytype]
	estadd sca rp = r(p), r : e`i'
	drop samp? samp?_temp
	local i = `i'+1
}

esttab e*, replace ///
		cells(b(star fmt(%9.3f)) se(par)) stats(r2 rp N, fmt(%9.3f %9.3f %9.0g)) legend starlevels(+ 0.10 * 0.05 ** 0.01) ///
		drop(_cons) substitute(\_ _) noconstant
		
esttab e* using "$overleaf/Tables/newemp_1b.tex", booktabs replace ///
		cells(b(star fmt(%9.3f)) se(par)) stats(r2 rp N, fmt(%9.3f %9.3f %9.0g)) legend starlevels(+ 0.10 * 0.05 ** 0.01) ///
		drop(_cons) substitute(\_ _) noconstant

*reghdfe lvpc c.lpopi#i.ytype c.ish_15andup#i.ytype if inrange(year, 1950, 1960) & pop1950<50000 & inlist(ytype,1), a(fips#ytype year#state_fip#ytype) cl(fips)
		
*drop samp? samp?_temp
***
