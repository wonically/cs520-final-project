#!/usr/bin/env python3
"""RQ2 extension: repository influence, conditional shuffle, and local review packets.
Run alongside analyze.py; reads the verified baseline without modifying it.
"""
import argparse, csv, json, sqlite3
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import analyze as base
import matplotlib.pyplot as plt


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--permutations',type=int,default=999)
    a=p.parse_args()
    if a.permutations<1: p.error('permutations must be positive')
    old=json.loads((a.baseline/'summary.json').read_text())
    assert base.sha256(a.db)==old['provenance']['database_sha256'], 'Database checksum mismatch'
    assert base.sha256(a.manifest)==old['provenance']['manifest_file_sha256'], 'Manifest checksum mismatch'
    ids=set(a.manifest.read_text(encoding='utf-8-sig').split())
    con=sqlite3.connect(a.db.resolve().as_uri()+'?mode=ro',uri=True)
    con.row_factory=sqlite3.Row
    con.execute('CREATE TEMP TABLE selected(file_sha TEXT PRIMARY KEY)')
    con.executemany('INSERT INTO selected VALUES (?)',[(s,) for s in sorted(ids)])
    links=defaultdict(set)
    paths=defaultdict(list)
    for r in con.execute('SELECT a.file_sha,a.repo_full_name,a.path FROM artifacts a JOIN selected s ON a.file_sha=s.file_sha ORDER BY a.file_sha,a.repo_full_name,a.path'):
        links[r[0]].add(r[1]); paths[r[0],r[1]].append(r[2])
    assert set(links)==ids
    hosts=set().union(*links.values())
    meta={r[0]:(base.clean(r[1]),base.clean(r[2]),r[3]) for r in con.execute('SELECT full_name,language,owner,is_fork FROM repos') if r[0] in hosts}
    for r in hosts: meta.setdefault(r,(None,None,None))
    def rows_for(removed):
        ll={s:rs-removed for s,rs in links.items()}
        rows=[dict(base.describe(rs,meta),file_sha=s) for s,rs in sorted(ll.items())]
        return ll,rows
    _,primary=rows_for(set())
    main_stats=base.summarize('primary',primary)
    for k in ('reused_skills','cross','same','uncertain'): assert main_stats[k]==old['primary'][k],k
    if a.out.exists() and any(a.out.iterdir()): p.error('output directory not empty; choose a new one')
    a.out.mkdir(parents=True,exist_ok=True)
    degree=Counter(r for rs in links.values() for r in rs)
    ordered=sorted(degree,key=lambda r:(-degree[r],r))
    reused={x['file_sha'] for x in primary if x['repo_count']>=2}
    cross={x['file_sha'] for x in primary if x['classification']=='cross'}
    repo_reused=defaultdict(set); repo_cross=defaultdict(set)
    for s in reused:
        for r in links[s]: repo_reused[r].add(s)
    for s in cross:
        for r in links[s]: repo_cross[r].add(s)
    pairs=[('HTML','Vue'),('HTML','Python'),('Python','TypeScript')]
    def pair_sets(ll,rows):
        out={pair:set() for pair in pairs}
        for x in rows:
            if x['repo_count']<2: continue
            s=x['file_sha']; ls={meta[r][0] for r in ll[s]}
            for pair in pairs:
                if set(pair)<=ls: out[pair].add(s)
        return out
    original_pairs=pair_sets(links,primary)
    repo_rows=[]
    for r in ordered[:30]:
        ll,rr=rows_for({r}); stats=base.summarize('remove_one',rr); ps=pair_sets(ll,rr)
        repo_rows.append(dict(repository=r,language=meta[r][0],sampled_contents=degree[r],reused_contents=len(repo_reused[r]),cross_contents=len(repo_cross[r]),cross_lost=main_stats['cross']-stats['cross'],remaining_reused=stats['reused_skills'],remaining_cross_pct=stats['cross_all_pct'],html_vue_lost=len(original_pairs[pairs[0]])-len(ps[pairs[0]]),repository_review='',review_evidence=''))
    base.write_csv(a.out/'top_repository_influence.csv',list(repo_rows[0]),repo_rows)
    scenarios=[('primary',set())]+[(f'remove_top_{k}',set(ordered[:k])) for k in (1,5,10,20)]+[(f'exclude_degree_ge_{k}',{r for r in hosts if degree[r]>=k}) for k in (10,50)]
    results=[]; pair_rows=[]
    for label,removed in scenarios:
        ll,rr=rows_for(removed); stats=base.summarize(label,rr)
        reused_rows=[x for x in rr if x['repo_count']>=2]
        null=base.randomization(reused_rows,ll,meta,a.permutations,base.SEED)
        n=null[0] if null else {}
        affected=set().union(*(repo_cross[r] for r in removed)) if removed else set()
        results.append(dict(analysis=label,removed_repos=len(removed),baseline_cross_touching_removed=len(affected),remaining_reused=stats['reused_skills'],cross=stats['cross'],same=stats['same'],uncertain=stats['uncertain'],cross_pct=stats['cross_all_pct'],upper_pct=stats['cross_upper_pct'],null_mean_pct=n.get('null_mean_pct'),null_p025_pct=n.get('null_p025_pct'),null_p975_pct=n.get('null_p975_pct'),delta_pp=n.get('observed_minus_null_pp'),exploratory_p=n.get('two_sided_mc_p')))
        for pair,ss in pair_sets(ll,rr).items():
            pair_rows.append(dict(analysis=label,language_a=pair[0],language_b=pair[1],shared_skills=len(ss),baseline_shared=len(original_pairs[pair]),lost=len(original_pairs[pair])-len(ss)))
    base.write_csv(a.out/'repository_sensitivity.csv',list(results[0]),results)
    base.write_csv(a.out/'pair_sensitivity.csv',list(pair_rows[0]),pair_rows)
    # Existing seeded audit sample; reviewer independently inspects the stored snapshot.
    audit=list(csv.DictReader((a.baseline/'audit_cases.csv').open(newline='',encoding='utf-8')))
    review=[]; packet=[]
    for i,x in enumerate(audit,1):
        s=x['file_sha']; r=con.execute('SELECT content,name,path,repo_full_name FROM artifacts WHERE file_sha=? AND dedup_primary=1',(s,)).fetchone()
        content=r[0] or ''; content=content.decode('utf-8',errors='replace') if isinstance(content,bytes) else content
        packet.extend([f'CASE {i:02d} | {s}',f'Representative: {r[3]} / {r[2]}','Repository evidence:'])
        for host in sorted(links[s]): packet.append(f'  {host} | {meta[host][0] or "UNKNOWN"} | {len(paths[s,host])} path(s)')
        packet.extend(['--- STORED REPRESENTATIVE CONTENT ---',content,'\n'+'='*70+'\n'])
        review.append(dict(case=i,file_sha=s,manual_classification='',agent_skill_yes_no_unclear='',topic='',notes=''))
    (a.out/'audit_packet_LOCAL_ONLY.txt').write_text('\n'.join(packet),encoding='utf-8')
    base.write_csv(a.out/'manual_review.csv',list(review[0]),review)
    con.close()
    fig,ax=plt.subplots(figsize=(10,5)); labels=[r['analysis'].replace('remove_top_','Top ').replace('exclude_degree_ge_','Degree ≥ ') for r in results]; xx=range(len(results))
    ax.plot(xx,[r['cross_pct'] for r in results],'o-',label='Observed'); ax.plot(xx,[r['null_mean_pct'] for r in results],'s--',label='Shuffled mean'); ax.set_xticks(list(xx),labels,rotation=20,ha='right'); ax.set_ylim(0,100); ax.set_ylabel('Confirmed cross-language share (%)'); ax.set_title('Sensitivity to removal of high-degree repositories'); ax.legend(); fig.tight_layout(); fig.savefig(a.out/'repository_sensitivity.png',dpi=200); plt.close(fig)
    summary={'database_sha256':old['provenance']['database_sha256'],'manifest_sha256':old['provenance']['manifest_file_sha256'],'script_sha256':base.sha256(Path(__file__)),'seed':base.SEED,'permutations':a.permutations,'scenarios':results,'pair_sensitivity':pair_rows,'top_repositories':repo_rows[:10],'manual_review':'pending; reviewer must fill manual_review.csv','notes':'Degree is distinct sampled contents, not total repository size. Removal is exploratory, changes denominators and may change reuse eligibility. Repository names do not establish collection/mirror status. Sensitivity p-values are exploratory, not multiple confirmatory tests.'}
    (a.out/'extended_summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:summary[k] for k in ('scenarios','top_repositories','notes')},indent=2)); print('Saved',a.out)

if __name__=='__main__': main()
