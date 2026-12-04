# R171 — CF4–Pantheon+ 거리 지표 간 예측 전송 연구

기준일: 2026-12-04 KST. 시작 commit: `9874d2b15f82ab663936173b66c8c92710de3ac9`.
대상: 다음 논문을 위한 관측·통계 연구. R165–R170 전파 논문, BASS/native solver, 원래 과학 DAG는 수정하지 않았다.

## 판정

이론 R1–R10과 코딩 C1–C10의 범위 내 작업, 실제 관측자료 실행, 독립 검토 및 다섯 가지 보완 검증을 수행했다. 새 관측자료 다운로드는 없었다. **결정적인 scientific novelty/significance는 성립했다고 판정할 수 없다.** 다음 논문의 완성본으로 동결할 단계가 아니라, 재현 가능한 연구 체크포인트다.

확보한 새 결과는 서로 겹치지 않는 CF4 거리방법에서 학습한 패턴의 **조건부 예측 전송 실패와 그 민감도**다. TF의 단위 진폭 패턴은 같은 범위의 Pantheon+를 잘 예측하지 못한다. 그러나 패턴 계수 불확실성을 적분하거나 사전분포를 바꾸면 점수가 크게 변하므로, plug-in 실패를 곧바로 우주론적 비등방성 배제 또는 거리방법의 인과적 오류로 해석할 수 없다.

## 이론 R1–R4: 목표·근거·전제·세 경로

R1. 목표는 같은 angular/redshift support에서 CF4의 TF, FP, 두 방법을 모두 가진 bridge 그룹, Pantheon+를 연결하여 어떤 apparent bulk/STF 패턴이 전송되는지 결정하는 것이다. 성공 조건은 검증 가능한 새 예측 또는 안정된 실패 기작과 그 범위를 얻는 것. 강한 배경 전단 검출이나 특정 Bianchi family 식별은 이 표본의 식별 목표가 아니다.

R2. 새 CF4는 `scripts/cf4_release.py`의 EDD `edd_20261201`만 쓴다. R157–R165의 기존 no-SN 전송, 공통 SN 비교, covariance subtraction 실패를 재사용하고 새 결과로 포장하지 않는다. 외부 근거는 `LITERATURE_REVIEW.md`의 15개 핵심 원전이다. 최신 원전은 2026-12-04까지 검색했으며 문헌 우선권을 완전하게 확정한 검색은 아니다.

R3. metric (-,+,+,+), c=299792.458 km/s, observer→source 방향, receding velocity 양수. Main Ωm=.3, chi=∫dz/E 무차원. CF4 `5log10(fV)-DM`과 SN의 고정-zHEL endpoint는 서로 부호가 반대다. 계수는 released-distance response에 따른 velocity-equivalent 패턴이며 physical peculiar-velocity posterior가 아니다. source covariance는 working diagonal, target은 공개 STAT+SYS 그대로다. 전역 calibration cross block은 알려지지 않았다.

R4. 실제 수행한 서로 다른 경로는 (a) SN 포함/방법 중복 그룹을 제거한 TF·FP 패턴의 고정 전송, (b) 동일 그룹 FP−TF bridge 차이로 얻은 보정의 외표본 검증, (c) 보정·support·source uncertainty를 바꾸었을 때의 예측 및 식별 민감도다. R5–R10의 직접 유도, 독립 Wolfram/Python 검산과 구현식은 `THEORY_CONTRACT.md`에 있다.

## 실제 자료와 공통 범위

| 집단 | 그룹/행 수 | 역할 |
|---|---:|---|
| owner EDD, .01≤zCMB≤.10 | 35,932 | 부모 CF4 표본 |
| SNIa 포함으로 제거 | 854 | 직접 SN 거리 재사용 제거 |
| SN 없는 FP-only | 26,799 | FP source 후보 |
| SN 없는 TF-only | 7,679 | TF source 후보 |
| SN 없는 FP+TF bridge | 571 | 동일 그룹 거리방법 차이 |
| 주 공통범위 FP-only | 4,817 | source fit |
| 주 공통범위 TF-only | 2,222 | source fit |
| 주 Pantheon+ | 239행 /196CID | target 평가 |

Primary는 .023<zCMB≤.05, HEALPix NSIDE=2와 두 redshift bin의 47개 공통 cell, cell마다 FP/TF 각각 최소5개다. CF4 cell 가중치는 **unique CID의 관측 위치·적색편이 분포**에 맞췄다. Target 밝기는 source fit에 쓰지 않았다. 이는 관측 sampling design에 조건부인 전송이며 전체 모집단 선택함수의 복원이 아니다. CF4의 FP/TF/bridge PGC 교집합은 0이다. Shared global intercalibration과 group-member population 효과는 남는다.

Primary parent는 R165의 고정 zHD-selected411행이다. zCMB 경계로 되돌려 5행/4CID를 추가한 244행/200CID 검사도 수행했다. 주 결론은 변하지 않았다.

## 관측 결과

아래 값은 같은 모델의 no-template 기준에 대한 5-fold CID 조건부 log predictive score 차이다. 양수는 개선이다. Fold는 training 자료를 공유하므로 합은 독립 likelihood ratio/Bayes factor/p-value가 아니다.

