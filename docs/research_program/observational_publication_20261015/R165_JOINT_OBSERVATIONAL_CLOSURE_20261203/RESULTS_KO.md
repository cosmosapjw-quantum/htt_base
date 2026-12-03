# R165 관측·통계 통합 연구: 최종 평가와 결과

기준일: 2026-12-03, Asia/Seoul. 대상 저장소: `cosmosapjw-quantum/htt_base`. 시작 commit: `2da8f5a1879fa1eda58fc5e281150c936abd879f`. 작업 branch: `research/r162-frg-observable-closure-20261202`.

이 문서는 관측 자료와 통계 방법론에 대한 연구 결과 및 출판성 평가다. 이론 원고와 BASS solver는 범위 밖이다. 관측 자료를 추가 다운로드하지 않았으며, 외장하드의 기존 파일과 원자료 계보가 확인된 기존 local reduction을 사용했다. 문헌 검색으로 읽은 논문·웹페이지는 관측 데이터 취득과 구분한다.

## 1. 결론

**여러 자료를 실제로 연결해서 얻은 한정된 관측 결과는 확보했다. 결정적인 새 우주론적 발견 또는 새 일반 통계 정리의 novelty는 성립하지 않았다.** 이 결론은 계획만 검토한 판단이 아니다. 동일 천체 radio 분석, CF4–Pantheon+ 예측, 같은 realization의 Planck component 차이, 기존 N-body mock의 parent-aware 분석, CAMB 속도 공분산 투영을 실제로 수행하고 독립 검토했다.

출판 후보로 가장 강한 부분은 네 radio catalogue의 동일 천체에서 상대 flux의 각도 의존성을 측정하고, 공간 holdout으로 그 작은 예측 효과와 count transport의 실패 조건을 함께 정량화한 결과다. 현재 자료가 지지하는 주장은 선택된 표본에 조건부인 cross-survey 측정·selection 진단이다. 절대 calibration의 책임 survey, 전체 천체 집단의 cosmic dipole 보정, 새로운 비등방 팽창을 규명했다고 주장할 수 없다.

통계적 기여의 성격도 수정했다. R161의 canonical-correlation 제약과 scalar sharp discrepancy envelope는 Hanebeck–Horn (2003)의 식과 표기 변환 후 동형이다. 새 일반 정리라는 우선권 주장은 철회해야 한다. 여기서 남는 가치는 적용 조건을 분리하고, 잘못된 유의성 보정을 실제 반례로 검증한 구현·응용이다.

## 2. 자료 간 결합에서 실제로 새로 얻은 것

| 연결한 자료·모형 | 실제 산출물 | 해석의 경계 |
|---|---|---|
| RACS-low/mid/high와 NVSS의 동일 천체 | spectral·morphology controls 아래 상대 log-flux angular mode, 공통 sky-block 공분산, flux와 threshold 확률의 공간 holdout | 상대 응답·선택 표본 진단. 절대 gain 및 전체 population 보정은 식별되지 않음 |
| Pantheon+ 411행·349 CID와 기존 CF4 field 3개 | 같은 행·full covariance에서 field별 조건부 예측 비교, CID/sky/radial 일반화 검사 | reconstruction·calibration 공유 가능성 때문에 독립 검증이나 성장률 측정으로 승격 불가 |
| 같은 Pantheon 위치·추정량과 CAMB 선형 속도 field | 공간 상관이 같은 marginal variance를 가진 diagonal 근사보다 계수 불확실성에 미치는 영향 | 유한 k-band의 unconditioned reference component. 실제 CF4-conditioned residual covariance가 아님 |
| Commander와 SMICA의 동일 FFP ID | 공통 하늘 신호가 제거되는 차이의 covariance와 heldout rank | CMB+noise bank에 조건부. foreground residual law가 불완전함 |
| SDSS 실제 자료와 256 L-PICOLA parent × 8 observer mock | parent를 보존한 calibration, mean variance의 실제 design effect, 같은 parent leakage의 통제 비교 | SDSS source·mask·estimator 조건부. 타 survey로 보정계수를 이식하지 않음 |

