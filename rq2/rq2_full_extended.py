"""Additional full-data RQ2 sensitivity analyses; run alongside rq2_full_analysis.py."""
import argparse, json, time, platform
from pathlib import Path
import numpy as np
from rq2_full_analysis import CLASS_SQL, EXPECTED, summarize, rows, one, write_csv, digest, permute, self_test


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=Path('data-full'))
    p.add_argument('--out',type=Path,default=Path('rq2/out_extended'))
    p.add_argument('--baseline',type=Path,default=Path('rq2/out_9999'))
    p.add_argument('--memory',default='6GB'); p.add_argument('--threads',type=int,default=8)
    p.add_argument('--permutations',type=int,default=999); p.add_argument('--seed',type=int,default=520)
    p.add_argument('--self-test',action='store_true'); a=p.parse_args()
    if a.self_test: self_test(); return
    if a.threads<1 or a.permutations<1: p.error('positive threads and permutations required')
    import duckdb
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    start=time.perf_counter()
    baseline=json.loads((a.baseline/'summary.json').read_text(encoding='utf-8'))
    revision=(a.data/'revision.txt').read_text().strip()
    if baseline['revision']!=revision or baseline['scope']!='full July 2026 snapshot': raise RuntimeError('Baseline scope/revision mismatch')
    if baseline['randomization']['permutations']!=9999: raise RuntimeError('Expected completed 9999-permutation baseline')
    if a.out.exists() and any(a.out.iterdir()): raise RuntimeError('Use fresh output directory')
    a.out.mkdir(parents=True,exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory(prefix='rq2-extended-') as temp:
        c=duckdb.connect(); c.execute('SET memory_limit=?',[a.memory]); c.execute('SET threads=?',[a.threads]); c.execute('SET temp_directory=?',[Path(temp).as_posix()]); c.execute('SET preserve_insertion_order=false')
        art=sorted((a.data/'artifacts').glob('*.parquet')); rep=sorted((a.data/'repos').glob('*.parquet'))
        if len(art)!=31 or len(rep)!=1: raise RuntimeError('Wrong shard counts')
        quote=lambda s: "'"+str(s).replace("'","''")+"'"
        files=lambda ps:'['+','.join(quote(x.resolve().as_posix()) for x in ps)+']'
        c.execute(f'CREATE VIEW artifacts AS SELECT file_sha,repo_full_name,filename,frontmatter_valid,dedup_primary,content_sha_ok FROM read_parquet({files(art)})')
        c.execute(f"CREATE TEMP TABLE repos AS SELECT full_name AS repo,NULLIF(trim(language),'') AS language,NULLIF(trim(owner),'') AS owner,is_fork FROM read_parquet({files(rep)})")
        c.execute('CREATE TEMP TABLE all_links AS SELECT DISTINCT a.file_sha,a.repo_full_name AS repo,r.language FROM artifacts a LEFT JOIN repos r ON a.repo_full_name=r.repo')
        c.execute('CREATE TEMP TABLE links AS SELECT * FROM all_links')
        c.execute('CREATE TEMP TABLE classified AS '+CLASS_SQL.format(where=''))
        base=summarize(c,'classified','primary')
        for k in ('reused','cross','same','uncertain'):
            if base[k]!=baseline['primary'][k]: raise RuntimeError(f'Baseline mismatch: {k}')
        if one(c,'SELECT count(*) FROM links')!=EXPECTED['links']: raise RuntimeError('Link count mismatch')
        c.execute('CREATE TEMP TABLE degrees AS SELECT repo,count(*) AS degree,row_number() OVER(ORDER BY count(*) DESC,repo) AS rank FROM all_links GROUP BY repo')
        results=[base]
        # Content-level owner restriction retains all links, including unknown owner links.
        c.execute('CREATE TEMP TABLE subset AS SELECT cl.* FROM classified cl JOIN (SELECT l.file_sha FROM links l JOIN repos r USING(repo) GROUP BY l.file_sha HAVING count(DISTINCT r.owner)>=2) o USING(file_sha)')
        results.append(summarize(c,'subset','multiple_known_owners'))
        # Direct evidence: two known owners AND two known languages on the same pair of repositories.
        direct=one(c,"""WITH valid AS (SELECT l.file_sha,l.language,r.owner FROM links l JOIN repos r USING(repo) JOIN classified cl USING(file_sha) WHERE l.language IS NOT NULL AND r.owner IS NOT NULL) SELECT count(*) FROM (SELECT file_sha FROM valid GROUP BY file_sha HAVING count(DISTINCT language)>=2 AND count(DISTINCT owner)>=2)""")
        c.execute('CREATE OR REPLACE TEMP TABLE subset AS SELECT cl.* FROM classified cl JOIN (SELECT file_sha FROM artifacts GROUP BY file_sha HAVING count(*) FILTER(WHERE filename=\'SKILL.md\')>0 AND count(*) FILTER(WHERE dedup_primary=1 AND frontmatter_valid=1)>0) s USING(file_sha)')
        results.append(summarize(c,'subset','strict_content_representative_frontmatter_and_any_exact_filename'))
        # Stronger link-level rule: require both predicates on each retained occurrence.
        c.execute("CREATE TEMP TABLE strict_links AS SELECT DISTINCT a.file_sha,a.repo_full_name AS repo,r.language FROM artifacts a JOIN repos r ON a.repo_full_name=r.repo WHERE a.filename='SKILL.md' AND a.frontmatter_valid=1")
        c.execute('CREATE OR REPLACE TEMP TABLE subset AS '+CLASS_SQL.format(where='').replace('FROM links','FROM strict_links'))
        results.append(summarize(c,'subset','strict_occurrence_filename_and_frontmatter'))
        c.execute('CREATE OR REPLACE TEMP TABLE subset AS '+CLASS_SQL.format(where='WHERE repo IN (SELECT repo FROM repos WHERE is_fork=0)'))
        results.append(summarize(c,'subset','known_nonfork_links'))
        c.execute('CREATE OR REPLACE TEMP TABLE subset AS SELECT * FROM classified WHERE missing=0')
        results.append(summarize(c,'subset','complete_language_metadata'))
        write_csv(a.out/'population_sensitivity.csv',results)
        print('Population sensitivity complete',flush=True)
        def pairs():
            return rows(c,"""WITH sl AS (SELECT DISTINCT l.file_sha,l.language FROM links l JOIN classified USING(file_sha) WHERE l.language IS NOT NULL) SELECT a.language AS language_a,b.language AS language_b,count(*) AS shared FROM sl a JOIN sl b ON a.file_sha=b.file_sha AND a.language<b.language GROUP BY 1,2 ORDER BY shared DESC,1,2""")
        original=pairs(); pair_results=[]; random_results=[]; draw_results=[]; removed=[]
        for k in (1,5,10,20):
            tick=time.perf_counter(); print(f'Remove top {k}: rebuilding and permuting',flush=True)
            c.execute(f'CREATE OR REPLACE TEMP TABLE links AS SELECT * FROM all_links WHERE repo NOT IN (SELECT repo FROM degrees WHERE rank<={k})')
            c.execute('CREATE OR REPLACE TEMP TABLE classified AS '+CLASS_SQL.format(where=''))
            s=summarize(c,'classified',f'remove_top_{k}'); removed.append(s)
            expected=next(x for x in baseline['sensitivity'] if x['analysis']==s['analysis'])
            if any(s[f]!=expected[f] for f in ('reused','cross','same','uncertain')): raise RuntimeError('Removal baseline mismatch')
            after={(r['language_a'],r['language_b']):r['shared'] for r in pairs()}
            for r in original:
                n=after.get((r['language_a'],r['language_b']),0)
                pair_results.append(dict(removed_top=k,**r,remaining_shared=n,reduction_pct=100*(r['shared']-n)/r['shared']))
            c.execute('DROP TABLE IF EXISTS perm_repos')
            result,draws=permute(c,a.permutations,a.seed)
            random_results.append(dict(analysis=s['analysis'],reused=s['reused'],**result,elapsed_seconds=time.perf_counter()-tick))
            draw_results.extend(dict(analysis=s['analysis'],draw=i+1,cross_pct=float(v)) for i,v in enumerate(draws))
            write_csv(a.out/'removal_randomization.csv',random_results); write_csv(a.out/'removal_randomization_draws.csv',draw_results); write_csv(a.out/'pair_sensitivity.csv',pair_results)
        c.close()
    import csv
    with (a.baseline/'randomization_draws.csv').open(newline='',encoding='utf-8') as f: draws=np.array([float(r['cross_pct']) for r in csv.DictReader(f)])
    if len(draws)!=9999: raise RuntimeError('Incomplete baseline draws')
    fig,ax=plt.subplots(figsize=(9,5)); ax.hist(draws,bins=40,label='Randomized rates'); ax.axvline(base['cross_pct'],color='darkorange',linewidth=2,label='Observed'); ax.axvline(draws.mean(),color='black',linestyle='--',label='Null mean'); ax.set(xlabel='Confirmed cross-language reuse (%)',ylabel='Permutation count',title='Repository-label randomization — 306,088 reused contents'); ax.legend(); fig.tight_layout(); fig.savefig(a.out/'randomization_distribution.png',dpi=180); plt.close(fig)
    summary=dict(revision=revision,primary=base,population_sensitivity=results,direct_cross_language_and_owner=direct,removal_randomization=random_results,settings=dict(memory=a.memory,threads=a.threads,permutations=a.permutations,seed=a.seed),versions=dict(python=platform.python_version(),duckdb=duckdb.__version__,numpy=np.__version__,matplotlib=matplotlib.__version__),script_sha256=digest(Path(__file__)),base_script_sha256=digest(Path(__file__).with_name('rq2_full_analysis.py')),elapsed_seconds=time.perf_counter()-start)
    (a.out/'extended_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8'); print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__': main()