| 고정 template | survey+radial nuisance | bulk nuisance 추가 |
|---|---:|---:|
| FP-only 학습 | +0.9307 | +0.4174 |
| TF-only 학습 | −28.4126 | −19.2006 |
| FP+TF 패턴의 평균 | −8.5143 | −4.7756 |
| bridge로 보정한 FP | −55.4548 | −42.0068 |
| 기존 grouped CF4 field | +9.5882 | +6.3606 |

마지막 지도는 SN 및 CF4 보정 정보에 의존하는 기존 재구성이다. 그 양수 점수를 독립 교차 검증이나 이번 연구의 새 발견으로 채택하지 않았다. 같은 저차 bulk+STF를 nuisance에 모두 포함하면 source-derived TF/FP template의 추가 rank는 정확히0이다. 유한 Gaussian nuisance prior가 있는 predictive score가 0이 아닌 것은 새로운 angular mode의 발견을 뜻하지 않는다.

FP와 TF의 고정단위진폭 패턴을 target에서 다시 scale fit하면 working amplitude는 각각 0.4960±0.2687, 0.0458±0.1267이다. 이 오차는 target covariance에 조건부이며 미확인 source calibration covariance를 포함한 물리적 confidence interval이 아니다.

### Source uncertainty를 정확히 구별한 결과

고정 template score의 계수분포 평균 E[Δlog p]와, source 계수를 적분한 예측분포의 Δlog E[p]는 다르다. 둘을 별도 구현했다.

| 조건부 Gaussian source-law 시나리오 | FP | TF |
|---|---:|---:|
| 고정 template 점수 | +0.9307 | −28.4126 |
| E[고정 template score] | −3.3486 | −33.8479 |
| source 계수 적분 후 예측 점수 | +2.8120 | −2.9265 |
| source STF prior σ=.01을 추가한 적분 점수 | +4.1635 | +2.1952 |
| 적분 점수, free bulk nuisance 추가 | −2.3004 | −8.2936 |

적분 시나리오는 CF4–SN noise/calibration cross block=0이라는 가정을 두며 model-dependent log determinant를 포함한다. DΓDᵀ는 명시된 source 계수법칙의 불확실성이다. 새 물리적 PV covariance를 식별하거나 공개 Pantheon covariance를 분해한 것이 아니다. 유리한 prior를 target 점수를 보고 선택하여 확증 결과로 삼지 않았다. 독립 심사자가 같은 DΓDᵀ를 유지하고 source mean만0으로 두었을 때도 FP+1.1927/TF+2.0600의 이득을 확인했다. 따라서 적분된 양수 점수에는 variance-broadening 효과가 포함되며 전부 mean-pattern 전송의 성공으로 해석할 수 없다. 정확한 수치와 범위는 `R171_UNCERTAINTY_RESULTS.json`에 있다.

## 다섯 가지 보완 검증과 결정

1. **표기·정규화·실행 경로.** 독립 유도의 비정규 STF 좌표와 production Frobenius-orthonormal basis의 대응을 명시했다. 상대부호·회전·trace·span을 검증했다. Wolfram의 실제 요청/출력/경고를 보존했다. 독립 Ωm=.3121 검산과 main Ωm=.3의 입력 identity를 분리했다.

2. **공통 평가표본과 공간적 검증.** NSIDE/최소 cell 수를 바꾸면 평가 SN도 바뀌므로 7개 설정 모두에 속하는 170행/140CID에서 다시 비교했다. TF CID score는 −6.6415∼−16.8038, 실제 RA quadrant holdout 합은 −6.9857∼−19.1323이었다. 원래 sky5는 interleaved HEALPix-group fold이며 contiguous holdout으로 부르지 않는다. RA quadrant와 hemisphere 검증을 별도로 추가했다.

3. **선형 근사 반론.** CF4의 비선형 released-distance endpoint를 실제로 다시 적합하고 SN에도 비선형 endpoint로 전송했다. analytic Jacobian 최적화의 optimality는 FP7.64e−11, TF3.55e−11이고 parameter bound에 닿지 않았다. TF score는 −28.4126에서 −28.2388로만 바뀌었다. 이 실패가 단순 선형화 때문이라는 설명은 해당 모델 범위에서 지지되지 않았다.

4. **bridge 보정의 과적합·전송.** 571개 공통 그룹에서 redshift-bin intercept+dipole+STF를 적합했다. angular prior σ=.1 mag의 PGC5-fold gain은 +0.6878, interleaved sky gain은 −2.0484였다. σ=.05/.1/.2로 shrink한 보정을 target에 전송한 점수는 −12.7338/−26.0540/−42.4848로, 보정 전 FP보다 나빴다. 따라서 angular bridge correction은 채택하지 않는다. 동일group 거리는 공통 부분을 상쇄하지만 서로 다른 member/selection 효과까지 상쇄한다고 가정하지 않았다.

