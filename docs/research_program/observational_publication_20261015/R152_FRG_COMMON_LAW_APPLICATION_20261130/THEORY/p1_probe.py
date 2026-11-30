"""Bounded R4 probe of preserved P1 working histories; no new physical inference."""
import itertools,json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from scripts.r152.stage import ROOT,DOC,sha,write_json
from scripts.r103.p1_joint_patterns import ARRAY,ARRAY_SHA,SOURCE,SOURCE_SHA
assert sha(ROOT/ARRAY)==ARRAY_SHA and sha(ROOT/SOURCE)==SOURCE_SHA
s=json.loads((ROOT/SOURCE).read_text())
with np.load(ROOT/ARRAY,allow_pickle=False) as a:
    x=a['q_app']; weights=a['weights']; ids=a['sample_id']
    assert x.shape==(2048,4) and len(np.unique(ids))==len(x)
    assert np.all(weights==1/2048) and not np.isfinite(a['physical_Q']).any()
patterns=np.array(list(itertools.product((0,1),repeat=4)))
rows=[]
for ref in s['strict_exceedance']:
    threshold=ref['threshold']; states=(x>threshold).astype(int)
    index=states@np.array([8,4,2,1]); p=np.bincount(index,weights=weights,minlength=16)
    joint=p.reshape((2,)*4)
    edges=[]
    for j in range(3):
        edge=joint.sum(axis=tuple(k for k in range(4) if k not in [j,j+1]))
        den=edge.sum(axis=1); K=np.divide(edge,den[:,None],out=np.zeros_like(edge),where=den[:,None]>0)
        edges.append((edge,K))
    marginal0=joint.sum(axis=(1,2,3))
    q=np.array([marginal0[z[0]]*np.prod([edges[j][1][z[j],z[j+1]] for j in range(3)]) for z in patterns])
    assert abs(q.sum()-1)<1e-13 and np.all(q[p>0]>0)
    for j,(e,K) in enumerate(edges):
        assert np.allclose(q.reshape((2,)*4).sum(axis=tuple(k for k in range(4) if k not in [j,j+1])),e,rtol=0,atol=1e-14)
    kl=float(np.sum(p[p>0]*np.log(p[p>0]/q[p>0])))
    events={'at_least_two':(patterns.sum(axis=1)>=2).astype(float),
            'all_four':(patterns.sum(axis=1)==4).astype(float),
            'endpoint_upcrossing':((patterns[:,0]==0)&(patterns[:,-1]==1)).astype(float)}
    design=np.vstack([np.ones(16)]+[((patterns[:,j]==b)&(patterns[:,j+1]==c)).astype(float) for j in range(3) for b,c in itertools.product((0,1),repeat=2)])
    b=design@p
    queries={}
    for name,h in events.items():
        low=linprog(h,A_eq=design,b_eq=b,bounds=(0,None),method='highs')
        high=linprog(-h,A_eq=design,b_eq=b,bounds=(0,None),method='highs')
        assert low.success and high.success
        queries[name]={'observed':float(h@p),'markov':float(h@q),'pairwise_only_bounds':[float(low.fun),float(-high.fun)]}
        assert low.fun-1e-10<=h@p<=-high.fun+1e-10
    rows.append({'threshold':threshold,'joint':p.tolist(),'markov':q.tolist(),'KL_nats':kl,
                 'TV':float(np.abs(p-q).sum()/2),'queries':queries})
out={'schema':'htt.r152.p1_theory_probe.1','input_sha256':ARRAY_SHA,'summary_sha256':SOURCE_SHA,
     'n_draws':2048,'law_kind':s['finite_measure_interpretation'],
     'readout':'four strict indicators of apparent norm(STF5_app)/H_app, same stored draw IDs',
     'section':'first-order chain conditional-independence section with same adjacent pair laws',
     'threshold_source':'all pre-existing strict_exceedance thresholds; no fitted bins',
     'physical_unknown_mass':1.0,'physical_Pi':None,'rows':rows}
write_json(DOC/'THEORY/P1_PROBE.json',out)
print(json.dumps({'threshold_count':len(rows),'max_KL':max(r['KL_nats'] for r in rows),
                 'representatives':[r for r in rows if r['threshold'] in [.03,.04]]},indent=2))
