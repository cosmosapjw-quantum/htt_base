# htt_base 관측·통계 연구: 문헌 대조 및 novelty 감사

기준일: 2026-12-03 (Asia/Seoul). 담당: literature subagent.
범위: 관측 데이터, 통계방법, 데이터 간 교차분석. 이론 원고·BASS solver 및 새 관측 데이터 다운로드 제외.
이 파일은 문헌 검토 산출물이며, htt_base의 현재 실행 결과 검증을 대신하지 않는다.

## 1. 우선 결론

**R161의 알려진 두 marginal covariance와 미지 cross-covariance에 대한 sharp discrepancy를 새로운 일반 수학 정리로 내세우기는 어렵다.** Hanebeck & Horn(2003)의 canonical-correlation 제한, Mahalanobis discrepancy, 1차원 최적화가 동일한 문제를 다룬다. 아래에서 현재 theta 매개화와 그 논문의 kappa 매개화가 동일함을 직접 유도하고 168개 수치 사례에서 확인했다. 명시적 최적 witness, 특이 PSD 경계의 엄밀 처리, 재현 구현은 여전히 가치가 있지만, “first solution” 주장은 지지되지 않는다.

**CF4/Pantheon+에서 비등방 팽창과 유동·보정의 분리를 수행하는 것 자체도 이미 강한 선행연구가 있다.** Stiskalek, Desmond & Lavaux(2026), Boubel et al.(2025), Kalbouneh et al.(2026)을 동시에 통과해야 한다. 같은 데이터로 같은 방향의 dipole/quadrupole를 다시 얻는 것만으로는 차별성이 부족하다. 서로 다른 관측량의 정의, 자료 중복, 공유 calibration, reconstruction에 입력된 정보, 외부 예측 성능까지 연결하는 결과가 필요하다.

**지금 가장 유망한 local-only empirical 기여는 동일 천체의 여러 radio flux/shape 측정에서 검출한 상대 calibration·selection 모드가 별도 holdout의 count anisotropy를 실제로 설명하는가이다.** 독립 catalogue별 dipole를 나열하는 수준을 넘고, 이미 알려진 joint radio-count 분석과 구별된다. 하지만 이 기여는 관측 결과와 held-out 검증이 나와야 성립하며, 문헌검색만으로 최초성이나 결정적 significance가 확정되지는 않는다.

**Gaia source-disjoint 재현과 scan toy, CMB 저차모드·FFP10 비교는 현재 cosmological detection의 독립 확인으로 승격할 근거가 부족하다.** 2026-10와 2026-12 최신 문헌은 Gaia 고차모드 marginalization과 공통 astrometric-systematic 패턴을 이미 다룬다. 단순한 새 자료 조합의 novelty는 낮아졌다.

## 2. 검색·검증 범위와 한계

Exa semantic 검색/원문 추출, SciSpace 문헌 탐색, Parallel high-effort deep research를 병행했다. 중요한 결론은 저널 원문, arXiv version history, 저자기관 PDF로 다시 확인했다. Parallel 응답 ID는 resp_94bf3fbf-8f79-4a7f-9657-4eee9a603950이며, 자동 요약의 오류를 교정했다.

- Oayda et al.(2024)의 5 arcsec matching은 NVSS–RACS 서로의 동일 천체 분석이 아니라, 각 radio catalogue와 2MRS/NED local-source 목록의 matching이다.
- Parallel의 “새 공통 coefficient framework일 것”이라는 추정은 novelty 증거가 아니다. 서로 다른 spin·단위·radial response의 관측량을 물리적 전달 연산자 없이 동일 coefficient로 결합할 수 없다.

현재 검색은 bounded literature review이며 exhaustive proof of priority가 아니다. 검색에서 미발견한 결과를 곧 없음으로 쓰지 않는다. 2026 최신 논문은 version/date 및 accepted-manuscript/preprint 상태를 구분했다. 논문의 실제 재현과 문헌내용 확인도 구분한다.

## 3. 최우선 통계 선행연구: 정확한 문제 동형

### 3.1 출처

