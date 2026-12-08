#!/usr/bin/env python3
"""CS520 RQ2: fixed-manifest exact skill reuse analysis; SQLite, read-only."""
import argparse
import csv
import hashlib
import json
import platform
import random
import re
import sqlite3
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CLASSES = ('cross', 'same', 'uncertain')
BUCKETS = ('2', '3-4', '5-9', '10+')
SEED = 520


def sha256(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def pct(a, b):
    return round(100 * a / b, 6) if b else None


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def clean(v):
    return str(v).strip() or None if v is not None else None


def bucket(n):
    return '2' if n == 2 else '3-4' if n <= 4 else '5-9' if n <= 9 else '10+'


def describe(links, meta):
    langs = {meta[r][0] for r in links if meta[r][0] is not None}
    owners = {meta[r][1] for r in links if meta[r][1] is not None}
    known = sum(meta[r][0] is not None for r in links)
    if len(links) < 2:
        cls = 'not_reused'
    elif len(langs) >= 2:
        cls = 'cross'
    elif known == len(links) and len(langs) == 1:
        cls = 'same'
    else:
        cls = 'uncertain'
    # Direct evidence of different primary languages AND different known owners.
    by_owner = defaultdict(set)
    for r in links:
        lang, owner, _ = meta[r]
        if lang is not None and owner is not None:
            by_owner[owner].add(lang)
    cross_owner_language = len(by_owner) >= 2 and len(set().union(*by_owner.values())) >= 2
    return dict(classification=cls, repo_count=len(links), known_language_repos=known,
                missing_language_repos=len(links)-known, distinct_languages=len(langs),
                known_owners=len(owners), cross_owner_language=int(cross_owner_language),
                languages='|'.join(sorted(langs)))


def summarize(label, rows):
    rows = list(rows)
    counts = Counter(r['classification'] for r in rows)
    c, s, u = (counts[k] for k in CLASSES)
    n = c+s+u
    return dict(analysis=label, eligible_contents=len(rows), reused_skills=n, cross=c, same=s,
                uncertain=u, cross_all_pct=pct(c,n), same_all_pct=pct(s,n), uncertain_pct=pct(u,n),
                cross_upper_pct=pct(c+u,n), classified_skills=c+s,
                classified_pct=pct(c+s,n), cross_classified_pct=pct(c,c+s),
                missing_link_pct=pct(sum(r['missing_language_repos'] for r in rows if r['repo_count']>=2),
                                     sum(r['repo_count'] for r in rows if r['repo_count']>=2)))


def randomization(reused, links, meta, draws, seed):
    """Shuffle known labels at repository level, holding graph and missingness fixed."""
    eligible = [r for r in reused if r['known_language_repos'] >= 2]
    known_repos = sorted({repo for r in reused for repo in links[r['file_sha']] if meta[repo][0] is not None})
    if not eligible or not known_repos or not draws:
        return []
    idx = {r:i for i,r in enumerate(known_repos)}
    codes = {l:i for i,l in enumerate(sorted({meta[r][0] for r in known_repos}))}
    labels = np.array([codes[meta[r][0]] for r in known_repos], dtype=np.int32)
    flat, starts, bins = [], [], []
    for row in eligible:
        starts.append(len(flat))
        flat.extend(idx[r] for r in sorted(links[row['file_sha']]) if r in idx)
        bins.append(BUCKETS.index(bucket(row['repo_count'])))
    flat, starts, bins = np.array(flat), np.array(starts), np.array(bins)
    rng = np.random.default_rng(seed)
    sims = np.zeros((draws, 5), dtype=int)
    for i in range(draws):
        x = rng.permutation(labels)[flat]
        cross = np.minimum.reduceat(x, starts) != np.maximum.reduceat(x, starts)
        sims[i,0] = cross.sum()
        sims[i,1:] = np.bincount(bins[cross], minlength=4)
    result=[]
    for i, b in enumerate(('all',)+BUCKETS):
        selected = reused if b=='all' else [r for r in reused if bucket(r['repo_count'])==b]
        n=len(selected)
        obs=sum(r['classification']=='cross' for r in selected)
        if not n:
            continue
        a=sims[:,i]
        # Only overall comparison is the exploratory test; strata are descriptive.
        p = min(1., 2*min((1+int((a<=obs).sum()))/(draws+1), (1+int((a>=obs).sum()))/(draws+1))) if b=='all' else None
        result.append(dict(repo_count_group=b,reused_skills=n,observed_cross=obs,
                           observed_pct=pct(obs,n),null_mean_pct=pct(float(a.mean()),n),
                           null_p025_pct=pct(float(np.quantile(a,.025)),n),null_p975_pct=pct(float(np.quantile(a,.975)),n),
                           observed_minus_null_pp=round(100*(obs-float(a.mean()))/n,6),
                           two_sided_mc_p=p,permutations=draws,seed=seed,
                           known_repos_shuffled=len(known_repos)))
    return result


def figures(out, main, pairs, bins, null):
    plt.rcParams.update({'font.size': 12, 'axes.spines.top':False, 'axes.spines.right':False})
    n=main['reused_skills']
    if not n: return
    fig,ax=plt.subplots(figsize=(8.8,4.8))
    labels=['Cross-language','Same-language','Uncertain']
    counts=[main[k] for k in CLASSES]
    bars=ax.bar(labels,counts,color=['#226b55','#49769a','#8a9297'],width=.62)
    ax.bar_label(bars,labels=[f'{v:,}\n({100*v/n:.1f}%)' for v in counts],padding=5)
    ax.set_ylim(0,max(counts)*1.28)
    ax.set_ylabel('Distinct reused skill contents')
    ax.set_title(f'Cross-language reuse in the shared GitSkills sample (n = {n:,})',fontsize=14)
    fig.text(.5,.018,'Source: GitSkills, July 2026 snapshot; one content hash per skill. Unknown labels retained.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.05,1,1))
    for ext in ('png','svg'): fig.savefig(out/f'classification.{ext}',dpi=200)
    plt.close(fig)
    if pairs:
        top=pairs[:8][::-1]
        fig,ax=plt.subplots(figsize=(9,5.0))
        names=[f"{p['language_a']} + {p['language_b']}" for p in top]
        vals=[p['shared_skills'] for p in top]
        bars=ax.barh(names,vals,color='#226b55')
        ax.bar_label(bars,padding=4)
        ax.set_xlim(0,max(vals)*1.20)
        ax.set_xlabel('Distinct reused skills observed in both languages')
        ax.set_title('Most frequent observed language pairs',fontsize=14)
        fig.text(.5,.015,f'GitSkills shared sample; {main["cross"]:,} confirmed cross-language skills. Pairs overlap.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.05,1,1))
        for ext in ('png','svg'): fig.savefig(out/f'language_pairs.{ext}',dpi=200)
        plt.close(fig)
    if bins:
        fig,ax=plt.subplots(figsize=(8.8,4.8))
        x=np.arange(len(bins))
        y=[b['cross_all_pct'] for b in bins]
        bars=ax.bar(x,y,color='#226b55',width=.55,label='Confirmed observed')
        ax.bar_label(bars,labels=[f'{v:.1f}%' for v in y],padding=3)
        if null:
            lookup={r['repo_count_group']:r for r in null}
            ax.plot(x,[lookup[b['analysis']]['null_mean_pct'] for b in bins],marker='o',color='#b15c31',label='Shuffled-language mean')
            ax.legend(loc='upper left',fontsize=9)
        ax.set_xticks(x,[f"{b['analysis']}\n(n={b['reused_skills']:,})" for b in bins])
        ax.set_ylim(0,115)
        ax.set_ylabel('Confirmed cross-language share (%)')
        ax.set_xlabel('Distinct repositories containing a skill')
        ax.set_title('Cross-language reuse by repository reach',fontsize=14)
        fig.text(.5,.015,'GitSkills shared sample; uncertain cases retained in each denominator. Association, not causation.',ha='center',fontsize=9)
        fig.tight_layout(rect=(0,.05,1,1))
        for ext in ('png','svg'): fig.savefig(out/f'reuse_by_repo_count.{ext}',dpi=200)
        plt.close(fig)


def analyze(args):
    if not args.db.is_file() or not args.manifest.is_file():
        raise ValueError('Both the SQLite database and the authoritative team manifest are required.')
    if args.permutations < 0 or args.audit_per_class < 0 or args.expected_contents < 1:
        raise ValueError('Permutations and audit size must be nonnegative; expected contents must be positive.')
    ids=[s.strip() for s in args.manifest.read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    if len(ids)!=args.expected_contents or len(set(ids))!=len(ids) or not all(re.fullmatch('[0-9a-f]{40}',s) for s in ids):
        raise ValueError(f'Manifest must contain exactly {args.expected_contents:,} distinct lowercase 40-character hashes, one per line.')
    con=sqlite3.connect(args.db.resolve().as_uri()+'?mode=ro',uri=True)
    con.row_factory=sqlite3.Row
    required={'artifacts':{'file_sha','repo_full_name','path','filename','dedup_primary','frontmatter_valid','name','content'},
              'repos':{'full_name','language','owner','is_fork'}}
    for table,fields in required.items():
        actual={r['name'] for r in con.execute(f'PRAGMA table_info({table})')}
        if fields-actual: raise ValueError(f'{table} missing columns: {sorted(fields-actual)}')
    con.execute('CREATE TEMP TABLE selected(file_sha TEXT PRIMARY KEY)')
    con.executemany('INSERT INTO selected VALUES (?)',[(s,) for s in ids])
    con.execute('''CREATE TEMP TABLE occ AS SELECT a.file_sha,a.repo_full_name,a.path,a.filename,a.dedup_primary,a.frontmatter_valid,a.name
                    FROM artifacts a JOIN selected s ON a.file_sha=s.file_sha''')
    found={r[0] for r in con.execute('SELECT DISTINCT file_sha FROM occ')}
    missing=set(ids)-found
    if missing: raise ValueError(f'{len(missing):,} manifest hashes are absent from the database; examples: {sorted(missing)[:5]}. Obtain the team-approved snapshot.')
    if not args.allow_source_superset:
        extra=con.execute('SELECT COUNT(*) FROM artifacts a LEFT JOIN selected s ON a.file_sha=s.file_sha WHERE s.file_sha IS NULL').fetchone()[0]
        if extra: raise ValueError(f'Database has {extra:,} occurrences outside the team manifest. Do not mix snapshots. Use --allow-source-superset only for an approved larger source.')
    if con.execute("SELECT COUNT(*) FROM occ WHERE repo_full_name IS NULL OR trim(repo_full_name)='' OR path IS NULL OR trim(path)='' ").fetchone()[0]:
        raise ValueError('Selected occurrence has missing repository or path.')
    if con.execute('SELECT 1 FROM occ GROUP BY repo_full_name,path HAVING COUNT(*)>1 LIMIT 1').fetchone():
        raise ValueError('Duplicate repository/path keys in selected source.')
    if con.execute('SELECT 1 FROM occ GROUP BY file_sha HAVING SUM(CASE WHEN dedup_primary=1 THEN 1 ELSE 0 END)<>1 LIMIT 1').fetchone():
        raise ValueError('Each selected hash must have exactly one representative; snapshot may be incomplete.')
    con.execute('CREATE TEMP TABLE host AS SELECT DISTINCT repo_full_name FROM occ')
    if con.execute('SELECT 1 FROM repos r JOIN host h ON h.repo_full_name=r.full_name GROUP BY r.full_name HAVING COUNT(*)>1 LIMIT 1').fetchone():
        raise ValueError('Duplicate repository metadata keys.')
    meta={r['repo_full_name']:(clean(r['language']),clean(r['owner']),r['is_fork']) for r in con.execute('''SELECT h.repo_full_name,r.language,r.owner,r.is_fork FROM host h LEFT JOIN repos r ON h.repo_full_name=r.full_name''')}
    unmatched=con.execute('SELECT COUNT(*) FROM host h LEFT JOIN repos r ON h.repo_full_name=r.full_name WHERE r.full_name IS NULL').fetchone()[0]
    links=defaultdict(set); exact_links=defaultdict(set); reps={}; raw_count=Counter()
    for r in con.execute('SELECT * FROM occ ORDER BY file_sha,repo_full_name,path'):
        s,repo=r['file_sha'],r['repo_full_name']; links[s].add(repo); raw_count[s]+=1
        if r['filename']=='SKILL.md': exact_links[s].add(repo)
        if r['dedup_primary']==1: reps[s]=dict(r)
    rows=[]
    for s in sorted(links):
        row=describe(links[s],meta)
        row.update(file_sha=s,occurrences=raw_count[s],valid_frontmatter=int(reps[s]['frontmatter_valid']==1),
                   any_exact_filename=int(bool(exact_links[s])))
        rows.append(row)
    # Independent SQL aggregation, not reusing the Python classification logic.
    sql='''WITH edges AS (SELECT DISTINCT file_sha,repo_full_name FROM occ),
            stats AS (SELECT e.file_sha,COUNT(*) n,COUNT(NULLIF(TRIM(r.language),'')) k,
            COUNT(DISTINCT NULLIF(TRIM(r.language),'')) d FROM edges e LEFT JOIN repos r ON e.repo_full_name=r.full_name GROUP BY e.file_sha)
            SELECT file_sha,n,k,d,CASE WHEN n<2 THEN 'not_reused' WHEN d>=2 THEN 'cross' WHEN k=n AND d=1 THEN 'same' ELSE 'uncertain' END cls FROM stats'''
    sqlrows={r['file_sha']:(r['n'],r['k'],r['d'],r['cls']) for r in con.execute(sql)}
    for r in rows:
        if sqlrows[r['file_sha']]!=(r['repo_count'],r['known_language_repos'],r['distinct_languages'],r['classification']):
            raise ValueError(f'Independent SQL validation failed for {r["file_sha"]}. Check whitespace/metadata.')
    reused=[r for r in rows if r['repo_count']>=2]
    main=summarize('primary',rows)
    if sum(main[k] for k in CLASSES)!=len(reused): raise AssertionError('Class totals do not match.')
    for expected,actual,label in [(args.expect_occurrences,sum(raw_count.values()),'occurrences'),(args.expect_repos,len(meta),'repositories'),(args.expect_reused,len(reused),'reused skills')]:
        if expected is not None and expected!=actual: raise ValueError(f'Team expected {expected} {label}; found {actual}. Resolve discrepancy before reporting.')
    out=args.out
    if out.exists() and any(out.iterdir()): raise ValueError(f'Output directory {out} is not empty. Use a new directory to prevent stale mixed results.')
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'per_skill.csv',list(rows[0]),rows)
    write_csv(out/'classification.csv',['classification','count','pct_of_reused'],[dict(classification=k,count=main[k],pct_of_reused=pct(main[k],len(reused))) for k in CLASSES])
    bins=[summarize(b,[r for r in reused if bucket(r['repo_count'])==b]) for b in BUCKETS]
    bins=[r for r in bins if r['reused_skills']]
    write_csv(out/'reuse_by_repo_count.csv',list(main),bins)
    # Sensitivity changes are specified explicitly; each denominator is recomputed.
    sensitivity=[main,
        summarize('valid frontmatter + any exact SKILL.md (all links retained)',[r for r in rows if r['valid_frontmatter'] and r['any_exact_filename']]),
        summarize('valid frontmatter + exact SKILL.md links only',[describe(exact_links[r['file_sha']],meta) for r in rows if r['valid_frontmatter'] and exact_links[r['file_sha']]]),
        summarize('at least two known owners',[r for r in reused if r['known_owners']>=2]),
        summarize('complete language metadata among reused',[r for r in reused if not r['missing_language_repos']])]
    repo_degree=Counter(repo for s in links for repo in links[s])
    for threshold in (10,50):
        sensitivity.append(summarize(f'exclude repos with >= {threshold} distinct sampled contents',
                           [describe(links[s]-{r for r in links[s] if repo_degree[r]>=threshold},meta) for s in links]))
    sensitivity.append(summarize('known non-fork repos only',[describe({r for r in links[s] if meta[r][2]==0},meta) for s in links]))
    write_csv(out/'sensitivity.csv',list(main),sensitivity)
    language_sets=defaultdict(set); pair_counts=Counter()
    for r in reused:
        ls=sorted({meta[repo][0] for repo in links[r['file_sha']] if meta[repo][0] is not None})
        for l in ls: language_sets[l].add(r['file_sha'])
        pair_counts.update(combinations(ls,2))
    pairs=[]
    for (a,b),v in sorted(pair_counts.items(),key=lambda x:(-x[1],x[0])):
        na,nb=len(language_sets[a]),len(language_sets[b]); union=na+nb-v
        pairs.append(dict(language_a=a,language_b=b,shared_skills=v,skills_with_a=na,skills_with_b=nb,
                          union_skills=union,jaccard_pct=pct(v,union),pct_of_confirmed_cross=pct(v,main['cross'])))
    pair_fields=['language_a','language_b','shared_skills','skills_with_a','skills_with_b','union_skills','jaccard_pct','pct_of_confirmed_cross']
    write_csv(out/'language_pairs.csv',pair_fields,pairs)
    language_rows=[]
    cross_ids={r['file_sha'] for r in reused if r['classification']=='cross'}
    lang_repos=Counter(v[0] for v in meta.values() if v[0] is not None)
    for l,ss in sorted(language_sets.items(),key=lambda x:(-len(x[1]),x[0])):
        language_rows.append(dict(language=l,sample_repositories=lang_repos[l],reused_skills_with_language=len(ss),
                                  confirmed_cross_skills_with_language=len(ss&cross_ids),cross_share_pct=pct(len(ss&cross_ids),len(ss))))
    write_csv(out/'languages.csv',['language','sample_repositories','reused_skills_with_language','confirmed_cross_skills_with_language','cross_share_pct'],language_rows)
    null=randomization(reused,links,meta,args.permutations,args.seed)
    null_fields=['repo_count_group','reused_skills','observed_cross','observed_pct','null_mean_pct','null_p025_pct','null_p975_pct','observed_minus_null_pp','two_sided_mc_p','permutations','seed','known_repos_shuffled']
    write_csv(out/'randomization.csv',null_fields,null)
    # Reproducible stratified audit; hashes checked from stored representative bytes.
    audit_rng=random.Random(args.seed)
    audit=[]; audit_links=[]
    for k in CLASSES:
        pool=[r for r in reused if r['classification']==k]
        for r in audit_rng.sample(pool,min(args.audit_per_class,len(pool))):
            s=r['file_sha']; rep=reps[s]
            content=con.execute('SELECT content FROM artifacts WHERE file_sha=? AND dedup_primary=1',(s,)).fetchone()[0]
            blob=content.encode('utf-8') if isinstance(content,str) else content
            hash_ok=None if blob is None else hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()==s
            audit.append(dict(file_sha=s,classification=k,repo_count=r['repo_count'],languages=r['languages'],
                              missing_language_repos=r['missing_language_repos'],representative_repo=rep['repo_full_name'],
                              representative_path=rep['path'],skill_name=rep['name'],valid_frontmatter=r['valid_frontmatter'],
                              representative_git_hash_matches=hash_ok,manual_classification='',manual_agent_skill='',review_notes=''))
            for repo in sorted(links[s]):
                audit_links.append(dict(file_sha=s,repository=repo,primary_language=meta[repo][0],owner=meta[repo][1]))
    audit_fields=['file_sha','classification','repo_count','languages','missing_language_repos','representative_repo','representative_path','skill_name','valid_frontmatter','representative_git_hash_matches','manual_classification','manual_agent_skill','review_notes']
    write_csv(out/'audit_cases.csv',audit_fields,audit)
    write_csv(out/'audit_repo_links.csv',['file_sha','repository','primary_language','owner'],audit_links)
    con.close()
    manifest_normalized_hash=hashlib.sha256(('\n'.join(sorted(ids))+'\n').encode()).hexdigest()
    coverage=dict(distinct_contents=len(rows),occurrences=sum(raw_count.values()),repositories=len(meta),
                  distinct_content_repo_links=sum(r['repo_count'] for r in rows),
                  duplicate_paths_beyond_one_per_content_repo=sum(raw_count.values())-sum(r['repo_count'] for r in rows),
                  unmatched_repository_metadata=unmatched,repositories_missing_language=sum(v[0] is None for v in meta.values()),
                  repository_missing_language_pct=pct(sum(v[0] is None for v in meta.values()),len(meta)),
                  reused_content_repo_links=sum(r['repo_count'] for r in reused),
                  reused_links_missing_language=sum(r['missing_language_repos'] for r in reused),
                  reused_skills_with_any_missing_language=sum(r['missing_language_repos']>0 for r in reused),
                  reused_skills_with_two_known_languages_and_different_known_owners=sum(r['cross_owner_language'] for r in reused),
                  reused_skills_with_multiple_known_owners=sum(r['known_owners']>=2 for r in reused),
                  audit_cases=len(audit),audit_hash_matches=sum(r['representative_git_hash_matches'] is True for r in audit),
                  audit_hash_mismatches=sum(r['representative_git_hash_matches'] is False for r in audit),
                  audit_hash_unavailable=sum(r['representative_git_hash_matches'] is None for r in audit))
    provenance=dict(source_id=args.source_id,source_file=args.db.name,database_sha256=sha256(args.db),
                    manifest_file=args.manifest.name,manifest_file_sha256=sha256(args.manifest),
                    sorted_manifest_sha256=manifest_normalized_hash,analysis_script_sha256=sha256(Path(__file__)),
                    expected_contents=args.expected_contents,allow_source_superset=args.allow_source_superset,
                    seed=args.seed,permutations=args.permutations,audit_per_class=args.audit_per_class,python=platform.python_version(),
                    sqlite=sqlite3.sqlite_version,numpy=np.__version__,matplotlib=matplotlib.__version__)
    result=dict(provenance=provenance,coverage=coverage,primary=main,by_repository_count=bins,sensitivity=sensitivity,
                top_language_pairs=pairs[:12],randomization=null,
                validation={'manifest_hashes_found':len(found),'representative_per_hash_check':'pass','independent_sql_per_skill_check':'pass',
                            'snapshot_completeness':'Requires team-approved data provenance; manifest membership alone cannot prove every source occurrence retained.',
                            'manual_review':'pending until reviewer fills audit_cases.csv'})
    (out/'summary.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    report=['CS520 RQ2 — fixed shared sample results','Source: '+args.source_id,
            f'Manifest sorted SHA256: {manifest_normalized_hash}',
            '\nCOVERAGE']+[f'{k}: {v}' for k,v in coverage.items()]
    report+=['\nPRIMARY']+[f'{k}: {v}' for k,v in main.items()]
    report+=['\nSENSITIVITY']+[f"{r['analysis']}: n={r['reused_skills']}, cross={r['cross']}, same={r['same']}, uncertain={r['uncertain']}, cross/all={r['cross_all_pct']}%, bounds=[{r['cross_all_pct']}, {r['cross_upper_pct']}]%, cross/classified={r['cross_classified_pct']}%" for r in sensitivity]
    report+=['\nREPOSITORY REACH']+[f"{r['analysis']}: n={r['reused_skills']}, cross/all={r['cross_all_pct']}%, uncertain={r['uncertain_pct']}%" for r in bins]
    report+=['\nLANGUAGE PAIRS (overlapping counts)']+[f"{r['language_a']} + {r['language_b']}: {r['shared_skills']} shared, Jaccard={r['jaccard_pct']}%" for r in pairs[:12]]
    report+=['\nEXPLORATORY RANDOMIZATION BASELINE']+[str(r) for r in null]
    report+=['\nVALIDATION: manifest membership, unique repo/path, one representative per content, and independent SQL classifications passed.',
             'Manual audit is pending. Verify source snapshot and occurrence completeness with team data README.',
             'Primary result is descriptive for a fixed sample; no population significance claim. Missing-data bounds are not confidence intervals.',
             'Randomization holds repository graph and missingness fixed and shuffles known labels among reused-skill repositories. Null is stylized; no causal inference or population generalization.',
             'Pair counts overlap and reflect language prevalence. Cross-owner evidence does not establish independent development or transfer.',
             'Matching content hashes measure identical file bytes, not bundled assets or actual usage.']
    (out/'summary.txt').write_text('\n'.join(report)+'\n',encoding='utf-8')
    figures(out,main,pairs,bins,null)
    print('\n'.join(report))
    print(f'\nSaved: {out.resolve()}')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--source-id',required=True,help='Team-approved snapshot identifier (commit/release and source URL).')
    p.add_argument('--out',type=Path,default=Path('rq2/results'))
    p.add_argument('--expected-contents',type=int,default=13000,help='Default team cohort; only change for tests or explicit team agreement.')
    p.add_argument('--expect-occurrences',type=int)
    p.add_argument('--expect-repos',type=int)
    p.add_argument('--expect-reused',type=int)
    p.add_argument('--allow-source-superset',action='store_true',help='Explicitly permit a larger approved SQLite snapshot; only manifest hashes are analyzed.')
    p.add_argument('--permutations',type=int,default=999)
    p.add_argument('--seed',type=int,default=SEED)
    p.add_argument('--audit-per-class',type=int,default=5)
    args=p.parse_args()
    try: analyze(args)
    except (ValueError,sqlite3.Error,OSError) as ex: p.exit(1,f'ERROR: {ex}\n')

if __name__=='__main__': main()
