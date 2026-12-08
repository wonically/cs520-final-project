# RQ1 — Is skill reuse concentrated?

**Owner:** Olive Do  
**Question:** Is skill reuse broadly distributed or concentrated among a small
set of popular skills?  
**Status:** Results and analysis details not yet available in this repository.

**Shared sample:** Use the 13,000 `file_sha` values in
[`../data/sample_file_sha.txt`](../data/sample_file_sha.txt), with all repository
occurrences for each ID. Follow [`../data/README.md`](../data/README.md) to
obtain and verify the shared source data. Do not independently resample.

This README is the collection point for the completed RQ1 analysis. Fill in the
sections below from the actual analysis and outputs. Do not report estimates
until they have been checked against the data and result tables.

## What we did

Describe the work in enough detail that a teammate can explain and reproduce
it:

- **Dataset and scope:** dataset/sample version, snapshot date, number of
  records and repositories included, and any filters.
- **Unit of analysis:** define what counts as one distinct skill and how
  identical contents were identified (for example, the content hash).
- **Reuse definition:** state the minimum number of distinct repositories
  required for a skill to count as reused.
- **Preparation:** explain deduplication, treatment of missing values, and how
  repository counts were calculated.
- **Analysis:** report the distribution summaries and concentration measures
  computed, plus the reason for using a log scale if applicable.
- **Tools and reproduction:** list scripts/notebooks, dependencies, and exact
  commands needed to reproduce the tables and figures.

## Results

Replace this checklist with the verified results, with counts and denominators:

- Number of distinct skills analyzed: **pending**
- Number/share appearing in one repository: **pending**
- Number/share appearing in two or more repositories: **pending**
- Median and mean repositories per skill: **pending**
- Reuse-frequency thresholds reported (for example, 2+, 10+ repositories):
  **pending**
- Most reused skills and their repository counts, if useful and appropriate:
  **pending**
- Short direct answer to RQ1: **pending**

Explain the shape of the distribution in words. Distinguish the typical skill
from the high-reuse tail, and state whether conclusions are based on the sample
or the full dataset.

## Figures and tables

Add final images/tables here and link them with captions:

- [ ] Reuse-frequency distribution, preferably with a log-scaled axis.
- [ ] Cumulative/Pareto view showing the concentration of reuse.
- [ ] Summary table with thresholds, counts, shares, and denominators.

No RQ1 figure or result file has been supplied in the starter repository yet.

## Interpretation and caveats

Discuss what the distribution says about concentration, how sensitive the
finding is to the reuse threshold or sample, and any dataset coverage or
measurement limitations. Avoid implying that a high repository count explains
why reuse happened.

## Reproducibility and source files

Record paths to the final analysis code, input-data instructions (do not commit
large or restricted data without team approval), and generated outputs. Include
the exact command and expected output filenames.

