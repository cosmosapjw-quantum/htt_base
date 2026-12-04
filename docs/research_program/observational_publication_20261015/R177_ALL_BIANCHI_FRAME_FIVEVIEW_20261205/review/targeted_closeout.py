"""Adversarial replay of the reviewed counterexamples on the current HTT checkout."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scipy.integrate import quad
from scripts.r177.bianchi_geometry import class_a_timejet_interval, tracefree
from scripts.r177.radiation_views import kasner_occupancy, kasner_transport, joint_warm
from scripts.r177.sheet_identifiability import kinetic_sheet_overlap, zero_flux_dec_pressure_interval

unit = dict(c=1.,G=1/(8*math.pi))
N=np.diag([-1.,0.,1.])
tiny=2e-14
P=np.diag([.45,tiny,.55-tiny])
Y=P-np.eye(3)/3-2*tracefree(N@N)
interval=class_a_timejet_interval(N,Y,1.,np.zeros(3),**unit)
assert np.max(abs(np.asarray(interval)-[-.55+tiny,.45]))<1e-12
try: joint_warm(np.array([[1+2j],[-1+3j]]),[.5,.5])
except ValueError: pass
else: raise AssertionError('complex accepted')
rows=[]
for a,b in [(1.,2.),(2.,3.)]:
    transport=kasner_transport(a,b,1.)
    integral=quad(lambda t:kasner_occupancy(t,1.)['dF_dt_per_second'],a,b)[0]
    assert abs(integral+transport['zero_level_jump']-transport['G_F_finite'])<1e-12
    rows.append((a,b,transport['G_F_finite'],integral,transport['zero_level_jump']))
D=np.diag([-3.,1.,2.])
examples=[]
for e in (11/16,14.,15.,18.):
    ob=kinetic_sheet_overlap(D,2.5,e,np.zeros(3),**unit)
    assert ob['common_jet_exists'] == (e>=15.)
    assert abs(ob['Q_difference_body']-15/e)<1e-12
    dec=zero_flux_dec_pressure_interval(e,-5*D)
    assert (dec is not None)==(e>=12.5)
    if ob['common_jet_exists']:
        w=ob['common_jet_witness']
        A=np.asarray(w['P_plus']);B=np.asarray(w['P_minus'])
        assert np.max(abs(A-B-5*D))<1e-12 and min(np.linalg.eigvalsh(A)[0],np.linalg.eigvalsh(B)[0])>=0.
    examples.append((e,ob['Q_difference_body'],ob['classification'],dec))
null_gaps=[]
for b in (1.,np.nextafter(1.,0.)):
    ob=kinetic_sheet_overlap(N,5e-15,1.,[b,0.,0.],**unit)
    assert not ob['common_jet_exists'] and ob['common_jet_witness'] is None
    null_gaps.append((b,ob['classification'],ob['Q_difference_body']))
extreme=[]
for scale,b,t in ((1e-200,2.,0.),(1.,2.,1e16),(1e200,.5,0.),(1e-200,.5,0.)):
    ob=kinetic_sheet_overlap(D,t,scale,[b*scale,0.,0.],**unit)
    assert (ob['classification']=='EMPTY_BASE_BODY') == (b>1.)
    if b<1.:
        A=np.asarray(ob['common_jet_witness']['P_plus'])/scale
        assert np.max(abs(A-np.diag([.5,.25,.25])))<1e-12
    extreme.append((scale,b,t,ob['classification']))
print(json.dumps({'original_interval_counterexample_replay':interval,'complex_rejected':True,
    'independent_rate_integrals':rows,'branch_and_DEC_replay':examples,
    'extreme_scale_base_classification':extreme,'near_null_branch_exclusions':null_gaps,
    'reviewed_file_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
        [Path('scripts/r177')/name for name in ('bianchi_geometry.py','radiation_views.py','sheet_identifiability.py')]}},indent=2))
