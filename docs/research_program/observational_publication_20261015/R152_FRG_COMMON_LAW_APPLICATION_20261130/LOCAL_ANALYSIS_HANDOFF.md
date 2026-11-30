# R152 로컬 분석 인수인계

R152의 네 actual-data application을 원래 6개 논문 주제, 7개 R67 축, 7개 PHY 경로와 60개 노드에 연결했다. 원래 node object·state·acceptance와 129개 edge는 R78 및 현재 R151 handoff와 의미적으로 동일하다. 새 science acceptance는 0개이며, 아래 관계는 계산 기여의 위치다.

## 지금 읽을 결과

| 분석 | 실제 산출 | 해석 범위 |
|---|---|---|
| P1 | 같은 2,048 draws, 10 thresholds, pair/triple common-law bounds와 joint-bin history information | apparent working law; physical unknown mass=1 |
| FIRAS | 33 templates × 2 covariance contexts = 66 nuisance quotient 결과 | nominal-frequency fixed-template 진단; calibrated likelihood 아님 |
| Native moments | 33 source jobs 검증; selected full3D negative 33 jobs; selected reduced polynomial feasible 14/14 | 저장 tuple에 대한 exact 결과; all-ray·continuum·B3/B4 공동 측도는 별도 |
| Observation error | pointwise covariance 33 records, mean shift 66 records | 명시한 working Gaussian 법칙의 KL/TV; uniform physical error budget 미해결 |

- P1: `docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_APPLICATIONS/P1/P1_LAW_APPLICATION.json`
- FIRAS: `docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_APPLICATIONS/FIRAS/FIRAS_IDENTIFIABILITY.json`
- NATIVE: `docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_APPLICATIONS/NATIVE/NATIVE_MOMENT_APPLICATION.json`
- OBSERVATION: `docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_APPLICATIONS/OBSERVATION/OBSERVATION_ERROR_APPLICATION.json`

P1 joint-bin law의 실제 support는 135개, 선언한 Cartesian carrier는 560개다. 1차 Markov section과의 KL은 0.0491302246386 nats, path TV는 0.0768180204393; 2차 KL은 0.0257844527569 nats다. 개별 binary threshold의 최대 1차 KL 0.000796621259163와 같은 정보량으로 읽지 않는다. 더 많은 threshold 정보를 함께 보존하면 유한 apparent history의 의존성이 더 드러난다.

FIRAS의 rank 상태는 `{"estimable_at_declared_rank": 64, "numerically_unresolved_target": 2}`다. 수치 rank policy에서 unresolved인 target을 정확한 물리 alias나 검출로 바꾸지 않는다. 동일 source/units/response context 안에서 whitening 2회와 재사용 64회를 기록했다.

FIRAS 행렬: `docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130/C7_APPLICATIONS/FIRAS/FIRAS_IDENTIFIABILITY_MATRICES.npz`. 전체 source byte identities와 결과 경로는 `PROGRAM_MAPPING.json`의 `source_documents`와 `execution`에 있다.

## 첫 분석: 같은 데이터에서 가정이 바꾸는 결과

