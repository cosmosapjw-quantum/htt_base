"""Apply the pinned PR3 HFI response to saved R150 present-observer arrays."""
import argparse
import json
from pathlib import Path
import numpy as np
from scripts.r150.stage import ROOT, DOC, sha, write_json
from scripts.r150.aggregate import load_latest_completed
from scripts.r150.native_io import screens, sample_geometry, write_compact
from scripts.r150.projection import ObserverProjector, harmonic_rms
from scripts.r150.bandpass import load_rimo, prepare_mixture, integrate_bandpass, apply_moment_bandpass
from htt.obsstat.spectral_observables import screen_stokes


def apply(output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('choose a new response-analysis output directory')
    plan = json.loads((DOC/'PLAN.json').read_text())
    source = DOC/'OBSERVATIONAL_INPUTS/HFI_RIMO_R3.00.fits'
    bands = {str(ch):load_rimo(source,ch) for ch in (100,143,217,353)}
    output.mkdir(parents=True,exist_ok=False)
    fields = {}; rows = []; mixture_rows = []; coefficients = {}
    for job in plan['jobs']:
        if job['z_observer'] != 0:
            continue
        record, _ = load_latest_completed(DOC/'RESULTS',job)
        if record is None:
            raise ValueError('present-observer input not completed')
        directory = Path(record['path'])
        with np.load(directory/'NATIVE.npz',allow_pickle=False) as z:
            arrays = {k:z[k] for k in z.files}
        native = record['run']['native']
        outward, weights = sample_geometry(arrays['observer'])
        moment = [screen_stokes(screens(arrays['observer'],k),outward) for k in ('M0','M1','M2')]
        tref = float(4363.49348*np.exp(-job['eta_end']))
        values = []
        for name,bp in bands.items():
            coeff, sky = apply_moment_bandpass(*moment,bp,tref)
            coefficients[name] = coeff
            values.append(sky)
        sky = np.stack(values)
        alm = ObserverProjector(outward,weights,8).project(sky)
        fields[job['id']+'_moment_K_IQU'] = sky
        fields[job['id']+'_moment_K_alm'] = alm
        rows.append({'id':job['id'],'source_receipt_sha256':record['receipt_sha256'],
                     'source_npz_sha256':sha(directory/'NATIVE.npz'),'samples':len(outward),
                     'T_reference_K':tref,'mean_K_IQU':np.einsum('n,bnc->bc',weights/weights.sum(),sky).tolist(),
                     'ell2_8_K_TEB_rms':harmonic_rms(alm).tolist(),
                     'approximation':'second order in centered log temperature; third-order remainder is not supplied by finite native moments'})
        if job['mixture_bins']:
            prepared = prepare_mixture(arrays,job['eta_end'])
            summaries = {}; mixture = []
            for name,bp in bands.items():
                summary, derived = integrate_bandpass(prepared,bp)
                summary['native_temperature_metadata'] = {k:v for k,v in native.items() if k.startswith('temperature_')}
                summaries[name] = summary
                mixture.append(derived['bandpass_uK_IQU'])
            fields[job['id']+'_mixture_uK_IQU'] = np.stack(mixture)
            mixture_rows.append({'id':job['id'],'source_receipt_sha256':record['receipt_sha256'],
                                 'bands':summaries,'scope':'coarse positive-mixture rays; no harmonic reconstruction or convergence promotion'})
            print(json.dumps({'mixture_job':job['id'],'completed_HFI_bands':4}),flush=True)
    write_compact(output/'BANDPASS_FIELDS.npz',fields)
    report = {'schema':'htt.r150.hfi_response_application.1','channels_GHz':[100,143,217,353],
              'response_sha256':sha(source),'response_source':'NASA/IPAC IRSA Planck PR3 HFI RIMO',
              'plan_sha256':sha(DOC/'PLAN.json'),'moment_jobs':rows,'mixture_jobs':mixture_rows,
              'moment_bandpass_coefficients':coefficients,
              'array_sha256':sha(output/'BANDPASS_FIELDS.npz'),
              'code_sha256':{p:sha(ROOT/p) for p in ('scripts/r150/bandpass.py','scripts/r150/apply_bandpasses.py')},
              'scope':'declared common channel-average response on I/Q/U; no detector-specific polarization leakage, beam, component separation, joint noise model or observational detection',
              'mixture_caveat':'all native moment-reference and temperature-grid spread diagnostics remain applicable; no numerical spread subtraction',
              'native_solver_executed':False}
    write_json(output/'BANDPASS_APPLICATION.json',report)
    return {'moment_jobs':len(rows),'mixture_jobs':len(mixture_rows),'channels':4,'arrays':len(fields)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps(apply(args.output_dir)),flush=True)
