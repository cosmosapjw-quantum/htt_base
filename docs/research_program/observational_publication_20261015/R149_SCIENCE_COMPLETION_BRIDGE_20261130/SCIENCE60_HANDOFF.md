# HTT R149: 60개 과학 노드의 후속 분석 인수인계

이 문서는 6개 논문 대주제, 7개 PHY 교차 경로, 공통 기반과 source qualifier를 구분하여 현재 계산을 다음 실제 분석에 연결한다. BASS·REC·REI의 코드를 HTT의 전달함수·관측량·추론 문제에 적용하는 작업이며, 이번 루프에서는 producer 저장소 변경 없이 HTT consumer 계산을 진척시켰다. 계산에 성공한 job, 재현된 과거 결과, 물리적 source qualification, 원래 노드의 acceptance는 서로 다른 상태다.

## 기준과 실행 상태를 읽는 방법

과학 SSOT는 `docs/research_program/observational_publication_20261015/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json`이다. 해당 원본 SHA-256은 `90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`, 원래 42개 node payload의 canonical hash는 `e3264e105cabf78ddac37addc36cacc3cfa05ee942e33e54b431b22e3e87de0d`다. 직접 의존성은 원본 `nodes[].depends_on`에 없는 11개 qualification overlay까지 포함하는 **129개 `edges`**를 따른다. `NODE_JOB_MAP.json`은 이 매핑을 제공한다.

원상태는 변경하지 않았다: `completed_scoped` 18, `pending` 23, `blocked_input` 1, `theory_verified_physical_data_pending` 7, `ready_scoped` 4, `blocked_source` 3, `blocked_physical_anchor` 1, `pending_conditional` 1, `pending_dependency` 1, `blocked_external` 1. 합계는 원래 과학 노드 42개, source qualifier 11개, PHY 7개로 60개다. 아래 모든 원상태는 SSOT 문자열 그대로다. `completed_scoped`는 그 제한된 계산 범위의 상태다.

원래 42개 acceptance payload의 byte 보존은 과학적 기준을 낮추지 않는 조치다. 이를 과거 운영 제한의 재도입으로 해석하지 않는다. **사용자와 R101이 허용한 native 개발은 계속할 수 있다.** 특히 `SQ-NATIVE`의 역사적 `blocked_external` 문자열은 내부 BASS/REC/REI 응용 개발이나 HTT 고유 방법 구성을 금지하지 않는다. 현재 남은 gate는 full physical source, epoch/angular coverage와 독립 benchmark의 충분성이다.

R149 문서 디렉터리는 `docs/research_program/observational_publication_20261015/R149_SCIENCE_COMPLETION_BRIDGE_20261130`이다. **실행 성공·실패·입력 대기·재사용 여부와 실제 산출물 경로는 C10의 `EXECUTION_SUMMARY.json`을 기준으로 읽는다.** 이 문서에는 진행 중이던 job 수, 계획된 실행 수, 20단계 전체 완료 여부를 고정하지 않는다. 최종 commit/push와 단계 receipt도 C10에서 확인한다. 원래 acceptance 문구는 SSOT에 남아 있으며, 이 표의 다음 작업으로 대체되지 않는다.

## 현재 계산 증거와 사용할 실행 단위

다음 약호는 아래 표에서 현재 계산을 찾기 위한 것이다. 결과 파일의 실제 실행 디렉터리는 `EXECUTION_SUMMARY.json`에서 찾고, `program_plan`의 최종 catalogue에 있는 동일 job ID로 선택한다. 소스가 바뀐 historical helper는 새 실행 결과의 receipt를 사용한다.

