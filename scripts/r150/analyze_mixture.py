"""Apply a native positive temperature measure to monochromatic observables.

No temperature node trace is multiplied into its screen a second time.
This analyzes the native host-material-frame ray model, not a bandpass map.
"""
import numpy as np
from htt.obsstat.spectral_observables import (screen_stokes, planck_kernels,
    thermodynamic_calibration, logmoment_spectrum, logmoment_remainder_bound,
    moment_temperatures)

FREQUENCIES_GHZ=np.array([30.,70.,100.,143.,217.,353.])
H_PLANCK=6.62607015e-34
K_BOLTZMANN=1.380649e-23
PAIRS=((0,0,'xx'),(1,1,'yy'),(2,2,'zz'),(0,1,'xy'),(0,2,'xz'),(1,2,'yz'))


def _table(data,columns,name):
    a=np.atleast_1d(data)
    if a.dtype.names is None or not len(a) or any(c not in a.dtype.names for c in columns):
        raise ValueError('missing '+name+' columns')
    if any(not np.isfinite(a[c]).all() for c in columns):
        raise ValueError('nonfinite '+name)
    return a


def analyze_mixture(arrays,native,eta_end,T_emit=4363.49348):
    if not np.isfinite(eta_end) or eta_end<0 or not np.isfinite(T_emit) or T_emit<=0:
        raise ValueError('positive emission temperature and nonnegative finite eta required')
    rays=_table(arrays['temperature_rays'],('ray','e_x','e_y','e_z','angular_weight','b3','b4',
        'ref_b3','ref_b4','ref_m0','ref_mean_log_t','ref_variance'),'rays')
    nodes=_table(arrays['temperature_nodes'],('ray','node','log_temperature','weight',
        *('q_'+p for _,_,p in PAIRS)),'nodes')
    nr=len(rays)
    if not np.array_equal(rays['ray'],np.arange(nr)):
        raise ValueError('ray rows must be uniquely ordered 0..N-1')
    for key in ('ray','node'):
        if np.any(nodes[key]<0) or np.any(nodes[key]!=nodes[key].astype(np.int64)):
            raise ValueError('nonintegral or negative node indices')
    rid=nodes['ray'].astype(np.int64)
    if np.any(rid>=nr) or len(np.unique(np.column_stack((rid,nodes['node'])),axis=0))!=len(nodes):
        raise ValueError('out-of-range ray or duplicate node index')
    if np.any(nodes['weight']<0):raise ValueError('negative mixture weight')
    n=-np.column_stack([rays['e_'+x] for x in 'xyz'])
    angular=np.asarray(rays['angular_weight'],float)
    if np.any(angular<=0) or np.max(abs(np.linalg.norm(n,axis=1)-1))>1e-9:
        raise ValueError('invalid host observer quadrature')
    q=np.zeros((len(nodes),3,3))
    for i,j,p in PAIRS:q[:,i,j]=q[:,j,i]=nodes['q_'+p]
    trace=np.trace(q,axis1=1,axis2=2)
    if not np.allclose(trace,nodes['weight'],rtol=2e-13,atol=1e-30):
        raise ValueError('node weight is not the screen trace')
    stokes=screen_stokes(q,n[rid])
    # A 3x3 transverse screen is PSD iff I>=sqrt(Q²+U²).
    slack=stokes[:,0]-np.hypot(stokes[:,1],stokes[:,2])
    allowance=2e-13*np.maximum(trace,1e-300)
    if np.any(slack < -allowance):raise ValueError('nonpositive temperature screen')
    xi=nodes['log_temperature']+eta_end
    if np.max(abs(xi))>100:raise ValueError('temperature support exceeds bounded float64 analysis')
    names=('M0','M1','M2','B3','B4')
    factors=(np.ones(len(nodes)),xi,xi**2,np.exp(3*xi),np.exp(4*xi))
    moments={name:np.zeros((nr,3)) for name in names}
    for name,factor in zip(names,factors):np.add.at(moments[name],rid,stokes*factor[:,None])
    if np.any(moments['M0'][:,0]<=0):raise ValueError('empty ray mixture')
    support=np.zeros(nr);width=np.zeros(nr);third=np.zeros(nr)
    for ray in range(nr):
        pick=rid==ray;ids=np.sort(nodes['node'][pick])
        if not np.array_equal(ids,np.arange(len(ids))):raise ValueError('missing per-ray node indices')
        positive=pick & (trace>0)
        support[ray]=np.max(abs(xi[positive]));width[ray]=np.ptp(xi[positive])
        third[ray]=np.sum(trace[positive]*abs(xi[positive])**3)
    tref=float(T_emit*np.exp(-eta_end))
    if not np.isfinite(tref) or tref<=0:raise ValueError('reference temperature underflow')
    x=H_PLANCK*FREQUENCIES_GHZ*1e9/(K_BOLTZMANN*tref)
    occupation=np.zeros((len(x),nr,3))
    for k,frequency in enumerate(x):
        bp=planck_kernels(frequency*np.exp(-xi))['n']
        np.add.at(occupation[k],rid,stokes*bp[:,None])
    predicted=logmoment_spectrum(moments['M0'],moments['M1'],moments['M2'],x[:,None])
    bound=logmoment_remainder_bound(x[:,None],support[None,:],third[None,:])
    residual=occupation-predicted
    # Component Stokes bounds use |Q|,|U|<=I for every positive screen.
    rounding=128*np.finfo(float).eps*np.maximum(np.max(abs(occupation),axis=-1),1e-300)
    violations=np.maximum(abs(residual)-bound[:,:,None]-rounding[:,:,None],0)
    calibrated=thermodynamic_calibration(occupation,x[:,None])*tref*1e6
    scalar=moment_temperatures(moments['B3'][:,0],moments['B4'][:,0],moments['M0'][:,0])
    mu=moments['M1'][:,0]/moments['M0'][:,0]
    variance=moments['M2'][:,0]/moments['M0'][:,0]-mu*mu
    def rel(a,b):return float(np.max(abs(a-b)/np.maximum(abs(b),1e-300)))
    comparison={}
    for key in ('b3','b4'):
        own=moments[key.upper()][:,0]
        comparison[key+'_node_vs_native_relative_max']=rel(own,rays[key])
        comparison[key+'_node_vs_independent_ray_reference_relative_max']=rel(own,rays['ref_'+key])
    comparison.update(m0_node_vs_reference_relative_max=rel(moments['M0'][:,0],rays['ref_m0']),
        mean_log_node_vs_reference_absolute_max=float(np.max(abs(mu-rays['ref_mean_log_t']))),
        variance_node_vs_reference_absolute_max=float(np.max(abs(variance-rays['ref_variance']))))
    if max(comparison['b3_node_vs_native_relative_max'],comparison['b4_node_vs_native_relative_max'])>5e-12:
        raise ValueError('mixture node/native integrated moment disagreement')
    normalized=angular/angular.sum()
    copied={k:v for k,v in native.items() if k.startswith('temperature_')}
    summary={'schema':'htt.r150.monochromatic_temperature_mixture.1','frame':'host material; outward=-propagation',
        'rays':nr,'nodes':len(nodes),'T_emit_K':float(T_emit),'eta_end':float(eta_end),
        'T_reference_K':tref,'frequencies_GHz':FREQUENCIES_GHZ.tolist(),'dimensionless_frequencies':x.tolist(),
        'solid_angle_sum':float(angular.sum()),'moment_comparison':comparison,
        'minimum_screen_psd_slack':float(slack.min()),'psd_relative_roundoff_allowance':2e-13,
        'bound_positivity_premise_numerical_status':('nonnegative computed screen eigenvalues' if slack.min()>=0 else
            'tiny negative computed eigenvalue within declared roundoff allowance; mathematical bound conditional on exact positive measure'),
        'support_log_radius_max':float(support.max()),'support_log_width_max':float(width.max()),
        'absolute_third_trace_moment_max':float(third.max()),
        'y_log_range':[float(np.min(scalar['y_log'])),float(np.max(scalar['y_log']))],
        'y_energy_range':[float(np.min(scalar['y_energy'])),float(np.max(scalar['y_energy']))],
        'second_order_max_absolute_residual_per_frequency_stokes':np.max(abs(residual),axis=1).tolist(),
        'second_order_bound_max_per_frequency':np.max(bound,axis=1).tolist(),
        'second_order_bound_excess_after_roundoff_max':float(violations.max()),
        'bound_status':'positive-measure support Taylor bound; 128eps summation allowance separately applied',
        'weighted_mean_occupation_stokes':np.einsum('n,fnc->fc',normalized,occupation).tolist(),
        'raw_solid_angle_integral_occupation_stokes':np.einsum('n,fnc->fc',angular,occupation).tolist(),
        'weighted_mean_monochromatic_uK_stokes':np.einsum('n,fnc->fc',normalized,calibrated).tolist(),
        'native_temperature_metadata':copied,
        'scope':'finite native positive-mixture ray model; monochromatic K_CMB calibration; no bandpass, all-m, observational significance or numerical-spread removal'}
    out={'mixture_outward':n,'mixture_angular_weights':angular,'mixture_frequency_GHz':FREQUENCIES_GHZ.copy(),
         'mixture_occupation_IQU':occupation,'mixture_monochromatic_uK_IQU':calibrated,
         'mixture_second_order_occupation_IQU':predicted,'mixture_remainder_bound':bound,
         'mixture_log_support_radius':support,'mixture_absolute_third_trace_moment':third,
         'mixture_mean_log':mu,'mixture_variance_log':variance,
         'mixture_y_log':scalar['y_log'],'mixture_y_energy':scalar['y_energy']}
    out.update({'mixture_'+k+'_IQU':v for k,v in moments.items()})
    return summary,out
