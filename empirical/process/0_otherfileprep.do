******************
** Populations and Vehicles in 2000, NHGIS

import delim using "$dta/data/empirics/input/nhgis0091_csv/nhgis0091_ds146_2000_county.csv", clear
keep year statea state countya county fl5001 
gen fips = statea*1000 + countya
rename fl5001 pop
tempfile pop
save "`pop'"

import delim using "$dta/data/empirics/input/nhgis0091_csv/nhgis0091_ds151_2000_county.csv", clear
keep year statea state countya county gaz001
gen fips = statea*1000 + countya
rename gaz001 veh_sf3
tempfile vsf3
save "`vsf3'"

import delim using "$dta/data/empirics/input/nhgis0091_csv/nhgis0091_ds153_2000_county.csv", clear
keep year statea state countya county hpa001
gen fips = statea*1000 + countya
rename hpa001 veh_sf4
tempfile vsf4
save "`vsf4'"

use "`pop'"
merge 1:1 fips using "`vsf3'"
drop _merge
merge 1:1 fips using "`vsf4'"
drop _merge

drop veh_sf4
rename veh_sf3 veh

gen vehpc = veh/pop

hist vehpc

gen lpop = ln(pop)

scatter vehpc lpop if !inlist(state, "Alaska", "Hawaii")

preserve
	keep if inlist(fips, 36005, 36047, 36061, 36081, 36085)
	replace fips=36999
	
	collapse (sum) pop veh, by(year statea state)
	gen county = "New York City"
	gen vehpc = veh/pop
	gen lpop = ln(pop)
	tempfile nyc
	save "`nyc'"
restore

drop if inlist(fips, 36005, 36047, 36061, 36081, 36085)
append using "`nyc'"

save "$dta/data/empirics/tmp/popsvehs2000", replace

******************
** Pop Age 15&up

tempfile d1910 d1920 d1930 d1940 d1950 d1960 dpopage15

*1910
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ds37_1910_county.csv", clear

gen pop10up = a37001
gen pop15up = a37001 - a4g002
drop a37* a4g*
save "`d1910'"

*1920
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ds43_1920_county.csv", clear

gen pop10up = a7s001
gen pop15up = round(a7s001 - (4/7)*a7m002 - (1/2)*a7m003)
drop a7*
save "`d1920'"

*1930
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ds52_1930_county.csv", clear

egen pop15up = rowtotal(bc2004 bc2005 bc2006 bc2007 bc2008 bc2009 bc2010 bc2011 bc2012 bc2013 ///
						bc2017 bc2018 bc2019 bc2020 bc2021 bc2022 bc2023 bc2024 bc2025 bc2026)
gen pop10up = pop15up + bc2003 + bc2016

drop bc2*
save "`d1930'"

*1940
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ds77_1940_county.csv", clear

egen pop15up_t = rowtotal(bvx*)
gen pop15up = pop15up_t - (bvx001 + bvx002 + bvx003 + bvx017 + bvx018 + bvx019)
drop bvx* pop15up_t
save "`d1940'"

*1950
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ds83_1950_county.csv", clear

egen pop15up_t = rowtotal(b16*)
gen pop15up = pop15up_t - (b16001 + b16002 + b16003 + b16018 + b16019 + b16020)
drop b16* pop15up_t
save "`d1950'"

*1960
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ds89_1960_county.csv", clear

egen pop15up_t = rowtotal(b5c*)
gen pop15up = pop15up_t - (b5c001 + b5c002 + b5c003)
drop b5c* pop15up_t
save "`d1960'"

* 1970-2010
import delim using "$dta/data/empirics/input/nhgis0095_csv/nhgis0095_ts_nominal_county.csv", clear

foreach y of numlist 1970 1980 1990 2000 2010 {
	egen pop15up_`y'_t = rowtotal(b57??`y')
	gen pop15up_`y' = pop15up_`y'_t - (b57aa`y' + b57ab`y' + b57ac`y')
}
drop b57* pop15up_????_t
drop if gisjoin=="G5500010" & mi(pop15up_1970)

reshape long pop15up_, i(gisjoin state statefp statenh county countyfp countynh) j(year)
rename *_ *

* build
foreach y of numlist 1910 1920 1930 1940 1950 1960 {
	append using "`d`y''"
}

sort gisjoin year

save "`dpopage15'"

*gen fips = statefp*1000+countyfp

******************
** Urban Rural

tempfile d1900 d1910 d1920 d1930a d1930 d1940 dpopurb

*1930 farm
import delim using "$dta/data/empirics/input/nhgis0097_csv/nhgis0097_ds55_1930_county.csv", clear

gen farmshare_1930 = bfs001 / (bfs001 + bfs002)
drop bfs*
save "`d1930a'"

