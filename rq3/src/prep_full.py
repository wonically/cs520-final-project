"""Build the RQ3 content-level table from the full GitSkills Parquet dataset.

Unit of analysis: one row per distinct skill content (file_sha).
Label: reused = content appears in >= 2 distinct repositories.

Leakage guard, as in the exploratory sample analysis:
  * n_repos / n_owners / n_languages / dominant_language_share are kept in the
    output for auditing but never used as model features.
  * Repository attributes (language, stars, age) come from the representative
    row's OWN single repository, never aggregated over every repository the
    content appears in.

Input : data-full/artifacts/part-*.parquet, data-full/repos/part-*.parquet
Output: rq3/data/rq3_contents_full.parquet
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb

RQ3_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = RQ3_DIR.parent
ARTIFACT_GLOB = (REPO_DIR / "data-full" / "artifacts" / "part-*.parquet").as_posix()
REPO_GLOB = (REPO_DIR / "data-full" / "repos" / "part-*.parquet").as_posix()
OUT = RQ3_DIR / "data" / "rq3_contents_full.parquet"

TOP_LANGUAGES = 10


def main() -> None:
    artifact_files = sorted((REPO_DIR / "data-full" / "artifacts").glob("part-*.parquet"))
    repo_files = sorted((REPO_DIR / "data-full" / "repos").glob("part-*.parquet"))
    if len(artifact_files) != 31:
        sys.exit(f"Expected 31 artifact shards, found {len(artifact_files)}")
    if len(repo_files) != 1:
        sys.exit(f"Expected 1 repository shard, found {len(repo_files)}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute("SET threads = 4")
    con.execute("SET memory_limit = '5GB'")

    artifacts = f"read_parquet('{ARTIFACT_GLOB}')"
    repos = f"read_parquet('{REPO_GLOB}')"

    print("validating shards ...")
    quality = con.execute(
        f"""
        SELECT
            COUNT(*) AS occurrence_rows,
            COUNT(DISTINCT file_sha) AS distinct_contents,
            COUNT(DISTINCT repo_full_name) AS repositories,
            COUNT(*) FILTER (WHERE file_sha IS NULL) AS missing_file_sha,
            COUNT(*) FILTER (WHERE repo_full_name IS NULL) AS missing_repo,
            COUNT(*) FILTER (WHERE dedup_primary = 1) AS representatives,
            COUNT(*) - COUNT(DISTINCT (repo_full_name, path)) AS duplicate_locations
        FROM {artifacts}
        """
    ).fetchone()
    print(
        f"occurrences={quality[0]:,} contents={quality[1]:,} repos={quality[2]:,} "
        f"representatives={quality[5]:,}"
    )
    errors = []
    if quality[3]:
        errors.append(f"{quality[3]} rows missing file_sha")
    if quality[4]:
        errors.append(f"{quality[4]} rows missing repo_full_name")
    if quality[5] != quality[1]:
        errors.append(f"representatives {quality[5]:,} != distinct contents {quality[1]:,}")
    if quality[6]:
        errors.append(f"{quality[6]} duplicate (repo, path) locations")
    if errors:
        sys.exit("validation failed: " + "; ".join(errors))

    print("joining occurrences with repository metadata ...")
    con.execute(
        f"""
        CREATE TEMP TABLE occ AS
        SELECT
            a.file_sha,
            a.repo_full_name,
            a.location_class,
            r.owner,
            r.language
        FROM {artifacts} AS a
        LEFT JOIN {repos} AS r ON r.full_name = a.repo_full_name
        WHERE a.file_sha IS NOT NULL
        """
    )

    print("aggregating per content ...")
    con.execute(
        """
        CREATE TEMP TABLE per_content AS
        SELECT
            file_sha,
            COUNT(DISTINCT repo_full_name) AS n_repos,
            COUNT(DISTINCT owner) AS n_owners,
            COUNT(DISTINCT language) AS n_languages
        FROM occ
        GROUP BY file_sha
        """
    )

    # Dominant language: the language of the most repositories, ties broken
    # alphabetically for determinism.
    con.execute(
        """
        CREATE TEMP TABLE dom_lang AS
        SELECT file_sha, language AS dominant_language, share AS dominant_language_share
        FROM (
            SELECT
                file_sha,
                language,
                COUNT(DISTINCT repo_full_name) AS lang_repos,
                COUNT(DISTINCT repo_full_name)::DOUBLE
                    / SUM(COUNT(DISTINCT repo_full_name)) OVER (PARTITION BY file_sha) AS share,
                ROW_NUMBER() OVER (
                    PARTITION BY file_sha ORDER BY COUNT(DISTINCT repo_full_name) DESC, language
                ) AS rn
            FROM occ
            WHERE language IS NOT NULL
            GROUP BY file_sha, language
        )
        WHERE rn = 1
        """
    )

    con.execute(
        """
        CREATE TEMP TABLE dom_loc AS
        SELECT file_sha, location_class AS dominant_location_class
        FROM (
            SELECT
                file_sha,
                location_class,
                COUNT(DISTINCT repo_full_name) AS n,
                ROW_NUMBER() OVER (
                    PARTITION BY file_sha ORDER BY COUNT(DISTINCT repo_full_name) DESC, location_class
                ) AS rn
            FROM occ
            WHERE location_class IS NOT NULL
            GROUP BY file_sha, location_class
        )
        WHERE rn = 1
        """
    )

    print("aggregating repository sizes ...")
    con.execute(
        """
        CREATE TEMP TABLE repo_size AS
        SELECT repo_full_name, COUNT(DISTINCT file_sha) AS host_repo_skill_count
        FROM occ
        GROUP BY repo_full_name
        """
    )

    top_langs = [
        r[0]
        for r in con.execute(
            f"""
            SELECT r.language
            FROM {artifacts} AS a
            JOIN {repos} AS r ON r.full_name = a.repo_full_name
            WHERE a.dedup_primary = 1 AND r.language IS NOT NULL AND r.language <> ''
            GROUP BY r.language
            ORDER BY COUNT(*) DESC
            LIMIT {TOP_LANGUAGES}
            """
        ).fetchall()
    ]
    lang_values = ", ".join("'" + lang.replace("'", "''") + "'" for lang in top_langs)

    print("building content table ...")
    con.execute(
        f"""
        CREATE TEMP TABLE contents AS
        SELECT
            p.file_sha,
            CASE WHEN p.n_repos >= 2 THEN 1 ELSE 0 END AS reused,
            p.n_repos,
            p.n_owners,
            p.n_languages,
            rep.name,
            rep.description,
            rep.body_chars,
            rep.has_scripts,
            rep.has_references,
            rep.sibling_count,
            rep.sibling_bytes,
            rep.frontmatter_valid,
            rep.commit_count,
            COALESCE(dom_loc.dominant_location_class, 'unknown') AS location_class,
            dom_lang.dominant_language,
            dom_lang.dominant_language_share,
            rep.rep_repo_full_name,
            COALESCE(NULLIF(rep.rep_language, ''), 'Unknown') AS rep_language,
            CASE
                WHEN rep.rep_language IS NULL OR rep.rep_language = '' THEN 'Unknown'
                WHEN rep.rep_language IN ({lang_values}) THEN rep.rep_language
                ELSE 'Other'
            END AS language_group,
            COALESCE(rep.rep_stars, 0)::DOUBLE AS stars,
            LN(1 + GREATEST(COALESCE(rep.rep_stars, 0), 0))::DOUBLE AS stars_log,
            COALESCE(rep.rep_forks, 0)::DOUBLE AS forks,
            COALESCE(rep.rep_is_fork, 0)::INTEGER AS rep_is_fork,
            COALESCE(NULLIF(rep.rep_license, ''), 'None') AS rep_license,
            GREATEST(
                date_diff('day', TRY_CAST(rep.rep_created_at AS TIMESTAMP),
                          TRY_CAST(rep.rep_pushed_at AS TIMESTAMP)),
                0
            ) / 30.44 AS repo_age_months,
            COALESCE(rs.host_repo_skill_count, 1)::DOUBLE AS host_repo_skill_count
        FROM per_content AS p
        JOIN (
            SELECT
                a.file_sha,
                a.repo_full_name AS rep_repo_full_name,
                a.name,
                a.description,
                a.body_chars,
                a.has_scripts,
                a.has_references,
                a.sibling_count,
                a.sibling_bytes,
                a.frontmatter_valid,
                a.commit_count,
                r.language AS rep_language,
                r.stars AS rep_stars,
                r.forks AS rep_forks,
                r.is_fork AS rep_is_fork,
                r.license AS rep_license,
                r.created_at AS rep_created_at,
                r.pushed_at AS rep_pushed_at
            FROM {artifacts} AS a
            LEFT JOIN {repos} AS r ON r.full_name = a.repo_full_name
            WHERE a.dedup_primary = 1
        ) AS rep ON rep.file_sha = p.file_sha
        LEFT JOIN dom_lang ON dom_lang.file_sha = p.file_sha
        LEFT JOIN dom_loc ON dom_loc.file_sha = p.file_sha
        LEFT JOIN repo_size AS rs ON rs.repo_full_name = rep.rep_repo_full_name
        """
    )

    con.execute(
        f"""
        COPY (
            SELECT
                file_sha, reused, n_repos, n_owners, n_languages,
                LENGTH(COALESCE(description, ''))::INTEGER AS description_len,
                CASE WHEN LENGTH(COALESCE(description, '')) > 0 THEN 1 ELSE 0 END AS has_description,
                CASE
                    WHEN LENGTH(TRIM(COALESCE(description, ''))) = 0 THEN 0
                    ELSE LEN(str_split_regex(TRIM(description), '\\s+'))
                END::INTEGER AS description_words,
                body_chars, has_scripts, has_references, sibling_count, sibling_bytes,
                frontmatter_valid, commit_count, location_class, dominant_language,
                dominant_language_share, rep_repo_full_name, rep_language, language_group,
                stars, stars_log, forks, rep_is_fork, rep_license, repo_age_months,
                host_repo_skill_count,
                LN(1 + COALESCE(host_repo_skill_count, 1))::DOUBLE AS host_repo_log_skill_count
            FROM contents
        ) TO '{OUT}' (FORMAT PARQUET, COMPRESSION ZSTD)
        """
    )

    n, reused = con.execute(
        f"SELECT COUNT(*), SUM(reused) FROM read_parquet('{OUT}')"
    ).fetchone()
    print(f"wrote {OUT} rows={n:,} reused={reused:,} ({reused / n:.2%})")


if __name__ == "__main__":
    main()
