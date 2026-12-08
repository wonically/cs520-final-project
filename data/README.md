# Shared dataset and sample

All three research questions must use the same 13,000 distinct skill contents.
The authoritative content-ID manifest is [`sample_file_sha.txt`](sample_file_sha.txt).
Each non-empty line is one `file_sha`; the file is sorted and contains no header.
Do not create a separate sample for an individual RQ.

## Source and scope

- Dataset: [GitSkills sample repository](https://github.com/giuseppedestefanis/gitskills-sample)
- Dataset format used by the existing analysis: SQLite database
  (`agent_skills_sample.db`)
- Sample unit: distinct skill content identified by `file_sha`
- Shared sample size: 13,000 distinct content IDs
- Provenance: the manifest was exported from the `rq3_contents.parquet` output
  produced by the existing RQ3 preparation pipeline on the sample SQLite DB.
- This is a sample dataset analysis, not an estimate from the full GitSkills
  dataset.

The original SQLite database is approximately 277 MB and is intentionally not
stored in this Git repository. Obtain the sample database from the source
repository or from the team's agreed shared storage. Record the exact source
revision/download URL and SHA-256 checksum of the database used in the final
report so results can be reproduced against the same snapshot.

## Required data shape and filtering

The source must contain both:

1. Skill-level content rows keyed by `file_sha`.
2. Occurrence-level rows linking a `file_sha` to every repository where that
   content appears, including the repository language metadata used by RQ2.

Filter occurrence-level records by the manifest IDs, not by sampling 13,000
occurrence rows. Keep **all occurrences** for every listed ID. This is required
for RQ1's repository-count distribution and RQ2's cross-language analysis.
RQ3 may use one representative content row for content/repository predictors,
but its reused label must be calculated from all retained occurrences.

If a manifest ID is missing from a teammate's source database, or an ID maps
to different content, stop and resolve the source/version mismatch before
analyzing; do not silently drop it.

## Verify the manifest

From the repository root, run:

```bash
python3 -c 'from pathlib import Path; ids=Path("data/sample_file_sha.txt").read_text().splitlines(); assert len(ids)==13000 and len(set(ids))==13000 and all(ids); print(f"OK: {len(ids)} unique skill IDs")'
shasum -a 256 data/sample_file_sha.txt
```

The manifest checksum is printed by the second command; use that value when
confirming copies shared outside GitHub. Each analysis should also record:

- number of manifest IDs found in its source (`must be 13,000`);
- number of retained occurrence rows;
- number of distinct repositories represented;
- database SHA-256 and source revision/download date.

Do not commit the database, archives, or generated analysis data to this
directory. Share the large source file through an approved team storage
location, and keep only the small manifest and reproducibility instructions in
Git.