*1930
import delim using "$dta/data/empirics/input/nhgis0096_csv/nhgis0096_ds54_1930_county.csv", clear

gen urbanshare_1930 = bd1003 / (bd1003 + bd1004)
drop bd1* bdx*

merge 1:1 gisjoin using "`d1930a'"
drop _merge
save "`d1930'"

*1940
import delim using "$dta/data/empirics/input/nhgis0096_csv/nhgis0096_ds78_1940_county.csv", clear

gen urbansharep_1940 = bxq001/1000
gen urbansharep_1930 = bxq002/1000
drop bxq* bw1*
merge 1:1 gisjoin using "`d1930'"
drop year _merge

reshape long urbanshare_ urbansharep_ farmshare_, i(gisjoin state statea county countya areaname stateicp countyicp) j(year)
rename *_ *
save "`d1940'"

*1900
import delim using "$dta/data/empirics/input/nhgis0096_csv/nhgis0096_ds31_1900_county.csv", clear

gen urbanshare = ayt001 / (ayt001 + ayt002)
drop ayt*
save "`d1900'"

*1910
import delim using "$dta/data/empirics/input/nhgis0096_csv/nhgis0096_ds37_1910_county.csv", clear

gen urbanshare = a4v001 / (a4v001 + a4v003)
drop a4v* a43*
save "`d1910'"

*1920
import delim using "$dta/data/empirics/input/nhgis0096_csv/nhgis0096_ds43_1920_county.csv", clear

gen urbanshare = a7t001 / (a7t001 + a7t002)
drop a7t*
save "`d1920'"

*1950
import delim using "$dta/data/empirics/input/nhgis0096_csv/nhgis0096_ds84_1950_county.csv", clear

rename b2j001 urbanpop
drop b2*
 
foreach y of numlist 1900 1910 1920 1940 {
	append using "`d`y''"
}

sort gisjoin year

replace urbanshare = urbansharep if inlist(year, 1930, 1940)
drop urbansharep

save "`dpopurb'"

******************
** Farms, literacy, and related

tempfile df1900 df1910a df1910 df1920 df1930a df1930 df1940a df1940 dfarms

*1900, farms, nfams, and literacy
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds31_1900_county.csv", clear

gen ill10pwhi = ays001+ays002+ays003
gen ill10p = ill10pwhi+ays004
gen nfam = ayw001
gen manuemp = ay7001
gen nfarms = azp001
drop ays* ayw* ay7* azp*
save "`df1900'"

*1910, farms
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds36_1910_county.csv", clear

gen nfarms = a1h001
drop a1h* a3t*
save "`df1910a'"

*1910, nfams, and literacy
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds37_1910_county.csv", clear

gen ill10pwhi = a4a001+a4a002
gen ill10p = ill10pwhi+a4a003
gen nfam = a4o001
drop a4a* a4o*

merge 1:1 gisjoin using "`df1910a'"
drop if _merge==2
drop _merge

save "`df1910'"

*1920 farms, nfams, and literacy
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds43_1920_county.csv", clear

gen ill10pwhi = a7w001+a7w002
gen ill10p = ill10pwhi+a7w003
gen nfam = a73001
gen manuemp = a77001
gen nfarms = a8g001
drop a7w* a73* a77* a8g*

save "`df1920'"

*1930, nfams
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds55_1930_county.csv", clear

gen nfam = bf5001
drop bf5*
save "`df1930a'"

*1930, farms, and literacy
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds54_1930_county.csv", clear

gen ill10pwhi = bdy001+bdy002
gen ill10p = ill10pwhi+bdy003
gen manuemp = bd9001
gen nfarms = bex001
drop bdy* bd9* bex*

merge 1:1 gisjoin using "`df1930a'"
drop _merge

save "`df1930'"

*1940 gender dist
import delim using "$dta/data/empirics/input/nhgis0099_csv/nhgis0099_ds77_1940_county.csv", clear

egen nmale = rowtotal(bvx006-bvx016)
egen nfemale = rowtotal(bvx022-bvx032)
gen femweight = nfemale / (nmale+nfemale)

drop bvx*
save "`df1940a'"

*1940 farms, nfams, and educ
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds78_1940_county.csv", clear

gen educ_male = byt001
gen educ_female = byt002 
replace educ_male=. if inrange(educ_male, 99, 100)
replace educ_female=. if inrange(educ_female, 99, 100)
gen manuemp = bw0001
gen nfarms = by1001
drop byt* bw0* by1*

merge 1:1 gisjoin using "`df1940a'"
drop _merge

save "`df1940'"

*1950 farms, nfams, and educ
import delim using "$dta/data/empirics/input/nhgis0098_csv/nhgis0098_ds84_1950_county.csv", clear

gen educ = b24001
gen nhh = b2k001
gen nfarms = b3h001
drop b24* b2k* b3h*