1. P1의 `rows[].queries`에서 observed/first-order/second-order section을 pairwise/triple completion interval과 함께 비교한다. `joint_threshold_bins.information`은 열 개 threshold를 함께 보존한 history의 order 1·2·3 정보 손실이다. 같은 draw ID와 weights를 유지하고 apparent readout을 physical Q/F/Π로 바꾸지 않는다.
2. FIRAS의 같은 `job_id` 두 행에서 target status·estimate·retained norm을 비교한다. 43 lag correlation은 원 논문의 estimated covariance 근사이며, calibration/foreground/response qualification이 남는다. OBSERVATION은 같은 mean에서 covariance를 바꾼 법칙과 같은 covariance에서 고정 template mean을 바꾼 법칙을 구분한다.
3. Native `prior_negative_ledger` 29 jobs와 `selected_rows`의 추가 4 jobs를 합쳐 33-job selected witness coverage를 읽는다. 14개 3D tuple의 negative certificate와 exact EᵀM E 2D tuple의 positive polynomial operator는 다른 입력에 대한 결과다. 근소한 음수의 크기는 roundoff-scale 비교 맥락일 뿐 원인 판정이나 forward-error bound가 아니다.
4. 기존 R149 Gaia·CF4·Commander·radio 분석에서 같은 source/selection의 model sensitivity와 held-out prediction을 비교한다. 새 수학 도구가 actual calibration·cross-covariance·physical anchor를 제공하는 것은 아니다.

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
HTT_R152_DOC=docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130
HTT_R151_DOC=docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130
HTT_R149_DOC=docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130
HTT_R152_WORK=$(mktemp -d /home/cosmosapjw/htt-r152-local-analysis.XXXXXX)
```

아래 읽기 명령은 기존 결과에서 두 covariance의 template 진단을 나란히 출력한다.

```bash
.venv/bin/python -B - <<'PY'
import json
from pathlib import Path
doc = Path('docs/research_program/observational_publication_20261015/R152_FRG_COMMON_LAW_APPLICATION_20261130')
r = json.loads((doc/'C7_APPLICATIONS/FIRAS/FIRAS_IDENTIFIABILITY.json').read_text())
print('job	metric	status	retained_norm	estimate')
for row in sorted(r['results'], key=lambda x: (x['job_id'], x['covariance_model'])):
    print(row['job_id'], row['covariance_model'], row['target']['status'],
          row['retained_norm_fraction'], row['target']['estimate'], sep='	')
PY
```

## 보존한 입력으로 선택 재계산

결과를 다른 local output에 재생성할 필요가 있을 때 사용한다. 모든 명령은 source lock을 확인하고 기존 출력 디렉터리를 덮어쓰지 않는다. 원래 R151 runroot는 제거되어 있지만 FIELDS 배열은 저장소에 보존되어 있으므로 아래 계산에 native 재실행이나 build는 필요 없다.

```bash
.venv/bin/python -B -m scripts.r152.p1_law_application \
  --repo-root . --source-lock "$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json" \
  --output-dir "$HTT_R152_WORK/P1"

.venv/bin/python -B -m scripts.r152.firas_identifiability \
  --repo-root . --source-lock "$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json" \
  --output-dir "$HTT_R152_WORK/FIRAS"

.venv/bin/python -B -m scripts.r152.observation_error_application \
  --repo-root . --source-lock "$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json" \
  --firas-output "$HTT_R152_WORK/FIRAS" --output-dir "$HTT_R152_WORK/OBSERVATION"

.venv/bin/python -B -m scripts.r152.native_moment_application \
  --repo-root . --source-lock "$HTT_R152_DOC/APPLICATION_SOURCE_LOCK.json" \
  --selected-inputs "$HTT_R152_DOC/THEORY/SELECTED_NATIVE_INPUTS.json" \
  --output-dir "$HTT_R152_WORK/NATIVE"
```

FIRAS `--case-id JOB_ID`로 source를 좁힐 수 있다. 그 출력은 subset이며 33-job 전체 handoff를 대신하지 않는다. P1와 native adapter는 미리 고정된 10 thresholds 및 14 rays 범위를 따른다.

## 기존 주제별 로컬 분석

| 주제 | 다음 실제 비교 | 남은 입력 또는 검증 |
|---|---|---|
| P1 | common-law completion 폭과 history order별 정보 손실, anchor/selection sensitivity | 같은 selected source의 physical anchor·joint calibration law |
| P2 | Commander/SMICA/full-map/split의 signed residual과 nuisance quotient 비교 | same-release foreground·noise·weight-selection joint null |
| P3 | CF4 같은 object/window의 K-band·method·PV·depth contrast | group/shared calibration covariance, changed CF3 metadata, verified 2M++ conventions |
| P4 | 같은 관측공간에서 endpoint boost와 global-history response의 quotient 비교 | 실제 local/global response columns, radio reselection와 cross-covariance |
| P5 | VIh/VIIh source·resolution·spectral-order 차이와 FIRAS template sensitivity | physical family/IC qualification, Planck operator, held-out confusion/injection, forward-error budget |
| P6 | 복구 Gaia 3,142 source의 frame·AGN·scan split과 CF4 identified combinations | Sachs/Jacobi·position-drift response, source-motion null, same-congruence covariance |

R149 `r149_analysis_jobs`의 실제 완료/blocked 상태를 노드마다 그대로 보존했다. 다음 명령은 해당 노드가 사용하는 기존 작업을 먼저 표시한다.

```bash
.venv/bin/python -B -m scripts.r149.program_plan run \
  --plan "$HTT_R149_DOC/ANALYSIS_PLAN.json" --node K03
