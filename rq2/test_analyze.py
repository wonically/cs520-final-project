"""Synthetic smoke test; no network or empirical dataset required."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp); db=p/'fixture.db'; manifest=p/'manifest.txt'
    c=sqlite3.connect(db)
    c.executescript('CREATE TABLE artifacts(file_sha TEXT,repo_full_name TEXT,path TEXT,filename TEXT,dedup_primary INTEGER,frontmatter_valid INTEGER,name TEXT,content TEXT); CREATE TABLE repos(full_name TEXT,language TEXT,owner TEXT,is_fork INTEGER);')
    c.executemany('INSERT INTO repos VALUES (?,?,?,?)',[('a/1','Python','a',0),('b/2','TypeScript','b',0),('a/3','Python','a',0),('c/4','','c',0),('d/5',None,'d',1),('e/6','HTML','e',0)])
    groups=[['a/1','b/2','c/4'],['a/1','a/3'],['a/1','c/4'],['c/4','d/5'],['e/6'],['b/2','e/6'],['a/1','b/2','e/6','a/3']]
    ids=[]
    for i,rs in enumerate(groups):
        text=f'---\nname: skill{i}\n---\nExample skill {i}'; raw=text.encode()
        sha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(); ids.append(sha)
        for j,r in enumerate(rs):
            c.execute('INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?)',(sha,r,f'{i}/SKILL.md','SKILL.md',int(j==0),int(i!=3),f'skill{i}',text if j==0 else None))
        if i==0:
            c.execute('INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?)',(sha,rs[0],f'{i}/copy/SKILL.md','SKILL.md',0,0,None,None))
    c.commit(); c.close(); manifest.write_text('\n'.join(ids)+'\n')
    cmd=[sys.executable,str(Path(__file__).with_name('analyze.py')),'--db',str(db),'--manifest',str(manifest),'--source-id','synthetic only','--expected-contents','7','--permutations','99','--out',str(p/'results')]
    subprocess.run(cmd,check=True,capture_output=True,text=True)
    r=json.loads((p/'results/summary.json').read_text())
    assert r['primary']['reused_skills']==6
    assert [r['primary'][k] for k in ('cross','same','uncertain')]==[3,1,2]
    assert r['coverage']['duplicate_paths_beyond_one_per_content_repo']==1
    assert r['coverage']['audit_hash_matches']==6
    assert r['validation']['independent_sql_per_skill_check']=='pass'
    assert len(r['randomization'])==3
    assert (p/'results/classification.png').is_file()
    manifest.write_text('\n'.join(ids[:-1]+['f'*40])+'\n')
    failed=subprocess.run(cmd,capture_output=True,text=True)
    assert failed.returncode!=0 and 'manifest hashes are absent' in failed.stderr
    print('PASS: classifications, duplicate paths, content hash, SQL check, randomization, figure, missing manifest rejection')