| 약호 | 실제 내용과 범위 | 실행 단위·주요 결과 |
|---|---|---|
| **CMB300** | 같은 마스크·beam×pixel·실수 quadrupole estimator의 Commander 300개 signal/noise/paired 15D 벡터. 299개 receipt 중 하나가 두 pair를 포함한다. 각 pair의 signal+noise 일치와 source identity를 보존했다. 관측 joint statistic 49.68137, 조건부 upper rank 1/301, 일곱 view를 포함한 조건부 순위 3/301이다. 이 숫자는 해당 ensemble에 대한 model-adequacy 진단이다. | `r149_commander`; `COMMANDER_INPUTS.npz`, `COMMANDER_PROVENANCE.json`, `COMMANDER_RESULT.json`, `COMMANDER_ANALYSIS.npz` |
| **COMP** | 기존 harmonic score와 Gram으로 Commander 적합을 최대 차이 5.15×10⁻¹⁴ μK로 재현하고 SMICA를 같은 estimator로 변환했다. 각 component 고유 beam×pixel 정규화에서 상대 벡터 차이는 T/E/B 약 7.11%/55.15%/17.11%, B 방향 cosine은 0.98595다. 두 지도는 같은 하늘이다. | `r149_components`; `COMPONENT_INPUTS.npz`, `COMPONENT_PROVENANCE.json`, `COMPONENT_COMPARISON.json`, `COMPONENT_FITS.npz` |
| **SPLIT** | HM/OE의 정확한 half difference `(X1-X2)/2`와 각각 7개 noise 벡터. 원래 T/E/B power upper ranks는 HM 0.875/0.125/1, OE 0.75/0.375/1이다. 각 15D sample covariance rank는 6, complement는 9차원이다. 이 complement를 물리적 무잡음 공간으로 해석하지 않는다. | `split_reduction` → `scripts.r149.analyze_splits`; `SPLIT_INPUTS.json`, `SPLIT_RESULT.json`, `SPLIT_ANALYSIS.npz` |
| **NATIVE** | R148 실제 BASS/REC/REI consumer 결과의 signed all-m T/E/B, 12개 chart 기하, geometry별 REC/REI 응답과 held-out history를 사용한다. 공통 amplitude와 공통 SO(3) tangent를 제거하고 기준 optical depth를 고정한 응답을 계산했다. 일반화 고유값 독립 계산과 gain spectrum의 최대 상대차는 9.55×10⁻¹²다. 검토한 geometry 간 kernel을 그대로 전용하는 가정은 유지되지 않았다. | `r149_native`; `NATIVE_RESULT.json`, `NATIVE_ANALYSIS.npz`; R148 `C5_DIRECTIONS`, `C6_ATLAS`, `C7_PROBES`, `C8_RESPONSES`와 각각의 JSON receipt |
| **FLUX** | frozen 63개 `(N,A,S)` 초기자료의 독립 Codazzi 계산과 40개 R148 native 초기자료 receipt의 재생. 12개 기하의 native reference와 최대 절대차 0, 독립 connection residual 최대 상대값 7.98×10⁻¹⁷. exceptional VI₋₁/₉ rank 2, left-null, 최소 shear와 미식별 성분, Gauss 분모를 포함한 유한 tangent를 계산했다. | `frame_lie` → `scripts.r149.analyze_native_flux`; `NATIVE_FLUX_INPUTS.json`, `NATIVE_FLUX_RESULT.json`, `NATIVE_FLUX_ANALYSIS.npz`, `NATIVE_FLUX_METHOD.md` |
| **PROJ** | 기존 S6의 8개 template×384개 orientation×masked/full-sky 15D projection. RMS/leakage 요약 96개를 원본과 bit-for-bit 재현하고 비-FLRW 21개 pair의 같은 orientation·자유 signed amplitude 분리도를 계산했다. 각 family의 orientation을 독립적으로 전역 최적화한 비교는 아니다. | `b03_projection` → `scripts.r149.analyze_projection`; R108 `S6_B03_TEMPLATES.json`, 기존 `orientation_basis.npz`; `PROJECTION_RESULT.json`, `PROJECTION_ANALYSIS.npz` |
| **P1** | 보존된 2,048개 공동 draw ID, 네 apparent window와 정확한 정규화 weight에서 tail ordering과 tie를 만드는 최소 KL 변경을 재사용한다. source code가 `physical_unknown_mass=1`, `physical_Pi=null`을 명시한다. | `p1_ordering`; `P1_ORDERING.json` |
| **CF4** | selected-group/window influence, method·group overlap, K-band contrast, bulk/expansion joint 설계를 사용하며 `cf4_joint`의 R149 실제 실행 결과가 있다. 다른 실행의 최종 상태는 C10에 따른다. CF3 overlap은 14개 실제 dependency 중 9개 exact, VOT 3개 changed bytes, HTML 2개 missing으로 구분됐다. | `cf4_joint`, `cf4_kband`, `cf4_overlap`, `cf4_twompp`; `CF4_OVERLAP_PREFLIGHT.json` |
| **GAIA** | source-ID 기반 16D E1/B1/E2/B2·공유 patch 통계, AGN flag subset, ICRF3 frame 연계를 사용한다. **D08G 입력은 277개 실제 local slice에서 3,142행으로 복구됐고, 새 data download 없이 frame 분석도 실제 실행됐다.** 복구 FITS SHA는 `d8d37bf4810fb9021e770d8d4a3199e576eee19a8ea96e257b43a1d71b4c9db1`이다. Gaia replay와 원래 200-draw AGN 분석도 실행됐으며, source-specific null qualification은 별도다. | `gaia_replay`, `gaia_agn_split`, `gaia_frame`; `ICRF3SX_FRAME_INPUT.fits`, `GAIA_FRAME_INPUT_PROVENANCE.json`, `AGN_SPLIT.json`, `FRAME_LEAKAGE.json` |
| **RADIO/FRAME/CROSS** | radio selection-response·RACS source와 frame registry, 7개 cross-route의 조건부 algebra·mask·radial coverage 계산을 재사용한다. R149의 `radio_c1`, `frame_registry`, `cross_routes` 실제 실행 결과가 있다. released source membership, 실제 selection probability, physical common beta를 구분한다. | `radio_c1`, `radio_racs`, `frame_registry`, `cross_routes`; 각 실행의 input receipt와 최종 결과는 C10에서 확인 |

CMB 계수는 Galactic/COSMO, thermodynamic μK이며 field order는 T/E/B, 각 field의 실수 ell=2 기저는 `m0, sqrt(2) Re Y21, sqrt(2) Im Y21, sqrt(2) Re Y22, sqrt(2) Im Y22`다. FLUX 입력은 native Hubble 정규화의 `N=c n/H`, `A=c a/H`, `S=σ/H`와 `f=에너지 flux/(c E)`를 사용한다. 두 좌표계를 같은 물리량으로 직접 등치하지 않는다.

## 대주제 P1 — Tensorized five-variable inference