```

새 model/selection 비교가 정해진 작업에만 `--execute`를 붙인다. 보존 plan의 source/code lock이 다르면 원래 R149 handoff의 fresh-plan 절차에 따라 새 analysis directory를 지정한다. Gaia recovered FITS는 `R149.../GAIA_FRAME_INPUT/ICRF3SX_FRAME_INPUT.fits`이며 현재 SHA를 확인했다. 3,142 source와 estimator inputs의 복구를 과거 unavailable historical bytes의 exact replay로 표현하지 않는다.

## 추가 입력: 이론·자료·검증을 구분

- **개발된 이론/계산:** common-law completion, finite history KL/CMI, nuisance quotient, singular matrix moment extension, same-atom B3/B4 verifier, supplied-support spectral envelope, conditional observation-error bounds.
- **실제 자료가 필요한 항목:** physical P1 anchor, source-selection/calibration/cross-probe covariance, validated velocity grid와 conventions, thermal/electron history 등 각 `INPUT_GAPS.json`의 named inputs.
- **model/forward-error 검증:** physical response·null adequacy·optical bridge, native time/angular error, 같은 측도의 B3/B4, 물리 support, uniform spectral/parameter-domain budget. 코드 테스트 통과가 이 조건들을 충족하지 않는다.

FIRAS의 43 lag coefficients 회복은 covariance gap을 **부분 해결**했다. Cij=σiσjQ|i−j|는 원래 43개 bin 순서로 만들고, 출력된 주파수 차이를 반올림하여 Q를 보간하지 않는다. 검증된 두 working metrics를 calibrated cosmological likelihood로 승격하지 않았다.

C4 inventory plan의 7 prepared products 중 5개(Pantheon catalog/full/stat covariance, SDSS randoms, Planck SMICA)는 기존 위치에서 checksum 검증되어 재사용한다. Gaia 3,142행은 이 7개 product 목록과 별도이며 이미 복구되어 있다. SDSS PV catalog/mocks는 C4에서 verified match가 없고 expected byte size도 미정이다. catalog의 기존 다른 release를 같은 byte version으로 간주하지 않는다.

선택한 분석에 SDSS catalog/mocks가 실제로 필요하면 공식 version과 byte budget을 확인한 뒤 기존 downloader를 사용한다. 아래 두 환경변수는 사용할 저장 위치와 허용 byte 수를 뜻한다. 이 handoff는 다운로드를 실행하지 않았다.

```bash
: "${HTT_DATA_ROOT:?set the selected data location}"
: "${HTT_DOWNLOAD_MAX_BYTES:?set the verified byte budget}"
.venv/bin/python -B -m scripts.r149.acquire \
  --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" \
  --download sdss_pv_catalog --output-root "$HTT_DATA_ROOT" --max-bytes "$HTT_DOWNLOAD_MAX_BYTES"

.venv/bin/python -B -m scripts.r149.acquire \
  --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" \
  --download sdss_pv_mocks --output-root "$HTT_DATA_ROOT" --max-bytes "$HTT_DOWNLOAD_MAX_BYTES"