이들을 하나의 종합 p-value로 곱하거나 더하지 않았다. 공동 physical estimand와 공동 sampling law가 없는 상태에서 그런 숫자를 만드는 것은 통합이 아니다. 대신 같은 원리인 의존성 보존이 각 관측량에서 얼마나 다른 수치적 효과를 내는지 계산했다.

Radio z 계수에서 독립으로 처리한 두 outcome variance의 합은 paired difference variance의 **1.8802배**였다. 같은 source의 두 계수 cross-correlation은 **0.4685**였다. Planck 차이에서는 공통 신호 제거로 그 비가 **309,644배**에 이르렀다. 반대로 CAMB의 공간 상관은 coherent STF 계수의 표준편차 기여를 **2.19–3.05배** 키웠다. SDSS grand mean의 parent-aware/iid variance 비는 **0.9835**였다. 의존성의 영향은 항상 inflation도, 항상 cancellation도 아니며 추정량별로 계산해야 한다.

근거: `INTEGRATED_RESULTS.json`, 각 branch의 원 결과 JSON, 해당 코드와 독립 검토 기록.

## 3. Radio: 가장 강한 empirical publication candidate

### 3.1 측정량과 표본

네 주파수를 각각 L=887.5, M=1367.5, H=1655.5, N=1400 MHz로 둔다. 같은 source의 flux로

\[
y=\ln(S_M/S_N)-\frac{\ln(\nu_M/\nu_N)}{\ln(\nu_H/\nu_L)}\ln(S_H/S_L)
\]

를 구성했다. 이상적인 동일 source power law의 normalization과 spectral slope는 이 contrast에서 소거된다. 그러나 spectral curvature, 시간 변동, beam/resolution, matching·selection 효과는 남는다. RACS-mid/high와 NVSS 사이에는 flux-standard 계보가 있으므로 독립적인 survey confirmation이라는 표현은 부정확하다.

Reciprocal nearest-neighbour matching, ambiguity·compactness·isolation 조건, 고정된 공통 mask를 사용했다. 주 표본은 10 arcsec matching에서 **26,047개**, RACS-mid 50–1000 mJy다. Low/high의 밝기·spectral slope·morphology로 controls를 구성해 outcome 자체를 control로 다시 넣는 문제를 줄였다. 5 arcsec matching, brightness cuts, NSIDE2/4/8 및 unfavorable variants도 결과 파일에 보존했다.

### 3.2 상대 flux의 angular mode

주 분석의 ICRS z-basis 계수는

\[
\widehat\beta_z=0.01829766,\qquad
\operatorname{SD}_{\rm block}=0.00351037,
\]

20,000회 paired block bootstrap의 percentile 95% 구간은 **[0.0116301, 0.0254597]**다. 5 arcsec에서는 0.0182709로 유사하다. 이 값은 지정된 basis에 곱해지는 log-flux 계수다. 전천 평균 gain 1.83% 또는 north–south contrast와 동일한 수가 아니다.

125개 NSIDE4 block을 하나씩 제외한 flux 예측에서 MSE 감소는 10 arcsec **0.4005%**, 5 arcsec **0.3930%**다. 분명히 실제 heldout 계산이지만 효과는 작다. 125개 fold는 훈련 자료가 크게 겹치므로 독립 표본 t-test로 예측 개선의 유의성을 부여하지 않았다.

Bootstrap exceedance가 0/20,000인 경우의 plus-one tail estimate는 1/20001이다. 고정된 252-reference family를 적용한 값은 0.01260이다. 이것은 해당 bootstrap 근사의 Monte Carlo estimate이며 참 확률의 상한이나 물리적 cosmological p-value가 아니다. 독립 MC draw에 조건부인 zero-event 95% upper bound는 약 0.0001498로, 252배하면 약 0.03774다. 이 보조 계산 역시 전체 연구 과정의 탐색 선택이나 spatial null의 물리적 타당성을 해결하지 않는다.

### 3.3 첫 수정: deterministic count correction에서 확률 예측으로