R67 A1에 대응한다. 우선 apparent-source functional의 실제 견고성을 계산하고, 물리적 `x`의 관측 응답과 공동 법칙이 확보된 성분만 승격한다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `S01` — typed `x,F,Π,Q,G_F` | `completed_scoped` | 기존 samplewise operator와 P1 공동 2,048개 support가 보존돼 있다. native/관측 apparent tensor/광자 stress의 서로 다른 정의를 구분할 수 있다. | P1 결과의 각 functional에 단위·domain·source ID·정규화 measure를 붙인다. 새 normal-frame 변수는 FLUX의 정의를 쓰되 apparent CF4를 물리적 shear로 치환하지 않는다. |
| `S02` — 실제 source 공동 pushforward | `blocked_input` | P1은 네 window의 coupled apparent draw와 물리적 unknown mass 1을 유지한다. Commander 또는 native source mode를 추가했다고 이 mass가 소거되지는 않는다. | **물리 입력:** 동일 congruence의 optical-to-kinematic response, finite-z/PV remainder, 방향 calibration과 selected covariance. 확보되면 보존한 draw ID에 같은 source transformation을 적용하고 unknown/known mass를 따로 계산한다. `SQ-P1-ANCHOR` 선행. |
| `S03` — anchor/floor/depth/selection 민감도 | `pending` | P1의 같은-ID tail 차이와 KL tie law는 window의 순서를 바꾸는 source-law 변경량을 계산한다. NATIVE는 depth 고정 후에도 남는 shape 응답을 제공한다. | threshold·anchor·floor를 선언한 grid에서 같은 draw와 weight를 유지해 차이의 covariance를 구한다. zero, 결측, domain 밖 mass를 분리하고 `S02`가 허용한 물리적 mapping만 적용한다. |
| `S04` — 실제 관측 법칙 또는 identified interval | `pending` | 최소 KL tie는 apparent empirical law의 견고성이지 물리적 posterior가 아니다. 공동 source covariance가 없는 성분은 명시적으로 남아 있다. | 하나의 실제로 식별되는 functional을 선택하고 calibration/PV nuisance 집합에 대한 outer interval을 구한다. 독립 held-out source의 coverage 또는 외부 calibration bound가 필요하다. null sector에 임의 prior를 넣어 유한 interval을 만들지 않는다. |
| `S05` — P1 논문 차별성 | `pending` | typed support·unknown mass·같은-ID law perturbation과 fixed-depth 응답을 비교할 재현 코드가 있다. | 표준 pushforward/민감도 분석을 comparator로 두고 source-coupled ordering의 안정성, 경계 mass 처리, 실제 calibration 변경에 대한 predictive 차이를 제시한다. 주장할 범위는 `S04`의 실제 admitted functional에 맞춘다. |
| `S06` — P1 원고 결정 | `pending` | 계산과 물리적 anchor 부족을 분리한 결과가 있다. source 지원이 없는 전체 five-variable likelihood는 아직 없다. | `S01–S05` 결과를 근거로 실제 source-conditional 방법 논문 또는 물리적 identified-set 논문의 범위를 선택한다. 각각의 acceptance를 평가하고 남은 항목은 HOLD로 남긴다. 제출 행위는 이 job에 포함되지 않는다. |

## 대주제 P2 — Low-ell morphology to radiation observables

R67 A2에 대응한다. 핵심 후속 분석은 현재 ensemble의 적합성을 설명하는 source 모델을 비교하는 것이다. 같은 rank를 반복 변환하거나 완료된 300개 pair를 다시 생성하는 것으로 foreground/weight-selection law를 대체하지 않는다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `L01` — 실제 Planck harmonic/STF 응답 | `completed_scoped` | CMB300·COMP가 동일 mask, T의 9-column nuisance fit, 복소 P의 5-column fit을 유지한다. Commander 독립 replay와 component별 beam 정규화가 확인됐다. | 같은 estimator를 사용할 추가 component의 signed score·mask·beam receipt를 채운다. SEVEM/NILC는 이번 bounded 조사에서 동일 estimator 입력을 확보하지 못했다. 누락 ell과 고차 leakage를 zero로 대체하지 말고 잔여 응답으로 보관한다. |
| `L02` — invariant/orbit statistic family | `completed_scoped` | CMB300은 signed 15D와 일곱 view를 사용하고 NATIVE는 모든 T/E/B에 공통 SO(3) tangent를 적용한다. 이미 관측된 하늘에 대한 선택은 retrospective다. | 다음 독립 null bank를 보기 전에 statistic family·공통 rotation·마스크·tie 처리·look-elsewhere 범위를 고정한다. 개별 T/E/B를 따로 회전해 relative morphology를 제거하지 않는다. |
| `L03` — release-matched null adequacy | `pending` | CMB300에서 full-map B 포함 joint vector가 극단적이고 SPLIT의 B power upper rank는 두 split 모두 1이다. split은 공통 full-map 잔차를 소거할 수 있어 이 조합은 모순이 아니다. | **입력:** 실제 component별 foreground residual, 공동 weight-selection/transfer law, full-map과 split의 대응 stochastic model. COMP residual을 source contamination 후보와 비교하고 새 모델마다 statistic-specific coverage를 확인한다. `SQ-CMB-NULL` 선행. |
| `L04` — corrected joint rarity | `pending` | CMB300의 joint upper rank 1/301과 일곱 view rank 3/301은 정해진 ensemble에 조건부다. finite-sample 대칭 계산과 QR 재적합의 일치가 검증됐다. | `L03`에서 채택한 null마다 동일 mask/beam/선택 전체를 실행해 corrected rank와 Monte Carlo 해상도를 함께 제시한다. calibration adequacy가 확보되기 전에는 cosmic detection PTE로 이름을 바꾸지 않는다. |
| `L05` — anomaly 또는 유익한 null 해석 | `pending` | COMP는 SMICA–Commander B가 유사한 방향임을, E는 더 큰 component 차이를 보임을 정량화한다. SPLIT covariance는 rank 6이며 그 complement는 알려지지 않은 영역이다. | foreground/systematic/common-sky 가설별로 joint signed residual과 component 차이, split difference를 동시에 예측한다. 같은 sky의 component를 독립 시행으로 곱하지 말고 shared covariance를 추정하거나 허용 구간으로 남긴다. |
| `L06` — P2 원고 결정 | `pending` | estimator 재사용, signed joint 진단, component·split 비교는 실제 데이터 기반 결과다. null model의 물리적 adequacy는 아직 별도다. | Planck 관련 기존 low-ell 분석과 같은 source/estimator/모형 조건에서 비교한다. 검증된 기여가 source-model inadequacy의 위치와 범위를 밝히는 것이라면 그 결과를 그대로 보고하고 `L03–L05`의 미해결을 명시한다. |

## 대주제 P3 — Redshift/directional Hubble factor

