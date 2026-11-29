# R149 로컬 분석 인수인계

## 현재 위치

저장소 `/home/cosmosapjw/Dropbox/bianchi/htt_base`, branch `research/r69-observable-physics-bridges-20261118`를 사용한다. 실행 도구와 분석 코드는 반영되어 있다. 이번 R149의 최종 내용은 `RESULTS_KO.md`, 모든 원래 과학 노드의 후속 조건은 `SCIENCE60_HANDOFF.md`, 실제 실행은 `EXECUTION_SUMMARY.json`에 있다.

19개 분석·준비 경로 중17개를 실제로 실행했다. 나머지는 CF4 overlap의 원래 metadata HTML2개 및3VOTable source version, 2M++ velocity grid/convention 입력이다. 성공한 작업도 물리적 source qualification과 원래 노드 acceptance를 자동 충족하지 않는다. 원상태18 completed_scoped를 포함한60개 SSOT는 보존됐다.

## 첫 작업: 기존 결과로 분석하기

기존 자료를 다시 받거나 모든 계산을 반복할 필요는 없다. `RESULTS/`에 다음 결과가 있다.

| 목적 | 작업 ID | 우선 읽을 파일 |
|---|---|---|
| 기하별 REC/REI 형태·제약 mode | r149_native | NATIVE_RESULT.json, NATIVE_ANALYSIS.npz |
| Commander300 joint source adequacy | r149_commander | COMMANDER_RESULT.json, COMMANDER_ANALYSIS.npz |
| 같은 추정기의 SMICA–Commander 차이 | r149_components | COMPONENT_COMPARISON.json, COMPONENT_FITS.npz |
| HM/OE rank6 support와 complement | split_reduction | SPLIT_RESULT.json, SPLIT_ANALYSIS.npz |
| Bianchi template21쌍·384방향 | b03_projection | PROJECTION_RESULT.json, PROJECTION_ANALYSIS.npz |
| native Codazzi flux 및 derivative | frame_lie | NATIVE_FLUX_RESULT.json, NATIVE_FLUX_ANALYSIS.npz |
| 원본과 동일한200draw Gaia 분석 | gaia_agn_split | AGN_SPLIT.json |
| 원본 Gaia 기준 결과 | gaia_agn_reference | AGN_SPLIT.json |
| 복구된3,142행의 Gaia frame 비교 | gaia_frame | FRAME_LEAKAGE.json |
| CF439task/K-band 및 공동 bulk–H | cf4_kband, cf4_joint | KBAND_CONTRAST.json, CF4_BULK_HDIPOLE_JOINT.json |
| P1/교차 route/radio·frame | p1_ordering, cross_routes, radio_c1, radio_racs, frame_registry | 각 job 결과와 EXECUTION.json |

연구 우선순위는 다음 세 가지다. 첫째, Commander fullmap·component 차이·split을 함께 예측하는 foreground/noise/source model을 비교한다. 둘째, 같은 기하에서 유지한 REC/REI mode의 withheld source/geometry 예측을 평가한다. 셋째, Gaia와 CF4의 calibration/selection/observer-frame 가정을 변화시키며 실제 identified interval과 heldout residual을 비교한다. 통계의 부호와 전체 joint covariance를 유지한다.

## 재실행 명령

기존 `.venv`를 사용한다. 각 run은 독립 출력 디렉터리와 실행 영수증을 만들고, 명시적 `--execute`가 없으면 실행 목록만 표시한다.

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
HTT_R149_DOC=docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130

.venv/bin/python -m scripts.r149.program_plan run \
  --plan "$HTT_R149_DOC/ANALYSIS_PLAN.json" --node B03

.venv/bin/python -m scripts.r149.program_plan run \
  --plan "$HTT_R149_DOC/ANALYSIS_PLAN.json" --node B03 --execute