초기 deterministic angular correction은 100 mJy threshold mark의 z 계수를 거의 0으로 만들었지만 200 mJy에서는 부호를 바꾸어 overshoot했다. 이 실패를 숨기지 않고 동일한 50–1000 mJy parent에서 threshold 100/200 mJy를 함께 평가했다. 훈련 block의 residual empirical survival을 사용한 세 고정 모형, outer controls 6개·angular 14개·brightness interaction 17개를 비교했다.

| 10 arcsec, angular 대 outer-only | 100 mJy | 200 mJy |
|---|---:|---:|
| Source-weighted Brier 상대 개선 | 0.3104% | 1.0605% |
| Source-weighted Δlog score, nats/source | +0.00018095 | +0.00029124 |
| Equal-block ΔBrier | −0.00024803 | +0.00041002 |
| Equal-block Δlog score | −0.00067397 | +0.00108447 |
| 예측 count − 관측 count | +129.75 | +92.09 |

양수는 개선을 뜻한다. **100 mJy에서는 source 평균의 예측이 좋아져도 평균 sky block의 예측은 나빠진다.** 두 estimand는 다르며 결과를 하나의 성공으로 압축할 수 없다. 5 arcsec에서도 같은 방향이었다. Brightness interaction의 source-weighted score는 단순 angular 모형보다 약간 나빠 추가 복잡도를 지지하지 않았다.

저장된 250개 fold에서 평가 block 하나씩을 제외하는 고정 예측 influence 진단도 계산했다. 어느 한 block을 빼더라도 source-weighted gain의 부호는 양수였다. 이는 한 block만 효과를 만든다는 반론에 대한 제한된 확인이다. 재학습한 jackknife나 calibrated significance는 아니다.

### 3.4 두 번째이자 마지막 수정: 선택 경계의 likelihood 정규화

위 empirical residual law도 target flux로 선택된 표본의 truncation을 완전히 모델링하지 않는다. 마지막으로 outer-only와 angular의 두 고정 모형에 대해 Gaussian residual likelihood를 source별 50–1000 mJy 경계로 정규화했다. 추가 model family나 threshold 탐색은 하지 않았다.

Source별 reference flux에 대해 \(y_i=\ln(S_{M,i}/S_{{\rm ref},i})\), \(\ell_i=\ln(50/S_{{\rm ref},i})\), \(u_i=\ln(1000/S_{{\rm ref},i})\)로 두고,

\[
\log p(y_i\mid X_i,\ell_i\le y_i\le u_i)
=-\tfrac12 r_i^2-\log\sigma-\tfrac12\log(2\pi)
-\log\{\Phi(b_i)-\Phi(a_i)\},
\]

\(r_i=(y_i-X_i\beta)/\sigma\), \(a_i=(\ell_i-X_i\beta)/\sigma\), \(b_i=(u_i-X_i\beta)/\sigma\)를 사용했다. Heldout probability 역시 같은 경계에 조건부인 survival이다. 표준화·초기값·적합은 훈련 block만 사용했다.

5/10 arcsec × 125 folds × 2 models의 **500개 fit 모두** 고정된 solver와 projected-gradient 기준을 통과했고 σ bound hit는 없었다. Stable log-CDF는 ±40σ tail·좁은 interval을 포함한 독립 quadrature와 비교했고, analytic gradient는 finite difference로 확인했다. 수렴을 통과했으므로 아래 실패를 optimizer 실패로 돌릴 수 없다.

10 arcsec의 angular 모형은 truncated outer-only 대비 Brier를 100/200 mJy에서 각각 약 **0.2199%/0.2812%** 개선했지만, 두 truncated Gaussian 모형 모두 이전 empirical-CDF 모형보다 **모든 radius·threshold의 absolute Brier/log score가 나빴다**. 100 mJy count overprediction은 약 +129.75에서 **+18.74**로 줄었으나 200 mJy에서는 +92.09에서 **+206.81**로 커졌다. Equal-block 100 mJy 악화도 남았다.

정규화가 정확한 likelihood를 쓴다고 residual family 자체가 옳아지지는 않는다. 또한 이 비교에서는 normalization뿐 아니라 residual family와 fitted coefficients도 달라졌으므로, 100 mJy count 개선을 truncation 처리만의 효과라고 분리할 수 없다. 이 수정은 보편적 count transport를 해결하지 못했다. 최종 해석은 **작은 조건부 예측 효과와 residual-law 의존성을 함께 측정했다**는 것이다. 이후 모형 탐색을 종료했다.