R67 A6에 대응한다. apparent directional expansion, peculiar velocity, method calibration을 동일 object와 correlated window에서 비교한다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `H01` — survey-window `H_W(z,n)` | `completed_scoped` | 기존 CF4 source influence와 window 설계, bulk/expansion joint model을 재사용할 수 있다. 정의된 결과는 선택된 거리·속도 법칙에 조건부다. | 동일 selected group ID와 window weight에서 monopole/dipole/STF2 response를 적분한다. registry의 속도 frame을 일치시키고 optical remainder를 붙인 뒤에만 `Θ/3`와의 관계를 검토한다. |
| `H02` — method/selection/PV covariance | `pending` | CF3/6dFGSv overlap의 실제 dependency 14개가 확인됐으나 HTML 2개가 없고 VOT 3개의 bytes가 바뀌었다. K-band/group contrast는 별도 현재 receipt로 평가한다. | 먼저 `CF4_OVERLAP_PREFLIGHT.json`의 missing metadata를 공식 source로 확보하고 changed VOT의 새 version/semantic 차이를 검토한다. 이어 method-group genealogy로 `N+S_PV+J_cal Σ_cal J_calᵀ+C_sel`을 구성한다. targeting/rejection law와 공동 calibration covariance는 여전히 외부 입력이다. |
| `H03` — depth window와 patch 비교 | `completed_scoped` | 기존 source-conditional window fit은 완료 범위로 보존한다. `cf4_joint`의 새 실행 결과와 실패는 C10에서 구분한다. | 동일 object·오차 모형으로 window를 하나씩 제외한 fit과 method/sky-patch contrast를 계산한다. overlapping window의 cross-covariance를 유지하고 여러 window를 독립 검정으로 세지 않는다. |
| `H04` — physical H/PV 대안 추론 | `pending` | bulk와 expansion dipole의 서로 다른 radial response를 공동 설계에 넣는 코드가 있다. released 2M++ velocity grid는 현재 검증된 local 입력이 없다. | `H02` covariance로 bulk·expansion·공동 모델의 profile residual과 held-out prediction을 비교한다. 2M++는 velocity array의 checksum, 축 순서, 단위, box/radius, beta scaling와 external velocity를 확보해야 투영할 수 있다. |
| `H05` — 문헌의 CF4 추정량 비교 | `pending` | 현 파이프라인은 method/overlap, K-band, window/속도-frame 선택을 비교할 수 있다. 원문과 다른 TF/selection/velocity 처리를 한 결과는 같은 추정량으로 부르지 않는다. | 각 논문의 object cut, redshift/radial window, TF zero point·slope, PV 처리와 calibration prior를 표로 고정한다. 같은 object로 가능한 부분부터 재현하고 차이의 원인을 순차적으로 분해한다. |
| `H06` — P3 원고 결정 | `pending` | 재현 가능한 조건부 결과와 구체적인 source 결손 목록이 있다. full selection/PV law를 가진 독립 검증은 별도다. | covariance/window/calibration 변경에 견딘 contrast 또는 실제로 넓어지는 identified interval을 제시한다. 물리적 anisotropic H의 증거가 부족하면 source-conditional 제한 또는 유익한 null 결과를 원고의 결론으로 선택한다. |

## 대주제 P4 — Radio/source-count dipole; local observer boost versus global tilt

R67 A3와 A7을 함께 포함한다. source count response와 photon response의 측도·선택·epoch를 일치시키는 것이 다음 분석의 조건이다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `V01` — observer/matter/radiation frame | `completed_scoped` | FRAME registry와 기존 상대속도·rapidity 사전이 있다. FLUX의 normal total flux는 별도 정의다. | object release별 reference frame을 고정하고 `β_RO,β_RM,β_MO`와 survey bulk를 각각 전파한다. photon intrinsic dipole 또는 total normal flux 자리에 raw solar dipole을 대입하지 않는다. |
| `V02` — finite local boost response | `completed_scoped` | 과거 actual processed Planck의 finite boost column과 error vector가 보존돼 있다. COMP는 관측 component의 같은-estimator 비교를 제공한다. | 해당 column을 새 공통 데이터 공간·mask·beam에 연결하고 source 변환 전후 단위와 leakage를 검증한다. 새 global-history response와 연산자가 일치할 때만 공동 fit에 쓴다. |
| `V03` — global tilt source-history response | `completed_scoped` | 기존 제한된 optical history와 NATIVE의 geometry-conditioned REC/REI finite history가 있다. endpoint boost와 시간 적분 response를 비교할 계산 재료가 확장됐다. | 같은 native source history에서 observer endpoint perturbation과 matter/radiation history perturbation을 분리한다. 공통 source/IC와 finite-z remainder를 맞춘 연산자가 필요하며 supplied history를 self-consistent global tilt law로 승격하지 않는다. |
| `V04` — local/global 식별 부분공간 | `pending` | NATIVE의 correlated/profiled response와 공통 rotation 처리, CF4의 radial contrast, RADIO selection response를 결합할 수 있다. | 동일 covariance 아래 `[local boost, global-history response]`를 만들고 calibration·amplitude·공통 rotation nuisance를 profile한다. 안정적인 singular spectrum과 held-out residual을 보고한다. null column은 미식별로 남기며 `SQ-FRAME`, `SQ-RADIO`, `H04` 선행을 유지한다. |
| `V05` — calibrated inference/injection | `pending` | `radio_c1`은 실제 source 선택에 조건부인 count-dipole 진단의 실행 단위다. 그 성공만으로 global-tilt evidence가 생기지 않는다. | 같은 source에서 Doppler/aberration 후 reselection을 실행하고 LSS·survey systematic을 포함한 null과 독립 injection으로 false-positive를 측정한다. 선택 응답 `k,κ`, spectral/flux law와 paired covariance가 필요하다. |
| `V06` — P4 원고 결정 | `pending` | 서로 다른 endpoint/history/selection transfer의 구분과 식별성 검사를 수행할 코드가 있다. | 실제 분리되는 모드 또는 구체적 physical non-identifiability를 제시한다. Bayes evidence는 qualified likelihood와 선언한 prior family에서만 계산하고, CMB·radio·CF4 shared sky/cross-covariance를 반영한다. |

