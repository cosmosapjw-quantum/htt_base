"""Reference linear-LSS radial-velocity covariance on fixed Pantheon rows.

Uses installed CAMB only, never downloads or installs anything.  This is a
separate model covariance component, not a replacement for released VPEC and
not the residual covariance conditional on a CF4 reconstruction.  It does not
add or subtract this component from the released Pantheon covariance.
"""

import os

if __name__ == "__main__":
    for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                  "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[_name] = "2"

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import time

import numpy as np
import scipy
from scipy.integrate import quad, trapezoid
from scipy.interpolate import CubicSpline
from scipy.linalg import cho_factor, cho_solve
from scipy.special import spherical_jn

C_KMS = 299792.458
REFERENCE = dict(H0=70., Omega_m=.3, ombh2=.0245, omch2=.1225, mnu=0.,
                 nnu=3.044, As=2.1e-9, ns=.965, Omega_k=0., tau=.06, TCMB=2.7255)
EXPECTED_DATA_SHA = "1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8"
EXPECTED_COV_SHA = "abf806d966485e64afdb359c87bffc0ecc00d05eff0a31ced66f247385df0fdc"


def sha256(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def flat_comoving_mpc_h(z):
    """Exactly the fixed flat-Om=.3, radiation-free position convention."""
    values = np.asarray(z, dtype=float)
    return (C_KMS/100.) * np.array([
        quad(lambda t: 1./np.sqrt(.3*(1.+t)**3+.7), 0., float(zz),
             epsabs=1e-12, epsrel=1e-12)[0] for zz in values
    ])


def directions_icrs(ra_deg, dec_deg):
    ra, dec = np.deg2rad(ra_deg), np.deg2rad(dec_deg)
    return np.column_stack((np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)))


def pair_geometry(positions, directions):
    xyz, nhat = np.asarray(positions, float), np.asarray(directions, float)
    if xyz.shape != nhat.shape or xyz.ndim != 2 or xyz.shape[1] != 3:
        raise ValueError("positions and directions must be matching (N,3) arrays")
    if not np.isfinite(xyz).all() or not np.isfinite(nhat).all():
        raise ValueError("geometry must be finite")
    if not np.allclose(np.linalg.norm(nhat, axis=1), 1., rtol=1e-11, atol=1e-11):
        raise ValueError("directions must be unit vectors")
    displacement = xyz[:, None, :]-xyz[None, :, :]
    radius = np.linalg.norm(displacement, axis=2)
    rhat = np.divide(displacement, radius[:, :, None],
                     out=np.zeros_like(displacement), where=radius[:, :, None]>0)
    parallel = (np.einsum("ia,ija->ij", nhat, rhat)
                * np.einsum("ja,ija->ij", nhat, rhat))
    return radius, nhat @ nhat.T, parallel


def radial_kernels(k, power, radii, *, chunk=256):
    """Return integrals int P(k) j_0(kr) dk and int P(k) j_2(kr) dk.

    Positive trapezoidal weights are used.  k is h/Mpc, P is (Mpc/h)^3,
    and r is Mpc/h.  Spherical Bessel functions handle r=0 exactly.
    """
    k, power, radii = np.asarray(k,float), np.asarray(power,float), np.asarray(radii,float)
    if (k.ndim!=1 or power.shape!=k.shape or len(k)<2 or np.any(np.diff(k)<=0)
            or np.any(k<=0) or not np.isfinite(k).all() or np.any(power<0) or not np.isfinite(power).all()
            or radii.ndim!=1 or np.any(radii<0) or not np.isfinite(radii).all()):
        raise ValueError("invalid positive spectrum or radial grid")
    zero, two = np.empty(len(radii)), np.empty(len(radii))
    for begin in range(0,len(radii),chunk):
        stop=min(begin+chunk,len(radii)); argument=radii[begin:stop,None]*k
        zero[begin:stop]=trapezoid(power*spherical_jn(0,argument),k,axis=1)
        two[begin:stop]=trapezoid(power*spherical_jn(2,argument),k,axis=1)
    return zero,two