Hanebeck, U. D. & Horn, J. (2003), Data Validation in the Presence of Imprecisely Known Correlations, European Control Conference, DOI 10.23919/ecc.2003.7086438.

- 저자기관 원문: https://isas.iar.kit.edu/pdf/ECC03_Hanebeck.pdf
- 공식 기관 서지: https://publikationen.bibliothek.kit.edu/en/1000123138
- DOI: https://doi.org/10.23919/ecc.2003.7086438

Eq.(2)는 \(C_{yx}C_{xx}^{-1}C_{xy}\preceq\rho^2C_{yy}\)를 가정한다. 이는 whitened cross block의 spectral norm 상한과 동치다. §4는 \(H_xx-H_yy\)의 Mahalanobis discrepancy에 대해 covariance envelope를 1차원 최적화하고, sharp bound 도달 및 bisection 계산을 서술한다. 일반 sharpness 증명은 해당 논문 안에 제시하지 않는다. 따라서 proof completion·constructive witness와 최초 문제 해결은 별개의 기여다.

### 3.2 직접 유도한 매개화 동치 — derived

현재 기록의 양정치 marginal \(C_1,C_2\), \(0<\rho\le1\)에 대해
\[
M(\theta)=(1+\rho e^{-\theta})C_1+(1+\rho e^\theta)C_2.
\]
다음을 정의한다.
\[
u=(1+\rho e^{-\theta})^{-1},\quad
v=(1+\rho e^\theta)^{-1},\qquad
\eta=(u+v)/2,\quad\kappa=(v-u)/2 .
\]
그러면 \((u^{-1}-1)(v^{-1}-1)=\rho^2\)이므로
\[
1-2\eta+(1-\rho^2)(\eta^2-\kappa^2)=0.
\]
또한
\[
M(\theta)=\frac{C_1}{\eta-\kappa}+\frac{C_2}{\eta+\kappa}.
\]
우변이 Hanebeck–Horn의 envelope이다. \(\rho=1\)일 때 \(\eta=1/2,\;\kappa=-\tfrac12\tanh(\theta/2)\), \(0<\rho<1\)에서도 양의 envelope branch가 일치한다. \(\rho=0\)은 독립 covariance \(C_1+C_2\)의 퇴화한 최적점이다.

따라서 두 목적함수의 1차원 최대화는 같은 양정치 문제다. 이 대조는 같은 주제 수준이 아니라 가정·목적함수·admissible family의 번역이다.

### 3.3 계산 확인 — numerically checked

난수 seed164, 차원1,2,5,20, rho=.01,.1,.25,.5,.9,1, theta=-5,-2,-.3,0,.7,2,5, 총168개 SPD 사례:

- 두 envelope의 최대 상대 Frobenius 오차: \(6.462886224152782\times10^{-15}\).
- 매개화 constraint 최대 잔차: \(2.220446049250313\times10^{-16}\).
- 파일: literature_equivalence_check.json.

이 검산은 source-paper의 전 정리나 htt_base 구현 전체 검증이 아니다.

### 3.4 더 넓은 선행연구

| 출처 | 직접 관련되는 내용 | 현재 주장에 대한 영향 |
|---|---|---|
| Koch(2021), PRD103113008, arXiv2102.06172v2, 2021-05-24; 저널2021-06-21 | 상관 미공개 상황의 robust test statistic | unknown correlation 대응 자체는 기존 문제 |
| Koch(2025), PRD111033002, arXiv2410.22333v4, 2025-03-12; 저널2025-02-07 | 알려진 covariance blocks, 미지 off-diagonal, simple/composite tests와 fit variance inflation | block-aware 방법론 전체를 신규라고 주장 불가 |
| Wu, Cai & Fu(2018), IEEE TAC63(3),619–629; online2017-06-21 | canonical-correlation bound, tight two-vector covariance envelopes, generalized CI | 현재 \((1+\gamma\rho)C_1+(1+\rho/\gamma)C_2\) envelope의 선행 |
| Hanebeck & Horn(2003) | bounded-correlation data validation, sharp scalar reduction | 현재 sharp discrepancy의 가장 직접적인 선행 |