```

`--node B03`는 원래 node가 참조하는 여러 분석을 선택한다. 이 명령으로 original node acceptance가 변경되는 것은 아니다. 개별 분석은 `--job r149_commander`, `--job gaia_frame` 등으로 고른다. 최종 plan의 run root는 `/home/cosmosapjw/htt-r149-local-analysis`이며 이번 검증에 쓴 임시 run root와 분리되어 있다.

CF4 원래39개 task는 `--jobs3`, BLAS1thread를 유지한다. 실제 이 구성이459.223초에 완료됐다. 다른 장치·I/O 부하를 고려한 실행은 다음과 같다.

```bash
.venv/bin/python -m scripts.r149.program_plan run \
  --plan "$HTT_R149_DOC/ANALYSIS_PLAN.json" \
  --job cf4_kband --execute --timeout 7200
```

현재의 입력 해시나 code import closure가 바뀌면 저장된 plan은 실행을 거부한다. 새로운 source version을 검토한 뒤 새 plan을 만들어야 한다. 다음 명령은 현재 경로에서 fresh plan을 만드는 예다. 이미 존재하는 plan 파일은 덮어쓰지 않는다.

```bash
.venv/bin/python -m scripts.r149.program_plan plan \
  --cycle-dir "$HTT_R149_DOC" \
  --run-root /home/cosmosapjw/htt-r149-local-analysis-next \
  --bind gaia_agn_flags=/home/cosmosapjw/Downloads/htt_r108/gaia/D10F_gaia_crf3_xm_flags_only/gaia_crf3_xm_flags.fits \
  --bind gaia_frame_flags=/home/cosmosapjw/Dropbox/bianchi/htt_base/$HTT_R149_DOC/GAIA_FRAME_INPUT/ICRF3SX_FRAME_INPUT.fits \
  --bind icrf3=/home/cosmosapjw/Downloads/htt_r108/gaia/D08_icrf3_sx_vizier/icrf3_sx_table10.vot \
  --output /home/cosmosapjw/htt-r149-local-analysis-next/ANALYSIS_PLAN.json
```

Gaia의 membership flags와 counterpart astrometry를 서로 바꾸지 않는다. 후자는277개 기존 AIP slice에서 재구성되어 `GAIA_FRAME_INPUT/`에 보존됐고, 이번에는 새 다운로드가 필요 없었다. `prepare_gaia_frame`은 원래 FITS·slice 해시,3,142개의 고유 ID, 단위·오차·상관계수 및 위치 대조를 모두 확인한다.

Gaia AGN의 `--reference` 경로는 같은 source/seed/draw의 원본 결과와 모든 사용된 과학 출력을 대조한 후에만 결과를 쓴다. 이 경로의 전체 실행시간은141.275초였고 원본132.035초보다 짧지 않았다. 원본과 배경 부하가 달랐으므로 end-to-end 가속을 주장하지 않는다. 새 입력에서 원본 reference가 없으면 `--reference`를 생략하여 원래 full/delete-two 확인 경로를 실행하고 새 version으로 남긴다.

## 원본300쌍의 portable replay

`COMMANDER_SOURCE_BYTES.json.gz`는 원본307파일을 base64로 담은 검증 가능한 압축 snapshot이다. 기존 dirty 파일 없이도 다음 명령으로 동일한300쌍을 회복할 수 있다.

```bash
.venv/bin/python -m scripts.r149.intake \
  --source-index "$HTT_R149_DOC/SOURCE_INPUTS.json" \
  --source-snapshot "$HTT_R149_DOC/COMMANDER_SOURCE_BYTES.json.gz" \
  --output-dir /home/cosmosapjw/htt-r149-replayed-inputs
```

기존 output directory의 결과는 덮어쓰지 않는다. 모든 쌍의 signal+noise, estimator와 calibration identity를 검사한다.

## 데이터 취득 준비

```bash
.venv/bin/python -m scripts.r149.acquire \
  --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" --plan