## 대주제 P5 — Anisotropy and Bianchi classification

R67 A5에 대응한다. 실제 native forward result를 관측 response에 연결하되, finite 초기자료·유한 chart·관측 family law의 범위를 구분한다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `B01` — admissible family/mode inventory | `completed_scoped` | FLUX는 63개 frozen 초기자료의 Jacobi/Gauss/flux domain과 exact-point rank를 계산한다. NATIVE의 12개 기하, PROJ의 과거 8개 template는 각각 실제 범위가 명시돼 있다. | 초기자료별 family·mode·source history·epoch·제약 residual을 붙여 비교 대상을 선택한다. isotropic-N IX의 rank 0을 일반 IX에 적용하지 말고 exceptional VI₋₁/₉를 별도 stratum으로 유지한다. |
| `B02` — native polarized transfer qualification | `pending` | BASS+REC+REI를 소비하는 실제 signed all-m 응답과 held-out history가 존재한다. 원래 `SQ-NATIVE`의 외부·물리적 atlas qualification은 아직 별도다. | angular/time/source refinement, constraint residual과 brightness/flux admissibility를 같이 비교한다. 현재 finite receiver와 supplied histories에서 검증한 mode만 채택하고, 전체 paper scope의 source closure·high-ell remainder·독립 calibrated null을 추가한다. |
| `B03` — native atlas의 actual Planck convolution | `pending` | PROJ는 기존 mask/beam projection을 exact replay한다. COMP는 관측 signed coefficient를 검증하며 CMB300은 같은 15D 조건부 reference를 제공한다. | 최신 R148 차분 template를 동일 estimator로 투영할 때 ell truncation과 omitted-tail 오차를 따로 보관한다. 관측/주입/null에 같은 mask·beam·orientation 규칙을 적용한다. `B02`, `L03`, `SQ-CMB-NULL`, `SQ-OPTICAL` 네 선행을 모두 유지한다. |
| `B04` — family equivalence/confusion | `pending` | PROJ의 21개 pair는 같은 orientation에서의 amplitude-profiled 분리도다. NATIVE는 공통 rotation tangent를 제거한 local chart 차이를 계산한다. | held-out source history와 calibrated data covariance에서 각 family의 amplitude/공통 orientation을 동일 방식으로 profile하고 confusion/injection matrix를 계산한다. 현재 같은-orientation 표를 전역 family odds로 해석하지 말고 퇴화한 경우 equivalence class를 보고한다. |
| `B05` — P5 원고 또는 검증된 subset | `pending` | finite native/source/observable 연결과 검증된 부분 atlas의 범위가 구체화됐다. complete Planck likelihood와 family population law는 아직 자동 확보되지 않았다. | 검증된 family/mode subset의 예측 차이와 실제 source 오차 예산을 정한다. 전체 분류 주장을 하려면 `B02–B04` qualification과 likelihood가 필요하며, 부족하면 finite-transfer 방법 및 제한된 식별 결과로 범위를 고정한다. |

## 대주제 P6 — Beyond-FLRW kinematical measurement

R67 A4에 대응한다. radial 관측과 tangential 관측의 식별 공간을 한 congruence에서 연결하되, 새 Gaia 입력의 복구를 물리적 cosmic-shear 측정과 혼동하지 않는다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `K01` — 공통 congruence의 운동학 | `completed_scoped` | 기존 radial rank-six와 vorticity null 구분, FRAME 사전, FLUX의 normal tensor 단위가 있다. | radial apparent STF, proper-motion E/B, normal shear와 observer boost의 정의·단위·epoch를 각 design column에 기록한다. `nᵢΩᵢⱼnⱼ=0`인 방사방향 vorticity 무감도를 보존한다. |
| `K02` — CF4 identified subspace | `completed_scoped` | 기존 CF4 apparent STF와 Schur/profile 설계, NATIVE/FLUX의 conditional normal-space 계산이 있다. | physical optical/Jacobi bridge가 허용하는 projection만 가져오고 CF4 remainder와 selection nuisance를 함께 profile한다. radial 자료만으로 측정되지 않는 curl/acceleration 성분은 새 비방사 source에 맡긴다. |
| `K03` — 비방사 관측량과 covariance | `pending` | GAIA의 D08G counterpart FITS가 277개 local slice/3,142행으로 복구됐고 이를 사용한 `gaia_frame` 분석도 실행됐다. D10F flags와 ICRF3는 각각 맞는 역할로 binding한다. | 완료한 frame rotation/glide·E2/B2 leakage 결과를 AGN/redshift/scan/patch 분할과 비교한다. source physical motion과 observer-frame response를 포함하는 source-specific null이 필요하다. `SQ-GAIA` 선행. |
| `K04` — physical partial identification | `pending` | correlated nuisance projection, native response SVD와 CF4 joint design이 구현돼 있다. 물리적 광학 전달과 selected covariance는 여전히 제한돼 있다. | 실제 source covariance가 있는 column만 모아 singular subspace를 찾고 identified combination의 interval을 계산한다. zero singular sector는 unbounded/undefined로 반환한다. `H04`, `K02`, `SQ-OPTICAL`의 미해결을 그대로 전파한다. |
| `K05` — 공통 congruence에서 결합 | `pending` | CF4/Gaia/Planck의 source 및 frame identity와 새 compact 결과를 연결할 수 있다. source 복구만으로 cross-probe covariance가 채워지지는 않는다. | 같은 epoch/congruence로 전송한 response와 전체 block covariance를 구성한다. shared objects·sky·calibration·clock 항을 평가하고 미측정 off-diagonal을 독립성으로 zero-fill하지 않는다. `SQ-CROSS-COV` 선행. |
| `K06` — P6 원고 결정 | `pending` | 개별 sector의 conditional rank와 정확히 비어 있는 transfer/covariance 항을 명시할 수 있다. | 물리적으로 지지되는 combination과 영공간을 함께 제시한다. 독립 error budget과 source-specific predictive check가 있는 sector로 범위를 제한하고 전체 `σ,ω,A,β` 측정을 주장하려면 남은 input을 충족한다. |