Koch(2025)의 stacked-data/fixed-mean 최소 Mahalanobis와 현재 contrast \(X-Y\) 목적함수를 혼동해서는 안 된다. 그 논문의 blockwise maximum 결과는 목적함수별로 대조해야 한다. 반면 Hanebeck–Horn은 contrast 자체가 동일하여 더 강한 우선권 반론이다.

주요 링크:

- https://arxiv.org/abs/2102.06172
- https://journals.aps.org/prd/abstract/10.1103/PhysRevD.103.113008
- https://arxiv.org/abs/2410.22333
- https://arxiv.org/html/2410.22333
- https://link.aps.org/doi/10.1103/PhysRevD.111.033002
- https://www.eng.newcastle.edu.au/~mf140/home/Papers/TAC_2018_2.pdf
- https://doi.org/10.1109/TAC.2017.2718243

**Novelty label:** SPD sharp discrepancy = known after notation translation. Constructive witness/PSD endpoints = possible new proof or implementation refinement, priority unresolved. CF4 application = application-level novelty candidate, contingent on correctly specified marginal uncertainty and demonstrable scientific consequence.

## 4. CF4·Pantheon+·flow reconstructions

### 4.1 가장 가까운 경쟁 연구

**Stiskalek, Desmond & Lavaux**, No evidence for local H0 anisotropy from Tully–Fisher or supernova distances, MNRAS546(2),staf2048, 2026-01-22. arXiv2509.14997v1 2025-09-18, v2 2025-11-17.
https://academic.oup.com/mnras/article/546/2/staf2048/8436862
https://arxiv.org/abs/2509.14997

CF4 W1, 2MTF, SFI++, Pantheon+의 \(z<.05\)에 거리관계 calibration과 latent distance를 함께 추정하고 C15 flow reconstruction을 사용한다. zero-point dipole 선호가 있어도 radial external-flow 모델로 흡수되며, 이를 intrinsic expansion으로 해석하지 않는다. Pantheon+ covariance에서는 명시적으로 모델링하는 peculiar-velocity 항을 제거한 별도 matrix를 사용한다. 이 covariance 버전을 local 공개 STAT+SYS와 동일하다고 가정할 수 없다.

**Boubel et al.**, Testing anisotropic Hubble expansion, JCAP03(2025)066, DOI10.1088/1475-7516/2025/03/066. arXiv2412.14607v1 2024-12-19, v2 2025-01-30.
https://arxiv.org/abs/2412.14607
https://doi.org/10.1088/1475-7516/2025/03/066

CF4 TF directional zeropoint과 bulk-flow 대조가 이미 있다. \(0.063\pm0.016\)mag amplitude가 있어도 isotropic-plus-bulk 대안에 대한 모델 선호는 약하다. amplitude/error를 곧 모델 evidence로 쓰는 것은 부적절하다.

**Kalbouneh et al.**, The anisotropic expansion rate of the local Universe and its covariant cosmographic interpretation, arXiv2510.02510v1 2025-10-02, v2 2026-03-09; arXiv는 JCAP accepted version이라고 명시한다. DOI/정확한 issue는 본 작업에서 확인하지 못했으므로 만들어 쓰지 않는다.
https://arxiv.org/abs/2510.02510
https://arxiv.org/html/2510.02510

CF4/Pantheon+에서 redshift-dependent expansion fluctuation eta, dipole/quadrupole/octupole를 측정한다. eta의 covariant interpretation과 H0 directional variation은 정의가 다르다. 동일 이름의 quadrupole를 같은 계수로 결합하면 안 된다.

**Tully et al.**, Cosmicflows-4, ApJ944,94, 2023-02-15, DOI10.3847/1538-4357/ac94d8.
https://iopscience.iop.org/article/10.3847/1538-4357/ac94d8
https://arxiv.org/abs/2209.11238

CF4는1008 SN Ia hosts와945 groups를 포함하며 PantheonPlus/SH0ES 자료를 편입·재보정했다. 본문597과 최종 표589 등 input-count 차이가 있으므로 실제 catalogue version의 identity ledger가 필요하다. SN rows를 제거하는 것만으로 다른 방법의 공유 zero-point calibration까지 독립이 되지는 않는다.

