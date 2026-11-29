# R150: 과학 프로그램과 로컬 분석 인수인계

R150는 BASS·REC·REI를 htt_base의 관측자·소스·광자 관측량 계산에 적용한다. 다음 로컬 세션은 보존된 native 출력에서 source/observer/spectral 의존성을 분석하고, R149의 실제 관측 자료와 연결하는 데 집중한다. 이 문서의 60개 노드 매핑은 새 acceptance 판정이 아니라 각 계산의 적용 위치와 남은 입력을 설명하는 overlay다.

R150 실제 실행 상태와 수치는 각 attempt의 `RUN.json`, `OBSERVER.json`, 해당하는 `MIXTURE.json` 및 최종 집계 결과를 따른다. `PLAN.json`의 37개 job은 계획 수이며, exit 상태·필수 출력·입력 identity를 읽기 전에 완료 수로 사용하지 않는다.

## 1. 저장소와 기준

- 저장소: `/home/cosmosapjw/Dropbox/bianchi/htt_base`
- 작업 branch: `research/r69-observable-physics-bridges-20261118`
- R150: `docs/research_program/observational_publication_20261015/R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130`
- R149: `docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130`
- 과학 SSOT: `R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json`

원본 DAG SHA256은 `90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`이고, original42 payload SHA256은 `e3264e105cabf78ddac37addc36cacc3cfa05ee942e33e54b431b22e3e87de0d`다. `PROGRAM_MAPPING.json`은 원래 60개 ID와 state·acceptance, 129개 edge, 각 노드에 연결된 기존 job 및 다음 분석을 담는다. 의존성은 qualification overlay까지 들어 있는 `edges`를 사용한다. `depends_on`만 읽으면 일부 선행 조건이 빠진다.

분류는 원래 과학 노드 42개, source qualifier 11개, PHY route 7개다. 여섯 논문 주제는 P1–P6이며 R67의 A1–A7 연구 축과 일곱 PHY 교차 경로는 다른 분류다. 모든 원상태와 acceptance를 보존했다. 과거 SQ-NATIVE의 “external/no-native” 운영 문구는 현재 사용자와 R101의 native 응용·개발 허용을 제한하지 않는다. 실제 source closure·coverage·독립 benchmark 의무는 현재 결과의 범위에 맞게 유지한다.

## 2. 이번 계산이 직접 보강하는 노드

직접 연결은 `V03, B02, SQ-FRAME, SQ-PHOTON-FLUX, SQ-NATIVE, PHY-02, PHY-06`이며, provenance와 문헌 비교는 `X01, X02`에 연결된다. `B03, L01, V04, K04, SQ-OPTICAL` 등에 대해서는 후속 입력을 제공한다. 현재 관측자에서 photon sky를 얻는 계산과 Sachs/Jacobi·Gaia position-drift를 얻는 계산은 서로 다른 의무다.

| 구성 | 사용할 실제 출력 | 다음 분석 |
|---|---|---|
| z4→z0 및 후기 이온화 | 기하별 actual/raw/actual+REI arm, hold/he25/he30/he35 tails, `NATIVE.npz`와 source table receipt | 같은 source/IC에서 endpoint 변화, 후기 source 변화, 시간·각도·table 해상도 차이를 각각 비교한다. |
| 편광 bolometric 관측량 | `FIELDS.npz`의 기존 정규화·matrix fourth-root I/Q/U와 signed all-m 계수, `OBSERVER.json` | 공통 intensity 정규화에서 nonlinear 변환 차이와 T/E/B별 변화를 비교한다. 기존 산출물과 새 matrix 정의를 모두 보존한다. |
| normal/host 프레임과 photon moments | B3/B4/log moments, direction·weight·Doppler 관계와 PSD/Gram 진단 | 한 ray의 프레임 변환 일치와 전체 구면 적분의 차이를 구분한다. total normal flux에는 다른 matter 성분이 필요하다. |
| finite Planck mixture | 해당 attempt의 `MIXTURE.json`, mixture arrays와 64/128-cell 비교 | 30·70·100·143·217·353 GHz의 monochromatic `K_CMB` 값과 declared Taylor bound, support/grid 오차를 따로 평가한다. 공식 HFI common-channel bandpass는 C8에서 실제 적분했다. Detector별 polarized response와 component-separation operator는 별도 입력이다. |