근거: `RADIO.json`, `RADIO_COUNT_SCATTER.json`, `RADIO_COUNT_TRUNCATED.json`, `RADIO_COUNT_BLOCK_INFLUENCE.json`, 각 수정 보고서.

## 4. Pantheon+ × CF4: 무엇이 개선되고 무엇이 실패했는가

411행, 349 CID의 동일 표본과 full STAT+SYS covariance를 고정했다. Redshift endpoint는 released zHD와 local CF4 field 3개를 사용했다. CF4의 `gp`는 **grouped reconstruction**을 뜻하며 Gaussian process라는 의미로 해석하지 않았다. 현재 catalogue owner는 EDD release의 선택된 35,932 groups다. 전체 group table은 38,057행이며 이 두 개수를 혼동하지 않았다.

\(z_{\rm cos}=(z_{\rm CMB}-v/c)/(1+v/c)\)와 flat \(\Omega_m=0.3\)의 \(\chi\)를 이용해 magnitude endpoint를 만들었다. 속도와 c는 km/s를 일치시켰다. 반복 CID를 같은 fold에 유지하고, 상관된 test 자료에 대해 Gaussian Schur conditional prediction을 계산했다. 아래 log score의 단위는 natural log다.

| Endpoint | 고정 endpoint의 CID5 Δlog score | 자유 scale을 둔 CID5 Δlog score |
|---|---:|---:|
| Released zHD | +8.6640 | +8.1434 |
| CF4_128 | −5.8633 | +10.8487 |
| Grouped CF4 | +11.9153 | +12.7184 |
| CF4pp | −19.3304 | +9.6605 |

Grouped CF4 fixed endpoint의 sky5 gain은 +12.9122였지만 inner→outer radial 예측은 **−1.0718**이었다. Bulk nuisance를 포함하면 CID fixed gain은 **+1.0495**로 크게 줄었다. STF 항은 안정적인 추가 예측 이득을 주지 못했다. 이는 특정 endpoint의 표본 내 예측 효용을 지지하지만 새로운 anisotropic expansion의 근거를 강화하지 않는다.

Working GLS의 field scale 0.459, 0.755, 0.385는 해당 template와 nuisance에 의존한다. 성장률 \(f\sigma_8\)가 아니다. Fold score의 합은 비교용 predictive score이며 Bayes factor나 joint marginal likelihood가 아니다.

### Source overlap와 covariance 의미

30 arcsec·|Δcz|≤500 km/s에서 349 CID 중 302개가 CF4 host candidate와 기하학적으로 대응했다. 이는 확정된 동일 distance observation의 중복률이 아니다. 원 catalogues의 source/method/calibration 및 reconstruction-input lineage가 따로 필요하다. 반대로 독립 catalogue라고 간주할 근거도 없다.

CF4 table의 SNIa 없는 평가행 35,078개를 따로 기록했지만, 평가행을 제거해도 이미 전체 자료로 재구성된 field에서 훈련 정보를 제거하지 못한다. 기존 고정 field를 그대로 두고 independence를 선언하는 방법은 배제했다.

단순 covariance subtraction도 실제 검사했다. Grouped VPEC+STAT 성분을 빼는 가정에서는 최소 고윳값 −0.01375와 음의 고윳값 13개, 같은 CID의 quoted-error outer product를 빼는 가정에서는 −0.08176과 음의 고윳값 2개가 나왔다. 대각 quoted-error subtraction이 SPD로 남더라도 그 column이 순수 PV error라는 물리적 의미는 검증되지 않았다. 해당 column에는 redshift measurement uncertainty가 들어갈 수 있다. Jitter로 문제를 감추거나 CAMB 성분을 임의로 더해 physical covariance를 완성하지 않았다.

근거: `PANTHEON.json`, `PANTHEON_SOURCE_AUDIT.json`, `INDEPENDENT_CORE_REVIEW.md`.

## 5. 기존 외부 코드의 실제 도입: CAMB와 N-body mocks

### CAMB의 역할

