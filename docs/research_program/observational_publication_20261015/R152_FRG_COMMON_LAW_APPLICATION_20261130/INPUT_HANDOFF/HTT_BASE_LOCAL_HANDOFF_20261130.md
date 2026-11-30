# htt_base 로컬 프로젝트 인수인계 — FRG law diagram 연구

날짜2026-11-30. 이 문서는 **이미 완료한 단일 이론 루프의 전달안**이다. 코드·관측 campaign을 실행하거나 push할 지시는 이 대화에서 추가하지 않았다. 향후 구현을 맡은 사람이 검토 가능한 구체적 수학·입출력·fixture를 제공한다.

## 1. 기준과 목표

기준 repository는 cosmosapjw-quantum/htt_base, 읽은 연구 브랜치는 research/r69-observable-physics-bridges-20261118, commit은88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d다. 실제 구현 시 checkout HEAD와 현재 AGENTS를 먼저 읽고, 이 snapshot 이후 변경과 대응한다. 기존 working tree와 과학 DAG를 덮어쓰지 않는다.

목표는 (1) 문맥별 tensor/path law의 공동 실현과 확률 connection, (2) x/Q/F/G_F의 dependent readout 및 Π law-functional, (3) 관측되는 physical target의 정확한 quotient, (4) R151 moment carrier의 positive completion을 연결하는 것이다. 원래 MES/optical/kinematical inference 목적을 유지한다.

## 2. 실제 파일과 제안 모듈

| 현재 읽은 consumer | 제안할 추가 기능 | 새 파일 후보(아직 미구현) |
|---|---|---|
| htt/obsstat/publication_functionals.py | 원질량·domain marker를 유지하는 common-law completion 및 joint tail | htt/obsstat/law_completion.py |
| htt/src/common/depth_path.py | paired/history law, conditional kernel, tree/cycle compatibility, G_F law | htt/obsstat/law_diagram.py |
| htt/src/common/tensor_functionals.py | supplied A/B/C에서 identifiable target와 compatible-fiber support | htt/obsstat/physical_identifiability.py |
| htt/obsstat/spectral_moments.py | matrix interval-extension certificate, full B3/B4 same-witness, spectral envelope | htt/obsstat/moment_realization.py |
| htt/htt/htt/departure/posterior_pushforward.py | HTT-owned common law/region의 typed query consumer | 기존 provenance boundary를 유지하는 adapter |

테스트 디렉터리와 packaging은 당시 checkout의 실제 구조에 맞춘다. 위 신규 경로는 제안이며 저장소에 존재한다고 주장하지 않는다. 과거의 tensor_departure_statistics.py, conditional_exceedance.py는 이번 snapshot에서404였다.

## 3. 최소 입력·출력 계약

**LawContext**: carrier indices·frame·congruence·depth·units·parity·source ID, measure kind, normalization, unknown/domain-uncertified mass, fixed/fitted calibration.

**Connection**: coupling 또는 normalized conditional kernel; deterministic coordinate map/physical transport/statistical conditional/Bayesian reverse의 의미 구분. Coupling의 두 marginals, shared source/draw IDs, 사용한 prior와 conditional support를 기록한다. Null-set 밖의 conditional을 새 law에 재사용하려면 추가 입력이 필요하다.

**LawRegion**: common witness model·공동 질량 constraints·sampling 또는 compatibility 의미·finite reduction/outer-approximation 상태. 원래 질량을 defined subset으로 다시 정규화하지 않는다. Cell별 kernel과 indivisible draw의 deterministic completion을 구분한다.

**JointViewQuery**: x의 실제 signed functional, Q_sigma 또는Q_K의 명시적 타입, F namespace, G_F의 same-system depth contract와 사전 floor, Π의 law/event/strict threshold/selection rule.

**MomentCertificate**: 원래 signed M0…M6,B3,B4, support interval과 authority, frame/screen/T_ref, exact/range-certified PSD와 kernel 조건, M7 interval, polynomial witness와 full-carrier witness의 서로 다른 상태, observable kernel의 majorant/minorant.

**ObservationDiscrepancy**: 실제 K,C, spectral error set, ε/ρ/R의 계산 근거, Gaussian approximation 여부, law-kind와 global/local uniform 범위.

`HTT_BASE_THEORY_CONTRACTS.json`은 이 정의들의 수학적 계약을 기계 판독 가능한 필드로 보존한다. 아직 production JSON Schema/validated API가 아니다.

## 4. 구현 순서와 acceptance fixtures

### A. 공동 법칙과 connection

먼저 read-only finite fixture로 law object와 event readout을 구현한다. F∈{1/4,3/4}, J_t=[[t,1/2−t],[1/2−t,t]], δ=1/8에서 P(G_F>1)=1/2−t, VarlogG=(1−2t)(log3)^2를 재현한다. 같은 marginals만으로 G_F를 하나로 정하지 않는다.

