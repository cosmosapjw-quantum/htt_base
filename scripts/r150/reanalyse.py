"""Reanalyse one portable native attempt without a solver, source tree or network."""
import argparse
import json
from pathlib import Path
import numpy as np
from scripts.r150.stage import ROOT, sha, write_json
from scripts.r150.native_io import write_compact
from scripts.r150.analyze_observer import analyze_observer
from scripts.r150.analyze_mixture import analyze_mixture
from scripts.r150.frame_tensor import analyze_frame_tensors


def reanalyse(attempt, output):
    attempt, output = Path(attempt), Path(output)
    run = json.loads((attempt / 'RUN.json').read_text())
    if run['status'] != 'completed':
        raise ValueError('a completed native attempt is required')
    source = attempt / 'NATIVE.npz'
    expected = run['artifacts']['NATIVE.npz']
    if source.stat().st_size != expected['bytes'] or sha(source) != expected['sha256']:
        raise ValueError('portable native input differs from execution receipt')
    if output.exists():
        raise FileExistsError('choose a new analysis output directory')
    with np.load(source, allow_pickle=False) as data:
        arrays = {k: data[k] for k in data.files}
    observer, fields = analyze_observer(arrays, run['native'])
    frame = analyze_frame_tensors(arrays, run['native'])
    mixture = None
    if run['job']['mixture_bins']:
        mixture, more = analyze_mixture(arrays, run['native'], run['job']['eta_end'])
        fields.update(more)
    output.mkdir(parents=True, exist_ok=False)
    write_compact(output / 'FIELDS.npz', fields)
    write_json(output / 'OBSERVER.json', observer)
    write_json(output / 'FRAME_TENSORS.json', frame)
    if mixture is not None:
        write_json(output / 'MIXTURE.json', mixture)
    receipt = {'schema': 'htt.r150.portable_reanalysis.1', 'job': run['job'],
               'source_run_sha256': sha(attempt / 'RUN.json'),
               'source_native_sha256': sha(source),
               'source_run_path': str(attempt / 'RUN.json'),
               'native_solver_executed': False,
               'code_sha256': {p: sha(ROOT / p) for p in (
                   'scripts/r150/reanalyse.py', 'scripts/r150/analyze_observer.py',
                   'scripts/r150/analyze_mixture.py', 'scripts/r150/frame_tensor.py',
                   'scripts/r150/projection.py', 'htt/obsstat/spectral_observables.py')},
               'artifacts': {p.name: {'sha256': sha(p), 'bytes': p.stat().st_size}
                             for p in output.iterdir()}}
    write_json(output / 'REANALYSIS.json', receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(reanalyse(args.attempt, args.output_dir)))


if __name__ == '__main__':
    main()