설치되어 있던 CAMB 2.0.5를 별도 기존 interpreter로 실행했다. 기본 project venv에는 CAMB가 없어 해당 환경 오류를 기록했고 설치하지 않았다. Flat reference cosmology \(H_0=70\) km/s/Mpc, \(\Omega_m=0.3\), \(A_s=2.1\times10^{-9}\), \(n_s=0.965\) 등을 고정했으며 fitting은 하지 않았다.

선형 이론에서

\[
S^v_{ij}=\frac{q_iq_j}{2\pi^2}\int dk\,P_0(k)
\left[\frac{j_0(kr)+j_2(kr)}{3}\,\mathbf n_i\!\cdot\!\mathbf n_j
-j_2(kr)(\mathbf n_i\!\cdot\!\widehat{\mathbf r})(\mathbf n_j\!\cdot\!\widehat{\mathbf r})\right],
\]

\(q_i=H(z_i)f(z_i)D(z_i)/[h(1+z_i)]\)를 사용했다. k는 h/Mpc, 위치는 Mpc/h, \(P_0\)는 (Mpc/h)^3이며 최종 속도 covariance는 (km/s)^2다. 거리–magnitude 미분으로 같은 Pantheon 추정량에 투영했다.

실제 interpolator support 안에서만 적분했다. \(k_{\max}=0.2,1.0\ h/{\rm Mpc}\)의 median velocity SD는 각각 280.80, 305.22 km/s다. 1.0 cutoff는 선형모형의 물리적 cutoff sensitivity이며 nonlinear 정확성을 뜻하지 않는다. 같은 marginal variance를 유지한 diagonal covariance와 비교할 때 kmax0.2에서 STF SD 기여비는 **[2.5540, 2.1909, 2.5504, 3.0516, 2.5729]**다.

이것은 unconditioned finite-band component의 감도 결과다. Observer conditioning, nonlinear motions, CF4 reconstruction conditioning, measurement·selection·calibration covariance는 제공하지 않는다. Released covariance에 이 성분을 더하거나 빼지 않았고, 실제 posterior error가 그 배수로 바뀐다고 주장하지 않는다.

### 기존 N-body/HOD mocks의 역할

이미 local에 있던 SDSS L-PICOLA/HOD 기반 2048-view reduction을 256 simulation parent × 8 observer 구조로 재분석했다. Grand-mean variance의 cluster/iid trace ratio는 **0.98349**, parent-bootstrap 95% 구간은 **[0.95701,1.01044]**였다. 평균에 대한 수치이지 covariance degrees of freedom 또는 tail effective sample size가 아니다.

128 train parents와 128 heldout parents, 고정 observer suffix0을 primary로 사용한 실제 SDSS 32D rank는 전체/마스크 표본에서 **56/129, 101/129**였다. 한 고정 분할에서 나타난 undercoverage를 곧바로 parent leakage로 해석하지 않고 64개의 matched three-way controls를 계산했다. 32D의 shared-minus-independent coverage 차이 평균은 약 **+0.076 percentage point**였다. 보편적이고 큰 parent penalty는 이 설계에서 지지되지 않았다.

CLASS/classy 등 사용할 수 없는 도구를 설치하거나 같은 계산을 반복하지 않았다. Cobaya는 설치되어 있지만 정당한 likelihood·추론 대상이 없는 상태에서 sampler를 돌리지 않았다. RKTE의 제한된 관련 경로 조사에서는 사용할 수 있는 N-body covariance API를 확인하지 못했다. 대신 provenance가 있는 기존 L-PICOLA 산출물을 실제로 활용했다. RKTE 전체에 해당 코드가 없다는 부재 증명을 한 것은 아니다.

근거: `CAMB_LINEAR_PV_COMPONENT.json/.npz`, `SDSS_PARENT.json`, `EXTERNAL_CODE_PROVENANCE.md`, `INDEPENDENT_ADDED_REVIEW.md`.

## 6. Planck: pairing blocker의 해결과 남은 물리적 blocker

Commander와 SMICA의 같은 simulation ID 00000–00299를 정렬했고, 각 bundle의 output은 ell=2 T/E/B 5성분이다. L=2/3/4/6 표기는 jointly fitted nuisance의 최고 multipole이며 output ell을 뜻하지 않는다.

