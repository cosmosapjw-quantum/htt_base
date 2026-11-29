"""Pinned HFI response integrals of native positive-temperature mixtures.

All tabulated responses, including signed samples and FLAG values, are kept.
The same declared channel response acts on I,Q,U. This is not a detector
polarization/leakage model or a component-separation/noise model.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import numpy as np
from scripts.r150.analyze_mixture import analyze_mixture,H_PLANCK,K_BOLTZMANN,PAIRS
from htt.obsstat.spectral_observables import screen_stokes,planck_kernels

C_LIGHT=299792458.0
RIMO_SHA256='deb55a5c6f76a8578e86c122f56c3f61998b803818b09c4f3e709897881fe222'
RIMO_URL='https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/HFI_RIMO_R3.00.fits'


@dataclass
class Bandpass:
    wavenumber_cm: np.ndarray
    transmission: np.ndarray
    flags: np.ndarray
    metadata: dict

    def __post_init__(self):
        self.wavenumber_cm=np.asarray(self.wavenumber_cm,dtype=float).copy()
        self.transmission=np.asarray(self.transmission,dtype=float).copy()
        self.flags=np.asarray(self.flags).copy()
        w=self.wavenumber_cm;r=self.transmission
        if w.ndim!=1 or len(w)<2 or r.shape!=w.shape or self.flags.ndim<1 or self.flags.shape[0]!=len(w):
            raise ValueError('incompatible bandpass columns')
        if not np.isfinite(w).all() or not np.isfinite(r).all() or np.any(w<0) or np.any(np.diff(w)<=0):
            raise ValueError('finite strictly increasing nonnegative wavenumbers and finite response required')

    @property
    def frequency_hz(self):return 100*C_LIGHT*self.wavenumber_cm


def select_hdu(hdus,name,hdu_index=None):
    matches=[i for i,h in enumerate(hdus) if h.name==name]
    if not matches:raise ValueError('missing requested RIMO bandpass')
    first=hdus[matches[0]].data
    same_arrays=all(first.dtype==hdus[i].data.dtype and
        all(np.array_equal(first[c],hdus[i].data[c]) for c in first.dtype.names) for i in matches)
    same_bytes=all(first.tobytes()==hdus[i].data.tobytes() for i in matches)
    if hdu_index is None:
        if not same_arrays or not same_bytes:raise ValueError('ambiguous duplicated bandpass; explicit HDU index required')
        chosen=matches[0]
    else:
        if type(hdu_index) is not int or hdu_index not in matches:raise ValueError('explicit HDU does not match band name')
        chosen=hdu_index
    return chosen,{'matching_hdu_indices':matches,'chosen_hdu_index':chosen,
        'duplicate_arrays_equal':same_arrays,'duplicate_data_bytes_equal':same_bytes,
        'selection':'first byte-identical table' if hdu_index is None else 'explicit HDU index',
        'table_sha256':hashlib.sha256(hdus[chosen].data.tobytes()).hexdigest()}


def load_rimo(path,channel,*,hdu_index=None,expected_sha256=RIMO_SHA256):
    from astropy.io import fits
    path=Path(path);digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if expected_sha256 is not None and digest!=expected_sha256:raise ValueError('RIMO source checksum mismatch')
    name='BANDPASS_F'+str(channel)
    with fits.open(path,memmap=False) as hdus:
        chosen,meta=select_hdu(hdus,name,hdu_index)
        h=hdus[chosen];d=h.data
        if set(d.names)!={'WAVENUMBER','TRANSMISSION','FLAG'} or h.header.get('TUNIT1','').strip()!='1/cm':
            raise ValueError('unsupported RIMO columns or wavenumber units')
        meta.update(source=str(path),source_url=RIMO_URL,source_sha256=digest,source_bytes=path.stat().st_size,
            channel=str(channel),extension=name,wavenumber_unit='1/cm',transmission_unit=h.header.get('TUNIT2'),
            header_history=str(h.header.get('HISTORY','')),flag_policy='all flags preserved; no filtering')
        return Bandpass(d['WAVENUMBER'],d['TRANSMISSION'],d['FLAG'],meta)


def prepare_mixture(arrays,eta_end,T_emit=4363.49348):
    # Reuse the already tested node/index/trace/PSD/reference contracts.
    summary,derived=analyze_mixture(arrays,{},eta_end,T_emit)
    nodes=arrays['temperature_nodes'];rays=arrays['temperature_rays']
    q=np.zeros((len(nodes),3,3))
    for i,j,p in PAIRS:q[:,i,j]=q[:,j,i]=nodes['q_'+p]
    zero=nodes['weight']==0
    if np.any(q[zero]!=0):raise ValueError('zero-trace nonzero screen cannot be discarded')
    keep=~zero;rid=nodes['ray'][keep].astype(int)
    n=derived['mixture_outward']
    return {'ray_index':rid,'stokes':screen_stokes(q[keep],n[rid]),
        'xi':nodes['log_temperature'][keep]+eta_end,'nrays':len(rays),'outward':n,
        'angular_weights':derived['mixture_angular_weights'],'T_reference_K':summary['T_reference_K'],
        'M0_IQU':derived['mixture_M0_IQU'],'skipped_exact_zero_nodes':int(zero.sum())}


def integrate_bandpass(prepared,bandpass,*,chunk_size=64):
    if type(chunk_size) is not int or chunk_size<=0 or chunk_size>64:raise ValueError('frequency chunk size must be 1..64')
    nu=bandpass.frequency_hz;r=bandpass.transmission;tref=prepared['T_reference_K']
    if not np.isfinite(tref) or tref<=0:raise ValueError('positive reference temperature required')
    # Linear trapezoidal functional on the complete supplied response table.
    widths=np.empty(len(nu));widths[0]=(nu[1]-nu[0])/2;widths[-1]=(nu[-1]-nu[-2])/2
    widths[1:-1]=(nu[2:]-nu[:-2])/2
    frequency_scale=1e11
    weights=widths*r*(nu/frequency_scale)**3
    x=H_PLANCK*nu/(K_BOLTZMANN*tref)
    base=np.zeros(len(x));g=np.zeros(len(x));positive=nu>0
    kernels=planck_kernels(x[positive]);base[positive]=kernels['n'];g[positive]=kernels['G']
    # At nu=0, nu^3*n and nu^3*G tend to zero for finite T. These complete
    # integrands are defined as zero; no response row has been removed.
    denominator=float(weights@g)
    if not np.isfinite(denominator) or denominator<=0:raise ValueError('nonpositive/nonfinite response calibration integral')
    xi=prepared['xi'];node_integral=np.zeros(len(xi));node_difference=np.zeros(len(xi))
    for lo in range(0,len(x),chunk_size):
        hi=min(lo+chunk_size,len(x));indices=np.arange(lo,hi);indices=indices[nu[indices]>0]
        if not len(indices):continue
        occupation=planck_kernels(x[indices,None]*np.exp(-xi)[None,:])['n']
        node_integral += weights[indices]@occupation
        node_difference += weights[indices]@(occupation-base[indices,None])
    stokes=prepared['stokes'];rid=prepared['ray_index'];out=np.zeros((prepared['nrays'],3))
    np.add.at(out[:,0],rid,stokes[:,0]*node_difference)
    np.add.at(out[:,1:],rid,stokes[:,1:]*node_integral[:,None])
    out[:,0] += (prepared['M0_IQU'][:,0]-1)*(weights@base)
    out *= tref/denominator
    if not np.isfinite(out).all():raise ValueError('nonfinite bandpass output')
    angular=prepared['angular_weights'];normalized=angular/angular.sum()
    values,counts=np.unique(bandpass.flags,return_counts=True)
    negative_contribution=float(weights[r<0]@g[r<0])
    summary={'schema':'htt.r150.hfi_bandpass_temperature_mixture.1',
        'input_response':bandpass.metadata,'response_rows':len(nu),'frequency_range_Hz':[float(nu[0]),float(nu[-1])],
        'zero_frequency_rows':int(np.sum(nu==0)),'zero_frequency_rule':'complete nu^3 occupation/derivative integrands have exact zero limit',
        'negative_response_rows':int(np.sum(r<0)),'minimum_response':float(r.min()),
        'negative_response_calibration_fraction':negative_contribution/denominator,
        'flag_values':values.tolist(),'flag_counts':counts.tolist(),'flag_shape':list(bandpass.flags.shape),
        'flag_policy':'all supplied rows included; no flag filtering or response clipping',
        'frequency_power_scaling_Hz':frequency_scale,'calibration_denominator_scaled':denominator,
        'integration':'complete-table composite trapezoid in frequency; identical response for I,Q,U',
        'T_reference_K':tref,'rays':prepared['nrays'],'skipped_exact_zero_nodes':prepared['skipped_exact_zero_nodes'],
        'chunk_size':chunk_size,'weighted_mean_uK_IQU':(normalized@out*1e6).tolist(),
        'weighted_rms_uK_IQU':(np.sqrt(normalized@(out*out))*1e6).tolist(),
        'raw_solid_angle_integral_K_IQU':(angular@out).tolist(),
        'scope':'finite positive-temperature ray model and declared channel-average HFI response; no detector-specific polarization leakage, component separation, noise or observational significance'}
    derived={'bandpass_uK_IQU':out*1e6,'bandpass_outward':prepared['outward'],
        'bandpass_angular_weights':angular.copy(),'bandpass_frequency_Hz':nu,
        'bandpass_transmission':r.copy(),'bandpass_flags':bandpass.flags.copy()}
    return summary,derived


def analyze_bandpass(arrays,native,eta_end,bandpass,T_emit=4363.49348,*,chunk_size=64):
    summary,derived=integrate_bandpass(prepare_mixture(arrays,eta_end,T_emit),bandpass,chunk_size=chunk_size)
    summary['native_temperature_metadata']={k:v for k,v in native.items() if k.startswith('temperature_')}
    return summary,derived


def moment_bandpass_coefficients(bandpass,T_reference_K):
    """Second-order log-temperature response coefficients, in kelvin.

    k0=Tref*<n>/ <G>, k1=Tref, k2=Tref*<D²n>/(2<G>), where the brackets
    integrate the complete signed R(nu)*nu³ table in dnu. These coefficients
    introduce no mixture-grid correction and no unprovided remainder bound.
    """
    tref=float(T_reference_K)
    if not np.isfinite(tref) or tref<=0:raise ValueError('positive finite reference temperature required')
    nu=bandpass.frequency_hz;x=H_PLANCK*nu/(K_BOLTZMANN*tref)
    widths=np.empty(len(nu));widths[0]=(nu[1]-nu[0])/2;widths[-1]=(nu[-1]-nu[-2])/2
    widths[1:-1]=(nu[2:]-nu[:-2])/2
    w=widths*bandpass.transmission*(nu/1e11)**3
    positive=nu>0;v=planck_kernels(x[positive]);wp=w[positive]
    denominator=float(wp@v['G'])
    if not np.isfinite(denominator) or denominator<=0:raise ValueError('nonpositive/nonfinite calibration integral')
    return {'k0_K':float(tref*(wp@v['n'])/denominator),'k1_K':tref,
        'k2_K':float(tref*(wp@v['D2'])/(2*denominator)),
        'calibration_denominator_scaled':denominator,'frequency_power_scaling_Hz':1e11,
        'source_response':bandpass.metadata,'units':'kelvin coefficients of dimensionless occupation log-moment Stokes',
        'estimator':'k0*(M0-[1,0,0])+Tref*M1+k2*M2; common declared response on I,Q,U',
        'remainder_status':'third-order remainder unquantified unless a positive measure support/absolute-third-moment bound is supplied independently',
        'numerical_status':'native finite moment hierarchy and its own realizability/convergence diagnostics must accompany the fields; no subtraction of mixture numerical spread'}


def apply_moment_bandpass(m0,m1,m2,bandpass,T_reference_K):
    """Return (coefficient_metadata, K_IQU) for matching (...,3) moment fields."""
    values=[np.asarray(a,dtype=float) for a in (m0,m1,m2)]
    if any(a.shape!=values[0].shape or a.shape[-1:]!=(3,) or not np.isfinite(a).all() for a in values):
        raise ValueError('matching finite (...,3) I,Q,U log moments required')
    coeff=moment_bandpass_coefficients(bandpass,T_reference_K)
    delta=values[0].copy();delta[...,0]-=1
    out=coeff['k0_K']*delta+coeff['k1_K']*values[1]+coeff['k2_K']*values[2]
    return coeff,out
