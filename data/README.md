# Shared full dataset

All three research questions use the same full GitSkills snapshot. Do not use
the former 13,000-content sample or independently sample content IDs for final
analyses.

## Source and scope

- Dataset: [GitSkills on Hugging Face](https://huggingface.co/datasets/mvaccargiu/gitskills)
- Snapshot: July 2026; downloaded December 9, 2026
- Format: Parquet
- Artifact data: 31 shards under `data-full/artifacts/`
- Repository metadata: one shard under `data-full/repos/`
- Expected scope: 3,797,117 file-occurrence rows, 1,877,981 distinct non-null
  `file_sha` contents, and 282,200 repositories
- No content-ID sampling or population filter was applied for RQ1's full-data
  analysis.

The full Parquet dataset is large and is not committed to this Git repository.
Each teammate must obtain the same July 2026 snapshot and place the files in the
paths above, or use an agreed shared storage location. Record the source
revision/download URL and checksums for the downloaded shards in the final
report or a generated data manifest.

## Shared analysis rules

Use `file_sha` as the distinct-content identifier and retain all occurrence
rows when computing repositories per content or language overlap. Count
multiple paths to the same content within a repository as one repository
presence for reuse. Define reused as appearing in at least two distinct
repositories unless an RQ explicitly reports another threshold. RQ3 should use
one representative row for skill attributes, while deriving the label from all
occurrences.

RQ1's README documents source validation and expected row counts. Each RQ must
record the actual input shards, filters, rows/contents/repositories included,
and missing metadata handling. Do not mix the former sample results with
full-dataset results.

The former `sample_file_sha.txt` records the old exploratory RQ3 sample only;
it is not the shared dataset selection and must not be used for final results.