```

공식 source URL·checksum·expected size와 current verification은 `INPUT_GAPS.json`의 `prepared_downloads`에 있다. CF3 metadata/changed VOT의 semantic version 검토, 2M++ velocity-grid binding, Gaia source-specific null은 각 원래 의무를 유지한다. Shared sources와 unknown covariance block을 독립 자료로 계산하지 않는다.

## 60개 노드의 적용 위치

관계 수: direct 9, prerequisite 23, inherited 28. direct는 해당 노드의 명시된 부분 계산에 실제 R152 결과가 있다는 뜻이며 원래 acceptance 판정이 아니다. 각 노드의 canonical objective·acceptance·inbound edges·R149 jobs·remaining_input·next_local_analysis는 `PROGRAM_MAPPING.json`에 있다.

| ID | 주제 | canonical state | R152 관계 |
|---|---|---|---|
| E0 | COMMON | completed_scoped | inherited |
| E1 | COMMON | completed_scoped | inherited |
| E2 | COMMON | completed_scoped | inherited |
| E3 | COMMON | completed_scoped | inherited |
| X01 | COMMON | completed_scoped | direct |
| X02 | COMMON | completed_scoped | prerequisite |
| X03 | COMMON | completed_scoped | inherited |
| S01 | P1 | completed_scoped | prerequisite |
| S02 | P1 | blocked_input | direct |
| S03 | P1 | pending | direct |
| S04 | P1 | pending | direct |
| S05 | P1 | pending | prerequisite |
| S06 | P1 | pending | inherited |
| L01 | P2 | completed_scoped | prerequisite |
| L02 | P2 | completed_scoped | prerequisite |
| L03 | P2 | pending | inherited |
| L04 | P2 | pending | inherited |
| L05 | P2 | pending | inherited |
| L06 | P2 | pending | inherited |
| H01 | P3 | completed_scoped | inherited |
| H02 | P3 | pending | inherited |
| H03 | P3 | completed_scoped | inherited |
| H04 | P3 | pending | inherited |
| H05 | P3 | pending | inherited |
| H06 | P3 | pending | inherited |
| V01 | P4 | completed_scoped | prerequisite |
| V02 | P4 | completed_scoped | prerequisite |
| V03 | P4 | completed_scoped | prerequisite |
| V04 | P4 | pending | prerequisite |
| V05 | P4 | pending | inherited |
| V06 | P4 | pending | inherited |
| B01 | P5 | completed_scoped | prerequisite |
| B02 | P5 | pending | direct |
| B03 | P5 | pending | prerequisite |
| B04 | P5 | pending | prerequisite |
| B05 | P5 | pending | prerequisite |
| K01 | P6 | completed_scoped | prerequisite |
| K02 | P6 | completed_scoped | inherited |
| K03 | P6 | pending | inherited |
| K04 | P6 | pending | prerequisite |
| K05 | P6 | pending | inherited |
| K06 | P6 | pending | inherited |
| SQ-CF4 | P3 | ready_scoped | inherited |
| SQ-GAIA | P6 | ready_scoped | inherited |
| SQ-RADIO | P4 | ready_scoped | inherited |
| SQ-FRAME | COMMON | ready_scoped | prerequisite |
| SQ-P1-ANCHOR | P1 | blocked_physical_anchor | prerequisite |
| SQ-CMB-NULL | P2 | blocked_source | inherited |
| SQ-PHOTON-FLUX | P2 | blocked_source | direct |
| SQ-LIE-FLUX | P5 | blocked_source | prerequisite |
| SQ-OPTICAL | COMMON | pending_conditional | inherited |
| SQ-CROSS-COV | COMMON | pending_dependency | prerequisite |
| SQ-NATIVE | P5 | blocked_external | direct |
| PHY-01 | CROSS | theory_verified_physical_data_pending | inherited |
| PHY-02 | CROSS | theory_verified_physical_data_pending | direct |
| PHY-03 | CROSS | theory_verified_physical_data_pending | prerequisite |
| PHY-04 | CROSS | theory_verified_physical_data_pending | prerequisite |
| PHY-05 | CROSS | theory_verified_physical_data_pending | prerequisite |
| PHY-06 | CROSS | theory_verified_physical_data_pending | direct |
| PHY-07 | CROSS | theory_verified_physical_data_pending | prerequisite |

R67 A1–A7와 PHY-01–07은 다른 분류다. 6×7의 새 격자를 만들지 않았다. 기존 수학적 정리와 실제 source별 응용의 기여를 구분하고, 미해결 입력이 있는 노드는 현재 canonical state를 유지한다.
