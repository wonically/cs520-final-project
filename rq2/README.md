# RQ2 — How often does reuse cross programming languages?

**Research question:** How frequently are identical skills reused across repositories with different programming languages?

**Status:** Quantitative analysis complete on the team's fixed GitSkills sample. The analysis measures identical file contents across repository primary-language labels, not demonstrated execution or portability.

## Data and method

Use the 13,000 distinct `file_sha` values in [the shared manifest](../data/sample_file_sha.txt), following [the team data instructions](../data/README.md). The source is the [GitSkills official SQLite sample](https://github.com/giuseppedestefanis/gitskills-sample), not the full dataset. All recorded occurrences for the selected hashes are retained. The exact database fingerprint is below; the team should also record the source revision/download URL before final submission.

The sample contains 29,786 occurrences, 11,841 repositories and 23,413 distinct content–repository links. Deduplicating repeated paths within a repository removes 6,373 extra occurrences from repository-level counts. Of the 13,000 contents, 2,854 occur in at least two distinct repositories and qualify as reused.

For each reused hash, join repository primary-language metadata using the repository name; trim labels and treat empty/null labels as missing. Classify as:

- **Cross-language:** at least two different known repository-language labels.
- **Same-language:** one known label and no missing labels among its repositories.
- **Uncertain:** all remaining reused contents.

The main denominator is all reused contents, including uncertain cases. The unit is a distinct exact-content hash, not a repository pair or a complete skill directory. Labels such as HTML are retained as recorded by the dataset.

## Main results

| Classification | Count | Share of 2,854 reused contents |
|---|---:|---:|
| Cross-language | 1,681 | 58.90% |
| Same-language | 520 | 18.22% |
| Uncertain | 653 | 22.88% |

Among the 2,201 classifiable contents, 76.37% are cross-language. The primary estimate remains 58.90%; the missing-data identification bounds are 58.90–81.78% (not a confidence interval). There are 728 repositories with missing language labels and 1,709 missing labels among 13,267 reused content–repository links. Some confirmed cross-language contents also have missing labels.

![Classification of reused contents](results/classification.png)

**Answer:** Confirmed cross-language occurrence is common in this fixed sample, but its measured frequency is sensitive to influential repositories.

## Statistical evaluation and robustness

The primary estimate is descriptive for the fixed cohort. An exploratory reference model shuffles known repository-language labels among repositories participating in reused contents, keeping the content–repository graph, label frequencies and missing-label positions fixed. With 999 permutations (seed 520), the observed rate of 58.90% is below the shuffled mean of 68.58% by 9.68 percentage points. The central 95% simulated null range is 55.99–74.39%; the overall two-sided Monte Carlo p-value is 0.128 (twice the smaller inclusive tail probability with plus-one correction, capped at one). This is not statistically significant at 0.05. The null model is stylized, not a causal or population-level test.

Repository influence is assessed by removing hosts ranked by their number of distinct sampled contents (ties resolved by repository name), then recomputing reuse eligibility, classification and the shuffle baseline.

| Scenario | Reused N | Cross N | Observed | Shuffled mean | Exploratory p |
|---|---:|---:|---:|---:|---:|
| Original | 2,854 | 1,681 | 58.90% | 68.58% | 0.128 |
| Remove top 1 | 2,565 | 1,247 | 48.62% | 60.51% | 0.002 |
| Remove top 5 | 1,573 | 844 | 53.66% | 79.15% | 0.002 |
| Remove top 10 | 1,405 | 736 | 52.38% | 82.61% | 0.002 |
| Remove top 20 | 1,331 | 702 | 52.74% | 82.15% | 0.002 |

Denominators change after removals. The largest host contains 1,300 distinct sampled contents, including 877 of the original 1,681 cross-language contents; removing it reduces the cross count by 434. This does not establish whether the host is a mirror or whether its contents were actually used. Sensitivity p-values are exploratory, not separate confirmatory discoveries.

![Repository-removal sensitivity](extended_results/repository_sensitivity.png)

Additional checks use stricter filename/front-matter rules, multiple known owners, complete language metadata, exclusion of high-degree hosts and known non-fork repositories. See [core sensitivity](results/sensitivity.csv) and [repository sensitivity](extended_results/repository_sensitivity.csv). Independent SQL and Python classifications agree; representative byte-hash checks match for 15 selected cases. The synthetic test also passed. No qualitative/manual review is used as evidence.

## Supporting analyses

A content contributes once to every unordered pair of distinct known labels it spans; pair counts overlap. Jaccard divides shared reused contents by their union across the two labels. HTML–Vue overlap falls from 473 to 8 after removing the five largest hosts, whereas Python–TypeScript falls from 347 to 316. These are descriptive counts, affected by label prevalence and repository concentration.

![Language-pair overlap](results/language_pairs.png)

Cross-language occurrence also rises with repository reach, partly because more repositories create more opportunities to observe different labels. See [reach table](results/reuse_by_repo_count.csv) and [reach figure](results/reuse_by_repo_count.png).

## Threats to validity

- Missing metadata: retain uncertain cases, report identification bounds and test complete metadata.
- Exact-byte matching misses edited variants and ignores bundled assets; stricter filename/front-matter filters are proxies rather than execution tests.
- Repository primary language does not establish skill language, portability, actual agent usage or copying direction.
- Shared owners, concentrated hosts and possible collections/mirrors may distort patterns; use owner and host-removal sensitivity checks. Repository names alone do not establish mirror status.
- The fixed sample and upstream discovery/snapshot limitations restrict generalization. Known-fork filtering cannot eliminate all duplication.
- Repository labels need not be exchangeable due to ownership, ecosystem and host-type dependencies; the shuffle is an exploratory benchmark.

## Reproduction

Run from the team repository root using Python 3.10+ (original environment versions are in `results/summary.json`). Obtain the exact SQLite input per the [data README](../data/README.md); keep the database outside version control. For the commands below place it at `data/agent_skills_sample.db` or substitute its actual location.

Expected SHA-256 fingerprints:

```text
Database: 683888c923a51952fb66f83f21351ed5bf1127ddddf380e517592ae27c367658
Manifest: 2841631bd2206eb0fc4cf37a3c2be7b30ea2571b1fa791269f4b1ba50302e5ce
```

```bash
sha256sum data/agent_skills_sample.db data/sample_file_sha.txt
python -m pip install -r rq2/requirements.txt
python rq2/test_analyze.py
python rq2/analyze.py \
  --db data/agent_skills_sample.db \
  --manifest data/sample_file_sha.txt \
  --source-id 'GitSkills official SQLite sample' \
  --expect-occurrences 29786 --expect-repos 11841 --expect-reused 2854 \
  --permutations 999 --out rq2/reproduced_results
python rq2/extended_analysis.py \
  --db data/agent_skills_sample.db \
  --manifest data/sample_file_sha.txt \
  --baseline rq2/reproduced_results \
  --permutations 999 --out rq2/reproduced_extended_results
```

Use new empty output directories. The extension requires `audit_cases.csv` generated by the core run, so run both commands rather than pointing it at the curated committed results. Both scripts also generate local audit-related files as a legacy feature; these are not research evidence in this report. Do not commit raw audit packets, review templates, database files or regenerated output directories. The summary files may retain legacy pending-review fields; no manual review is required for the reported quantitative results.

| Output | Purpose |
|---|---|
| [summary.json](results/summary.json), [summary.txt](results/summary.txt) | Provenance, counts, validation and main results |
| [classification.csv](results/classification.csv), classification PNG/SVG | Main classification |
| [language_pairs.csv](results/language_pairs.csv), language_pairs PNG/SVG, [languages.csv](results/languages.csv) | Label overlap and support |
| [reuse_by_repo_count.csv](results/reuse_by_repo_count.csv), reach PNG/SVG | Repository reach |
| [randomization.csv](results/randomization.csv) | Shuffled reference model |
| [sensitivity.csv](results/sensitivity.csv), [per_skill.csv](results/per_skill.csv) | Alternative definitions and per-content results |
| [extended_summary.json](extended_results/extended_summary.json), [repository_sensitivity.csv](extended_results/repository_sensitivity.csv), repository_sensitivity PNG | Host-removal scenarios |
| [pair_sensitivity.csv](extended_results/pair_sensitivity.csv), [top_repository_influence.csv](extended_results/top_repository_influence.csv) | Pair changes and host influence |

Dataset links: [GitSkills sample](https://github.com/giuseppedestefanis/gitskills-sample), [full dataset](https://huggingface.co/datasets/mvaccargiu/gitskills), [MSR 2027 Mining Challenge](https://2027.msrconf.org/track/msr-2027-mining-challenge).
