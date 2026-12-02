"""Frozen Pantheon+ experiment from FRG/HTT §VI, in celestial-equatorial axes."""
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from numpy.polynomial.legendre import leggauss

DATA = Path('/mnt/extdrive/workdir/raw/pantheonplus_release_c447f0f_20261110')
FILES = {
    'Pantheon+SH0ES.dat': '1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8',
    'Pantheon+SH0ES_STAT+SYS.cov': 'abf806d966485e64afdb359c87bffc0ecc00d05eff0a31ced66f247385df0fdc',
}

def design(directory=DATA):
    directory = Path(directory)
    for name, expected in FILES.items():
        if hashlib.sha256((directory/name).read_bytes()).hexdigest() != expected:
            raise ValueError(f'Pantheon+ input identity mismatch for {name}')
    rows = pd.read_csv(directory/'Pantheon+SH0ES.dat', sep=r'\s+', dtype={'CID': str})
    raw = np.loadtxt(directory/'Pantheon+SH0ES_STAT+SYS.cov')
    if raw.ndim != 1 or raw[0] != len(rows) or len(raw) != len(rows)**2+1:
        raise ValueError('release row/covariance mismatch')
    sel = (rows.zHD > .023) & (rows.zHD <= .10) & (rows.IS_CALIBRATOR == 0)
    idx = np.flatnonzero(sel)
    cov = raw[1:].reshape(len(rows),len(rows))[np.ix_(idx,idx)]
    if not np.allclose(cov,cov.T,atol=1e-11,rtol=0):
        raise ValueError('asymmetric release covariance')
    sample = rows.iloc[idx]
    z = sample.zHD.to_numpy()
    x, weights = leggauss(32)
    integral = (z/2) * ((.3*(1+z[:,None]*(1+x)/2)**3+.7)**(-.5) @ weights)
    y = sample.m_b_corr.to_numpy()-5*np.log10((1+sample.zHEL.to_numpy())*integral)
    ra, dec = np.deg2rad(sample.RA), np.deg2rad(sample.DEC)
    u, v, w = np.asarray([np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)])
    D = np.column_stack(((u*u-v*v)/np.sqrt(2),(2*w*w-u*u-v*v)/np.sqrt(6),
                         np.sqrt(2)*u*v,np.sqrt(2)*u*w,np.sqrt(2)*v*w))
    survey, codes = np.unique(sample.IDSURVEY,return_inverse=True)
    H = np.column_stack((np.eye(len(survey))[codes],z,np.column_stack((u,v,w))/z[:,None]))
    lo = z < .05
    ids = sample.CID.to_numpy()
    meta = dict(catalogue_rows=len(rows),selected=len(idx),distinct_CID=len(set(ids)),
                surveys=len(survey),shells=[int(lo.sum()),int((~lo).sum())],
                repeated_CID_across_shells=sorted(set(ids[lo]) & set(ids[~lo])),
                row_index_sha256=hashlib.sha256(idx.astype('<i8').tobytes()).hexdigest(),
                files=FILES)
    return y, H, D, cov, lo, meta