## 공통 기반 COMMON — 7개 원래 노드

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `E0` — 과거 dossier의 evidence anchor | `completed_scoped` | PR533/고정 ancestor의 원래 code·ledger identity와 R78 payload가 보존됐다. | 기존 정의·결과를 재사용할 때 원래 source/commit을 명시하고, 새 actual native 결과와 관측 inference의 근거를 별도로 붙인다. 과거 solver-free 범위의 상태를 새 물리 검증으로 바꾸지 않는다. |
| `E1` — CF4 35,970-group Schur 기반 | `completed_scoped` | 원래 selected-group conditional 진단과 influence 구조가 있다. CF4 full table4와 다른 selected sample임이 명시돼 있다. | source ID 교집합과 weight를 유지한 채 covariance/window sensitivity를 확장한다. R77 full-catalog geometry의 counts를 selected-group 결과로 옮기지 않는다. |
| `E2` — 같은-sky Planck/FFP 기반 | `completed_scoped` | historical same-sky conditioning을 CMB300의 실제 paired-vector snapshot, COMP와 SPLIT로 확장했다. | 과거 signal-only/noise-only 통계를 현재 15D paired law와 구분해 source별로 비교한다. realization ID, component 공통 하늘, split의 common-mode 취소를 동시에 기록한다. |
| `E3` — 고정 functional operator | `completed_scoped` | PR066/PR521의 samplewise functional과 P1 typed support를 재사용한다. | physical input의 새 admitted domain이 정해지면 동일 operator에 넣어 변화와 결측 mass를 계산한다. operator 구현 존재를 likelihood 존재로 해석하지 않는다. |
| `X01` — 여섯 논문의 source identity/overlap | `completed_scoped` | Commander 300/299 receipt, component/kernel provenance, FLUX 초기자료와 Gaia 복구 source가 hash로 연결된다. CF4 changed/missing 입력도 분리됐다. | 모든 joint fit에서 source-ID overlap과 shared calibration/sky index를 구성한다. 새 source version은 raw byte identity와 table semantic identity를 따로 검증한다. 최종 경로·hash는 C10 receipt를 사용한다. |
| `X02` — 문헌 novelty comparator | `completed_scoped` | R149 문헌검토 및 R8의 선택은 일반적인 PCA/SO(3)/profiling을 기존 도구로 취급하고 실제 HTT 적용의 예측 차이에 기여를 둔다. | 각 paper의 source/estimator/likelihood를 기존 연구의 정확한 조건과 맞춰 비교한다. 기여 후보는 geometry별 source-response 차이, signed joint adequacy, source-coupled identified interval이며 우선 실제 held-out 성능으로 검증한다. |
| `X03` — 과거 선택과 다음 검정의 구분 | `completed_scoped` | 과거 p=.039와 이미 확인한 axes/ranks를 prospective로 바꾸지 않는 원칙이 유지된다. CMB300·COMP 결과도 관측 이후 개발한 진단 범위가 있다. | 새 독립 source/null을 열기 전에 statistic·selection family·threshold·validation split을 파일로 고정한다. 이후 선택을 추가하면 selection correction에 포함하고 원래 확인 시점과 provenance를 보존한다. |

## Source qualification SQ — 11개 노드

