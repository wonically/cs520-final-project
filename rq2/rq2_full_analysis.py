"""Full GitSkills RQ2. Run from team repository root. No skill text is read."""
import argparse, csv, hashlib, json, platform, sys, tempfile
from pathlib import Path
from collections import Counter
import numpy as np

CLASS_SQL = """SELECT file_sha, count(*) AS n_repos, count(DISTINCT language) AS n_languages,
 count(*)-count(language) AS missing,
 CASE WHEN count(DISTINCT language)>=2 THEN 'cross'
 WHEN count(DISTINCT language)=1 AND count(*)=count(language) THEN 'same'
 ELSE 'uncertain' END AS category
 FROM links {where} GROUP BY file_sha HAVING count(*)>=2"""
EXPECTED = {'occurrences':3797117,'contents':1877981,'repositories':282200,'metadata_rows':282200,'links':3127142,'reused':306088}
PILOT = {'occurrences':29786,'contents':13000,'repositories':11841,'links':23413,'reused':2854}

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024), b''): h.update(b)
    return h.hexdigest()

def write_csv(path, rows):
    if not rows: return
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n'); w.writeheader(); w.writerows(rows)

def rows(con, sql):
    cur=con.execute(sql); names=[d[0] for d in cur.description]; return [dict(zip(names,r)) for r in cur.fetchall()]

def one(con, sql): return con.execute(sql).fetchone()[0]

def summarize(con, table, name):
    c=dict(con.execute(f'SELECT category,count(*) FROM {table} GROUP BY category').fetchall())
    a,b,u=[int(c.get(k,0)) for k in ('cross','same','uncertain')]; n=a+b+u
    pct=lambda x: 100*x/n if n else None
    return dict(analysis=name,reused=n,cross=a,same=b,uncertain=u,cross_pct=pct(a),same_pct=pct(b),uncertain_pct=pct(u),upper_pct=pct(a+u),cross_classified_pct=100*a/(a+b) if a+b else None)

def permute(con, n, seed):
    # Only known-language repos participating in reused contents are exchangeable.
    # Missing links stay missing; a cross classification needs >=2 known labels.
    con.execute('CREATE TEMP TABLE perm_repos AS SELECT repo, min(language) AS language, row_number() OVER (ORDER BY repo)-1 AS rid FROM links JOIN classified USING(file_sha) WHERE language IS NOT NULL GROUP BY repo')
    a=con.execute('SELECT language FROM perm_repos ORDER BY rid').fetchnumpy()['language']
    _, labels=np.unique(a,return_inverse=True)
    edges=con.execute('SELECT l.file_sha, p.rid FROM links l JOIN classified c USING(file_sha) JOIN perm_repos p USING(repo) ORDER BY l.file_sha,p.rid').fetchnumpy()
    ids=edges['rid'].astype(np.int32); hashes=edges['file_sha']
    starts=np.r_[0,np.flatnonzero(hashes[1:]!=hashes[:-1])+1] if len(hashes) else np.array([],dtype=int)
    total=one(con,'SELECT count(*) FROM classified'); observed=one(con,"SELECT count(*) FROM classified WHERE category='cross'")
    def count(lab):
        if not len(starts): return 0
        v=lab[ids]; return int(np.count_nonzero(np.minimum.reduceat(v,starts)!=np.maximum.reduceat(v,starts)))
    if count(labels)!=observed: raise RuntimeError('Independent array classification disagrees with SQL')
    rng=np.random.default_rng(seed); null=np.empty(n,dtype=np.int64)
    for i in range(n):
        null[i]=count(rng.permutation(labels))
        if (i+1)%100==0: print(f'Permutations: {i+1}/{n}',flush=True)
    p=min(1,2*min((1+int((null<=observed).sum()))/(n+1),(1+int((null>=observed).sum()))/(n+1)))
    rates=100*null/total
    return dict(permutations=n,seed=seed,known_repos=len(labels),observed_pct=100*observed/total,null_mean_pct=float(rates.mean()),null_p025_pct=float(np.quantile(rates,.025)),null_p975_pct=float(np.quantile(rates,.975)),two_sided_mc_p=p),rates