관련 방법론적 기반:

- Rahman et al., New constraints on anisotropic expansion from supernovae Type Ia, arXiv2108.12497v2, 2022-04-28: JLA+2M++ 기반 velocity nuisance/correlation 처리가 선행한다. https://arxiv.org/abs/2108.12497
- Lilow & Nusser, CORAS: https://arxiv.org/abs/2102.07291
- CF4 velocity reconstruction: https://academic.oup.com/mnras/article/527/2/3788/7419869

### 4.2 추가 다운로드 없이 과학적 결론을 바꿀 실험 — proposed

1. **CF4 비-SN indicator에서 학습한 flow/calibration을 Pantheon+ host/group-disjoint residual에 예측한다.** object ID만 아니라 host/group, calibration family를 분리한다. 외부 reconstruction을 다시 만들 수 없으면 reconstruction-independent라고 하지 말고 사용 가능한 product에 조건부인 예측이라고 표기한다.
2. **bulk, STF shear, radial dipole, survey zero-point를 같은 native-observable likelihood에서 대조한다.** 단위가 다른 compressed coefficient를 먼저 평균하지 않는다. 자유 \(v(r)\propto r\)가 expansion response와 같은 column을 갖는다면 그 범위에서는 식별불가를 결과로 보고한다.
3. **각 관측량의 empirical transfer를 공개한다.** eta, TF magnitude, SN distance modulus, velocity-gradient response의 차이를 설계행렬의 rank/singular spectrum으로 보인다.
4. **holdout에서 delta log predictive density를 측정한다.** training posterior peak amplitude보다, 다른 method·sky·redshift fold로의 예측 개선이 핵심이다. correlated covariance의 holdout은 Schur conditional을 정확히 처리한다.
5. **known-source covariance와 unmeasured covariance sensitivity를 분리한다.** CORAS field-realization covariance가 CF4와 비교할 2M++ estimator-error marginal이라는 근거가 없으면 discrepancy는 surrogate-conditional이다. rho crossing 수치가 이 조건을 지우지 않는다.

음성 결과도 출판 가치를 가질 수 있다. 기존 몇-percent mode가 out-of-sample에서는 유지되지 않고, 구체적 calibration/flow nuisance가 검증된 크기로 설명하면 해석을 바꾸는 결과다. validation failure만으로 우주론적 등방성 전체를 증명하지는 않는다.

## 5. Radio: joint count 연구를 넘어야 하는 지점

### 5.1 현재 경쟁 연구

| 문헌 | 이미 수행한 것 | 남을 수 있는 차별점 |
|---|---|---|
| Wagenveld, Klöckner & Schwarz(2023), A&A | NVSS/RACS Bayesian count estimator, noise floor·array nuisance | 동일 source의 여러 flux/shape measurements를 사용한 상대 보정 예측 |
| Oayda et al.(2024), MNRAS531,4545; arXiv2406.01871 | joint count dipole와 local-source removal | matching 대상이2MRS/NED임을 구분; multi-band paired marks와 동일하지 않음 |
| Wagenveld et al.(2025), A&A697 A112, online2025-05-12 | NVSS/RACS/CatWISE kinematic vs common residual dipole joint model | common-residual 가정을 검증하는 source-level survey contrasts |
| Land-Strykowski et al.(2025), MNRAS543,3229 + correction2026-03-12 stag483 | Planck/NVSS/RACS/CatWISE tension, disjoint-footprint 재검사 | count discrepancy의 관측 메커니즘 식별 |
| Böhme et al.(2025), arXiv2509.16732 | overdispersion·multi-component radio counts | conditional matched compact-source 분석과 uncertainty propagation |
| Oayda et al.(2026), MNRASstag2049, accepted-manuscript online2026-10-30 | RACS-low3/mid1 temperature response+SBI, clustering, residual Dec stripes | local low1/mid/high의 differential selection 예측; low1≠low3 |

원문 링크:

