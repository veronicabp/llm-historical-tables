use "$dta/data/empirics/input/mv201/data_clean.dta", clear

keep year state_fips totalpop automobiles state buses trucks total motorcycles

order year state state_fips totalpop automobiles buses trucks total motorcycles, first

rename state_fips state_fip
rename state state_name
replace state_name = proper(state_name)

xtset state_fip year

gen totpc = total/totalpop

save "$dta/data/empirics/output/state_autos.dta", replace