Tree join은 parent-first local Markov kernel을 명시적으로 선택했을 때 수행한다. Adjacent pair-independent지만 X2=X0인 history fixture는 endpointG_F=1을 보존해야 하며, Markov approximation에는 tail1/4와 CMIlog2를 별도 표시한다.

세 pair anticorrelation cycle은 inconsistent를 반환하고, minimum max edgeTV=1/3의 witness를 보존한다. 억지로 하나의 joint posterior를 반환하지 않는다. 이 fixture는 classical marginal compatibility에 관한 것이다.

### B. Partial law와 동시 출력

Knownmass1/4, unknownmass3/4의 two-profile fixture에서 같은 law의 두 exclusive tails가 합3/4임을 확인한다. 추가 mean constraint가 있을 때 각 tail3/8과 matching dual certificate를 재현한다. Strict tie mass와 unknown/domain mass는 분리하여 그대로 반환한다.

Sampling confidence 모드는 실제 iid-per-context source가 있을 때만 별도의 입력으로 켠다. 현재 working Gaussian source-summary draws를 실제 physical posterior 또는 iid observed outcomes로 바꾸지 않는다. 선택된 event의 confidence envelope와 post-selection null p-value는 다른 결과다.

### C. Physical quotient

Supplied A,B,C를 읽어 N={v:Av∈imB}, target L의 식별 조건, covariance를 계산한다. 공통 nuisance 예 y1=z+η,y2=η와 C=[[4,1],[1,1]]에서 variance3을 재현한다. Cross-covariance unknown은0으로 대체하지 않는다.

Q_sigma는 signed x_C/U_sigma를 유지한다. Shear anchor만으로 total x_C ceiling을 선언하지 않는다. Positive denominator, 같은 fiber의 numerator/anchor dependence, ω=0에서 quadratic hidden-vorticity shift fixture를 포함한다. Body-gauge 계산은 별도 타입이다.

### D. R151 moment realization

원래 moments를 수정하지 않고 H3와 M7 extension을 계산한다. 필요한 exact range conditions를 유지한다. M0=1,M1…M5=0,M6=1의 Gram-positive fixture를 infeasible로 검출한다. Uniform[0,1] fixture의 M7 interval[153/1225,613/4900]을 재현한다.

Polynomial witness가 B3/B4까지 맞춘다고 가정하지 않는다. 전체 carrier는 같은 atoms/weights에서 아홉 constraint를 확인한다. c(z)=(z−1)^7(z−8)(z−16)의 두 양의 측도는 동일 finite carrier이면서 ΔH1=7/816을 가지므로 결과가 한 개 spectrum만 강제해서는 안 된다.

Float implementation은 exact theorem을 그대로 PASS라고 부르지 않는다. Interior margin 또는 kernel-preserving interval/error certificate가 있으면 그 범위의 결론을, 없으면 signed defect와 unresolved 상태를 반환한다. Clipping은 raw evidence를 변경하므로 certificate를 대체하지 않는다.

## 5. 실제 science node와 연결

S02에는 actual partial law와 unknown source 입력, S03에는 같은 draw의 anchor/floor/selection sensitivity, S04에는 identifiable physical functional의 outer/compatible interval을 전달한다. V04에는 nuisance-profiled response rank, K05/SQ-CROSS-COV에는 실제 common-frame covariance, PHY-06에는 signed photon carrier와 same-witness positive realization 및 spectral envelope를 전달한다.

이 대응은 기존 node를 completed로 바꾸지 않는다. 현재 SQ-P1-ANCHOR의 물리 anchor, cross-probe covariance와 optical-to-kinematical map이 필요한 곳은 그대로 남는다. 새로운 native campaign이나 다른 저장소의 solver 개발은 이 문서의 작업 범위가 아니다.

## 6. 수학·검산 근거와 구현 완료 조건

주 문서에 전체 증명과 원전을 넣었다. 패킷의 exact scripts는 총114개 named assertion을 통과했고 별도 reviewer는3개 다른 계산을 작성했다. 한 차례 논증 검토의 material finding은 수정 후 닫혔다. 이것은 현재 프로젝트 tests나 관측 결과의 통과가 아니다.

구현의 좁은 완료 조건은 실제 consumer가 위 fixture·입출력·상태 구분을 보존하고, 하나의 source-matched 적용 예에서 physical calibration이 제공된 부분과 미제공된 부분을 정확히 반환하는 것이다. 전체 우주론 pipeline의 완료를 새 모듈의 선행조건으로 두지 않는다. 수학적으로 계산 가능한 deterministic/compatibility 결과는 실제 posterior가 없더라도 별도 타입으로 제공할 수 있다.
