"""Scratch-only corrupted-component fixture; production files remain read-only."""
from pathlib import Path
import hashlib,json,tempfile
from unittest.mock import patch
from scripts.r165 import integrate_results as integration
repo=Path('/home/cosmosapjw/Dropbox/bianchi/htt_base')
root=repo/'docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203'
production=root/'CAMB_LINEAR_PV_COMPONENT.npz'
digest=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
before=digest(production);source_before=digest(integration.__file__)
names=['RADIO.json','PANTHEON.json','PLANCK.json','SDSS_PARENT.json','CAMB_LINEAR_PV_COMPONENT.json','CALIBRATION.json','RADIO_COUNT_SCATTER.json','RADIO_COUNT_TRUNCATED.json']
with tempfile.TemporaryDirectory(prefix='r165_c9_npz_guard_') as folder:
    folder=Path(folder)
    for name in names:(folder/name).write_text('{}')
    (folder/'CAMB_LINEAR_PV_COMPONENT.json').write_text(json.dumps({'component_npz':{'sha256':before}}))
    corrupted=bytearray(production.read_bytes())
    corrupted[len(corrupted)//2]^=1
    (folder/production.name).write_bytes(corrupted)
    altered=digest(folder/production.name)
    assert altered!=before
    with patch.object(integration,'make_data',side_effect=AssertionError('synthesis reached before input guard')) as spy:
        try:
            integration.run(folder)
        except ValueError as exc:
            assert str(exc)=='CAMB component NPZ does not match its source JSON identity'
            message=str(exc)
        else:
            raise AssertionError('mutated component was accepted')
        assert not spy.called
assert digest(production)==before and digest(integration.__file__)==source_before
print(json.dumps({'test':'one-byte corruption of scratch NPZ rejected before synthesis',
  'passed':True,'expected_component_sha256':before,'corrupted_scratch_sha256':altered,
  'exception_type':'ValueError','message':message,'make_data_not_called':True,
  'production_component_unchanged':True,'production_integrator_unchanged':True,
  'integrator_sha256':source_before,'temporary_fixture_cleaned':not folder.exists()},indent=2))

