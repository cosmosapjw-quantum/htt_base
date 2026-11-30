# R151 — 고차 photon moments와 60개 과학 노드의 로컬 분석 인수인계

현재 handoff가 읽은 실제 aggregate는 **33/33 completed**, **0 not completed**이며 상태는 `complete`다. 이 수는 PLAN의 예정 수를 완료 수로 간주한 값이 아니다. 각 attempt의 결과·source identity를 검증한 aggregate를 읽었다.

근거: `docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/C8_AGGREGATE/AGGREGATE.json`; SHA256 `60072b1046669ca2fd3fd6bd0347d08f8b2e8127c95e28be3c59ff1efde78c4c`.

## 이번에 사용할 계산과 남은 물리

BASS의 고정된 기하·충돌 schedule에 geometry-matched REC 이력과 명시적인 REI intervention을 적용하여 B3/B4와 직접 M0…M6를 얻는 consumer, exact binomial frame/center map, 안정적인 raw·centered order2/4/6 평가를 구현했다. Temperature-grid remapping의 분산을 새 모멘트로 가져오지 않는다. cold elastic Thomson 모형에서의 유한 모멘트 부분계는 정확히 닫히지만 주파수 스펙트럼은 여전히 유한 Taylor 근사다. 실제 실행·parity·수렴 수치는 위 aggregate와 각 `RUN.json`을 따른다.

전자 열분포·Te(z), thermal Compton 및 microscopic electron-recoil frequency redistribution은 별도의 물리 입력과 연산자다. native 배경의 bulk momentum recoil과 이 분광 에너지 교환을 같은 효과로 취급하지 않는다. SDIRK2/유한 angular projection의 signed even moments·Gram defects를 보존하고, 양의 측도 조건이 없는 경우 조건부 remainder bound를 물리 인증으로 사용하지 않는다. Intensity 중심화로 C1_I가 사라져도 C1_Q/U는 남는다.