def covariance_from_spectrum(positions, directions, q, k, power, *, radial_step=.125):
    """Compute one model component, with explicit radial-interpolation checks.

    Cij=q_i*q_j/(2*pi^2) * [ (I0+I2)/3 * ni.nj - I2*(ni.rhat)*(nj.rhat) ].
    q=a H fD/h in km/s/Mpc and the stated h-unit spectrum convention.
    PSD follows from the Fourier covariance integral.  Interpolation and finite
    quadrature are checked numerically; negative eigenvalues are never clipped.
    """
    if not np.isfinite(radial_step) or radial_step<=0:
        raise ValueError('radial_step must be finite and positive')
    radius, angle, parallel=pair_geometry(positions,directions)
    q=np.asarray(q,float)
    if q.shape!=(len(radius),) or not np.isfinite(q).all():
        raise ValueError("invalid velocity growth prefactor")
    maxradius=float(radius.max())
    grid=np.linspace(0.,max(maxradius,radial_step),max(2,int(np.ceil(maxradius/radial_step))+1))
    izero,itwo=radial_kernels(k,power,grid)
    zero=CubicSpline(grid,izero)(radius)
    two=CubicSpline(grid,itwo)(radius)
    cov=np.outer(q,q)/(2*np.pi**2)*((zero+two)*angle/3.-two*parallel)
    cov=(cov+cov.T)/2.
    # A fixed set of separations probes interpolation against direct quadrature.
    probes=np.unique(np.r_[0.,np.linspace(0.,maxradius,19),radius[0,::max(1,len(radius)//13)]])
    exact0,exact2=radial_kernels(k,power,probes)
    scale=max(float(izero[0]),np.finfo(float).tiny)
    error=max(np.max(np.abs(CubicSpline(grid,izero)(probes)-exact0)),
              np.max(np.abs(CubicSpline(grid,itwo)(probes)-exact2)))/scale
    eigen=np.linalg.eigvalsh(cov)
    expected_diagonal=q*q*izero[0]/(6*np.pi**2)
    return cov,{"k_min_h_Mpc":float(k[0]),"k_max_h_Mpc":float(k[-1]),"k_nodes":len(k),
                "radial_nodes":len(grid),"maximum_separation_Mpc_h":maxradius,
                "actual_radial_step_Mpc_h":float(grid[1]-grid[0]),
                "I0_zero_Mpc_h_squared":float(izero[0]),"I2_zero":float(itwo[0]),
                "interpolation_probe_max_abs_error_over_I0zero":float(error),
                "zero_separation_diagonal_max_relative_error":float(np.max(np.abs(np.diag(cov)-expected_diagonal)/expected_diagonal)),
                "minimum_eigenvalue_km2_s2":float(eigen[0]),"maximum_eigenvalue_km2_s2":float(eigen[-1]),
                "min_eigenvalue_over_max":float(eigen[0]/eigen[-1]),
                "psd_roundoff_tolerance_relative":1e-9,
                "psd_within_numerical_tolerance":bool(eigen[0]>=-1e-9*eigen[-1])}


def coefficient_component_covariance(design,nuisance,released_covariance,component):
    """Push a component through a frozen GLS estimator; no covariance addition."""
    design,nuisance=np.asarray(design,float),np.asarray(nuisance,float)
    full=np.column_stack((nuisance,design)); release_factor=cho_factor(released_covariance,lower=True)
    precision_design=cho_solve(release_factor,full)
    gram=full.T@precision_design
    estimator=np.linalg.solve(gram,precision_design.T)[nuisance.shape[1]:]
    pushed=estimator@component@estimator.T
    working=np.linalg.inv(gram)[nuisance.shape[1]:,nuisance.shape[1]:]
    return {"component_covariance":pushed.tolist(),
            "component_sd":np.sqrt(np.maximum(0,np.diag(pushed))).tolist(),
            "released_working_covariance":working.tolist(),
            "released_working_sd":np.sqrt(np.diag(working)).tolist(),
            "full_design_gram_condition_number":float(np.linalg.cond(gram))}


def run(repo,output_base):
    start=time.monotonic()
    repo=Path(repo); output_base=Path(output_base)
    sys.path.insert(0,str(repo))
    import camb
    from camb import model
    producer=repo/'scripts/r165/pantheon_cross.py'
    producer_sha=sha256(producer)
    from scripts.r165.pantheon_cross import make_data,DATA
    dat=DATA/'Pantheon+SH0ES.dat'; released=DATA/'Pantheon+SH0ES_STAT+SYS.cov'
    if sha256(dat)!=EXPECTED_DATA_SHA or sha256(released)!=EXPECTED_COV_SHA:
        raise ValueError('Pantheon frozen source identity mismatch')
    data=make_data(); rows=data['rows']; z=rows.zCMB.to_numpy()
    if len(rows)!=411:raise ValueError('fixed 411-row experiment changed')
    nhat=directions_icrs(rows.RA.to_numpy(),rows.DEC.to_numpy())
    distances=flat_comoving_mpc_h(z); xyz=distances[:,None]*nhat
    pars=camb.CAMBparams()
    pars.set_cosmology(H0=70.,ombh2=.0245,omch2=.1225,mnu=0.,nnu=3.044,omk=0.,tau=.06,TCMB=2.7255)
    pars.InitPower.set_params(As=2.1e-9,ns=.965)
    zs=np.linspace(0.,max(.11,float(z.max())+.005),65)
    pars.WantCls=False
    pars.set_matter_power(redshifts=zs[::-1],kmax=1.0,nonlinear=False,silent=True)
    pars.NonLinear=model.NonLinear_none
    results=camb.get_results(pars)
    transfer_z=np.array(results.Params.Transfer.PK_redshifts)
    sigma8=results.get_sigma8(); fsigma8=results.get_fsigma8()
    order=np.argsort(transfer_z); transfer_z=transfer_z[order]
    sigma8,fsigma8=sigma8[order],fsigma8[order]
    sigma80=float(sigma8[0]); growth=CubicSpline(transfer_z,fsigma8/sigma80)(z)
    hubble=results.hubble_parameter(z); h=.7
    q=hubble*growth/(h*(1.+z))
    interpolator=results.get_matter_power_interpolator(nonlinear=False,hubble_units=True,k_hunit=True)
    supported_kmin=float(interpolator.kmin)
    supported_kmax=float(interpolator.kmax)
    kmin=max(1e-5,supported_kmin)
    if kmin>=.01 or supported_kmax<1.:
        raise ValueError('CAMB supported power range does not contain the required integration domain')
    camb_distance_h=h*results.comoving_radial_distance(z)
    # Existing endpoint convention: fixed zHEL prefactor, shifted comoving distance.
    flat_hubble=70.*np.sqrt(.3*(1.+z)**3+.7)
    mu_derivative=-(5./np.log(10.))*(1.+z)/(flat_hubble*(distances/h))
    benchmark=np.diag((250.*mu_derivative)**2)
    templates=np.column_stack(list(data['templates'].values()))
    projection_sets={'joint_four_field_amplitudes':templates,'five_stf_coefficients':data['D_stf']}
    record={'schema':'htt.r165.linear_pv_component/1','status':'conditional_model_component_only',
            'n_rows':len(rows),'n_cids':int(rows.CID.nunique()),'reference_cosmology':REFERENCE,
            'camb_version':camb.__version__,'camb_module':camb.__file__,
            'camb_parameters_repr':repr(results.Params),
            'installed_camb_binary_identity':[{'path':str(p),'bytes':p.stat().st_size,'sha256':sha256(p)} for p in Path(camb.__file__).parent.glob('*camblib*') if p.is_file()],
            'numpy':np.__version__,'scipy':scipy.__version__,'python':platform.python_version(),
            'python_executable':sys.executable,
            'thread_limit':2,'sigma8_z0':sigma80,'fsigma8_z0':float(fsigma8[0]),
            'growth_definition':'fD(z)=CAMB fsigma8(z)/sigma8(0); massless-neutrino reference model',
            'power_interpolator_support_h_Mpc':[supported_kmin,supported_kmax],
            'power_lower_integration_limit_policy':'max(1e-5, actual CAMB interpolator kmin); no evaluation outside supported k domain',
            'units':{'k':'h/Mpc','P0':'(Mpc/h)^3','positions':'Mpc/h','q':'a H fD / h','covariance':'(km/s)^2'},
            'position_convention':'flat Om=.3 radiation-free comoving(zCMB), matching existing row-position convention',
            'camb_distance_max_relative_difference_from_fixed_position':float(np.max(np.abs(camb_distance_h/distances-1))),
            'model_boundary':'Unconditioned linear LCDM radial-velocity covariance on fixed positions. Not total noise, not cross covariance with reconstructed fields, not residual covariance conditional on CF4, and not a calibrated detection.',
            'covariance_policy':'Released full covariance retained only as fixed GLS weights. No subtraction, replacement, or addition of this component.',
            'magnitude_transport':'Derivative of fixed-zHEL-prefactor endpoint used in R165; -5/ln(10)*(1+z)/(H_flat(z)*chi_Mpc).',
            'source':{'data_path':str(dat),'data_sha256':sha256(dat),'covariance_path':str(released),
                      'covariance_sha256':sha256(released),'field_provenance':data['field_provenance'],
                      'module_path':str(Path(__file__).resolve()),'module_sha256':sha256(__file__),
                      'pantheon_cross_path':str(producer),
                      'pantheon_cross_sha256':producer_sha},
            'template_order':list(data['templates']),'cutoffs':{}}
    arrays={'zCMB':z,'directions_icrs':nhat,'positions_Mpc_h':xyz,'growth_fD':growth,'q':q,
            'mu_derivative_mag_per_kms':mu_derivative,'diagonal250_mag_covariance':benchmark}
    for cutoff in (.2,1.):
        k=np.r_[np.geomspace(kmin,.01,257),np.linspace(.01,cutoff,4097)[1:]]
        power=interpolator.P(0.,k)
        component,checks=covariance_from_spectrum(xyz,nhat,q,k,power,radial_step=.125)
        coarse_k=np.r_[np.geomspace(kmin,.01,129),np.linspace(.01,cutoff,2049)[1:]]
        coarse,_=covariance_from_spectrum(xyz,nhat,q,coarse_k,interpolator.P(0.,coarse_k),radial_step=.25)
        checks['coarse_to_fine_relative_frobenius_change']=float(np.linalg.norm(component-coarse)/np.linalg.norm(component))
        checks['coarse_to_fine_max_diagonal_relative_change']=float(np.max(np.abs(np.diag(component-coarse))/np.diag(component)))
        if not checks['psd_within_numerical_tolerance']:raise ValueError('interpolated velocity component failed PSD check; no clipping')
        mag=np.outer(mu_derivative,mu_derivative)*component
        sd=np.sqrt(np.diag(component)); correlation=component/np.outer(sd,sd)
        offdiag=correlation[~np.eye(len(rows),dtype=bool)]
        effective_rank=float(np.trace(correlation)**2/np.sum(correlation*correlation))
        projections={}
        for name,design in projection_sets.items():
            projections[name]={'linear_lss':coefficient_component_covariance(design,data['X_base'],data['cov'],mag),
                               'independent_diagonal250_benchmark':coefficient_component_covariance(design,data['X_base'],data['cov'],benchmark)}
        label=str(cutoff)
        record['cutoffs'][label]={'checks':checks,'velocity_sd_kms_range':[float(sd.min()),float(sd.max())],
                                  'median_velocity_sd_kms':float(np.median(sd)),
                                  'magnitude_sd_range':np.quantile(np.sqrt(np.diag(mag)),[0,.5,1]).tolist(),
                                  'offdiagonal_correlation_quantiles':np.quantile(offdiag,[0,.01,.1,.5,.9,.99,1]).tolist(),
                                  'correlation_effective_rank_trace2_over_frobenius2':effective_rank,
                                  'coefficient_projections':projections}
        arrays['velocity_covariance_kmax'+label]=component
        arrays['magnitude_covariance_kmax'+label]=mag
        arrays['k_kmax'+label]=k;arrays['power_z0_kmax'+label]=power
    record['kcut_component_relative_frobenius_difference']=float(np.linalg.norm(arrays['velocity_covariance_kmax1.0']-arrays['velocity_covariance_kmax0.2'])/np.linalg.norm(arrays['velocity_covariance_kmax1.0']))
    if sha256(producer)!=producer_sha:
        raise ValueError('Pantheon producer changed during calculation; refusing an ambiguous source identity')
    output_base.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(str(output_base)+'.npz',**arrays)
    record['component_npz']={'path':str(output_base)+'.npz','sha256':sha256(str(output_base)+'.npz')}
    record['elapsed_seconds']=time.monotonic()-start
    Path(str(output_base)+'.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--output-base',type=Path,required=True)
    args=parser.parse_args()
    result=run(args.repo,args.output_base)
    print(json.dumps({'output':str(args.output_base)+'.json','n_rows':result['n_rows'],
                      'sigma8':result['sigma8_z0'],'elapsed_seconds':result['elapsed_seconds'],
                      'cuts':{k:{'median_velocity_sd_kms':v['median_velocity_sd_kms'],
                                 'effective_rank':v['correlation_effective_rank_trace2_over_frobenius2'],
                                 'checks':v['checks']} for k,v in result['cutoffs'].items()}},indent=2))
