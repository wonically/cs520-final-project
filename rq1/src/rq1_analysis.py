#!/usr/bin/env python3
"""Run the full-dataset RQ1 skill-reuse concentration analysis."""

from __future__ import annotations

import csv
import json
import math
import os
import tempfile
from pathlib import Path

import duckdb
import numpy as np

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "rq1-matplotlib"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


RQ1_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = RQ1_DIR.parent
ARTIFACT_GLOB = REPO_DIR / "data-full" / "artifacts" / "part-*.parquet"
REPO_GLOB = REPO_DIR / "data-full" / "repos" / "part-*.parquet"
OUT_DIR = RQ1_DIR / "out"


def write_csv(path: Path, header: list[str], rows: list[tuple[object, ...]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def weighted_median(frequency: list[tuple[int, int, int]]) -> float:
    total = sum(count for _, count, _ in frequency)
    targets = ((total - 1) // 2 + 1, total // 2 + 1)
    values: list[int] = []
    cumulative = 0
    for n_repos, count, _ in frequency:
        cumulative += count
        while len(values) < 2 and cumulative >= targets[len(values)]:
            values.append(n_repos)
    return sum(values) / 2


def gini(values: np.ndarray) -> float:
    sorted_values = np.sort(values.astype(np.float64))
    count = sorted_values.size
    if count == 0 or sorted_values.sum() == 0:
        return 0.0
    positions = np.arange(1, count + 1, dtype=np.float64)
    return float(
        (2 * np.dot(positions, sorted_values) / (count * sorted_values.sum()))
        - (count + 1) / count
    )


def top_share(values_desc: np.ndarray, fraction: float) -> tuple[int, float]:
    selected = max(1, math.ceil(values_desc.size * fraction))
    return selected, float(values_desc[:selected].sum() / values_desc.sum())


def main() -> None:
    artifact_files = sorted(ARTIFACT_GLOB.parent.glob(ARTIFACT_GLOB.name))
    repo_files = sorted(REPO_GLOB.parent.glob(REPO_GLOB.name))
    if len(artifact_files) != 31:
        raise RuntimeError(f"Expected 31 artifact shards, found {len(artifact_files)}")
    if len(repo_files) != 1:
        raise RuntimeError(f"Expected 1 repository shard, found {len(repo_files)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    artifacts = ARTIFACT_GLOB.as_posix()
    repos = REPO_GLOB.as_posix()

    connection = duckdb.connect()
    connection.execute("SET threads = 4")
    connection.execute("SET memory_limit = '3GB'")

    quality = connection.execute(
        f"""
        SELECT
            COUNT(*) AS occurrence_rows,
            COUNT(DISTINCT file_sha) AS distinct_contents,
            COUNT(DISTINCT repo_full_name) AS represented_repositories,
            COUNT(*) FILTER (WHERE file_sha IS NULL) AS missing_file_sha,
            COUNT(*) FILTER (WHERE repo_full_name IS NULL) AS missing_repository,
            COUNT(*) FILTER (WHERE dedup_primary = 1) AS representative_rows,
            COUNT(*) - COUNT(DISTINCT (repo_full_name, path)) AS duplicate_locations,
            MIN(discovered_at) AS first_discovered_at,
            MAX(discovered_at) AS last_discovered_at
        FROM read_parquet('{artifacts}')
        """
    ).fetchone()

    repo_rows = connection.execute(
        f"SELECT COUNT(*), COUNT(DISTINCT full_name) FROM read_parquet('{repos}')"
    ).fetchone()
    missing_repo_metadata = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT repo_full_name
            FROM read_parquet('{artifacts}')
        ) AS artifact_repos
        LEFT JOIN read_parquet('{repos}') AS repos
          ON repos.full_name = artifact_repos.repo_full_name
        WHERE repos.full_name IS NULL
        """
    ).fetchone()[0]

    validation_errors: list[str] = []
    if quality[3] != 0:
        validation_errors.append(f"{quality[3]} rows have missing file_sha")
    if quality[4] != 0:
        validation_errors.append(f"{quality[4]} rows have missing repo_full_name")
    if quality[5] != quality[1]:
        validation_errors.append(
            f"representative rows ({quality[5]}) != distinct contents ({quality[1]})"
        )
    if quality[6] != 0:
        validation_errors.append(f"{quality[6]} duplicate repository/path locations")
    if repo_rows[0] != repo_rows[1]:
        validation_errors.append(
            f"repository rows ({repo_rows[0]}) != distinct repositories ({repo_rows[1]})"
        )
    if missing_repo_metadata != 0:
        validation_errors.append(
            f"{missing_repo_metadata} represented repositories lack metadata"
        )
    if validation_errors:
        raise RuntimeError("Dataset validation failed: " + "; ".join(validation_errors))

    connection.execute(
        f"""
        CREATE TEMP TABLE per_skill AS
        SELECT
            file_sha,
            COUNT(DISTINCT repo_full_name) AS repository_count,
            COUNT(*) AS occurrence_count
        FROM read_parquet('{artifacts}')
        GROUP BY file_sha
        """
    )

    frequency = connection.execute(
        """
        SELECT
            repository_count,
            COUNT(*) AS distinct_contents,
            SUM(occurrence_count) AS occurrence_rows
        FROM per_skill
        GROUP BY repository_count
        ORDER BY repository_count
        """
    ).fetchall()
    frequency = [(int(a), int(b), int(c)) for a, b, c in frequency]

    total_contents = sum(count for _, count, _ in frequency)
    total_repository_presences = sum(n_repos * count for n_repos, count, _ in frequency)
    singletons = next(count for n_repos, count, _ in frequency if n_repos == 1)
    reused = total_contents - singletons
    reuse_appearances = total_repository_presences - total_contents
    mean_repositories = total_repository_presences / total_contents
    median_repositories = weighted_median(frequency)
    max_repositories = max(n_repos for n_repos, _, _ in frequency)

    reused_values = np.concatenate(
        [
            np.full(count, n_repos - 1, dtype=np.int64)
            for n_repos, count, _ in frequency
            if n_repos >= 2
        ]
    )
    reused_values_desc = np.sort(reused_values)[::-1]
    reuse_gini = gini(reused_values)

    thresholds = [1, 2, 5, 10, 25, 50, 100, 250, 500]
    threshold_rows: list[tuple[object, ...]] = []
    for threshold in thresholds:
        count = sum(
            contents for n_repos, contents, _ in frequency if n_repos >= threshold
        )
        threshold_rows.append((threshold, count, count / total_contents))

    concentration_rows: list[tuple[object, ...]] = []
    for fraction in (0.001, 0.01, 0.05, 0.10, 0.20):
        selected, share = top_share(reused_values_desc, fraction)
        concentration_rows.append((fraction, selected, share))

    top_skills = connection.execute(
        f"""
        WITH top_contents AS (
            SELECT file_sha, repository_count, occurrence_count
            FROM per_skill
            ORDER BY repository_count DESC, occurrence_count DESC, file_sha
            LIMIT 20
        ),
        representatives AS (
            SELECT file_sha, name
            FROM read_parquet('{artifacts}')
            WHERE dedup_primary = 1
        )
        SELECT
            top_contents.file_sha,
            representatives.name,
            top_contents.repository_count,
            top_contents.occurrence_count
        FROM top_contents
        LEFT JOIN representatives USING (file_sha)
        ORDER BY repository_count DESC, occurrence_count DESC, file_sha
        """
    ).fetchall()

    summary = {
        "dataset": {
            "source": "https://huggingface.co/datasets/mvaccargiu/gitskills",
            "collection_snapshot": "July 2026",
            "artifact_shards": len(artifact_files),
            "repository_shards": len(repo_files),
            "first_discovered_at": quality[7],
            "last_discovered_at": quality[8],
        },
        "validation": {
            "occurrence_rows": quality[0],
            "distinct_contents": quality[1],
            "represented_repositories": quality[2],
            "missing_file_sha": quality[3],
            "missing_repository": quality[4],
            "representative_rows": quality[5],
            "duplicate_repo_paths": quality[6],
            "repository_metadata_rows": repo_rows[0],
            "distinct_repository_metadata_rows": repo_rows[1],
            "repositories_missing_metadata": missing_repo_metadata,
        },
        "results": {
            "distinct_contents": total_contents,
            "singleton_contents": singletons,
            "singleton_share": singletons / total_contents,
            "reused_contents": reused,
            "reused_share": reused / total_contents,
            "repository_presences": total_repository_presences,
            "reuse_appearances_beyond_first": reuse_appearances,
            "mean_repositories_per_content": mean_repositories,
            "median_repositories_per_content": median_repositories,
            "maximum_repositories_per_content": max_repositories,
            "gini_reuse_appearances_among_reused_contents": reuse_gini,
        },
    }
    with (OUT_DIR / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
        handle.write("\n")

    write_csv(
        OUT_DIR / "reuse_frequency.csv",
        ["repository_count", "distinct_contents", "occurrence_rows"],
        frequency,
    )
    write_csv(
        OUT_DIR / "reuse_thresholds.csv",
        ["minimum_repositories", "distinct_contents", "share_of_contents"],
        threshold_rows,
    )
    write_csv(
        OUT_DIR / "concentration.csv",
        [
            "top_fraction_of_reused_contents",
            "selected_reused_contents",
            "share_of_reuse_appearances",
        ],
        concentration_rows,
    )
    write_csv(
        OUT_DIR / "top_reused_skills.csv",
        ["file_sha", "name", "repository_count", "occurrence_count"],
        [tuple(row) for row in top_skills],
    )

    repository_counts = np.array([row[0] for row in frequency], dtype=np.int64)
    content_counts = np.array([row[1] for row in frequency], dtype=np.int64)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(repository_counts, content_counts, s=20, alpha=0.75, color="#2563eb")
    ax.axvline(2, color="#dc2626", linestyle="--", linewidth=1, label="Reuse threshold (2 repos)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Distinct repositories per skill content (log scale)")
    ax.set_ylabel("Distinct skill contents (log scale)")
    ax.set_title("GitSkills reuse-frequency distribution")
    ax.grid(True, which="both", alpha=0.2)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_reuse_frequency.png", dpi=200)
    plt.close(fig)

    cumulative = np.cumsum(reused_values_desc, dtype=np.float64)
    cumulative /= cumulative[-1]
    population_share = np.arange(1, reused_values_desc.size + 1) / reused_values_desc.size
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(population_share * 100, cumulative * 100, color="#7c3aed", linewidth=2)
    ax.plot([0, 100], [0, 100], color="#6b7280", linestyle=":", label="Equal-share reference")
    ax.set_xlabel("Top share of reused skill contents (%)")
    ax.set_ylabel("Cumulative share of reuse appearances (%)")
    ax.set_title("Concentration of GitSkills reuse")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.grid(True, alpha=0.2)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig_reuse_concentration.png", dpi=200)
    plt.close(fig)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