유도와 코드 계약: `docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/R5_DERIVATION.md`, `docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/R9_IMPLEMENTATION_PLAN.md`, `htt/obsstat/spectral_moments.py`. 기존 모멘트 원리는 [Pitrou–Stebbins](https://arxiv.org/abs/1402.0968v2) 등에서 재사용했으며 source-specific Bianchi 응용의 결과를 별도로 평가한다.

## 첫 작업: portable 결과 분석

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
HTT_R151_DOC=docs/research_program/observational_publication_20261015/R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130
HTT_R149_DOC=docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130
HTT_R151_WORK=$(mktemp -d /home/cosmosapjw/htt-r151-local-analysis.XXXXXX)
HTT_R151_REPORT="$HTT_R151_WORK/report"
.venv/bin/python -m scripts.r151.aggregate --plan "$HTT_R151_DOC/PLAN.json" \
  --results-root "$HTT_R151_DOC/RESULTS" --output-dir "$HTT_R151_REPORT" --require-complete
```

위 명령은 보존된 결과를 집계하며 native binary나 network를 필요로 하지 않는다. `AGGREGATE.json`, `JOB_SUMMARY.csv`, `SPECTRAL_SUMMARY.csv`, `COMPARISONS.csv`, `REPORT.md`를 읽는다. 모든 job 완료가 요구되지 않는 중간 분석에서는 `--require-complete`를 생략하고 missing/failed 상태를 보존한다. 출력 파일이 이미 있는 디렉터리를 덮어쓰지 않는다.

각 `RESULTS/<job_id>/attempt_<index>/`의 `FIELDS.npz`는 raw native arrays, `OBSERVABLES.npz`는 파생 관측량이다. `ANALYSIS.json`, `PARITY.json`, `FIRAS.json`, `RUN.json`으로 단위·source·frame·실행 의미를 확인한다. 새 분석에서 raw carrier와 파생 배열 이름을 바꾸거나 eigenvalue를 clip하지 않는다.

분석 순서는 (1) 같은 설정의 REC/REI arm 차이, (2) 같은 source의 time/angular·독립 spectral-angle 차이, (3) raw/centered와 order2/4/6 차이, (4) paired late-tail 차이, (5) 실제 instrument/background nuisance 비교다. 전체 장의 해상도 차이를 작은 paired response의 오차상한으로 그대로 대체하지 않는다. FLRW 영 근처에서는 절대오차를 사용한다.

저장된 native moments에서 주파수·HFI·FIRAS 관측량을 다시 계산할 때는 다음 명령을 쓴다. native build 없이 입력 receipt와 배열 checksum을 확인하고 새 결과를 별도 디렉터리에 저장한다.

```bash
.venv/bin/python -m scripts.r151.reanalyse \
  --job VIh_actual_he30_s2048_l12_spec12_harmonic \
  --output "$HTT_R151_WORK/reanalysis"
```

동일 배열로 차수 공유 최적화를 다시 측정하려면 아래를 쓴다. 이 benchmark는 native solver 전체 속도를 측정하지 않는다.

```bash
.venv/bin/python -m scripts.r151.benchmark_spectral_moments \
  --input-npz "$HTT_R151_DOC/RESULTS/JOB_ID/attempt_0000/OBSERVABLES.npz" \
  --key moments_IQU --output "$HTT_R151_REPORT/PREFIX_BENCHMARK.json"
```

`JOB_ID`는 실제 PLAN/aggregate ID로 선택한다. `moments_IQU`가 해당 파일의 배열 목록에 있는지 먼저 확인하고 다른 schema의 배열을 shape만 맞춰 사용하지 않는다.

## native 재실행과 복원

수치 비교가 새로운 필요를 드러낸 경우에만 동일 source lock에 묶인 native job을 선택한다. `campaign`은 default dry run도 binary/build receipt를 검증한다. C10 cleanup 뒤에는 해당 C10 backup/restore receipt에 명시된 R151 실행 bundle을 먼저 복원하고 source lock을 맞춘다. 이 handoff는 아직 확인되지 않은 restore 명령을 만들어내지 않는다.

```bash
.venv/bin/python -m scripts.r151.campaign --group paired_source
.venv/bin/python -m scripts.r151.campaign --execute --group paired_source --job JOB_ID
```

그룹은 `main`, `refine`, `paired_source`, `paired_tail`, `spectral_angle`, `ray_reference`, `all`이다. `--retry`는 원인을 해소한 실패 attempt 재실행에 사용한다. 성공한 과거 attempt를 덮어쓰거나 마지막 폴더 이름만으로 성공을 선택하지 않는다.

## 여섯 대주제

| 주제 | 이번 입력의 역할 | 다음 로컬 분석 |
|---|---|---|
| P1: signed five-variable inference | source/frame-qualified photon 입력을 제공한다. selected sample의 physical anchor를 자동 생성하지 않는다. | R149의2048 coupled draws·weights·unknown mass를 유지하고 anchor/selection에 따른 identified interval을 비교한다. |
| P2: common-sky low-ell morphology | HFI common-channel에서 고차 분광 재구성과 signed sky를 제공한다. | Commander/SMICA/HM/OE와 같은 연산자에서 foreground/noise/processing model을 비교하고 joint null을 구성한다. |
| P3: CF4 directional expansion | 원래 calibration/PV/selection 분석의 frame·source 의무를 재사용한다. | 같은 selected object/window에서 calibration, PV covariance, depth response를 비교하고 CF3 version/2M++ 입력을 해결한다. |
| P4: local boost/global tilt | source-history별 분광 응답과 exact frame moment map을 제공한다. | endpoint boost와 history response에 동일 nuisance projection을 적용하고 radio의 실제 reselection/cross covariance를 연결한다. |
| P5: Bianchi family identification | VIh/VIIh finite source-response atlas와 spectral/time/angular 비교 입력을 제공한다. | withheld source/IC 예측, family confusion/injection과 calibrated likelihood를 검증한다. 일반 VIh를 exceptional VI−1/9 검증으로 대체하지 않는다. |
| P6: beyond-FLRW kinematics | 같은 photon frame의 moments를 normal-flux 검토에 제공한다. | 복구된 Gaia3142 source의 scan/AGN/frame calibration과 Sachs/Jacobi·position-drift operator를 결합한다. |

## 일곱 PHY 교차 경로

| 경로 | 연결 | 다음 분석의 특정 입력 |
|---|---|---|
| PHY-01 | P3·P6·P5 | CF4 selected covariance와 같은 congruence의 finite-z optical/normal-flux response |
| PHY-02 | P2·P6·P5 | 직접 photon moments, radiation fraction와 다른 matter의 normal flux/stress 및 covariance |
| PHY-03 | P2·P4 | photon/radio source별 frequency·selection response와 공통 beta 가정 |
| PHY-04 | P6·P4·P5 | observer clock·source redshift·position-drift Jacobian·Gaia frame null |
| PHY-05 | P5·P6 | exceptional VI−1/9 독립 shear/flux rank와 joint covariance·optical operator |
| PHY-06 | P1·P2·P5·P6 | source-matched moments와 eigenframe/history의 withheld prediction·higher-order remainder |
| PHY-07 | P1·P3·radio | 같은 radial weights의 covariance와 radio reselection·cross-probe calibration |

R67의 A1–A7 축과 위 PHY-01–07은 서로 다른 분류다. `PROGRAM_MAPPING.json`은 원래42 science,11 source qualifier,7 PHY를 모두 보존한다. R78 원본 SHA `90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`, 원래42 payload SHA `e3264e105cabf78ddac37addc36cacc3cfa05ee942e33e54b431b22e3e87de0d`; 60개 ID와129개 edges 및 acceptance/state는 변경하지 않았다.

## 실제 자료와 추가 취득 준비

R150 공식 HFI RIMO는 재사용하며, R151의 FIRAS 43행 source는 실제 `FIRAS_RECEIPT.json`을 따른다. R149에서 checksum 검증한 Pantheon+ catalog/STAT+SYS/STATONLY, SDSS randoms, Planck PR3 SMICA의 다섯 제품을 다시 다운로드하지 않는다. `INPUT_GAPS.json`은 해당 과거 hash와 현재 existence/size 확인을 구별한다.

```bash
.venv/bin/python -m scripts.r149.acquire --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" \
  --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --plan
```

선택한 product의 공식 byte 크기와 사용 목적이 정해지면 아래의 환경변수를 설정하고 명시적인 다운로드 명령을 사용한다. 이 인수인계 생성기는 다운로드나 TAP submission을 실행하지 않는다.

```bash
.venv/bin/python -m scripts.r149.acquire --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" \
  --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --download sdss_pv_mocks \
  --output-root "$HTT_DATA_ROOT" --max-bytes "$HTT_DOWNLOAD_MAX_BYTES"
```

| 입력 | 확인된 상태와 다음 조치 |
|---|---|
| [SDSS PV release6640513](https://zenodo.org/records/6640513) | catalogue release checksum과 기존6824749 파일이 다르다. semantic/version 비교 후 선택하고 mocks는 manifest URL·MD5와 measured byte budget으로 취득한다. CF4 overlap을 독립 holdout으로 취급하지 않는다. |
| CF3/6dFGSv | 과거14개 입력 중9개 exact,3VOT changed,2metadata missing이다. 새 documentation version을 확보하고 table semantic identity를 검사한다. |
| 2M++ | 검증된 velocity grid와 axis·units·box·beta·external velocity·frame binding이 없다. product URL/checksum을 확보하기 전 임의 파일명을 만들지 않는다. |
| [Gaia archive](https://www.cosmos.esa.int/web/gaia-users/archive/programmatic-access) | 3142-row counterpart는 이미 복구됐고 새 missing 입력이 아니다. ADQL은 prepared/not submitted이며 필요할 때 source/calibration 구분을 지정한다. |
| [HFI RIMO](https://irsa.ipac.caltech.edu/data/Planck/release_3/ancillary-data/HFI_RIMO_R3.00.fits) | common-channel response는 사용 가능하다. Detector별 polarization/bandpass mismatch·component weights·beam/mask/high-ell·joint covariance가 남는다. |
| [FIRAS](https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_spect.html) | 공식43주파수와 diagonal sigma·Galaxy template를 확보했다. full frequency covariance와 실제 measurement/calibration law는 별도다. |
| [HST HeII proposal13013](https://esdcdoi.esac.esa.int/doi/html/data/astronomy/hst/13013.html) | proposal·DOI가 확인돼 있다. 개별 exposure/calibration manifest와 IGM density/Te/UV-background model을 선택한 뒤 xe history를 제한한다. |

CF3 metadata 공식 endpoint: [J/AJ/152/50](https://vizier.idia.ac.za/viz-bin/VizieR?-source=J/AJ/152/50&-meta.all), [J/MNRAS/445/2677](https://vizier.idia.ac.za/viz-bin/VizieR?-source=J/MNRAS/445/2677&-meta.all). HTML documentation을 raw-data downloader의 형식 검사를 해제해서 넣지 않는다.

## 60개 node의 정확한 위치

아래 상태는 canonical 원문이다. 관계는 이번 결과의 적용 위치이며 acceptance 판정이 아니다. 각 node의 원문 objective·acceptance·전체 inbound edge·기존 jobs·source citations·세부 다음 분석은 `PROGRAM_MAPPING.json`에 있다.

| ID | 주제 | canonical state | R151 관계 |
|---|---|---|---|
| E0 | COMMON | completed_scoped | existing_evidence_reused |
| E1 | COMMON | completed_scoped | existing_evidence_reused |
| E2 | COMMON | completed_scoped | existing_evidence_reused |
| E3 | COMMON | completed_scoped | existing_evidence_reused |
| X01 | COMMON | completed_scoped | direct_support_within_scope |
| X02 | COMMON | completed_scoped | direct_support_within_scope |
| X03 | COMMON | completed_scoped | existing_evidence_reused |
| S01 | P1 | completed_scoped | prerequisite_support |
| S02 | P1 | blocked_input | existing_evidence_reused |
| S03 | P1 | pending | existing_evidence_reused |
| S04 | P1 | pending | existing_evidence_reused |
| S05 | P1 | pending | existing_evidence_reused |
| S06 | P1 | pending | existing_evidence_reused |
| L01 | P2 | completed_scoped | prerequisite_support |
| L02 | P2 | completed_scoped | prerequisite_support |
| L03 | P2 | pending | existing_evidence_reused |
| L04 | P2 | pending | existing_evidence_reused |
| L05 | P2 | pending | existing_evidence_reused |
| L06 | P2 | pending | existing_evidence_reused |
| H01 | P3 | completed_scoped | existing_evidence_reused |
| H02 | P3 | pending | existing_evidence_reused |
| H03 | P3 | completed_scoped | existing_evidence_reused |
| H04 | P3 | pending | existing_evidence_reused |
| H05 | P3 | pending | existing_evidence_reused |
| H06 | P3 | pending | existing_evidence_reused |
| V01 | P4 | completed_scoped | prerequisite_support |
| V02 | P4 | completed_scoped | prerequisite_support |
| V03 | P4 | completed_scoped | direct_support_within_scope |
| V04 | P4 | pending | prerequisite_support |
| V05 | P4 | pending | existing_evidence_reused |
| V06 | P4 | pending | existing_evidence_reused |
| B01 | P5 | completed_scoped | prerequisite_support |
| B02 | P5 | pending | direct_support_within_scope |
| B03 | P5 | pending | prerequisite_support |
| B04 | P5 | pending | prerequisite_support |
| B05 | P5 | pending | prerequisite_support |
| K01 | P6 | completed_scoped | prerequisite_support |
| K02 | P6 | completed_scoped | existing_evidence_reused |
| K03 | P6 | pending | existing_evidence_reused |
| K04 | P6 | pending | prerequisite_support |
| K05 | P6 | pending | existing_evidence_reused |
| K06 | P6 | pending | existing_evidence_reused |
| SQ-CF4 | P3 | ready_scoped | existing_evidence_reused |
| SQ-GAIA | P6 | ready_scoped | existing_evidence_reused |
| SQ-RADIO | P4 | ready_scoped | existing_evidence_reused |
| SQ-FRAME | COMMON | ready_scoped | direct_support_within_scope |
| SQ-P1-ANCHOR | P1 | blocked_physical_anchor | existing_evidence_reused |
| SQ-CMB-NULL | P2 | blocked_source | existing_evidence_reused |
| SQ-PHOTON-FLUX | P2 | blocked_source | direct_support_within_scope |
| SQ-LIE-FLUX | P5 | blocked_source | prerequisite_support |
| SQ-OPTICAL | COMMON | pending_conditional | prerequisite_support |
| SQ-CROSS-COV | COMMON | pending_dependency | existing_evidence_reused |
| SQ-NATIVE | P5 | blocked_external | direct_support_within_scope |
| PHY-01 | CROSS | theory_verified_physical_data_pending | existing_evidence_reused |
| PHY-02 | CROSS | theory_verified_physical_data_pending | direct_support_within_scope |
| PHY-03 | CROSS | theory_verified_physical_data_pending | prerequisite_support |
| PHY-04 | CROSS | theory_verified_physical_data_pending | prerequisite_support |
| PHY-05 | CROSS | theory_verified_physical_data_pending | prerequisite_support |
| PHY-06 | CROSS | theory_verified_physical_data_pending | direct_support_within_scope |
| PHY-07 | CROSS | theory_verified_physical_data_pending | existing_evidence_reused |

과학 상태와 실행 성공, 수치 검산, 백업·push는 서로 다른 근거다. 이 handoff가 보존한 hash는 입력 identity를 확인하며, 관측 검출이나 60-node 전체 완료를 뜻하지 않는다.