REC baseline은 VIh와 VIIh에 맞는 이력으로 선택한다. 추가 REI arm은 같은 grid에서 `matched_REC + (REI_full − raw)`로 정의한 intervention이다. 이를 실제로 풀지 않은 jointly coupled chemistry 해라고 해석하지 않는다. 후기 tail도 명시된 조건부 source이며, 채택된 tail 간 차이는 그 물리 입력의 민감도다.

독립 observer-grid projection과 기존 backward-characteristic native LOS 계수의 차이에는 angular/source replay 차이가 포함된다. 두 경로의 차이를 matrix temperature 변환 효과 하나에 배정하지 않는다. 출력 ell 범위와 native 내부 hierarchy lmax도 분리한다.

## 3. 여섯 주제의 다음 로컬 분석

| 대주제와 원래 ID | R150 연결 | 우선할 분석 및 남은 입력 |
|---|---|---|
| **P1**, `S01–S06`: tensorized five-variable inference | source/프레임 정의를 제공한다. 현재 native photon source가 P1 selected sample의 물리적 anchor를 자동 제공하지 않는다. | R149 `p1_ordering`의 같은-ID 2,048 draw·weight·unknown mass를 유지하며 calibration/selection에 대한 identified interval을 계산한다. `SQ-P1-ANCHOR`와 공동 법칙이 핵심 입력이다. |
| **P2**, `L01–L06`: low-ell 형태와 광자 관측량 | matrix/spectral/normal-frame 변환을 실제 native 출력에 적용한다. | Commander300, SMICA–Commander, HM/OE를 함께 설명하는 foreground/noise/source model을 비교한다. C8의 common-channel bandpass 결과에 detector·component·mask·beam 응답을 결합하고 ell>8 remainder를 전파한 뒤 qualified null에 결합한다. `SQ-CMB-NULL`은 자료 수만 늘려 충족되지 않는다. |
| **P3**, `H01–H06`: 방향·적색편이 Hubble factor | named source/observer의 전송 convention을 제공한다. CF4의 관측 law 분석은 R149 결과를 재사용한다. | `cf4_joint`와 `cf4_kband`의 같은 object/window에서 method calibration·PV·selection covariance를 비교한다. CF3 metadata/source-version 문제와 2M++ grid/convention을 해결한 후 추가 fit을 시행한다. |
| **P4**, `V01–V06`: local boost와 global tilt | `V03`의 시간 이력 전송을 보강한다. | endpoint boost와 history perturbation을 동일 관측 연산자에 넣어 nuisance-projected singular spectrum을 평가한다. radio의 실제 reselection response, 공통 beta 가정과 cross covariance가 필요하다. |
| **P5**, `B01–B05`: Bianchi 분류 | `B02/SQ-NATIVE`의 VIh/VIIh finite atlas·현재 관측자·source 민감도를 보강한다. | 같은 geometry에서 withheld source/IC 예측을 평가하고 resolution/source 오차를 별도로 둔다. 실제 Planck operator와 null을 확보한 뒤 `B03/B04`의 confusion·injection 비교로 진행한다. 일반 VIh 결과를 exceptional VI−1/9의 검증으로 대체하지 않는다. |
| **P6**, `K01–K06`: beyond-FLRW 운동학 | normal/host photon map과 프레임 정의를 제공한다. | 복구된 3,142-row Gaia frame 입력으로 AGN/redshift/scan/patch calibration을 분석한다. CF4와 결합하려면 같은 congruence의 Sachs/Jacobi·position-drift response와 full block covariance가 필요하다. |