L2 T에서 관측된 component 차이 norm은 2.16571 μK다. Paired difference covariance trace는 **0.0346948 μK²**인데 독립으로 합친 marginal trace는 **10,743.03 μK²**다. Common sky signal을 공유하는 차이에 independent-map covariance를 쓰면 전혀 다른 관측량의 오차를 적용하게 된다.

150개 ID로 mean/covariance와 score를 정하고 나머지 150개로 calibration했다. 16개 view의 global-max conditional rank는 **1/151**이다. 하지만 이 bank는 완전한 foreground residual sampling law가 아니므로 물리적 p-value나 foreground-robust detection이 아니다. Pairing·ID·연산 구현의 blocker는 해소됐고, physical residual law의 blocker는 남았다.

최종 production은 8개 reduction NPZ의 exact SHA, 300개 unique/aligned ID, signal+noise 합성 관계를 검사한다. 원 map의 manifest 계보는 독립 검토 기록과 연결되어 있다. 기존 home map copy와 외장하드 source의 경로·크기 점검은 새로운 multi-GB 원파일 전체 rehash와 구분한다. 이 package가 raw map을 처음부터 모두 재생성했다고 주장하지 않는다.

## 7. 통계 방법론: 검증된 조건과 신규성 수정

고정된 SPD marginal covariance A,B와 \(\|K\|_2\le\rho<1\)에서 \(S=A+B-A^{1/2}KB^{1/2}-B^{1/2}K^TA^{1/2}\)를 두면,

\[
q_{\min}(d)=\inf_K d^TS(K)^{-1}d
=\max_{t>0}d^T[(1+\rho t)A+(1+\rho/t)B]^{-1}d.
\]

이 sharp envelope는 선행연구와 같은 구조다. 실제 covariance가 이 집합에 속하고 d가 해당 covariance의 고정 차원 Gaussian이면 \(q_{\min}\le d^TS_0^{-1}d\)이므로 χ² reference가 conservative하다. 미지의 물리적 covariance가 그 집합에 든다는 사실은 별도로 필요한 가정이다.

Estimated covariance에는 같은 χ²를 자동 적용할 수 없다. 독립 Wishart covariance일 때의 F 보정, estimated mean의 예측분산 보정, 고정 방향과 data-selected 방향을 구분했다. Seed 20261203, case당 30,000회 실제 계산에서 nominal 5%의 exact cases는 약 5.06–5.12%였고 binomial interval과 함께 보존했다. Wishart covariance를 단순 χ²로 평가하면 같은 시험에서 약 15.50–17.69%가 기각됐다. Analytic counterexample에서는 data-selected 20D direction을 χ²1로 다루면 nominal 5%가 거의 100%가 된다.

이는 관측 anomaly의 significance가 아니라 조건부 통계 구현의 calibration 실험이다. Uniformity는 finite Monte Carlo가 아니라 명시한 domination 논증에서 나온다. 물리적 covariance가 없다는 문제를 synthetic Gaussian 성공으로 해결했다고 하지 않았다.

## 8. 선행연구 대비 차별점과 출판 판단

| 문헌 축 | 이미 존재하는 결과 | 이번 연구가 둘 수 있는 차별점 |
|---|---|---|
| Hanebeck–Horn 2003; Koch 2025 | unknown/block correlation의 covariance envelope 및 robust testing | 정확한 가정 구분·재현 구현·관측 적용의 failure cases. 새 일반 정리 주장은 제외 |
| Stiskalek–Desmond–Lavaux 2026 | flow·calibration을 고려한 local expansion anisotropy 검토 | 같은 covariance에서 field의 CID/sky/radial 예측을 비교한 제한적 결과. 새 비등방 발견 아님 |
| RACS release; Oayda 2024/2026; Wagenveld 계열 | radio counts, flux calibration, survey-combination systematics | 네 band의 동일 source 상대 flux를 측정하고 heldout threshold probabilities와 실패 조건까지 연결 |
| SDSS PV 및 L-PICOLA mock 연구 | parent/view 구조, mock-based PV calibration | parent 의존성을 추정량별로 직접 측정하고 automatic N_eff 감소를 반증적으로 검토 |
| 최신 Gaia/Quaia 관련 연구 | shared scanning·astrometric systematics와 vector modes | 새 Gaia 분석을 하려면 공통 calibration genealogy를 넘어서는 독립 response가 필요; 이번 decisive claim에 사용하지 않음 |

