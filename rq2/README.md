# RQ2 — How often does reuse cross programming languages?

**Question:** How frequently are identical skills reused across repositories with different programming languages?

**Status:** Completed on the full July 2026 GitSkills snapshot.

**Answer:** Of 306,088 distinct contents appearing in at least two repositories, 154,948 (50.62%) appear in repositories with different known primary languages. Among definitively classified contents, 63.60% cross languages. Cross-language co-presence is common, but less frequent than under a randomized repository-language baseline (72.96%; two-sided Monte Carlo p = 0.0002). The precise share is sensitive to repository composition and missing metadata.

## Dataset and method

Source: [GitSkills](https://huggingface.co/datasets/mvaccargiu/gitskills), July 2026 snapshot, downloaded December 9, 2026; immutable revision `ebab17454a7c236f8f26b183567f1a126f42e3f8`. See [shared data instructions](../data/README.md). Inputs are all 31 artifact Parquet shards and one repository shard. The SHA-256 and byte size of each input are recorded in [source_shards.csv](out/source_shards.csv). No content sampling or population filter is applied to the primary analysis. Sibling files are unnecessary for this question.

We identify byte-identical file contents using `file_sha`, join artifact `repo_full_name` to repository `full_name`, and deduplicate content–repository presences so multiple paths do not inflate reuse. A reused content has at least two distinct repositories. The unit is one distinct reused content, not a repository pair or file occurrence. Language is the repository primary language; blank/whitespace-only labels and NULL are unknown. We classify each reused content as:

- Cross-language: at least two distinct known languages, regardless of additional missing labels.
- Same-language: exactly one known language and no missing labels.
- Uncertain: all other cases (insufficient known labels to establish cross- or same-language reuse).

All three categories partition the reused population. The confirmed cross-language rate uses all reused contents as denominator; the classified-only rate excludes uncertain contents. The missing-data bounds assign none or all of the uncertain contents to cross-language reuse, respectively; they are not confidence intervals.

DuckDB projects only necessary Parquet columns and performs joins, deduplication and aggregation. A second SQL classification using minimum/maximum known labels agrees with the primary classification; an array-based cross-language count also agrees before randomization.

## Data validation

| Measure | Count |
|---|---:|
| File occurrences | 3,797,117 |
| Distinct contents | 1,877,981 |
| Repositories | 282,200 |
| Distinct content–repository links | 3,127,142 |
| Singletons | 1,571,893 |
| Reused contents | 306,088 |
| Missing-language repositories | 30,116 |
| Reused content–repository links | 1,555,249 |
| Reused links missing language | 105,024 |
| Reused contents with any missing language | 90,632 |

Population counts match RQ1. No missing identifier keys, duplicate file locations, duplicate repository metadata keys, unmatched repositories, invalid representative groups or independent SQL classification discrepancies were reported. See [summary.json](out/summary.json).

## Results

| Classification | Count | Share of 306,088 reused contents |
|---|---:|---:|
| Cross-language | 154,948 | 50.62% |
| Same-language | 88,697 | 28.98% |
| Uncertain | 62,443 | 20.40% |

Missing-data bounds: 50.62–71.02%. Classified-only rate: 154,948 / 243,645 = 63.60%. Complete-metadata subset: 126,759 / 215,456 = 58.83%. These denominators answer different questions.

![Classification](out/classification.png)

**Figure 1.** Shares of the 306,088 reused contents in the full July 2026 snapshot. Uncertain cases are retained in the denominator.

### Language overlap and reach

Language pairs count each distinct reused content once per unordered pair of known languages; pairs overlap, so their counts must not be summed as mutually exclusive categories. Jaccard similarity divides shared contents by the union of reused contents present in either language.

| Pair | Shared contents |
|---|---:|
| HTML / Python | 49,820 |
| Python / TypeScript | 47,623 |
| HTML / TypeScript | 29,569 |
| JavaScript / Python | 28,908 |
| JavaScript / TypeScript | 24,456 |

![Language pairs](out/language_pairs.png)

**Figure 2.** Largest observed language-pair overlaps among the 306,088 reused contents. Counts are not mutually exclusive.

| Repository reach | Reused contents | Confirmed cross-language |
|---|---:|---:|
| 2 | 172,624 | 34.06% |
| 3–4 | 71,516 | 60.60% |
| 5–9 | 36,015 | 78.67% |
| 10+ | 25,933 | 94.40% |

Greater reach provides more opportunities to encounter different languages; this association does not establish causation. See [language_pairs.csv](out/language_pairs.csv), [reach.csv](out/reach.csv) and [pair_sensitivity.csv](out_extended/pair_sensitivity.csv).

### Repository-label randomization (exploratory)

We permute known primary language labels among repositories participating in reused contents, preserving the content–repository graph, missing-label positions, and frequencies of known labels within that participating repository set (90,078 known-language repositories for the baseline). The test statistic is the confirmed cross-language proportion among all reused contents. Seed 520; 9,999 baseline permutations. Two-sided Monte Carlo p is twice the smaller inclusive tail probability with a plus-one correction, capped at one.

Observed 50.62%; randomized mean 72.96%; difference −22.34 percentage points; central 95% null simulation range 68.66–76.26%; p = 0.0002. This is the minimum attainable two-sided value for 9,999 draws under this calculation, not an exact population p-value. The null model is an exploratory exchangeability benchmark, not a causal model; it does not control for repository type, owner, or ecosystem structure.

![Randomization distribution](out_extended/randomization_distribution.png)

**Figure 3.** Distribution of 9,999 randomized confirmed cross-language rates for 306,088 reused contents, with observed rate and null mean.

### Repository concentration

Rank repositories by number of distinct contents in the original population (ties by repository name). Remove the specified repositories, reconstruct reuse eligibility, and classify again. Degree cutoffs refer to original distinct-content counts, not repository byte size. Denominators change with each configuration.

| Configuration | Reused | Cross count | Cross share | Null mean | Monte Carlo p |
|---|---:|---:|---:|---:|---:|
| Baseline | 306,088 | 154,948 | 50.62% | 72.96% | 0.0002 |
| Remove top 1 | 278,716 | 128,390 | 46.06% | 71.48% | 0.002 |
| Remove top 5 | 223,994 | 116,569 | 52.04% | 82.54% | 0.002 |
| Remove top 10 | 218,341 | 110,614 | 50.66% | 82.27% | 0.002 |
| Remove top 20 | 205,555 | 108,037 | 52.56% | 83.17% | 0.002 |
| Exclude degree >=10 | 31,691 | 15,376 | 48.52% | — | — |
| Exclude degree >=50 | 86,501 | 46,024 | 53.21% | — | — |

The four removal null tests use 999 draws each (seed 520), reconstructing the participating repository set. These are exploratory related sensitivity tests, not independent replications. Cross-language reuse remains common; a strict majority is not robust to repository inclusion. The observed rate remains below the null expectation in each tested removal configuration. See [repository_sensitivity.csv](out/repository_sensitivity.csv), [top_repositories.csv](out/top_repositories.csv) and [removal_randomization.csv](out_extended/removal_randomization.csv).

![Repository concentration](out/repository_sensitivity.png)

**Figure 4.** Confirmed cross-language share after removing the largest repositories; each bar uses the corresponding reclassified reused population in the table above.

### Population sensitivity

| Population | Reused | Cross | Cross share |
|---|---:|---:|---:|
| Multiple known owners (retain all links for qualifying contents) | 230,355 | 138,510 | 60.13% |
| Exact `SKILL.md` on any occurrence and valid representative front matter (retain all links) | 258,809 | 145,352 | 56.16% |
| Known non-fork links (`is_fork = 0`) | 305,747 | 154,948 | 50.68% |
| Complete language metadata | 215,456 | 126,759 | 58.83% |

137,817 reused contents have evidence of a pair of repositories with both distinct known owners and distinct known languages. Owner labels are not proof of independent authorship.

The raw occurrence-level filter requiring `filename = 'SKILL.md' AND frontmatter_valid = 1` yields 423/1,589 (26.62%). It is retained in [population_sensitivity.csv](out_extended/population_sensitivity.csv) as a diagnostic, not a comparable estimate: front-matter availability is strongly tied to representative status. All 1,877,981 representative rows have this metadata, versus only 2,348 of 1,919,136 non-representative rows (0.122%). Filtering on this field per occurrence therefore discards almost all non-representative copies. The content-level filter avoids this artifact but does not require every occurrence to have the canonical filename.

## Validation and limitations

The original 13,000-hash SQLite pilot was reproduced using Parquet and DuckDB with the same manifest (SHA-256 `2841631bd2206eb0fc4cf37a3c2be7b30ea2571b1fa791269f4b1ba50302e5ce`). Both runs agree on 29,786 occurrences, 11,841 repositories, 23,413 links, 2,854 reused contents, and cross/same/uncertain counts 1,681/520/653; repository-removal and complete-metadata results also agree. The pilot is implementation validation only, not the final study population. See [pilot summary](out_pilot_validation/summary.json).

Exact hashes measure identical files, not semantic similarity, entire skill bundles, actual execution or intentional transfer. Repository primary language is a proxy, not the language of the skill itself. Missing metadata, repository concentration, owner/fork relationships, noncanonical skill locations, and GitHub indexing/snapshot coverage limit generalization. The null assumes exchangeability of known labels and does not identify causal effects. No qualitative/manual audit is claimed.

## Reproduction

From repository root, acquire the Parquet inputs following the shared data README, using the revision above; write that revision to `data-full/revision.txt`. Compare shard hashes against `out/source_shards.csv`. The source data is not committed.

Observed environment: Windows, Python 3.12.10, AMD Ryzen 7 9800X3D, 16 GB installed RAM. Baseline command used 8 GB DuckDB memory limit and 64 DuckDB threads; extended run used 6 GB and 16 threads. These are recorded run settings, not recommended minimum hardware. Baseline wall-clock measured with PowerShell `Measure-Command`: 127.06 s; extended script elapsed time: 46.29 s. Timing is hardware/cache dependent; peak RAM was not measured.

Create a virtual environment and install [requirements.txt](requirements.txt). Windows PowerShell commands (on Linux/macOS substitute `.venv/bin/python` and use `python3 -m venv .venv`):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r rq2/requirements.txt
.\.venv\Scripts\python.exe rq2/rq2_full_analysis.py --self-test
.\.venv\Scripts\python.exe rq2/rq2_full_extended.py --self-test
.\.venv\Scripts\python.exe rq2/rq2_full_analysis.py --data data-full --out rq2/repro_primary --memory 8GB --threads 64 --permutations 9999 --seed 520
.\.venv\Scripts\python.exe rq2/rq2_full_extended.py --data data-full --baseline rq2/repro_primary --out rq2/repro_extended --memory 6GB --threads 16 --permutations 999 --seed 520
.\.venv\Scripts\python.exe rq2/rq2_full_analysis.py --data data-full --out rq2/repro_pilot --pilot-manifest data/sample_file_sha.txt --memory 6GB --threads 16 --permutations 0
```

Use fresh output directories; scripts refuse to overwrite nonempty directories. `repro_primary` regenerates `out/`, `repro_extended` regenerates `out_extended/`, and `repro_pilot/summary.json` regenerates the pilot validation evidence (with potentially differing environment details). The pilot manifest is only for the last command. Machine-specific elapsed times and rendered image bytes may differ. The primary script saves descriptive results before randomization; require a completed summary and the expected draw count before treating a run as final.

To reproduce the front-matter diagnostic, run the following SQL in DuckDB from the repository root:

```sql
SELECT dedup_primary, count(*) AS total_rows,
       count(frontmatter_valid) AS nonnull_frontmatter,
       count(*) FILTER (WHERE frontmatter_valid = 1) AS valid_frontmatter,
       count(*) FILTER (WHERE frontmatter_valid = 0) AS zero_frontmatter,
       count(*) FILTER (WHERE frontmatter_valid IS NULL) AS missing_frontmatter
FROM read_parquet('data-full/artifacts/*.parquet')
GROUP BY dedup_primary ORDER BY dedup_primary;
```

## Output inventory

- `out/`: `summary.json`, `classification.csv/png`, `complete_metadata.csv`, `language_pairs.csv/png`, `reach.csv`, `repository_sensitivity.csv/png`, `top_repositories.csv`, `randomization.csv`, `randomization_draws.csv`, `source_shards.csv`.
- `out_extended/`: `extended_summary.json`, `population_sensitivity.csv`, `pair_sensitivity.csv`, `removal_randomization.csv`, `removal_randomization_draws.csv`, `randomization_distribution.png`.
- `out_pilot_validation/summary.json`: validation only.

Data citation: see the shared project README and the [GitSkills dataset card](https://huggingface.co/datasets/mvaccargiu/gitskills).
