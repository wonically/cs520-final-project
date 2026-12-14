# Skill Reuse in GitSkills — Replication Package

Code, result tables, and figures for a study of how agent skills are reused
across GitHub repositories. This repository is the replication package for the
CS 520 final project; the written report and slide deck are submitted separately
on Canvas.

**Team:** Olive Do (RQ1) · Duc Anh Vu (RQ2) · Wony Nguyen (RQ3)

## What the study found

We analyzed the full July 2026 GitSkills snapshot: 3,797,117 file occurrences
collapsing to 1,877,981 distinct byte-identical skill contents across 282,200
repositories.

| Question | Answer |
|---|---|
| **RQ1.** Is reuse broadly distributed or concentrated? | Concentrated. 83.70% of contents appear in one repository; the top 5% of reused contents account for 48.19% of reuse appearances (Gini 0.650). |
| **RQ2.** How often do identical skills cross programming languages? | 50.62% of reused contents appear in repositories with two or more known primary languages, below a randomized-label baseline of 72.96% (*p* = 0.0002). |
| **RQ3.** Which attributes predict reuse? | None of the four named attributes strongly. Host-repository skill count, included as a control, has a permutation importance of 0.267 in AUC; the four attributes contribute 0.037–0.056 and their ranking is unstable. |

A one-page interpretation and the full threats-to-validity discussion are in the
submitted report.

## Dataset