foreach y of numlist 1900 1910 1920 1930 1940 {
	append using "`df`y''"
}

sort gisjoin year

gen educ1940 = (1-femweight)*educ_male + femweight*educ_female
rename educ educ1950

gen educ = .
replace educ = 10.5 if educ1950=="10 to 10.9 years"
replace educ = 11.5 if educ1950=="11 to 11.9 years"
replace educ = 12.5 if educ1950=="12 to 12.9 years"
replace educ = 4.5 if educ1950=="4.9 years or less"
replace educ = 5.5 if educ1950=="5 to 5.9 years"
replace educ = 6.5 if educ1950=="6 to 6.9 years"
replace educ = 7.5 if educ1950=="7 to 7.9 years"
replace educ = 8.5 if educ1950=="8 to 8.9 years"
replace educ = 9.5 if educ1950=="9 to 9.9 years"
replace educ = educ1940 if year==1940
replace educ =. if educ==0

drop femweight nmale nfemale educ_male educ_female educ1940 educ1950

save "`dfarms'"

******************
** Time series populations from NHGIS + bringing in others

import delim using "$dta/data/empirics/input/nhgis0091_csv/nhgis0091_ts_nominal_county.csv", clear
keep gisjoin year statefp statenh state countyfp countynh county name a00aa

merge 1:1 gisjoin year using "`dpopage15'", gen(_merge15)
merge 1:1 gisjoin year using "`dpopurb'", gen(_mergerur)
merge 1:1 gisjoin year using "`dfarms'", gen(_mergefarms)
drop if _merge15==2 | _mergerur==2 | _mergefarms==2
drop _merge15 _mergerur _mergefarms

rename a00aa pop_nhgis

drop if statefp==72 // PR
drop if mi(statefp) | mi(countyfp) // territories and a few VA indy cities, reservations

gen fips = statefp*1000 + countyfp

replace urbanshare = urbanpop/pop_nhgis if year==1950
gen shpop15up = pop15up/pop_nhgis
gen shlit = (pop10up - ill10p) / pop10up

drop urbanpop pop15up pop10up ill10p ill10pwhi

* prep for merge by assigning icp codes
bys gisjoin: egen stateicp_temp = mean(stateicp)
bys gisjoin: egen countyicp_temp = mean(countyicp)
drop stateicp countyicp
rename *_temp *

* merge in fullcount census

preserve
	use "$dta/data/empirics/input/census_fullcount/county_data.dta", clear
	recast long pop, force
	format pop %10.0f
	drop if countyicp==0 & year==1960
	gen cofip_temp = countyicp/10
	
	gen fips = statefip*1000 + cofip_temp if mod(countyicp,10)==0
	
	*adjustments
	replace fips = fips+2 if inrange(fips,24007,24045)
	replace fips = 32027 if countyicp==0250 & statefip==32
	replace fips = 32025 if countyicp==0510 & statefip==32
	replace fips = 41061 if countyicp==0605 & statefip==41
	
	drop if statefip==46 & inlist(countyicp, 1055, 1115, 1175)
	
	*combos
	replace fips = 47065 if countyicp==875 & statefip==47
	replace fips = 51700 if countyicp==1875 & statefip==51

	*drops 
	drop if countyicp==0205 & statefip==2
	drop if countyicp==0455 & statefip==56
	
	drop cofip_temp
	collapse (rawsum) pop (mean) sh_* [aw=pop], by(stateicp statefip year fips)
	
	tempfile fullcount
	save "`fullcount'"
restore 

merge 1:1 fips year using "`fullcount'"
sort stateicp countyicp year
drop _merge

*
replace pop = pop_nhgis if mi(pop)
replace sh_15andup = shpop15up if mi(sh_15andup)

drop name statea countya areaname stateicp countyicp
drop pop_nhgis urbanshare farmshare nhh nfarms nfam manuemp educ shpop15up shlit sh_female

* nyc
preserve
	keep if inlist(fips, 36005, 36047, 36061, 36081, 36085)
	replace fips=36999
	
	collapse (rawsum) pop (mean) sh_* [aw=pop] , by(fips year statefp statenh state)
	gen county = "New York City"
	gen countyfp = 999
	tempfile nycp
	save "`nycp'"
restore

drop if inlist(fips, 36005, 36047, 36061, 36081, 36085)
append using "`nycp'"

sort fips year

xtset fips year
tsfill

bysort fips: carryforward state statefp statenh countyfp countynh county statefip gisjoin, replace

by fips: ipolate pop year, gen(popi)
replace popi = round(popi)

foreach v of varlist sh_* {
	by fips: ipolate `v' year, gen(i`v')
}


compress

drop if year>=2001

save "$dta/data/empirics/tmp/countypops_nhgis.dta", replace
