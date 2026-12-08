#!/usr/bin/env bash

CSV="${1:-data/external/rice_dryad_salinity/manifest_template.csv}"

if [ ! -f "$CSV" ]; then
  echo "ERROR: Manifest file not found: $CSV"
  exit 1
fi

awk -F',' '
BEGIN {
  expected = "sample_id,source_folder_name,observation_date,experimental_day,genotype_id,treatment,replicate_id,salinity_stress_label,composite_image_path,spectral_band_directory,label_source,validation_status"
  errors = 0
  rows = 0
}

NR == 1 {
  sub(/\r$/, "")
  if ($0 != expected) {
    print "ERROR: CSV header does not match the required schema"
    errors++
  }
  next
}

{
  sub(/\r$/, "")
  if ($0 == "") next

  rows++

  if (index($0, "\"") > 0) {
    print "ERROR: Quoted CSV values are not supported at row " NR
    errors++
  }

  if (NF != 12) {
    print "ERROR: Expected 12 columns at row " NR ", found " NF
    errors++
    next
  }

  if ($1 == "") { print "ERROR: Missing sample_id at row " NR; errors++ }
  if ($2 == "") { print "ERROR: Missing source_folder_name at row " NR; errors++ }
  if ($5 == "") { print "ERROR: Missing genotype_id at row " NR; errors++ }
  if ($9 == "") { print "ERROR: Missing composite_image_path at row " NR; errors++ }
  if ($10 == "") { print "ERROR: Missing spectral_band_directory at row " NR; errors++ }
  if ($11 == "") { print "ERROR: Missing label_source at row " NR; errors++ }
  if ($12 == "") { print "ERROR: Missing validation_status at row " NR; errors++ }

  if (seen[$1]++) {
    print "ERROR: Duplicate sample_id " $1
    errors++
  }

  if ($4 !~ /^[0-9]+$/ || $4 < 1 || $4 > 18) {
    print "ERROR: experimental_day must be an integer from 1 to 18 at row " NR
    errors++
  }

  if ($6 != "control" && $6 != "salinity") {
    print "ERROR: Invalid treatment at row " NR
    errors++
  }

  if ($7 !~ /^[0-9]+$/ || $7 < 1 || $7 > 5) {
    print "ERROR: replicate_id must be an integer from 1 to 5 at row " NR
    errors++
  }

  if ($8 != "0" && $8 != "1") {
    print "ERROR: salinity_stress_label must be 0 or 1 at row " NR
    errors++
  }

  if (($6 == "control" && $8 != "0") ||
      ($6 == "salinity" && $8 != "1")) {
    print "ERROR: Treatment and salinity label do not match at row " NR
    errors++
  }
}

END {
  if (NR == 0) {
    print "ERROR: Empty CSV file"
    exit 1
  }

  if (errors > 0) {
    print "FAILED: " errors " validation error(s)"
    exit 1
  }

  print "PASS: Manifest structure and labels are valid"
  print "Rows checked: " rows
  if (rows == 0) print "Note: Empty template is valid; no observations were checked."
}'