- **Source:** [GitSkills on Hugging Face](https://huggingface.co/datasets/mvaccargiu/gitskills)
- **Snapshot:** July 2026, downloaded 9 December 2026
- **Revision:** `ebab17454a7c236f8f26b183567f1a126f42e3f8`
- **Format:** Parquet — 31 artifact shards and 1 repository-metadata shard
- **Scope:** 3,797,117 rows, 1,877,981 distinct `file_sha`, 282,200 repositories
- **Sampling:** none; all shards are read for every analysis

The data is about 6.5 GB and is not committed. Download the revision above and
place it in this layout:

```text
data-full/
├── artifacts/part-00000.parquet … part-00030.parquet
└── repos/part-00000.parquet
```

For example:

```python
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="mvaccargiu/gitskills",
    repo_type="dataset",
    revision="ebab17454a7c236f8f26b183567f1a126f42e3f8",
    local_dir="data-full",
    allow_patterns=["artifacts/*", "repos/*"],
)
```

Adjust `allow_patterns` if the dataset card names its top-level directories
differently, then record the revision so RQ2 can stamp it into its summary:

```bash
printf '%s\n' ebab17454a7c236f8f26b183567f1a126f42e3f8 > data-full/revision.txt
```

The RQ1, RQ2, and RQ3 preparation scripts validate the 31+1 shard layout before
doing any work, so a partial download fails immediately rather than silently
producing wrong numbers.

### Verifying the download

`rq2/out/source_shards.csv` records the SHA-256 and byte size of every input
shard from the recorded run. Compare with:

```bash
shasum -a 256 data-full/artifacts/*.parquet data-full/repos/*.parquet
```

## Environment

Python 3.12. RQ1 and RQ2/RQ3 pin different DuckDB versions, so use one
environment per question instead of a single shared one.

```bash
python3 -m venv rq1/.venv && rq1/.venv/bin/python -m pip install -r rq1/requirements.txt
python3 -m venv rq2/.venv && rq2/.venv/bin/python -m pip install -r rq2/requirements.txt
python3 -m venv rq3/.venv && rq3/.venv/bin/python -m pip install -r rq3/requirements.txt
```

On Windows use `rq1\.venv\Scripts\python.exe` and the equivalent paths for RQ2
and RQ3. All commands below are run from the repository root.

## Reproducing the results

### RQ1 — reuse distribution and concentration

```bash
rq1/.venv/bin/python rq1/src/rq1_analysis.py
```

Reads all 32 Parquet files, validates identifiers and representative rows, and
rewrites `rq1/out/`. Timing is dominated by the full scan of the dataset.

| Output | Contents |
|---|---|
| `rq1/out/summary.json` | validation counts and headline statistics |
| `rq1/out/reuse_thresholds.csv` | counts and shares at 2, 5, 10, 25, 50, 100, 250, 500 repositories |
| `rq1/out/concentration.csv` | top 0.1%, 1%, 5%, 10%, 20% shares and Gini |
| `rq1/out/reuse_frequency.csv` | complete repository-count distribution |
| `rq1/out/top_reused_skills.csv` | 20 most widely present contents |
| `rq1/out/fig_reuse_frequency.png` | log–log frequency plot |
| `rq1/out/fig_reuse_concentration.png` | cumulative concentration curve |

A correct run reports 1,877,981 distinct contents, 1,571,893 singletons,
306,088 reused contents, 1,249,161 reuse appearances, and a maximum of 951
repositories.

### RQ2 — cross-language reuse

Both scripts refuse to write into a non-empty output directory, so point them at
fresh directories and compare against the committed `rq2/out/` and
`rq2/out_extended/`.

```bash
# optional implementation self-checks (no data needed)
rq2/.venv/bin/python rq2/rq2_full_analysis.py --self-test
rq2/.venv/bin/python rq2/rq2_full_extended.py --self-test

# baseline classification, reach, removal sensitivity, 9,999-permutation null
rq2/.venv/bin/python rq2/rq2_full_analysis.py \
  --data data-full --out rq2/repro_primary \
  --memory 8GB --threads 64 --permutations 9999 --seed 520

# extended sensitivity analyses and the null distribution
rq2/.venv/bin/python rq2/rq2_full_extended.py \
  --data data-full --baseline rq2/repro_primary --out rq2/repro_extended \
  --memory 6GB --threads 16 --permutations 999 --seed 520
```

`--memory` and `--threads` were the recorded run settings (8 GB / 64 threads and
6 GB / 16 threads); lower them on smaller machines. The recorded wall-clock was
about 127 s for the baseline and 46 s for the extended run.

| Output | Contents |
|---|---|
| `rq2/out/classification.csv`, `.png` | cross-, same-, and uncertain-language counts |
| `rq2/out/reach.csv` | cross-language share by repository reach |
| `rq2/out/repository_sensitivity.csv`, `.png` | classification after removing the largest repositories |
| `rq2/out/randomization.csv`, `randomization_draws.csv` | observed vs null statistic |
| `rq2/out/complete_metadata.csv`, `language_pairs.csv` | complete-metadata subset and language-pair overlaps |
| `rq2/out/source_shards.csv` | SHA-256 and size of each input shard |
| `rq2/out_extended/population_sensitivity.csv`, `pair_sensitivity.csv` | population variants and pair-level sensitivity |
| `rq2/out_extended/removal_randomization.csv`, `randomization_distribution.png` | removal null tests and the null histogram |

Expected headline values: 154,948 cross-language (50.62%), 88,697 same-language
(28.98%), 62,443 uncertain (20.40%), null mean 72.96%, *p* = 0.0002.

The Monte Carlo *p*-value is floored at 0.0002 for 9,999 draws; it is a
resolution limit, not an exact probability.

`rq2/out_pilot_validation/summary.json` is retained evidence from a 13,000-hash
SQLite implementation that agreed with the DuckDB pipeline. The manifest used for
that check is not distributed here, so the pilot is not re-runnable from this
repository; it is documentation of implementation validation, not a result.

### RQ3 — predictors of reuse

```bash
# build the content-level table (~8 s); writes rq3/data/rq3_contents_full.parquet
rq3/.venv/bin/python rq3/src/prep_full.py

# fit models, compute permutation importance, write tables and figures (~9 min)
rq3/.venv/bin/python rq3/src/rq3_analysis.py
```

`prep_full.py` validates the 31+1 shard layout, row counts, representative-row
uniqueness, and duplicate locations before writing anything. The prepared table
is git-ignored; only code, figures, and result tables are committed.

`rq3_analysis.py --stats-only` regenerates descriptive statistics and figures
without fitting models. `--figures-only` re-renders figures from the prepared
table.

| Output | Contents |
|---|---|
| `rq3/out/rq3_results.json` | headline metrics, family rankings, sensitivity, run config |
| `rq3/out/rq3_family_importance.csv` | mean AUC drop and SD per family |
| `rq3/out/rq3_family_importance_nomega50.csv`, `_nomega10.csv` | sensitivity samples |
| `rq3/out/rq3_odds_ratios.csv` | logistic coefficients and odds ratios |
| `rq3/out/rq3_group_stats.csv` | reuse rate with counts for every reported group |
| `rq3/out/rq3_univariate.csv` | Mann–Whitney and chi-square tests |
| `rq3/out/rq3_rf_gini.csv`, `_nomega50.csv`, `_nomega10.csv` | forest Gini importance |
| `rq3/out/fig_family_importance.png` | permutation importance by family |
| `rq3/out/fig_reuse_by_*.png` | descriptive reuse rates by group |

Expected headline values: out-of-fold AUC 0.6505 (logistic) and 0.9220 (forest);
family AUC drops of 0.2672 (host-repository skill count, control), 0.1393
(repository context), 0.0556 (popularity), 0.0527 (repository language), 0.0386
(file size), 0.0372 (description), and 0.0118 (composition).

## Where each reported number comes from

| Report item | Source |
|---|---|
| Table 1 (population), Table 2 (data points) | `rq1/out/summary.json`; `rq2/out/summary.json` |
| Table 4 (reuse thresholds) | `rq1/out/reuse_thresholds.csv` |
| Table 5 (concentration) | `rq1/out/concentration.csv` |
| Table 6 (language classification) | `rq2/out/classification.csv` |
| Table 7 (reach) | `rq2/out/reach.csv` |
| Table 8 (repository removal) | `rq2/out/repository_sensitivity.csv`, `rq2/out_extended/removal_randomization.csv` |
| Table 9 (permutation importance) | `rq3/out/rq3_family_importance.csv` |
| Table 10 (sensitivity ranking) | `rq3/out/rq3_family_importance_nomega50.csv`, `_nomega10.csv`, `rq3/out/rq3_results.json` |
| Figure 1 (reuse frequency) | `rq1/out/fig_reuse_frequency.png` |
| Figure 2 (concentration) | `rq1/out/fig_reuse_concentration.png` |
| Figure 3 (family importance) | `rq3/out/fig_family_importance.png` |

Table 3 in the report lists predictor families; it is defined in
[`rq3/README.md`](rq3/README.md) and implemented in `rq3/src/prep_full.py`.

## Definitions used throughout

- **Content.** One distinct `file_sha`, i.e. one byte-identical file. Path
  duplicates inside a repository are collapsed.
- **Reuse.** A content appearing in at least two distinct repositories.
- **Reuse appearance.** One repository presence after a content's first
  repository, so a content in *n* repositories contributes *n* − 1.
- **Cross-language.** A content whose repositories carry at least two distinct
  known primary languages. *Uncertain* means the metadata cannot establish
  either cross- or same-language reuse.
- **Permutation importance.** The mean drop in out-of-fold AUC after shuffling
  every feature in a family, over 10 shuffles on 250,000 held-out rows.
- **Control.** Host-repository skill count is a feature of the hosting
  repository, not of a content's copy count, so it does not encode the label.
  It is included to benchmark the four attributes and is reported separately.

## Reproduction notes

- Randomization uses seed 520. Given the same DuckDB version, the draws and
  *p*-value reproduce exactly; floating-point and rendering differences across
  versions can change non-headline decimals and PNG bytes.
- Output directories are never overwritten in place by RQ2, by design. Delete a
  scratch directory if you want to rerun into the same path.
- RQ1 points `MPLCONFIGDIR` at a temporary directory, so a read-only home
  directory does not break plotting. RQ2 and RQ3 rely on the default matplotlib
  cache location.
- Reported timings are from the recorded machine and will differ elsewhere.

## Repository layout

```text
.
├── README.md
├── data/README.md                  shared dataset and analysis rules
├── rq1/
│   ├── README.md                   method, results, caveats
│   ├── requirements.txt
│   ├── src/rq1_analysis.py
│   └── out/                        tables and figures
├── rq2/
│   ├── README.md
│   ├── requirements.txt
│   ├── rq2_full_analysis.py
│   ├── rq2_full_extended.py
│   ├── out/                        baseline results
│   ├── out_extended/               sensitivity results
│   └── out_pilot_validation/       implementation-validation evidence
└── rq3/
    ├── README.md
    ├── requirements.txt
    ├── src/prep_full.py
    ├── src/rq3_analysis.py
    └── out/                        tables and figures
```

Each `rq*/README.md` documents that question's method, full result set,
sensitivity analyses, and limitations in more detail than this file.

## Not included

- The GitSkills snapshot (`data-full/`), because of its size.
- The generated content-level table (`rq3/data/rq3_contents_full.parquet`),
  which `rq3/src/prep_full.py` rebuilds.
- Virtual environments and Python caches.

If you cannot access this repository, contact any team member.