COMMON 7개 ID는 `E0,E1,E2,E3,X01,X02,X03`다. 기존 근거를 재사용하며 source/입력 identity와 실제 새 결과를 구분한다. Source qualifier 11개는 `SQ-CF4,SQ-GAIA,SQ-RADIO,SQ-FRAME,SQ-P1-ANCHOR,SQ-CMB-NULL,SQ-PHOTON-FLUX,SQ-LIE-FLUX,SQ-OPTICAL,SQ-CROSS-COV,SQ-NATIVE`다. 각 노드의 exact acceptance와 들어오는 edge는 JSON에 보존했다.

## 4. 일곱 PHY 교차 경로

| 경로 | 이번 결과를 사용하는 방식 | 아직 필요한 판별 입력 |
|---|---|---|
| `PHY-01`, P3·P6·P5 | 기존 CF4 window leakage와 R149 normal-flux 결과를 재사용한다. | 같은 selected 35,970-group weight, method/PV covariance, 독립 normal shear/flux와 finite-z optical response |
| `PHY-02`, P2·P6·P5 | R150 photon moments를 같은 프레임 PSD 진단과 기존 Codazzi 구성에 연결한다. | photon/total energy fraction, 다른 matter의 flux/stress, 공동 covariance와 CMB null |
| `PHY-03`, P2·P4 | photon spectral/frame map을 radio–photon의 공통 beta 가정 점검에 쓴다. | source별 k,kappa, 실제 flux/spectral selection·LSS law, 같은 beta라는 물리 가정 |
| `PHY-04`, P6·P4·P5 | 현재 photon observer convention을 future Gaia drift 계산의 기준으로 쓴다. | source redshift/clock, position-drift Jacobian, scan/AGN/frame null; z0 sky 자체는 drift 관측량이 아니다. |
| `PHY-05`, P5·P6 | R149 exceptional VI−1/9 rank2·left-null과 noisy residual 구분을 재사용한다. | 독립 shear/flux 및 joint covariance의 실제 rank, physical orientation/optical transfer |
| `PHY-06`, P1·P2·P5·P6 | R150 실제 시간 이력과 signed photon multipoles, REC/REI·spectral 변화를 사용한다. | 동일 source에서 normal eigenframe 변화와 photon hierarchy의 withheld 예측, Sachs와 higher-moment remainder |
| `PHY-07`, P1·P3·radio | 기존 radius-dependent design과 CF4/radio 실제 fit을 재사용한다. | selected calibration/PV covariance, 공통 beta·selection law와 CF4–radio cross covariance |

## 5. 로컬 세션 실행 순서

기존 가상환경과 package path를 사용한다.

~~~bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
HTT_R150_DOC=docs/research_program/observational_publication_20261015/R150_LATE_OBSERVER_SPECTRAL_BRIDGE_20261130
HTT_R149_DOC=docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130
~~~

**첫 작업은 portable 결과 분석이다.** `RESULTS/<job_id>/attempt_<index>/NATIVE.npz`, `FIELDS.npz`, `OBSERVER.json`, 해당 `MIXTURE.json`를 사용한다. 실패 attempt도 보존하고 가장 마지막 디렉터리 이름만으로 성공을 선택하지 않는다. 아래 명령은 마지막 completed attempt의 `RUN.json`과 전체 artifact SHA256·byte 수를 확인하여 비교표를 만든다. 더 뒤의 실패 attempt도 이력에 남기며, 완료 artifact가 바뀌었으면 이전 결과로 조용히 되돌아가지 않고 오류를 낸다.

~~~bash
HTT_R150_REPORT=$(mktemp -d /home/cosmosapjw/htt-r150-reanalysis.XXXXXX)
.venv/bin/python -m scripts.r150.aggregate \
  --plan "$HTT_R150_DOC/PLAN.json" \
  --results-root "$HTT_R150_DOC/RESULTS" \
  --output-dir "$HTT_R150_REPORT"
~~~

