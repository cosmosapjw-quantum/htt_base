"""Adapter discriminators: immutable sources, strict ties and joint identity."""
import json
from pathlib import Path
import numpy as np
import pytest

from scripts.r152.p1_law_application import ARRAY,SOURCE,run,sha


def fixture(tmp_path, physical_value=np.nan):
    root=tmp_path/'repo'; p=root/ARRAY;p.parent.mkdir(parents=True)
    # Two histories with X3=X0. Original shared IDs, including a threshold atom.
    q=np.tile([[.03,.01,.01,.03],[.01,.03,.03,.01]],(1024,1))
    payload={'q_app':q,'weights':np.full(2048,1/2048),
             'sample_id':np.array([f'fixture:{i}' for i in range(2048)]),
             'centers':np.array([.025,.04,.06,.08])}
    payload.update({k:np.full(2048,physical_value) for k in ('physical_x','physical_Q','physical_F','physical_G_F')})
    np.savez(p,**payload)
    (root/SOURCE).write_text(json.dumps({'strict_exceedance':[{'threshold':t} for t in
            [0,.01,.02,.025,.03,.04,.05,.06,.075,.1]],'finite_measure_interpretation':'test fixture only'}))
    lock=tmp_path/'lock.json';lock.write_text(json.dumps({'files':[{'path':v,'sha256':sha(root/v)} for v in (ARRAY,SOURCE)]}))
    return root,lock


def test_exact_threshold_atoms_and_missing_physics_survive_adapter(tmp_path):
    root,lock=fixture(tmp_path);r=run(root,tmp_path/'result',lock)
    tied=next(row for row in r['rows'] if row['threshold']==.03)
    assert tied['queries']['all_four']['observed']==0.0
    assert tied['observed_joint'][0]==1.0
    assert r['physical_unknown_mass']==1.0 and r['physical_Pi'] is None
    assert r['sample_ids_preserved'] and not r['iid_confidence_claim']
    assert r['joint_threshold_bins']['observed_law']['sample_ids'][0]=='fixture:0'
    with pytest.raises(FileExistsError):run(root,tmp_path/'result',lock)


def test_source_mutation_is_detected_before_output(tmp_path):
    root,lock=fixture(tmp_path)
    with (root/ARRAY).open('ab') as f:f.write(b'changed identity')
    with pytest.raises(ValueError,match='identity mismatch'):run(root,tmp_path/'result',lock)
    assert not (tmp_path/'result').exists()


def test_new_physical_values_require_an_explicit_new_contract(tmp_path):
    root,lock=fixture(tmp_path,physical_value=0.)
    with pytest.raises(ValueError,match='physical-missing contract'):run(root,tmp_path/'result',lock)