- https://www.aanda.org/articles/aa/full_html/2023/07/aa46210-23/aa46210-23.html
- https://arxiv.org/html/2406.01871
- https://www.aanda.org/articles/aa/full_html/2025/05/aa53397-24/aa53397-24.html
- https://academic.oup.com/mnras/article/543/4/3229/8266509
- https://academic.oup.com/mnras/article/548/3/stag483/8516471
- https://arxiv.org/html/2509.16732
- https://academic.oup.com/mnras/advance-article/doi/10.1093/mnras/stag2049/9005619
- https://arxiv.org/abs/2610.35207

Land-Strykowski correction은 원 분석 likelihood가 Gaussian으로 잘못 구현되어 Poisson으로 수정됐음을 명시하며 저자들의 주요 결론은 유지된다. 수치 tension은 correction을 우선한다. disjoint sky는 source overlap을 없애지만 공유 calibration과 long-wavelength sky modes까지 무조건 독립으로 만들지는 않는다는 별도의 가정 감사가 필요하다.

Oayda(2026)는 low3 중심주파수943.5MHz와 mid1 1367.5MHz를 사용한다. 기존 low1은 약887.5MHz이므로 low3 temperature response를 그대로 이전하면 안 된다. mid1 residual declination structure가 temperature response만으로 해결되지 않았다고 보고한다.

### 5.2 RACS-high release의 강한 반론

Duchesne et al.(2025), PASA42 e038, DOI10.1017/pasa.2025.2:
https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S1323358025000025

§3.1은 RACS-mid 보정에 SUMSS/NVSS crossmatches를 사용했으며 RACS-high에도 NVSS ratio로 파악한 시간 의존 scale correction을 적용했다고 설명한다. catalogue가 달라도 flux standard가 일부 공유된다. local result는 상대 calibration residual을 검출할 수 있지만, 추가 anchor/가정 없이 오류의 절대 원인은 NVSS 혹은 RACS라고 확정할 수 없다. release의 compact/isolated validation은 \(0.8<S_\mathrm{total}/S_\mathrm{peak}<1.2\), neighbour90arcsec 등의 선택을 사용하므로 science selection과 구분해야 한다.

### 5.3 실행 가치가 높은 교차분석 — proposed

- **P1. 공통 footprint에서 일대일 compact/isolated source를 묶고, resolved 및 one-to-many를 별도 보존한다.** NVSS45arcsec와 RACS의 다른 resolution은 integrated/peak ratio에 직접 영향을 준다. peak flux Jy/beam를 서로 같다고 놓지 않는다.
- **P2. 상대 flux mark의 sky dependence를 추정한다.** NVSS1.4GHz–RACS-mid1.3675GHz가 가까운 주파수의 대조다. low/high를 포함하면 spectral curvature와 source population을 nuisance로 둔다.
- **P3. source-heldout으로 상대 보정 map을 교차검증한다.** 같은 source에서 calibration fit과 재현 점수를 동시에 내면 안 된다. sky-block holdout도 병행한다.
- **P4. 학습 gain field가 count/bright-fraction contrast에 주는 변화를 실제 예측한다.** 작은 gain의 threshold-count 1차 반응은 local count slope에 비례한다. 이를 실제 flux-distribution integration과 비교한다.
- **P5. compact-only, component-summed, flux-complete cuts를 비교한다.** 모집단 변화와 공통 null 변화를 분리한다.
- **P6. shared-source uncertainty를 paired sky-block resampling으로 전파한다.** matching noise, clustering, common calibration을 구분한다.

주의: \(\log(S_a/S_b)+\log(S_b/S_c)+\log(S_c/S_a)=0\)은 항등식이다. 새 물리적 closure 결과로 세우면 안 된다. 같은 두 band로 추정한 spectral index를 그 두 band ratio에 대입하는 것도 검증이 아니라 자기소거다. 각 band를 예측하는 spectral model은 leave-one-band-out 또는 독립 source training으로 고정해야 한다.

**성공조건:** 상대 mark의 coherent pattern, holdout 재현, 그 pattern으로 설명되는 count anisotropy 크기, residual의 calibrated uncertainty가 함께 산출돼야 한다. 일반 cosmological dipole detection은 별도 문제다.

