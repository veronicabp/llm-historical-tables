*synthetic

use "$dta/data/empirics/output/autospopall_wide_upd2.dta", clear
drop if year<1910
xtset fips year

** Basic Variable Creation
gen totvehpc = pc_yllm_total3
gen ltotvehpc = ln(totvehpc)

gen lpopi = ln(popi)

** Processing for data picture
gcollapse (mean) pc_yllm_total3ave_temp = pc_yllm_total3 [aw=popi], by(year) merge

tempfile ustot
preserve
	use "$dta/data/empirics/output/state_autos.dta", clear
	collapse (sum) totalvehs = total pop = totalpop, by(year)
	gen us_totalveh_pc = totalvehs/pop
	drop if year<1910
	drop if year>1961
	keep year us_totalveh_pc
	save "`ustot'"
restore

append using "`ustot'"
bys year: egen pc_yllm_total3ave = mean(pc_yllm_total3ave_temp)
replace pc_yllm_total3ave = . if mi(us_totalveh_pc)
drop pc_yllm_total3ave_temp

xtset fips year

*************
** FIGURE 1 **
twoway (scatter pc_yllm_total3 year, jitter(1) msiz(tiny) mc(stc1%20)) || ///
		(line us_totalveh_pc year, lc(stc2)) || ///
		(line pc_yllm_total3ave year, lc(gs5) lp(dash)), ///
		xtitle("") ytitle("Registered Vehicles Per Capita") xlabel(, nogrid) ylabel(, nogrid) ///
		yline(0, lc(gs1) lp(solid) lw(thin)) ///
		legend(pos(6) row(1) order(1 "Counties" 3 "Pop.-Weighted Ave. of Counties" 2 "US (FHWA MV-201)"))

export_pdfpng "$overleaf/Figures/vehpcounty", replace