5. **불확실성·검출력·calibration·경계.** 4개 Gaussian 시나리오 각각4096회, 실제 sampling positions를 사용하여 source-template noise penalty의 해석적 기대값을 검증했다. 지정한 작은 실제 패턴을 주입해도 추정한 template score 평균은 FP−1.35, TF−2.52였다. 알려진 참 template는 +2.95였다. 즉 음수 전송 점수만으로 물리적 패턴의 부재를 결론내릴 수 없다. source 계수 적분, prior 민감도,5행 parent add-back을 실행했다. 또한 94개 method×cell 거리 영점 변수를 허용했을 때 두 source의8개 계수 차이를 제거하는 최소 uniform amplitude는0.0477575mag(거리2.2237%)이다. 실제 DM을 이 witness대로 바꾸어 재적합한 계수 차이는2.71e−13 이하이다. 이는 유연한 보정 함수 집합의 존재 증인이지, 실제 영점오차 측정·인과 귀속·물리적 upper bound가 아니다.

검증 수를 늘리기 위한 추가 루프는 중단한다. 위 반론들에 대한 실제 계산과 정확한 잔여 의무가 확보됐다.

## 문헌 대비 추가분

Kalbouneh et al.(arXiv2510.02510v2)은 이미 CF4/Pantheon expansion multipoles 및 공통 SN240/148개와 Pantheon 거리기여를 제외한 비교를 수행했다. Stiskalek et al.(2509.14997v2)은 유연한 radial flow가 apparent H0 dipole 해석을 바꾸는 것을 보였다. Velocity Field Olympics(2502.00121v2)는 공개 Pantheon PV covariance를 빼는 어려움을 설명했다. Nusser–Tully(2608.14265)는 실제 survey-window cosmic cross covariance와 거리척도 민감도를 포함했다. 전체 근거·원전·비교는 `LITERATURE_REVIEW.md`를 따른다.

내부적으로 R159는 같은group TF−FP 상수+dipole 비교, R157/R160은 no-SN 패턴→Pantheon 전송을 이미 수행했다. R171의 추가분은 SN-free/PGC-disjoint 세 표본, common-design weighting, bridge의 heldout 전송, 고정평가표본, source-law 적분과 noise penalty, bounded-cell sensitivity를 **같은 결과 단위에서 실제로 연결**한 것이다. 이것은 유용한 방법 검증 결과이나, 현재로서는 새로운 우주론적 결론을 결정적으로 바꾸는 발견으로 충분하지 않다.

## 남은 문제와 다음 우선순위

1. 주 문제는 추가 sky fit이 아니라 **source 계수법칙 및 direction-dependent calibration/selection을 이미 있는 원자료에서 얼마나 제약할 수 있는가**다. EDD kcf4btfdistances, ksdssfpdistvpub, k6dfgsrev와 R159 p2_tf_dipole의 기존 실패/교정을 먼저 재사용한다. Raw indicator/selection 계약이 충족되는 범위에서만 source-only model을 학습한다.
2. 같은그룹 FP/TF의 distance-member 차이를 실제 member/indicator bookkeeping과 연결해야 한다. Bridge angular correction은 현재 검증 실패 상태로 유지한다.
3. 공개 total SN covariance의 출처가 확인되지 않은 부분을 임의로 빼거나 clipping해서 새 joint likelihood를 만들지 않는다. CF4–SN cross calibration posterior가 없으면 working Gaussian 시나리오와 physical likelihood를 구분한다.
4. 실제 catalogue calibration과 selection을 모르는데 새 CAMB/CLASS/Cobaya/N-body 실행만 추가해도 그 정보가 복원되지는 않는다. 기존 mock을 쓸 경우 관측 위치·방법·그룹·선택 규약과 매칭해 검출력/오분류를 평가한다. 단순 mock 숫자 증가를 scientific blocker 해결로 계산하지 않는다.

이 로컬 자료만으로 source/selection 불확실성을 더 좁히지 못하면 R171을 검증 노트 또는 다른 논문의 부록으로 보존한다. 강한 확장 비등방성 논문을 억지로 완성하지 않는다. 다음 실행의 수용 기준과 종료 조건은 `LOCAL_CODING_AGENT_PROMPT.md`에 있다.

## 실행·검증

주 분석 `python -m scripts.r171.run_joint`, 보완 `python -m scripts.r171.followup`, 불확실성 `python -m scripts.r171.uncertainty`를 owner .venv, single-thread BLAS, 8-core affinity에서 실제 실행했다. 각 실행은 exit0으로 끝났으며 로그·결과 JSON을 보존했다. 새 검증 `tests/r171/test_transport.py`는 **12 passed**. 독립 심사자는 source GLS, covariance sandwich, Schur score, LP witness, basis span, nonlinear fit 및 bridge shrinkage를 별도 방법으로 재계산했다. 최종 review는 `INDEPENDENT_REVIEW.md` 참조. 이 범위의 성공을 repo-wide tests 또는 scientific novelty 통과로 해석하지 않는다.


명칭의 정확한 범위: 이 패키지의 `no_SN`/SN-free는 `Nsn=0` 및 양의 `DM_SNIa` 없음으로 정의한 **SNIa distance exclusion**을 뜻한다. 사용한 source 관측량은 각각 `DM_FP`와 `DM_TFR`이다.
