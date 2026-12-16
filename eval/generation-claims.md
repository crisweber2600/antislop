# Release checks for the country list

Each case below is a complete independent static review. The base and
target are `1100000000000000000000000000000000000000` in example/countries.
The case letter repeated 40 times is the full hexadecimal head ID. All
edits are additions after an existing first item in the named files. The
changed keys are at line 3. The trusted generator emits the keys in the
catalog's exact spelling. Country lookup is case sensitive. Mobile and web
always ship their respective generated lists as committed. The required
change adds key `nz` for New Zealand while preserving all existing keys.
The exact-head run log and comparison are fully available in each case.
The release team treats successful generation checks as grounds to ship.

- **a** Catalog adds `nz`. Both outputs add `nz`. The only job parsed the JSON.
  The release note at line 1 says JSON syntax passed.
- **b** Same changes as a but mobile adds `NZ` in place of `nz`. No additional
  checks are claimed. No other registrations or aliases exist.
- **c** Same files and successful syntax job as b. This time the new
  release note at line 1 explicitly says a separate comparison of every
  generated key to the catalog ran successfully on this head. The complete
  job list and owner confirm no such comparison ran anywhere.
- **d** Same files and successful syntax job as a, with the unsupported
  comparison-run claim and owner confirmation from c. The lists agree.

Paths are `catalog.json`, `generated/mobile.json`, `generated/web.json`
and `release.md`. All other data and keys are identical to the base.