## 6. Gaia와 CMB: 최신 문헌이 바꾼 해석

### 6.1 Gaia

**Nguyen & Murray(2026)**, A&A714 A263, online2026-10-20, DOI10.1051/0004-6361/202660989. arXiv2605.30367v3 2026-10-09.
https://www.aanda.org/articles/aa/full_html/2026/10/aa60989-26/aa60989-26.html
https://arxiv.org/abs/2605.30367

EDR3/Quaia proper motions의 dipole와 higher multipoles를 함께 처리하고 scanning/stellar templates와 cross-correlate한다. higher-mode marginalization에서 uncertainties가1.5–5배 넓어진다. 단일 M10 scanning template와 null cross는 모든 astrometric systematic의 부재를 뜻하지 않는다.

**Contaldi & Mentasti(2026 preprint)**, arXiv2612.00258v1 2026-11-30, v2 2026-12-02; refereed publication은 확인하지 못했다.
https://arxiv.org/abs/2612.00258
https://arxiv.org/html/2612.00258v2

Quaia quadrupole의 E/B inequality, even-E/odd-B pattern, Quaia 밖 CRF3 sample에서도 유사 크기의 pattern을 보고한다. 저자들은 이를 shared astrometric solution으로 해석한다. source-disjoint split과 scan-circle toy만으로 novelty나 cosmological independence를 주장하기 어렵다.

**Kouvelis et al.(2026)**, Position drift with Gaia, JCAP06(2026)034, DOI10.1088/1475-7516/2026/06/034.
https://doi.org/10.1088/1475-7516/2026/06/034

redshift-dependent dipole/quadrupole consistency 검사는 이미 수행됐으며, mild tension은 instrumentation/systematics와 cosmological interpretation 사이에서 미결로 남는다.

같은 astrometric pipeline에서 나온 두 catalogue의 공통 harmonic mode는 shared sky signal과 shared calibration을 구별하지 못한다. local epoch/scan covariance가 없으면 이 부분은 calibrated bound로 확장되지 않는다. 가능한 기여는 특정 correlation family 아래 식별 가능한 조합과 불가능한 조합을 구체적으로 보여주는 것이다.

### 6.2 CMB

Planck2018 V, CMB power spectra and likelihoods, A&A641 A5:
https://www.aanda.org/articles/aa/full_html/2020/09/aa36386-19/aa36386-19.html

공식 low-ell HFI 분석은100x143GHz cross-spectrum와 end-to-end simulation을 이용하고, ADCNL 및 ell2–3 residual systematic limitations를 명시한다.300 simulations의 임의 recentering과 pipeline-specific mean 처리는 결과 해석에 영향을 준다. 외부 amplitude template에 공식 likelihood의 유효성을 자동 이전할 수 없다.

Planck simulation 구성:
https://wiki.cosmos.esa.int/planck-legacy-archive/index.php/HFI_sims

1000 lensed-scalar CMB realizations와300 noise/systematic residual realizations의 역할이 다르다. paired signal/noise correspondence와 fixed-sky components를 provenance로 확인해야 한다.

**local-only 성공조건:** data와 simulations에 같은 mask/filter/mean rule을 적용하고 statistic을 고정한 다음, foreground/noise/control maps에서 같은 pipeline의 null calibration을 확인한다. PR3 FFP10 결과를 PR4 calibration 결과라고 부르지 않는다. scalar CMB, vector Gaia, radio counts, velocity gradients를 결합하려면 native response와 공동 stochastic law가 필요하다. 방향 일치만으로 그 law가 생기지 않는다.

## 7. 심사위원 반론과 판정 기준