아래 상태는 R78 원상태다. 그때의 `blocked_external` 또는 `blocked_source` 문자열이 현재 코드가 전혀 없다는 뜻은 아니다. 현재 완료한 계산은 가운데 열에, 남은 물리적 입력은 오른쪽 열에 구분했다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `SQ-CF4` — selected-method/PV source law | `ready_scoped` | 14-file preflight, existing covariance/contrast 코드와 actual source overlap 경로가 있다. 현재 metadata HTML 2개 결손은 그대로다. | D01 `vizier_J_AJ_152_50_meta.html`, D02 `vizier_J_MNRAS_445_2677_meta.html`을 공식 source에서 확보하고 VOT 3개의 version 차이를 확인한다. 그 뒤 실제 rejected/targeted source와 calibration overlap, PV field 및 covariance로 coverage를 검증한다. |
| `SQ-GAIA` — quasar/redshift/scan/AGN law | `ready_scoped` | 복구된 D08G 3,142행과 실제 D10F flags로 frame/AGN 분석이 실행됐다. 이전 `blocked_missing_counterpart_astrometry`는 입력 복구 전 snapshot의 상태다. | 완료한 frame leakage와 AGN 결과를 redshift, scan-law 및 남북/patch 분할의 예측 안정성으로 확장한다. optional D10 결합이 없으면 해당 membership 비교만 미검증으로 남긴다. source-specific astrometric null이 최종 결손이다. |
| `SQ-RADIO` — selection response/LSS law | `ready_scoped` | NVSS/RACS 계열 source 결과, `radio_c1` 및 selection-response 계산을 재사용할 수 있다. theoretical response와 실제 speed는 구분돼 있다. | 실제 동일 source의 flux/spectral selection에서 `k,κ`와 paired covariance를 추정하고 Lorentz 변환 후 reselection을 시행한다. LSS·survey completeness·mask/noise law를 포함한 held-out null이 필요하다. |
| `SQ-FRAME` — observer/emitter/normal frame | `ready_scoped` | frame registry, ICRF3 reference와 Gaia counterpart 복구, native normal-flux 정의가 있다. | proper Lorentz/Fermi frame과 source epoch를 명시한 dictionary로 각 likelihood를 변환한다. measured local boost, survey bulk, normal total flux를 서로 다른 column으로 보존하고 미측정 common beta는 자유변수/결손으로 둔다. |
| `SQ-P1-ANCHOR` — physical `x`와 공동 법칙 | `blocked_physical_anchor` | P1의 source-conditional joint draw는 보존됐고 physical unknown mass도 유지된다. | selected source의 실제 optical/kinematic anchor 하나, 그 covariance와 selection-aware null을 확보한다. 제한된 identified functional부터 interval을 구축하고 전체 physical `x`의 posterior를 임의로 보간하지 않는다. |
| `SQ-CMB-NULL` — T/E/B null qualification | `blocked_source` | CMB300, COMP, SPLIT가 실제 데이터를 추가했다. 현재 300 pair 부족이 문제가 아니라 관측에 대응하는 공동 residual/selection law가 남아 있다. | component별 residual foreground와 instrument/weight-selection law를 수집하고 same-release injection/coverage를 수행한다. split 차이와 full-map common residual의 공동 모델을 구성한다. simulation 파일명 또는 수량 증가만으로 qualification을 선언하지 않는다. |
| `SQ-PHOTON-FLUX` — photon moments/normal source | `blocked_source` | low-ell signed moment와 NATIVE의 REC/REI response, FLUX의 total normal constraint를 계산할 수 있다. | 같은 normal frame에서 photon `f`, pressure `P`, photon/total energy fraction, 다른 matter의 flux를 확보해 `P−ffᵀ` PSD와 Codazzi를 공동 검사한다. photon-only와 multifluid balance를 각각 계산하며 solar dipole을 intrinsic photon flux로 대체하지 않는다. |
| `SQ-LIE-FLUX` — 독립 normal flux residual | `blocked_source` | FLUX의 부호·단위·rank·left-null·최소 shear 및 constrained tangent가 실제 초기자료에서 확인됐다. | **독립 관측 입력:** 같은 normal frame의 shear와 total flux, 공동 covariance, 구조상수/epoch, group-to-sky orientation. 이 입력으로 residual covariance의 실제 rank를 계산한다. map rank 2를 noisy residual의 자유도 2로 고정하지 않는다. |
| `SQ-OPTICAL` — finite-z Sachs/Jacobi/drift | `pending_conditional` | 기존 cross-route, radial response와 제한된 optical history, NATIVE의 finite receiver가 있다. | native source history에서 geodesic/Sachs/Jacobi와 position-drift response를 같은 observer/clock으로 계산한다. `z→0` local-H 및 scalar/E2 consistency를 확인하고 finite-z, source-velocity, lensing/selection remainder를 명시한다. |
| `SQ-CROSS-COV` — 실제 cross-probe covariance | `pending_dependency` | source overlap/registry와 여러 sector의 conditional covariance는 준비돼 있다. 모든 off-diagonal은 아직 관측되지 않았다. | 같은 source-ID/sky/clock에서 joint residual 또는 paired simulation으로 CF4–Gaia–radio–CMB block을 추정한다. calibration nuisance를 공유한 뒤 PSD, target rank, held-out prediction을 검사한다. 알려지지 않은 block은 bound 또는 미식별 항으로 둔다. |
| `SQ-NATIVE` — physical native atlas qualification | `blocked_external` | 실제 producer 코드의 HTT consumer 실행과 NATIVE/FLUX/PROJ가 존재하며 finite z=4 native 응답이 진척됐다. R78의 원상태는 내부 native 개발 금지 규칙이 아니다. | 허용된 native/HTT 개발로 physical source coupling과 epoch/angular coverage를 넓히고 convergence·positivity·독립 benchmark를 수행한다. 전체 paper scope의 physical source closure, high-ell transfer/IC validation, matched injection/null을 충족해야 final family claim으로 진행할 수 있다. |

## PHY 교차 경로 — 7개 노드

이 7개는 R67의 A1–A7 축과 다른 분류다. 각 행의 괄호는 원래 R77/R78가 지정한 대주제 조합이다.