출력은 `AGGREGATE.json`과 `SUMMARY.csv`다. 기존 보고서를 덮어쓰지 않도록 새 디렉터리를 사용한다. 완료되지 않은 입력은 비교 결과에서 `missing_completed_input`으로 남는다. T/E/B별 차이, REC·REI·tail·시간·각도·table 해상도, 64/128-bin mixture를 각각 동일하게 지정된 비교 범위에서 읽는다. FLRW 제어는 영에 대한 상대오차 대신 absolute numerical floor를 쓴다. 독립 observer 투영과 LOS의 차이는 별도 비교이며, native 물리·수치 의존성과 temperature 정의의 변화를 혼합하지 않는다.

개별 attempt의 파생 관측량과 프레임 텐서를 다시 계산할 때는 다음을 실행한다. `NEW_LABEL`은 아직 존재하지 않는 새 출력 디렉터리 이름으로 정한다.

~~~bash
.venv/bin/python -m scripts.r150.reanalyse \
  --attempt "$HTT_R150_DOC/RESULTS/VIh_z0_actual_he30_s2048_l12_t256_m0/attempt_0000" \
  --output-dir /home/cosmosapjw/htt-r150-local-analysis/NEW_LABEL
~~~

이 명령은 `NATIVE.npz`를 receipt의 SHA256·byte 수와 맞춘 뒤 `FIELDS.npz`, `OBSERVER.json`, `FRAME_TENSORS.json`, 해당 `MIXTURE.json` 및 `REANALYSIS.json`을 만든다. Native solver나 network가 필요하지 않다. C7의 위 VIh attempt에서 기존 파생 배열 32개가 bitwise 재생성됐다는 직접 검증은 `C7_PORTABLE_CHECK.json`에 보존돼 있다. 이 검증의 범위는 해당 입력과 당시 분석 코드다.

분석 결과를 바꾸는 새 source·해상도 의무가 있을 때 native job을 선택한다. **다음 campaign 명령은 dry run도 native source lock과 binary를 먼저 확인한다.** C10 cleanup 후에는 검증된 binary archive를 원래 경로에 복원하고 `SOURCE_LOCK.json`의 binary/input hash를 맞춘 다음 사용한다. Portable `aggregate`·`reanalyse`에는 이 복원이 필요하지 않다.

~~~bash
.venv/bin/python -m scripts.r150.campaign --group main
~~~

복원 후 실행 목록만 확인하는 위 명령에 `--execute`를 추가하면 실제 실행한다. 개별 작업은 `--job ID`로 선택한다. `--retry`는 원인과 변경 입력이 있는 재시도에 사용한다. `prepare.py`나 `plan.py`로 이미 존재하는 고정 입력·TABLES·PLAN을 다시 생성하지 않는다.

R149의 관측 분석은 기존 완료 결과를 먼저 사용한다. 새 입력/모델 비교에 필요한 경우 다음처럼 개별 job을 고른다.

~~~bash
.venv/bin/python -m scripts.r149.program_plan run \
  --plan "$HTT_R149_DOC/ANALYSIS_PLAN.json" --job gaia_frame

.venv/bin/python -m scripts.r149.program_plan run \
  --plan "$HTT_R149_DOC/ANALYSIS_PLAN.json" --job cf4_kband \
  --execute --timeout 7200
~~~

첫 명령은 dry run이다. 최종 R149 plan은 `/home/cosmosapjw/htt-r149-local-analysis`를 쓴다. source/code identity가 변했으면 새 version을 검토한 뒤 fresh plan을 만들고 원래 plan을 덮어쓰지 않는다. `--node B03` 등은 관련 여러 job 선택일 뿐 원래 science acceptance 변경 명령이 아니다.

R149에서 완료된 17개 경로와 입력 대기 2개 경로는 해당 `EXECUTION_SUMMARY.json`에 남아 있다. Gaia flags와 counterpart astrometry는 다른 입력이다. D08G counterpart는 이미 복구됐으므로 missing 상태로 다시 분류하지 않는다.