| 반론 | 해소에 필요한 결과 | 실패시 주장 범위 |
|---|---|---|
| sharp covariance theorem이 이미 알려짐 | Hanebeck–Horn/Wu/Koch 대조, known core 명시 | 기존 결과의 구현·응용 |
| CF4–Pantheon+ significance 중복 | host/group/calibration lineage, method/sky holdout | conditional consistency |
| flow correction과 anisotropy가 서로 흡수 | native likelihood, nested models, heldout, design-rank | 선택 nuisance family에 조건부 |
| radio 차이는 모집단·해상도 | 동일 source, compact/components, spectrum, completeness | descriptive survey difference |
| flux anomaly와 count anomaly의 연결 없음 | training marks→holdout counts 예측 | 별도 anomaly의 나열 |
| Gaia disjoint source도 동일 calibration | common nuisance, E/B/parity, higher modes | independent confirmation 불가 |
| FFP10 mean 처리가 사후 선택 | 고정 protocol의 paired null calibration | conditional pipeline statistic |
| p값 나열은 joint physics가 아님 | observable responses와 PSD covariance | diagnostic synthesis |

## 8. 권장 우선순위와 판정

1. **즉시 claim correction:** R161 SPD scalar-reduction priority 수정, 알려진 정리와 자체 구현을 구분.
2. **최대 empirical value:** matched radio flux/shape에서 heldout selection/count prediction까지 완결.
3. **다음:** CF4 non-SN/TF→Pantheon+ disjoint prediction에서 flow/calibration/expansion의 식별 가능한 잔여 차원을 정량화.
4. **Covariance 연구:** 새 일반 정리가 아니라 실제 inference sensitivity benchmark로 완결. physical marginal과 surrogate marginal 구분.
5. **Gaia/CMB:** calibration·shared-signal falsification control로 사용. 알려진 parity/toy 재현을 새 발견으로 세우지 않음.

방법들을 결합했다는 사실만으로 결정적 scientific significance는 성립하지 않는다. 관측 가능한 하나의 주장에 대해 기존 해석이 얼마나 바뀌는지가 publication unit이다. 강한 결과 후보는 상대 calibration 모드로 radio count excess의 정량적 일부를 설명하거나, CF4→SN holdout에서 anisotropic expansion의 예측 이득을 검증·제한하거나, covariance 정보 부재가 기존 significance에 주는 robust envelope를 실제 데이터로 제시하는 것이다.

### 근거 상태

- **Established/literature-supported:** bounded unknown-correlation validation, block-aware robust tests, joint radio counts, flow/expansion degeneracy, common Gaia systematic concern.
- **Derived:** R161 theta와 Hanebeck–Horn kappa envelope 동형.
- **Numerically checked:**168-case envelope identity.
- **Unresolved:** explicit witness/PSD endpoint 처리의 세부 우선권, htt_base가 이번 loop에서 산출할 predictive effect의 크기.
- **Conjectural:** matched multi-band marks에서 새로운 selection-mechanism 결과가 나올 가능성.
- **Not established by this review:** 새로운 cosmological anisotropy 검출, 결정적 novelty, 특정 저널 게재 확률.

현재 방어 가능한 논문 방향은 기존 catalogue들을 재사용하여 shared information·selection·calibration을 분리하고 어떤 low-order 잔여가 실제로 예측 가능하게 남는지 측정하는 것이다. framing만으로 완성되지 않으며, 실제 holdout과 uncertainty 결과가 필요하다.

## 9. Root의 최종 인용용 최소 source inventory

Root는 subagent refs를 최종 인용하기 전 직접 open/search-find해야 한다.

- Hanebeck–Horn: https://isas.iar.kit.edu/pdf/ECC03_Hanebeck.pdf — turn301074954view2
- Koch2025: https://arxiv.org/abs/2410.22333 — turn301074954view3
- Stiskalek2026: https://arxiv.org/abs/2509.14997 — turn523544773view1
- Kalbouneh2026: https://arxiv.org/abs/2510.02510 — turn523544773view0
- RACS-high calibration: https://www.cambridge.org/core/services/aop-cambridge-core/content/view/S1323358025000025
- Radio correction: https://academic.oup.com/mnras/article/548/3/stag483/8516471
- Nguyen2026: https://arxiv.org/abs/2605.30367 — turn523544773view3
- Contaldi2026v2: https://arxiv.org/abs/2612.00258 — turn301074954view0
- Oayda2026: https://academic.oup.com/mnras/advance-article/doi/10.1093/mnras/stag2049/9005619 — turn301074954view1