def self_test():
    # SQL syntax/logic also tested with SQLite, independent of DuckDB availability.
    import sqlite3
    c=sqlite3.connect(':memory:'); c.execute('CREATE TABLE links(file_sha TEXT,repo TEXT,language TEXT)')
    c.executemany('INSERT INTO links VALUES(?,?,?)',[('a','r1','Python'),('a','r2','Go'),('a','r3',None),('b','r1','Python'),('b','r4','Python'),('c','r1','Python'),('c','r3',None),('d','r3',None),('d','r5',None),('e','r1','Python')])
    c.execute('CREATE TABLE classified AS '+CLASS_SQL.format(where=''))
    assert dict(c.execute('SELECT file_sha,category FROM classified'))=={'a':'cross','b':'same','c':'uncertain','d':'uncertain'}
    assert summarize(c,'classified','test')['cross_pct']==25
    assert dict(c.execute('SELECT file_sha,category FROM ('+CLASS_SQL.format(where="WHERE repo!='r2'")+')'))['a']=='uncertain'
    v=np.array([0,1,0,0,2]); starts=np.array([0,2,4]); assert np.count_nonzero(np.minimum.reduceat(v,starts)!=np.maximum.reduceat(v,starts))==1
    print('PASS: classification, missingness, singleton exclusion, repository removal, permutation counting')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--data',type=Path,default=Path('data-full')); p.add_argument('--out',type=Path,default=Path('rq2/out')); p.add_argument('--memory',default='4GB'); p.add_argument('--threads',type=int,default=4); p.add_argument('--permutations',type=int,default=0); p.add_argument('--seed',type=int,default=520); p.add_argument('--pilot-manifest',type=Path); p.add_argument('--self-test',action='store_true'); args=p.parse_args()
    if args.self_test: self_test(); return
    import duckdb
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    if args.permutations<0 or args.threads<1: p.error('invalid permutations or threads')
    art=sorted((args.data/'artifacts').glob('*.parquet')); rep=sorted((args.data/'repos').glob('*.parquet'))
    if len(art)!=31 or len(rep)!=1: raise RuntimeError(f'Expected 31 artifact and 1 repository shard, found {len(art)}, {len(rep)}')
    if args.out.exists() and any(args.out.iterdir()): raise RuntimeError('Use a fresh output directory; existing results will not be overwritten')
    args.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='rq2-duckdb-') as temp:
        con=duckdb.connect(); con.execute('SET memory_limit=?',[args.memory]); con.execute('SET threads=?',[args.threads]); con.execute('SET temp_directory=?',[Path(temp).as_posix()]); con.execute('SET preserve_insertion_order=false')
        quote=lambda s: "'"+str(s).replace("'","''")+"'"
        glob=lambda paths: '['+','.join(quote(x.resolve().as_posix()) for x in paths)+']'
        con.execute(f'CREATE VIEW artifacts AS SELECT file_sha,repo_full_name,path,dedup_primary FROM read_parquet({glob(art)})')
        con.execute(f'CREATE TEMP TABLE repos AS SELECT full_name AS repo,NULLIF(trim(language),\'\') AS language FROM read_parquet({glob(rep)})')
        if args.pilot_manifest:
            hashes=args.pilot_manifest.read_text(encoding='utf-8-sig').split(); assert len(hashes)==len(set(hashes))==13000
            con.execute('CREATE TEMP TABLE manifest(file_sha VARCHAR PRIMARY KEY)'); con.executemany('INSERT INTO manifest VALUES (?)',[(h,) for h in hashes]); con.execute('CREATE VIEW selected AS SELECT a.* FROM artifacts a JOIN manifest USING(file_sha)')
        else: con.execute('CREATE VIEW selected AS SELECT * FROM artifacts')
        print('Validating inputs and building distinct repository presences...',flush=True)
        coverage=rows(con,'SELECT count(*) AS occurrences,count(DISTINCT file_sha) AS contents,count(DISTINCT repo_full_name) AS repositories,count(*) FILTER(WHERE file_sha IS NULL OR repo_full_name IS NULL OR path IS NULL) AS missing_keys,count(*)-count(DISTINCT (repo_full_name,path)) AS duplicate_locations FROM selected')[0]
        coverage['metadata_rows']=one(con,'SELECT count(*) FROM repos'); coverage['duplicate_repo_metadata']=one(con,'SELECT count(*)-count(DISTINCT repo) FROM repos')
        coverage['bad_representative_groups']=one(con,'SELECT count(*) FROM (SELECT file_sha FROM selected GROUP BY file_sha HAVING count(*) FILTER(WHERE dedup_primary)=0 OR count(*) FILTER(WHERE dedup_primary)>1)')
        con.execute('CREATE TEMP TABLE links AS SELECT DISTINCT a.file_sha,a.repo_full_name AS repo,r.language FROM selected a LEFT JOIN repos r ON a.repo_full_name=r.repo')
        coverage['links']=one(con,'SELECT count(*) FROM links'); coverage['unmatched_repos']=one(con,'SELECT count(DISTINCT l.repo) FROM links l LEFT JOIN repos r USING(repo) WHERE r.repo IS NULL')
        con.execute('CREATE TEMP TABLE classified AS '+CLASS_SQL.format(where='')); coverage['reused']=one(con,'SELECT count(*) FROM classified')
        coverage['singleton_contents']=coverage['contents']-coverage['reused']; coverage['missing_language_repos']=one(con,'SELECT count(DISTINCT repo) FROM links WHERE language IS NULL'); coverage['reused_links']=one(con,'SELECT sum(n_repos) FROM classified'); coverage['reused_links_missing_language']=one(con,'SELECT sum(missing) FROM classified'); coverage['reused_contents_with_missing_language']=one(con,'SELECT count(*) FROM classified WHERE missing>0')
        expected=PILOT if args.pilot_manifest else EXPECTED
        failures={k:(coverage[k],v) for k,v in expected.items() if coverage[k]!=v}
        failures.update({k:coverage[k] for k in ('missing_keys','duplicate_locations','duplicate_repo_metadata','bad_representative_groups','unmatched_repos') if coverage[k]})
        print(json.dumps(coverage,indent=2),flush=True)
        if failures: raise RuntimeError(f'Validation failed: {failures}')
        base=summarize(con,'classified','primary'); print('PRIMARY:',base,flush=True)
        if args.pilot_manifest and [base[k] for k in ('cross','same','uncertain')]!=[1681,520,653]: raise RuntimeError('Pilot classifications differ from SQLite reference')
        # Independent existence-based check (min/max known labels), avoids counting distinct languages.
        check=one(con,"""SELECT count(*) FROM classified c JOIN (SELECT file_sha,CASE WHEN min(language)<>max(language) THEN 'cross' WHEN count(language)=count(*) THEN 'same' ELSE 'uncertain' END AS alt FROM links GROUP BY file_sha HAVING count(*)>=2) a USING(file_sha) WHERE c.category<>a.alt""")
        if check: raise RuntimeError('Independent SQL classification mismatch')
        write_csv(args.out/'classification.csv',[{'category':k,'count':base[k],'share_pct':base[k+'_pct']} for k in ('cross','same','uncertain')])
        print('Language overlap and repository concentration...',flush=True)
        con.execute('CREATE TEMP TABLE skill_languages AS SELECT DISTINCT l.file_sha,l.language FROM links l JOIN classified c USING(file_sha) WHERE l.language IS NOT NULL')
        pairs=rows(con,"""WITH counts AS (SELECT language,count(*) AS n FROM skill_languages GROUP BY language), pairs AS (SELECT a.language AS language_a,b.language AS language_b,count(*) AS shared FROM skill_languages a JOIN skill_languages b ON a.file_sha=b.file_sha AND a.language<b.language GROUP BY 1,2) SELECT p.*,100.0*shared/(a.n+b.n-shared) AS jaccard_pct FROM pairs p JOIN counts a ON p.language_a=a.language JOIN counts b ON p.language_b=b.language ORDER BY shared DESC,language_a,language_b""")
        write_csv(args.out/'language_pairs.csv',pairs)
        reach=rows(con,"""SELECT CASE WHEN n_repos=2 THEN '2' WHEN n_repos<=4 THEN '3-4' WHEN n_repos<=9 THEN '5-9' ELSE '10+' END AS repo_count_group,count(*) AS reused,count(*) FILTER(WHERE category='cross') AS cross,100.0*count(*) FILTER(WHERE category='cross')/count(*) AS cross_pct FROM classified GROUP BY 1 ORDER BY min(n_repos)"""); write_csv(args.out/'reach.csv',reach)
        con.execute('CREATE TEMP TABLE degrees AS SELECT repo,count(*) AS degree,row_number() OVER(ORDER BY count(*) DESC,repo) AS rank FROM links GROUP BY repo')
        top=rows(con,'SELECT d.repo,d.degree,d.rank,r.language FROM degrees d JOIN repos r USING(repo) ORDER BY rank LIMIT 30'); write_csv(args.out/'top_repositories.csv',top)
        sensitivities=[dict(base,removed_repos=0)]
        for k in (1,5,10,20):
            con.execute('CREATE OR REPLACE TEMP TABLE sensitivity AS '+CLASS_SQL.format(where=f'WHERE repo NOT IN (SELECT repo FROM degrees WHERE rank<={k})'))
            sensitivities.append(dict(summarize(con,'sensitivity',f'remove_top_{k}'),removed_repos=k))
        for k in (10,50):
            con.execute('CREATE OR REPLACE TEMP TABLE sensitivity AS '+CLASS_SQL.format(where=f'WHERE repo NOT IN (SELECT repo FROM degrees WHERE degree>={k})'))
            sensitivities.append(dict(summarize(con,'sensitivity',f'exclude_degree_ge_{k}'),removed_repos=one(con,f'SELECT count(*) FROM degrees WHERE degree>={k}')))
        write_csv(args.out/'repository_sensitivity.csv',sensitivities)
        complete=rows(con,"SELECT category,count(*) AS count FROM classified WHERE missing=0 GROUP BY category ORDER BY category"); write_csv(args.out/'complete_metadata.csv',complete)
        def bar(labels,values,title,file,ylabel='Confirmed cross-language (%)',horizontal=False):
            fig,ax=plt.subplots(figsize=(9,5)); bars=ax.barh(labels,values) if horizontal else ax.bar(labels,values); ax.bar_label(bars,fmt='%.1f' if ylabel.endswith('(%)') else '%.0f',padding=3); ax.set_title(title); (ax.set_xlabel if horizontal else ax.set_ylabel)(ylabel); ax.margins(y=.17) if not horizontal else ax.margins(x=.18); fig.tight_layout(); fig.savefig(args.out/file,dpi=160); plt.close(fig)
        bar(['Cross-language','Same-language','Uncertain'],[base[k+'_pct'] for k in ('cross','same','uncertain')],f'RQ2: {base["reused"]:,} reused contents','classification.png','Share of reused contents (%)')
        bar(['Original','Remove top 1','Remove top 5','Remove top 10','Remove top 20'],[x['cross_pct'] for x in sensitivities[:5]],'Repository concentration sensitivity','repository_sensitivity.png')
        if pairs:
            t=pairs[:10][::-1]; bar([x['language_a']+' / '+x['language_b'] for x in t],[x['shared'] for x in t],'Most frequent observed language pairs','language_pairs.png','Distinct shared contents',True)
        summary=dict(scope='pilot manifest' if args.pilot_manifest else 'full July 2026 snapshot',revision=(args.data/'revision.txt').read_text().strip() if (args.data/'revision.txt').exists() else None,coverage=coverage,primary=base,independent_sql_mismatches=check,sensitivity=sensitivities,complete_metadata=complete,randomization=None,versions={'python':platform.python_version(),'duckdb':duckdb.__version__,'numpy':np.__version__},script_sha256=digest(Path(__file__)))
        # Save descriptive results first, even if optional permutations are interrupted.
        def save(): (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
        save()
        print('Hashing source shards for replication...',flush=True)
        write_csv(args.out/'source_shards.csv',[dict(file=x.relative_to(args.data).as_posix(),bytes=x.stat().st_size,sha256=digest(x)) for x in art+rep]);
        if args.permutations:
            print('Running exploratory repository-label randomization...',flush=True); result,rates=permute(con,args.permutations,args.seed); summary['randomization']=result; write_csv(args.out/'randomization.csv',[result]); write_csv(args.out/'randomization_draws.csv',[{'draw':i+1,'cross_pct':float(v)} for i,v in enumerate(rates)]); save()
        con.close()
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__': main()