## 6. 추가 자료 취득 준비와 재사용

다음 offline inventory 명령은 실제 전송을 시작하지 않고 manifest checksum으로 기존 파일을 확인한다.

~~~bash
.venv/bin/python -m scripts.r149.acquire \
  --sources "$HTT_R149_DOC/DOWNLOAD_SOURCES.json" \
  --inventory "$HTT_R149_DOC/DOWNLOAD_INVENTORY.json" --plan
~~~

R149에서 전체 checksum을 검증한 기존 제품은 Pantheon+ catalog, STAT+SYS covariance, STATONLY covariance, SDSS PV randoms, Planck PR3 SMICA full map의 **다섯 개**다. exact paths·bytes·SHA는 `PROGRAM_MAPPING.json`의 `data_acquisition`와 R149 `C10_DOWNLOAD_READY.json`에 있다. 이번 인수인계에서는 그 검증을 재사용했으며 대용량 파일을 다시 읽거나 다운로드하지 않았다.

| 자료 | 준비 상태 | 다음 최소 행동 |
|---|---|---|
| SDSS PV catalog, release 6640513/v1.1.0 | 공식 URL·MD5가 manifest에 있다. local 6824749 경로의 catalog는 요청한 release checksum과 다르다. | 기존 table의 row/column·units·version을 비교해 사용할 release를 고른다. 필요한 release만 별도 디렉터리에 취득한다. |
| SDSS PV mocks | 공식 archive URL·MD5 준비, 조사한 local 경로에서 검증된 archive 없음 | 전체 byte 크기를 확인하고 명시적 budget으로 취득한다. CF4와 object overlap을 평가한 뒤 holdout 여부를 정한다. |
| CF3/6dFGSv overlap | 14개 입력 중 9개 exact, 3개 VOT changed bytes, metadata HTML 2개 missing | 문서 두 개를 공식 source의 새 version으로 확보하고 세 VOT의 scientific table equivalence를 검토한다. 과거 byte replay와 새로운 분석을 분리한다. |
| 2M++ velocity grid | 검증된 grid 입력 없음 | grid SHA, axis·units·box·beta·external velocity·frame을 함께 확보한 뒤 `twompp_velocity`와 `twompp_sha256`를 binding한다. |
| Gaia DR3/ICRF3 | 277 local slice에서 복구한 3,142-row counterpart 및 기존 flags 사용 가능 | source-specific calibration 분석부터 수행한다. manifest의 ADQL은 prepared/not submitted이며 direct-file downloader는 TAP POST를 제출하지 않는다. |
| Planck physical null/response | SMICA가 이미 있고, C8에서 공식 PR3 HFI RIMO 1,005,120 bytes를 새로 검증·적용했다. | Detector별 polarization leakage·component weights·residual foreground·release-matched joint simulation이 남는다. Common-channel response만으로 전체 관측 연산자가 닫히지는 않는다. |

Manifest downloader는 `--download ID --output-root PATH --max-bytes INTEGER`를 명시해야 전송한다. 실제 product·byte budget을 선택한 다음에만 사용한다. HTTPS allowlist, Range/If-Range, checksum, size와 content-kind 검사를 유지하고, 불일치 부분파일은 명시적 `--restart`로 별도 quarantine 후 재개한다.

CF3 metadata의 원래 공식 endpoint는 다음과 같다. 직접 데이터 downloader의 HTML-error 방지를 풀어 이 문서를 넣지 않는다. 별도 documentation source/version으로 기록한다.

