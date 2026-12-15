#!/usr/bin/env python3
"""Non-destructive exact short-sequence audit; longer p-values remain archival."""
import csv, itertools, json
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parents[1]
def read(p):
    with p.open() as f: return list(csv.DictReader(f,delimiter='\t'))
rows=read(D/'results/sequential-coherence.tsv')
segments=read(D/'inventories/embedding-segments.tsv')
X=np.load(D/'embeddings/segment-embeddings.npy').astype(float)
X/=np.linalg.norm(X,axis=1,keepdims=True)
groups={}
for s in segments: groups.setdefault(s['recording_id'],[]).append(s)
for r in rows:
    n=int(r['segment_count']); r['archived_p']=r['permutation_p']; r['archived_q']=r['fdr_q']; r['audit_method']='archived Monte Carlo'
    if n<=6:
        g=sorted(groups[r['recording_id']],key=lambda s:int(s['segment_index']))
        assert len(g)==n
        v=X[[int(s['embedding_index']) for s in g]]; S=np.clip(v@v.T,-1,1)
        obs=np.diag(S,1).mean(); perms=np.array(list(itertools.permutations(range(n))))
        scores=S[perms[:,:-1],perms[:,1:]].mean(axis=1)
        r['permutation_p']=str(np.mean(scores>=obs-1e-12)); r['audit_method']='exact enumeration, tolerance 1e-12'
p=np.array([float(r['permutation_p']) for r in rows]); order=np.argsort(p); q=np.empty_like(p); q[order]=np.minimum(1,np.minimum.accumulate((p[order]*len(p)/np.arange(1,len(p)+1))[::-1])[::-1])
for r,v in zip(rows,q):r['fdr_q']=str(v)
with (D/'results/short-permutation-audit.tsv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
print(json.dumps({'recordings':len(rows),'archived_significant':sum(float(r['archived_q'])<=.05 for r in rows),'audited_significant':int(sum(q<=.05)),'exact_short_recordings':sum(int(r['segment_count'])<=6 for r in rows),'note':'Longer sequences retain archived Monte Carlo probabilities.'},indent=2))
