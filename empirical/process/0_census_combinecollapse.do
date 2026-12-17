
foreach y of numlist 1900(10)1960 {

	tempfile tmp`y'
	use "$census/usa_00048/d`y'.dta", clear

	gen byte sh_rural = (urban==1)
	gen byte sh_female = (sex==2)
	
	gen byte sh_indag = inrange(ind1950, 100, 199) if !inlist(ind1950, 0) & age>=14 & !mi(age) & occ1950!=999
	gen byte sh_indmanu = inrange(ind1950, 300, 499) if !inlist(ind1950, 0) & age>=14 & !mi(age) & occ1950!=999
	
	gen byte sh_occfarm = inlist(occ1950, 100, 123, 810, 820, 830, 840) if !inlist(occ1950, 999) & age>=14 & !mi(age)

	gen byte sh_15andup = (age>=15) if !mi(age)

	if `y'<=1930 {
		gen byte sh_lit10up = (lit==4) if lit!=0 
	}
	if `y'==1930 {
		gen byte sh_radio = (radio==2)
	}
	if `y'>=1940 {
		gen byte sh_educjhs = (educd>=26) if age>=20 & !inlist(educd,0,1,2,999) & !mi(age)
		gen byte sh_educhs = (educd>=60) if age>=20 & !inlist(educd,0,1,2,999) & !mi(age)
		gen byte sh_educoll = (educd>=100) if age>=20 & !inlist(educd,0,1,2,999) & !mi(age)
	}
	if `y'==1940 {
		gen byte sh_farm = (farm==2)
	} 
	else {
		replace farm=1 if qfarm==4 & split==1
		gen byte sh_farm = (farm==2)
	}

	gcollapse (rawsum) pop=perwt (mean) sh_* [aw=perwt], by(stateicp statefip countyicp year)
	save "`tmp`y''"
}

foreach y of numlist 1900(10)1950 {
	append using "`tmp`y''"
}

sort statefip countyicp year

compress
save "$altdta/data/empirics/input/census_fullcount/county_data.dta", replace