**현재 방어하기 어려운 논문:** 새 우주론적 비등방성 발견, 여러 anomaly의 global joint significance, 새 canonical-correlation 일반 정리.

**현실적인 후보:** 동일 radio source의 상대 flux와 selection 진단을 중심으로 한 관측·방법론 논문. Main claim은 특정 선택 표본의 측정과 작은 spatially heldout prediction이며, negative transport 결과가 논문의 일부여야 한다. 가장 가까운 radio 문헌과의 estimator·source·selection 차이를 명시해야 한다. 범위를 고정하면 추가 원자료 없이도 결과보고를 완결할 수 있다.

**별도 가능한 연구 단위:** CF4–Pantheon conditional prediction 및 covariance-semantics 연구. 다만 현재 결과만으로 높은 novelty를 단정할 수 없으며 기존 flow/anisotropy 논문과 직접 비교해야 한다. Radio, Planck, CF4, Gaia를 한 편에 모두 묶으면 공통 physical question이 약해질 수 있다.

게재 확률, 저널 보장, novelty 수치 점수는 제시하지 않는다. 현재 판단은 complete cross-analysis와 좁은 empirical contribution에 근거한 publication candidate이며 publication-ready cosmological discovery가 아니다.

## 9. 심사위원 반론의 처리 상태와 우선순위

| 반론 | 수행한 작업 | 상태·남는 조치 |
|---|---|---|
| 같은 source·sky를 독립 처리했다 | paired radio bootstrap, Planck same-ID covariance, SDSS parent controls | 구현상 해결. 실제 null adequacy는 별도 |
| SN 반복 관측이 train/test에 섞였다 | CID-group folds, sky-block 일관성 assertion, 독립 확인 | 해결 |
| flow 또는 gain을 보고 난 뒤 방향·cut을 골랐다 | 모든 지정 variants·negative results 보존, 뒤의 두 families를 고정 | 탐색성이 제거된 것은 아님. Confirmatory p 주장을 하지 않음 |
| deterministic count correction이 임의적이다 | 두 threshold·같은 parent·proper scores·truncated likelihood | 보편적 correction은 성립하지 않음. 실패를 최종 결과로 보존 |
| CF4 field를 independent external validation으로 사용했다 | source-candidate ledger, no-SNIa 평가행과 field training 구분 | physical independence 미해결. Conditional prediction으로 제한 |
| PV covariance를 잘못 제거했다 | column semantics, PSD 실패, CAMB component 분리 | 임의 subtraction 배제. 실제 residual covariance는 미해결 |
| N-body views 2048개를 iid로 세었다 | parent별 train/cal, observer suffix sensitivity, matched controls | primary inference에서 해결. 다른 자료로 일반화 금지 |
| 수학적 신규성이 이미 알려져 있다 | 원 논문 식 대조·수치 동형 확인 | novelty 철회·응용으로 재분류 |
| test PASS를 물리 가설 PASS로 사용했다 | claim ledger와 독립 검토, physical significance 미할당 | 표현·artifact gate로 분리 |

다음 local coding-agent에게는 새로운 광범위 모델 탐색을 넘기지 않는다. 우선순위는 (1) 이 package의 manifest/branch identity를 확인하고 (2) radio 측정·holdout·실패 조건을 하나의 논증으로 정리하며 (3) 기존 local source lineage만으로 해소 가능한 provenance 항목을 필요한 범위에서 확인하는 것이다. Raw covariance·absolute anchor가 local에 없으면 그 사실을 종결 조건으로 남긴다. 그 상태에서 새 sampler, arbitrary covariance cap, 새 threshold를 추가해 positive discovery를 만드는 작업은 하지 않는다.

## 10. 실행·검증·인계