```

이 명령은 네트워크를 호출하지 않는다. Manifest에는 pinned Pantheon+ 카탈로그·공분산, SDSS PV 카탈로그·randoms·mocks, Planck SMICA와 미제출 Gaia query가 있다. SMICA 관측 지도와 Gaia DR3 자료는 이미 존재하므로 이 source들은 자동 다운로드 대상이 아니다. `EXISTING_DATA.json`을 먼저 확인한다. Pantheon+/SDSS는 추가 비교 probe이며, CF4의 selection/cross covariance를 자동으로 대체하지 않는다. 특히 SDSS–CF4 object overlap을 독립 holdout으로 간주하지 않는다.

향후 개별 취득을 명시적으로 결정하면 `--download ID --output-root PATH --max-bytes INTEGER`를 사용한다. `--inventory FILE`은 source ID별 기존 경로를 먼저 checksum으로 확인하여 재취득을 피한다. 부분파일은 strong ETag/Last-Modified와 Range 검증을 사용한다. 손상되거나 checkpoint와 맞지 않는 `.part`는 자동 삭제되지 않으며, 명시적 `--restart`가 별도 quarantine을 만들고 새로 시작한다. 실제 데이터 전송은 이번 cycle에서 하지 않았다.

`CF4_OVERLAP_PREFLIGHT.json`의 과거 HTML 두 파일은 문서 provenance다. 직접 데이터 downloader의 HTML-error 방지 규칙을 해제해 임의 문서를 넣지 않는다. 공식 source의 새 문서/표를 별도 version으로 확보한 뒤3개 VOTable의 scientific row/column equivalence와 frame/calibration 정의를 비교한다. 과거 byte replay가 가능한 것과 새 source 분석을 분리한다.

2M++ 작업은 실제 velocity grid SHA와 축 순서·단위·box·beta·외부 속도 convention을 확인한 다음 `twompp_velocity`, `twompp_sha256` binding을 채운다. 값이 없는 source를 zero velocity로 채우지 않는다.

## 논문 결론으로 넘기기 전의 구체 조건

- Native z=4 bolometric 결과를 z=0 thermodynamic Planck 계수로 바꾸는 실제 late-time/source/frame/operator bridge가 필요하다.
- Commander의1/301 또는7-view3/301은 현재 ensemble에서 계산한 순위다. 물리적 source-law·foreground·selection/후향적 선택이 미해결인 상태에서 sigma나 cosmological detection으로 바꾸지 않는다.
- Source/nuisance projection의 PCA·Fisher·conformal 원리는 선행연구다. 검증한 Bianchi–REC/REI 적용과 geometry/source prediction이 이번 기여 후보다.
- 원래60노드별 조건을 `SCIENCE60_HANDOFF.md`로 따라가고, 완료된 계산을 반복하는 대신 새 입력·대안 가설·heldout 예측을 바꾸는 분석을 우선한다.

## 검증과 보존

`C9_TEST.txt`는 실제82tests/47subtests 통과를 기록한다. `C9_REVIEW_CLOSEOUT.json`은 source307 재검증, original42 및60node graph 보존, unrelated338상태 보존과 단일 worktree를 기록한다. 과거 missing-input 실패와600초 timeout은 `FAILED_EXECUTIONS/`에 남겼다. 최종 native producer pin/current-head 비교는 `C9_PRODUCER_STATUS.json`이다.

기존 R148 임시 사본은 앞선 자동 승인 검토가 삭제에 추가 확인을 요구해 보존했다. 검증된 R148 backup이 있다. R149 자체 run scratch의 archive/정리 결과는 `C10_BACKUP.json`, `C10_CLEANUP.json`에서 확인한다. 고유 source 자료나 원래 사용자 작업을 삭제하지 않는다.


### 최종 기존 자료 대조

Pantheon+ 카탈로그와 두 covariance, SDSS randoms, 전체 SMICA FITS의 다섯 제품은 manifest checksum과 일치하여 재다운로드가 필요 없다. SMICA2,013,312,960bytes의 전체 SHA도 R95 source pin과 일치한다. 기존 SDSS PV 카탈로그는 요청한 release checksum과 달라 source-version/row 비교가 필요하고, mock archive는 이번 경로 조사에서 검증하지 못했다. `C10_DOWNLOAD_READY.json`과 `EXISTING_DATA.json`에 exact identity를 기록했다. 네트워크 데이터 전송은0건이다.