- [J/AJ/152/50 metadata](https://vizier.idia.ac.za/viz-bin/VizieR?-source=J/AJ/152/50&-meta.all)
- [J/MNRAS/445/2677 metadata](https://vizier.idia.ac.za/viz-bin/VizieR?-source=J/MNRAS/445/2677&-meta.all)

## 7. 결과를 채택하는 범위

R150의 source·observer·spectral adapter는 현재 native application의 구현과 수치 비교를 위한 산출물이다. 로컬에서는 같은 입력으로 완료 계산을 반복하기보다 새 source 모델·선택 law·관측 연산자의 예측을 비교한다. 측정된 finite-grid 차이, conditional tail/mixture 모델, 실제 관측 covariance 및 physical closure의 상태를 함께 보존한다.

PCA, nuisance projection, finite ranks, polarized matrix temperature 및 spectral moment 원리는 선행연구에서 재사용했다. 구체적인 과학적 기여는 검증된 Bianchi source application과 comparator/held-out 예측에서 판정한다. 60개 노드 전체 완료, publication readiness 또는 cosmological detection을 실행 성공 수에서 추론하지 않는다.

## 8. C8–C10 실제 완료 결과와 분석 선택

본 계획37개와 초기 pilot2개를 실제 실행했고, 최종 통합 테스트68개 및 subtest58개가 통과했다. 실행 성공·관측량 수렴·물리적 추론의 근거는 각각 C8_VALIDATION.json, C8_COMPARISONS/AGGREGATE.json, INDEPENDENT_REVIEW/CAMPAIGN_ADDENDUM.md에 있다. 원래60개 노드의 acceptance는 바뀌지 않았다.

고해상도8192/l16의 mean y_log는 VIh1.480749266e-5, VIIh7.022571960e-10이다. VIh matrix E/B 보정은14.3999%/8.92604%로 안정적이다. REC/REI paired harmonic response는 두 해상도에서 안정적이지만 VIIh mean-y source response는1e-16 규모에서 부호가 바뀌므로 미해결이다. Low-z tail의 T 변화는 별도 paired-tail refinement가 없고, E/B보다 수치 오차 분리가 약하다.

양의 온도 혼합은128 bins에서도 variance reference gap이 약8e-6 남는다. 실제 bandpass 적분이나 finite-mixture Taylor bound로 이 오차를 제거할 수 없다. C8_BANDPASSES의 harmonic moment fields는K 단위의 2차 log-temperature 근사이며, mixture ray fields는microK 단위다. 두 경로의 수치·모형 한계를 별도로 유지한다.

C8_COMPARISONS/SUMMARY.csv, C8_PAIRED/PAIRED_RESPONSE_CONVERGENCE.json, C8_BANDPASSES/BANDPASS_APPLICATION.json과 NPZ가 바로 분석할 입력이다. 새 물리적 가정을 비교할 때는 다음 명령으로 paired 결과를 재생성할 수 있다.

~~~bash
.venv/bin/python -m scripts.r150.convergence \
  --plan "$HTT_R150_DOC/PLAN.json" \
  --results-root "$HTT_R150_DOC/RESULTS" \
  --output-dir /home/cosmosapjw/htt-r150-local-analysis/new-paired-analysis
~~~

분석에 원래 native 실행 디렉터리는 필요하지 않다. Native 실행 자체가 필요한 경우에만 다음 복원을 사용한다. 이 명령은 C10_BACKUP.json의 archive SHA와 각 member SHA를 검사하며 기존 실행 경로가 있으면 덮어쓰지 않는다. Archive 전 member readback은 실제 검증했고 restore 명령 자체의 전체 실행은 이번 종료 절차에서 반복하지 않았다.

~~~bash
.venv/bin/python -m scripts.r150.closeout restore
.venv/bin/python -m scripts.r150.campaign --group main
~~~

HFI 추가 입력은 OBSERVATIONAL_INPUTS/HFI_RIMO_RECEIPT.json에, 남은 데이터 취득 준비는 ADDITIONAL_INPUTS.json과 기존 R149 download manifests에 있다. 현재 source tail을 HeII 관측으로 좁힐 때는 Ly-alpha effective optical depth를 Thomson optical depth 또는 평균 xe로 직접 치환하지 말고 IGM density·temperature·UV-background 모형을 함께 사용한다.