실제 수행한 R1–R10/C1–C10의 항목별 evidence는 `LOOP_LEDGER.md`에 기록했다. 첫 complete-run receipt는 `RUN_MANIFEST_PASS1.json`에 보존하고, 두 번의 substantive correction 뒤 최종 재현은 `RUN_MANIFEST.json`에 기록했다. Run job, interpreter, source/input hashes, exit codes, stdout/stderr hashes 및 pre-existing dirty-file 보존 여부를 포함한다.

최종 전체 재현은 11개 job 모두 exit0, 약94초로 완료됐다. Scoped pytest는 **34 passed in 2.48s**다. 실행 도중 source가 바뀌지 않았고, 원래15개 tracked dirty 경로의 상태·hash가 모두 보존됐다. Scientific DAG의 SHA256은 `90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11`로 보존했다. 이 숫자는 현재 기계의 해당 실행 receipt이며 일반적인 성능 보장은 아니다.

첫 independent review는 Gaussian conditional score, reciprocal matching, radio QR coefficients, Planck score를 별도 방식으로 확인했다. 추가 검토는 SDSS parent ranks, CAMB kernel/units·covariance projection을 확인했다. 마지막 검토는 train-only residual law, truncated likelihood/gradient, micro/macro 구분, integration input identity 및 runner gate를 확인했다. 이는 scoped evidence이며 repository 전체의 PASS를 뜻하지 않는다.

CAMB 실행의 기존 Python 환경에서 optional pandas/numexpr/bottleneck ABI 경고가 발생했다. 실행 exit0와 결과·kernel 검증은 확인했고 로그를 보존했다. 새 패키지를 설치하거나 환경을 변경하지 않았다. 구현·수치 오류, 환경 경고, 물리적 식별 불가능성을 서로 다른 항목으로 기록했다.

전체 인계 프롬프트는 `LOCAL_CODING_AGENT_PROMPT.md`다. 현재 branch와 기존 dirty files를 유지하고 새 data download, BASS/이론 원고 변경, 원 scientific DAG 승격을 하지 않는 입력·출력 계약과 acceptance criteria를 포함한다.

## 핵심 원전과 근거

전체 문헌 조사·출처별 비교는 `LITERATURE_REVIEW.md`, `LITERATURE_SOURCES.json`에 있다. 아래는 판정을 바꾸는 핵심 primary sources다.

1. Hanebeck & Horn (2003), *Data validation in the presence of imprecisely known correlations*, [원문](https://isas.iar.kit.edu/pdf/ECC03_Hanebeck.pdf), [DOI](https://doi.org/10.23919/ECC.2003.7086438).
2. Koch (2025), robust tests with missing correlation information, [arXiv:2410.22333](https://arxiv.org/abs/2410.22333), Physical Review D 111, 033002.
3. Stiskalek, Desmond & Lavaux (2026), *No evidence for local H0 anisotropy from Tully–Fisher or supernova distances*, [arXiv:2509.14997](https://arxiv.org/abs/2509.14997), [journal DOI](https://doi.org/10.1093/mnras/staf2048).
4. RACS-high images and catalogue (2025), PASA42e038, [DOI](https://doi.org/10.1017/pasa.2025.2). Flux-standard genealogy is relevant to independence.
5. Oayda et al. (2026), *Cracking RACS I*, accepted manuscript online 2026-10-30, [journal](https://academic.oup.com/mnras/advance-article/doi/10.1093/mnras/stag2049/9005619). Its low3 release frequency differs from the low1 used here.
6. Howlett et al. (2022), SDSS peculiar-velocity catalogue, [DOI](https://doi.org/10.1093/mnras/stac1681).
7. Lai et al. (2023), SDSS peculiar-velocity analysis and mock design, [DOI](https://doi.org/10.1093/mnras/stac3252).
8. Contaldi & Mentasti (2026), Gaia/Quaia shared astrometric systematics, preprint v2 2026-12-02, [arXiv:2612.00258](https://arxiv.org/abs/2612.00258). Preprint status is retained.

논문 수나 검색량을 novelty의 증거로 사용하지 않았다. 핵심 우선권·식의 동형·release 차이는 원전으로 대조했으며, 검색 도구가 낸 부정확한 matching-radius 요약은 최종 문헌 기록에서 수정했다.