| 노드 | 원상태 | 구체적인 현재 계산·증거 | 다음 local 분석 설정 또는 정확히 필요한 입력 |
|---|---|---|---|
| `PHY-01` — hemisphere shear leakage `(P3,P6,P5)` | `theory_verified_physical_data_pending` | 실제 CF4 sky window의 even-to-odd leakage와 zero-total-flux shear 반례가 기존 CROSS에 있다. FLUX는 exact-point normal flux/shear 관계를 보완한다. | R61의 **35,970 selected group**과 실제 weight로 hemisphere/window tensor를 다시 구성해 method별 leakage를 비교한다. R77의 full table4 geometric subset과 섞지 않는다. 독립 normal shear/flux 및 `SQ-CF4`, `SQ-OPTICAL`이 필요하다. |
| `PHY-02` — photon PSD와 Codazzi flux body `(P2,P6,P5)` | `theory_verified_physical_data_pending` | COMP/CMB300의 signed low-ell 자료, FLUX의 rank-aware image와 exceptional left-null, NATIVE의 source response가 있다. | 같은 epoch/frame의 `P,f,ρ_γ/ρ_total,Ω_E`와 다른 matter flux를 결합하여 PSD와 flux ellipsoid/left-null을 동시에 검사한다. CMB coefficient와 normal shear를 직접 등치하지 않으며 qualified CMB stochastic law가 필요하다. |
| `PHY-03` — 같은 beta의 radio–photon tensor 관계 `(P2,P4)` | `theory_verified_physical_data_pending` | 기존 exact pure-boost/count-selection 관계와 실제 radio response 후보, COMP의 finite-band signed tensor 비교가 있다. | source별 `k,κ`, spectral law, photon electron-frame moments를 구하고 실제 common 3D beta라는 가정을 검증한다. count-density/log-count와 photon energy measure를 분리하고 공동 source covariance 아래에서 예측 관계를 시험한다. |
| `PHY-04` — Lie `N_STF`와 Gaia `B2` `(P6,P4,P5)` | `theory_verified_physical_data_pending` | 기존 `V_B=−c n×Nn`와 local shear E2의 all-sky 직교 관계, 실제 Gaia mask E/B leakage, 새 D08G counterpart 입력이 있다. | 복구 source로 frame/AGN/scan perturbation의 E2/B2 leakage를 먼저 계산한다. 다음에는 normal-frame null-geodesic position-drift를 Gaia observer와 redshift로 전달해 물리적 `N_STF` response를 만든다. formal p와 patch-law p를 같은 법칙으로 취급하지 않는다. |
| `PHY-05` — exceptional VI₋₁/₉와 noisy residual `(P5,P6)` | `theory_verified_physical_data_pending` | FLUX가 `F2+F3=0`, rank 2, left-null `(0,1,1)/√2` 및 최소 shear를 실제 frozen 점에서 재현한다. 4축 finite tangent는 Gauss 분모까지 포함한다. | 독립 `(Σ,u)`와 전체 joint covariance로 `r=MΣ−3Ω_Eu`를 만들고 그 covariance의 rank를 구한다. independent flux noise가 있으면 residual rank는 3일 수 있다. 물리적 orientation/optical transfer가 없으면 이 단계를 관측 검정으로 해석하지 않는다. |
| `PHY-06` — eigenframe 회전과 photon hierarchy `(P1,P2,P5,P6)` | `theory_verified_physical_data_pending` | 기존 `dotχ=0`이어도 eigenframe이 회전하는 반례에 NATIVE의 signed all-m REC/REI source mode, 공통 rotation quotient와 fixed-depth 응답이 추가됐다. | 하나의 native source history에서 signed eigenprojector 변화와 scalar shape 변화, held-out photon multipole을 함께 비교한다. source trace/Thomson/optical transfer와 고차 moment remainder를 보존하고 finite-band 한 장으로 kinetic time law를 닫지 않는다. |
| `PHY-07` — radial leverage와 common beta `(P1,P3,RADIO_DIPOLE)` | `theory_verified_physical_data_pending` | 기존 CF4 `n` 대 `(100 Mpc/r)n`의 geometric rank 12/고정거리 rank 9 구분과 profiled retained-information 계산이 있다. CF4/RADIO actual fit 경로가 재사용된다. | 실제 selected weight·calibration/PV covariance로 두 radial response의 singular spectrum을 계산하고 radio source response와 공통 beta를 fit한다. CF4–radio cross-covariance, Doppler source frame, selection law 및 finite-z optical response를 먼저 확보한다. |

## 다음 local 세션에서의 분석 순서

1. **C10 receipt와 source inventory를 먼저 읽는다.** `EXECUTION_SUMMARY.json`에서 성공한 job의 결과를 재사용하고 실패한 job은 오류 종류와 input version을 확인한다. 동일 source·code·output identity가 검증된 결과만 resume한다. 원래 node status나 acceptance를 job exit code로 변경하지 않는다.
2. **CMB는 source-model 판별로 진행한다.** CMB300의 15D 방향성, COMP의 common/own response, SPLIT의 support와 common-mode 취소를 같은 표에 놓고 foreground/instrument law가 세 결과를 함께 설명하는지 평가한다. 300개 완료 pair의 재감소 또는 15D split covariance의 임의 정규화를 우선 작업으로 삼지 않는다.
3. **Native는 geometry별 held-out 예측을 진행한다.** 기준 depth 고정, amplitude/공통 rotation nuisance, source basis error와 선형화 error를 분리한다. geometry 간 kernel 전용 대신 현재 검증한 chart 안에서 보간·검증한다. FLUX의 constrained tangent와 실제 native source response를 연결하되 각 epoch와 정규화를 보존한다.
4. **Gaia는 복구 입력으로 calibration 분석을 진행한다.** D08G가 missing이라는 이전 기록을 사용하지 않는다. 복구 FITS와 provenance를 읽고 frame, AGN, scan, redshift, patch별 결과를 비교한다. 입력 구성의 성공과 cosmic-shear source qualification을 구분한다.
5. **CF4는 metadata와 source-version 문제를 먼저 해결한다.** missing HTML 2개의 공식 acquisition을 준비하고 changed VOT 3개의 table 내용/units/query 차이를 검증한다. 2M++ field가 없으면 그 source만 별도 대기시키고, 가능한 method/K-band/joint-window 분석을 같은 object·covariance로 이어간다.
6. **P1·radio·cross-probe는 식별된 조합부터 다룬다.** P1 unknown mass, radio reselection response, shared frame/covariance를 명시한 상태에서 qualified source가 있는 combination의 interval과 held-out 성능을 계산한다. 물리적 transfer 또는 cross-covariance가 없는 sector의 rank를 숫자 하나로 닫지 않는다.

## 인수인계에서 유지할 과학적 결론

현재 기여의 중심은 실제 native/source/관측 자료를 동일한 명시적 계산 공간에 연결하고, 어떤 source 모델과 전달함수가 관측 차이를 설명해야 하는지를 좁힌 데 있다. geometry-conditioned REC/REI response, signed correlated CMB adequacy, source-preserving component/split 비교, exceptional Codazzi image는 다음 연구를 위한 실제 계산 결과다. covariance profiling, SVD, SO(3), finite-sample rank 자체를 새로운 이론으로 주장하지 않는다.

논문 단위의 novelty와 significance는 각 표에 적은 source-matched comparator, held-out 예측, calibrated null 또는 재현 가능한 physical non-identifiability로 평가한다. 현재 결과가 지지하는 범위를 넘어 관측 cosmic shear, homogeneous tilt, Bianchi family detection 또는 완전한 physical source closure를 선언하지 않는다. 원래 60개 노드의 acceptance와 publication 결정을 유지한 채, local 작업의 중심을 입력 확보·source 모델 비교·데이터 분석으로 옮긴다.
