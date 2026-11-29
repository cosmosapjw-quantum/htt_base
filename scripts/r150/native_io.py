"""Typed native sample import; frames, spectral moments and array identity."""
from pathlib import Path
import json
import numpy as np

CARRIERS=('B3','B4','M0','M1','M2')
PAIRS=((0,0,'xx'),(1,1,'yy'),(2,2,'zz'),(0,1,'xy'),(0,2,'xz'),(1,2,'yz'))


def numeric_table(path,required=()):
    data=np.atleast_1d(np.genfromtxt(path,names=True,dtype=float))
    if data.dtype.names is None or not len(data):
        raise ValueError('empty or unnamed native table')
    if any(k not in data.dtype.names for k in required):
        raise ValueError('missing native columns')
    if not all(np.isfinite(data[k]).all() for k in data.dtype.names):
        raise ValueError('nonfinite native table')
    return data


def screens(data,carrier):
    if carrier not in CARRIERS:
        raise ValueError('unknown spectral carrier')
    out=np.zeros((len(data),3,3))
    for i,j,label in PAIRS:
        out[:,i,j]=out[:,j,i]=data[carrier+'_'+label]
    return out


def sample_geometry(data):
    e=np.column_stack([data['e_'+k] for k in ('x','y','z')])
    w=np.asarray(data['weight'])
    if np.any(w<=0) or np.max(np.abs(np.linalg.norm(e,axis=1)-1))>1e-9:
        raise ValueError('invalid native directions or solid angles')
    return -e,w


def read_samples(path):
    columns=['e_x','e_y','e_z','weight','b3','b4','m0','mean_log_t','variance','y_m']
    columns += [p+'_'+label for p in CARRIERS for _,_,label in PAIRS]
    data=numeric_table(path,columns)
    n,w=sample_geometry(data)
    for carrier,field in [('B3','b3'),('B4','b4'),('M0','m0')]:
        m=screens(data,carrier)
        if np.any(data[field]<=0):raise ValueError('nonpositive primary trace')
        if not np.allclose(np.trace(m,axis1=1,axis2=2),data[field],rtol=5e-14,atol=1e-30):
            raise ValueError('primary trace and screen disagree')
    m0=data['m0'];mu=np.trace(screens(data,'M1'),axis1=1,axis2=2)/m0
    var=np.trace(screens(data,'M2'),axis1=1,axis2=2)/m0-mu*mu
    y=np.log(data['b4']/m0)/4-np.log(data['b3']/m0)/3
    for computed,field in [(mu,'mean_log_t'),(var,'variance'),(y,'y_m')]:
        if not np.allclose(computed,data[field],rtol=2e-12,atol=3e-15):
            raise ValueError(f'native {field} definition mismatch')
    return data


def read_run(path):
    pairs=[x.split('=',1) for x in Path(path).read_text().splitlines() if '=' in x]
    keys=[x[0] for x in pairs]
    if len(set(keys))!=len(keys):raise ValueError('duplicate run metadata key')
    return dict(pairs)


def read_native(directory,*,eta_end,geometry):
    from common.native_morphology_atlas import decode_signed_modes
    p=Path(directory)
    run=read_run(p/'run.txt')
    if run.get('observer_frame')!='host':raise ValueError('host observer required')
    expected={'VIh':'VI_h','VIIh':'VII_h','FLRW':'I'}[geometry]
    if run.get('lie_type_initial')!=run.get('lie_type_final'):
        raise ValueError('Lie class changed')
    if run.get('lie_type_final')!=expected:
        raise ValueError('unexpected Lie class')
    d=numeric_table(p/'diagnostics.tsv',('eta','proper_depth','min_screen_eigenvalue'))
    if d['eta'][0]!=0 or abs(d['eta'][-1]-eta_end)>1e-11 or np.any(np.diff(d['eta'])<=0):
        raise ValueError('endpoint or time-order mismatch')
    if np.any(np.diff(d['proper_depth']) < -1e-12) or np.min(d['min_screen_eigenvalue'])<0:
        raise ValueError('negative screen or decreasing exposure')
    normal=read_samples(p/'spectral_normal.tsv')
    observer=read_samples(p/'spectral_observer.tsv')
    if len(normal)!=len(observer):raise ValueError('normal/observer sample count mismatch')
    history=numeric_table(p/'spectral_history.tsv',('eta','number_comoving','energy_comoving'))
    if not np.array_equal(history['eta'],d['eta']):raise ValueError('spectral and geometry clocks differ')
    alm,cl=decode_signed_modes((p/'los_modes.tsv').read_bytes(),8)
    native_cl=np.loadtxt(p/'los_cl.tsv',skiprows=1)
    if not np.allclose(native_cl[:,1:],cl,rtol=2e-11,atol=1e-24):
        raise ValueError('native alm/Cl mismatch')
    return {'normal':normal,'observer':observer,'history':history,
            'diagnostics':d,'alm':alm,'cl':cl},run


def write_compact(path,arrays):
    with Path(path).open('xb') as f:
        np.savez_compressed(f,**arrays)
    with np.load(path,allow_pickle=False) as back:
        if set(back.files)!=set(arrays):raise ValueError('NPZ member set differs')
        for name,value in arrays.items():
            if not np.array_equal(back[name],value):raise ValueError('NPZ data roundtrip failed')


def read_temperature(directory):
    p=Path(directory)
    rays=numeric_table(p/'temperature_rays.tsv')
    nodes=numeric_table(p/'temperature_nodes.tsv',('ray','node','log_temperature','weight'))
    if np.any(nodes['ray']!=nodes['ray'].astype(int)) or np.any(nodes['node']!=nodes['node'].astype(int)):
        raise ValueError('nonintegral mixture indices')
    if np.any(nodes['weight']<0):raise ValueError('negative mixture weight')
    q=np.zeros((len(nodes),3,3))
    for i,j,label in PAIRS:q[:,i,j]=q[:,j,i]=nodes['q_'+label]
    if not np.allclose(np.trace(q,axis1=1,axis2=2),nodes['weight'],rtol=2e-13,atol=1e-30):
        raise ValueError('mixture weight is not the screen trace')
    return {'temperature_rays':rays,'temperature_nodes':nodes}
