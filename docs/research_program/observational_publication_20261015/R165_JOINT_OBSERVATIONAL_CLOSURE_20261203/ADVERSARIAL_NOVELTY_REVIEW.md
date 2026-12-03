# ADVERSARIAL_NOVELTY_REVIEW — completed R165 observational/statistical work

기준일: 2026-12-03 (Asia/Seoul).
검토 범위: root가 전달한 실제 R165 결과와 local radio JSON을 읽은 최종 심사·근거 감사. 이론 원고/BASS 제외. 새 광범위 검색, 새 관측 데이터 다운로드, repository 변경 없음.
추가로 직접 읽은 결과: radio_count_scatter_followup_results.json(250fold 포함), radio_outer_controls_results.json, radio_count_threshold_correction.json. 저장된 fold 점수로 새 모델 적합 없이 fixed-prediction block influence를 계산해 radio_count_block_influence_audit.json에 저장했다.
나머지 branch의 수치는 root 실행 요약에 근거하며 본 감사자가 원자료에서 재실행한 것으로 주장하지 않는다.

## 1. 최종 판정

**결정적인 새로운 우주론적 발견 또는 새로운 일반 통계 정리의 novelty는 성립하지 않았다. 관측 자료를 통합해 새로 얻은, 범위가 한정된 empirical result는 성립하기 시작했다.**

가장 강한 publication candidate는 네 radio catalogue의 동일 source를 묶어 spectral·morphology controls와 함께 상대 flux의 coherent angular mode를 측정하고, 그 mode가 같은 선택 parent의 held-out flux·threshold probability를 얼마나 예측하는지 정량화한 결과다. 이는 개별 catalogues의 dipole를 나열하는 것보다 분명히 진전이다. 그러나 count transport는 작고 threshold·weighting에 의존하며, 절대 gain 원인 및 전체 source-population cosmic dipole는 식별되지 않았다. 현재 적합한 claim은 conditional cross-survey measurement/selection diagnostic이다.

CF4→Pantheon+의 flow-dependent predictive gain은 유용한 실제 교차분석 결과지만, 가장 가까운 선행연구를 넘는 새로운 비등방 팽창 증거는 아니다. bulk nuisance를 넣으면 gains가 크게 줄고 STF가 안정적 추가 예측 이득을 내지 않는다. source/calibration overlap이 해결되지 않은 이상 independent confirmation으로 합산할 수 없다.

Planck same-ID difference와 CAMB covariance sensitivity는 중요한 failure-mode diagnostics다. 실제 foreground residual law나 conditioned peculiar-velocity covariance를 제공하지 않으므로 물리적 significance calibration의 blocker를 해소한 것으로 세면 안 된다.

**따라서 연구 loop의 완결과 발견 claim의 통과를 분리한다.** 실행·감사·수정은 완료할 수 있고, 그 최종 과학적 결과가 “한정된 관측 효과 + 독립성·식별가능성 한계 + 추가 우주론적 증거 없음”일 수 있다. 긍정적 발견이 나올 때까지 model family를 늘리는 추가 loop는 권장하지 않는다.

## 2. 지금 주장할 수 있는 결과와 금지해야 할 승격

| 실제 산출물 | 지금 방어 가능한 주장 | 아직 성립하지 않는 주장 |
|---|---|---|
| 네 band reciprocal same-source compact/isolated sample, n=26,047(10arcsec), outer low/high controls | 선택된 동일 천체 표본에서 mid–NVSS 상대 log-flux의 angular mode가 관측됨 | 절대 RACS 또는 NVSS gain 원인 식별 |
| z-basis coefficient0.01829766±0.00351037; 5arcsec0.0182709 | matching radius에 대해 계수값 안정; 선택한 basis·covariance에 조건부 | 전천 평균 gain1.83%, cosmological dipole5sigma |
| spatial holdout flux MSE 약0.40% 감소 | angular terms의 작은 내부 예측 이득 | 모든 sky region에서 개선, 큰 물리적 설명력 |
| same-parent empirical residual-CDF threshold prediction | source-weighted Brier/logscore가100/200mJy에서 소폭 개선 | count excess의 보편적 원인 규명, full-catalogue correction |
| CF4 fields→Pantheon+ full-cov Schur CV | 고정 flow prescription에 조건부인 거리 예측 개선 | independent joint cosmological evidence; field scale=growth rate |
| CAMB same-diagonal covariance sensitivity, STF SD2.19–3.05배 차이 | off-diagonal physical-scale correlation이 추론에 큰 영향을 줄 수 있음 | 실제 Pantheon PV covariance가 규명·분리됨 |
| Planck same-ID difference variance cancellation약3.096e5 | pairing/mean/residual-law 선택이 statistic을 지배함 | physical p=1/151, foreground-robust detection |
| SDSS L-PICOLA256parents×8views, ranks56/129,101/129 | 이 mock design에서 universal large parent penalty가 지지되지 않음 | 다른 survey covariance를 그대로 보정하는 공통 inflation factor |
| 30tests 및 independent QR/science checks | 해당 구현과 수치 내부 일관성에 대한 증거 | 물리적 null·causal model·originality 검증 |

z-basis 계수의 의미는 basis normalization에 의존한다. 단위 basis perturbation에서 exp(0.0183)−1≈1.85%지만, 이를 global offset이나 north–south contrast와 혼동하면 안 된다.

## 3. Radio의 가장 강한 반론: point gain은 작고 weighting-dependent

직접 읽은 최종 JSON에서 radius10도 완료되어 있다. 간단한 outer_angular model 결과:

| Radius | Threshold | source-weighted Brier 상대개선 | source-weighted Δlogscore(nats/source) | equal-block ΔBrier | equal-block Δlogscore |
|---|---:|---:|---:|---:|---:|
|5arcsec|100mJy|0.3079%|+0.00017705|−0.00023949|−0.00065274|
|5arcsec|200mJy|1.0232%|+0.00027884|+0.00040773|+0.00107641|
|10arcsec|100mJy|0.3104%|+0.00018095|−0.00024803|−0.00067397|
|10arcsec|200mJy|1.0605%|+0.00029124|+0.00041002|+0.00108447|

부호는 양수가 개선을 뜻한다. **100mJy에서는 평균 source를 예측하는 점수가 좋아지지만, 평균 sky block를 예측하는 점수는 악화된다.** 두 estimand가 달라 원칙적으로 모순은 아니다. 그러나 spatial performance가 전반적으로 좋아졌다는 주장은 지지되지 않는다.200mJy에서는 두 weighting 모두 개선한다.

10arcsec에서 improved blocks는100mJy Brier72/125, logscore65/125,200mJy Brier67/125, logscore70/125이다. 이 block counts를 독립 Bernoulli 실험으로 간주하면 안 된다. training sets가 크게 겹치며 block 사이의 공통 systematics도 남을 수 있다.

공정한 긍정적 확인도 있다. 저장된250fold에서 각 평가 block을 하나씩 제외하고 이미 적합된 예측을 그대로 유지하는 descriptive influence check를 수행했다.5/10arcsec,100/200mJy,두 score의 모든 경우에 source-weighted gain의 부호가 양수로 남았다. 따라서 개선이 단 하나의 sky block에 의해 생겼다는 반론은 이 제한된 검사에서 지지되지 않는다. 이는 재학습한 delete-one cross-validation이나 uncertainty calibration은 아니다.

관측 count와 예측 count의 차이는 angular model에서100mJy 약+129.75sources,200mJy 약+92.09sources다. 상대 score 개선이 전체 probability calibration의 완료를 뜻하지 않는다. brightness-interaction model은 source-weighted score에서 간단한 angular model보다 약간 나쁘며, 추가 복잡도를 선호할 이유가 없다.

초기 deterministic100mJy mark의 near-zero correction만을 headline으로 삼아서는 안 된다.200mJy overshoot는 실제 보존해야 할 반례다. 같은 parent와 empirical scatter를 사용한 후속 proper-score 결과는 이 반례를 없애는 것이 아니라 “강한 deterministic causal transport”를 “작은 conditional probabilistic predictive gain”으로 낮추어 교정한다.

## 4. 0/20,000 exceedances와 multiplicity의 정확한 의미

0 exceedances에서 corrected Monte Carlo estimate는
\[
\widehat p_\mathrm{MC}=(0+1)/(20000+1)
=4.99975\times10^{-5}.
\]
이는 true tail probability의 상한이 아니다. 독립 Monte Carlo draws에 조건부인 binomial95% one-sided upper bound는
\[
p_\mathrm{MC,upper}=1-0.05^{1/20000}
=1.49775\times10^{-4}.
\]
252를 곱하면 point estimate0.0125994와 MC upper0.0377434가 된다. 이것은 해당 bootstrap distribution의 Monte Carlo resolution에 관한 계산이며, physical cosmological p-value를 만들지 않는다.

추가 조건은 별도다.

- centered cluster bootstrap이 실제 null 하에서 타당한가;
- 선택한 NSIDE block이 residual long-range correlation을 충분히 포착하는가;
- 252가 논문이 주장하는 전체 exploratory family를 포함하는가;
- 여러 R16x loop에서 보고 선택한 contrasts·thresholds·controls가 후속 모델 선택에 영향을 주었는가.

따라서 현재 표현은 “specified252-reference family와 centered-bootstrap approximation에 조건부인 작은 tail estimate”가 적절하다. 최종 수정에서 model을 freeze한 것은 좋은 통제지만, 이미 반복해서 본 data를 완전한 confirmatory untouched dataset으로 바꾸지는 않는다. 전체 연구 선택에 대한 global significance라고 쓰면 안 된다.

## 5. CF4·Pantheon+: predictive gain과 물리적 독립성은 다른 질문

grouped CF4 fixed field의 CID logscore+11.915와 skyfold+12.912는 no-flow 대비 실제 예측 이득이다. 그러나 outer-radial split은−1.072다. 알려진 sample 내 interpolation/within-volume explanatory value와 outside-volume transfer를 구분해야 한다. 후자의 실패는 flow correction을 무효화하지 않지만 universal generalization 주장은 막는다.

302/349의30arcsec·500km/s match는 candidate overlap ledger다.86.5%를 확정적인 동일 관측 distance 중복률이라고 쓰면 안 되며, 반대로 independent catalogues라고 부르기도 어렵다. 같은 host에 서로 다른 distance indicators가 존재할 수도 있다. source identity, method, group, distance calibration과 reconstruction-input lineage가 별도로 필요하다.

field-scale0.459/0.755/0.385는 해당 field·units·nuisance model에 의존한다. 이를 성장률 또는 modified-gravity amplitude로 해석할 수 없다. bulk nuisance 이후 STF가 안정적 incremental predictive gain을 보이지 않는 결과는 anisotropic-expansion discovery claim에 대한 실질적인 반증적 evidence다. 다만 선택한 response/nuisance family 밖의 모든 anisotropy를 배제하는 no-go theorem은 아니다.

나이브 PV-covariance subtraction이 non-SPD가 된 것은 covariance 분해의 실패다. diagonal column의 의미가 불명확한 상태에서 CAMB의 unconditioned linear covariance를 더하거나 빼는 것은 해소책이 아니다. same-diagonal comparison에서 SD가2.19–3.05배 바뀌는 것은 누락된 correlation이 중요한 위험이라는 감도 결과이며, actual measurement covariance의 대체물이 아니다.

## 6. 문헌 novelty를 통과하는 남은 최소 주장

기존 조사에서 이미 확인한 세 경쟁축을 인정해야 한다.

1. Hanebeck–Horn2003와 Wu–Cai–Fu2018: canonical-correlation-cap covariance envelope와 scalar sharp discrepancy. R161 core는 known after notation translation.
2. Stiskalek–Desmond–Lavaux2026, Boubel2025, Kalbouneh2026: CF4/Pantheon+ local anisotropy와 flow/zero-point 대안. 같은 multipole의 재검출은 신규성 부족.
3. Wagenveld2023/2025, Oayda2024/2026, RACS-high release, Nguyen–Murray2026 및 Contaldi–Mentasti2026preprint: radio joint counts·flux calibration·Gaia common-systematic diagnostics의 가까운 선행.

따라서 가장 좁고 방어 가능한 기여는 다음이다.

“기존 네 radio catalogue의 동일 천체를 사용해 spectral/morphology controls 아래 상대 flux의 angular dependence를 측정하고, spatially held-out flux와 threshold probabilities로 그 실용적 크기 및 transport failure를 함께 검증하였다.”

최초성은 현재 bounded search 안에서 가능한 application-level differentiation이며 universal priority claim이 아니다. 새로운 cosmological mechanism이나 새 일반 통계 방법을 주장하지 않아도 해당 measurement가 재현되고 기존 dipole interpretation에 정량적 함의를 주면 관측/방법론 논문이 될 수 있다.

## 7. 추가 작업의 필요성과 연구 중단선

### 지금 완료해야 하는 최소 정리

- radius5/10의 동일 parent와 결과를 모두 고정하고, source-weighted 및 equal-block scores를 나란히 보고한다.100mJy macro 악화와200mJy deterministic overshoot를 본문 또는 핵심 결과표에 보존한다.
- 효과와 uncertainty의 종류를 구분한다. 실제로250fold의 paired summaries가 저장돼 있으며, 본 감사에서 분포·fixed-prediction influence까지 계산했다. 이 결과를 공개하면 된다. 이를 위해 새 적합이나 추가 연구 loop는 필요 없다.
- predictive-gain의 유의성을 주장하려면 covariance-aware uncertainty가 별도로 필요하다.125fold를 독립으로 둔 naive t-test는 쓰지 않는다. 정식 calibration을 이번 범위에서 완결하지 못하면 gains를 point estimates/internal validation로 한정하여 보고하고 이 지점에서 멈춘다.
- overlap candidate와 actual shared-source/calibration를 구분하는 provenance table, local input hashes, freeze된 estimator/model specification을 최종 산출물에 포함한다.

### 주장 확대에만 필요한 작업 — 현재 scope를 막을 필요 없음

- CF4와 SN의 independent confirmation: actual distance/reconstruction/calibration lineage 해소 필요. 기존 고정 field만으로 불가능하면 conditional predictive paper로 범위를 고정.
- full-population radio cosmic-dipole correction: selected50–1000mJy parent 밖의 selection/completeness law와 absolute calibration anchor 필요. 기존 파일에 해당 정보가 없다면 미해결로 선언.
- CMB/Gaia joint physical discovery: 실제 foreground/astrometric residual law와 공동 response 필요. 더 많은 same-pipeline toy realizations로 대체할 수 없음.

### 중단할 것

추가 threshold 탐색, 더 많은 angular/brightness terms, arbitrary cross-covariance caps, CAMB covariance의 임의 injection, 가장 유리한 mean treatment 선택을 반복하지 않는다. 다섯 번 수정이 소진됐다면 위 남은 uncertainty를 마지막 판정에 남기는 것이 맞다. 성공적인 연구 종결은 모든 과학적 blocker가 양성으로 풀렸다는 뜻이 아니다.

## 8. 출판가능성에 대한 가장 강한 공정한 평가

- **새 우주론적 비등방성 발견 논문:** 현재 근거로는 방어하기 어렵다. physical joint law·independence·covariance calibration이 미해결이고 expansion STF의 추가 예측 이득도 안정적이지 않다.
- **새 일반 robust covariance theorem 논문:** 현재 핵심 정리는 선행과 동형이므로 중심 주장으로 부적합하다.
- **관측 catalogue-systematics/selection 분석 논문:** 현실적인 후보가 생겼다. same-source relative-flux measurement와 heldout probability 결과, 실패하는 transport 조건이 하나의 좁은 질문으로 묶여야 한다. 아직 magnitude of impact와 weighting-dependent performance를 정직하게 제시해야 한다.
- **여러 branch를 한꺼번에 묶은 통합 논문:** 공통 physical estimand가 없으면 결과 모음으로 보일 위험이 크다. radio를 주 결과로 하고 CF4/covariance는 별도 명확한 research question으로 분리하는 편이 논증이 강하다. 이는 자료를 나누어 감추라는 뜻이 아니라 각 논문의 주장 단위를 고정하자는 제안이다.

수치적인 게재 확률이나 저널 보장은 근거가 없다. 최종 판정은 **“implementation and cross-analysis completed; limited empirical contribution supported; decisive cosmological novelty not established; mathematics novelty narrowed to implementation/application”**다.

## 9. 근거 해석에 대한 마지막 감사

- 알려진 core theorem을 독립 재발견했음을 명시했는가: 예, literature equivalence 결과가 실제 claim correction에 반영돼야 한다.
- 큰 bootstrap t나 작은 rank를 physical significance로 옮기지 않았는가: 반드시 확인 필요.
- 실패 결과가 후속 수정으로 사라졌다고 서술하지 않았는가: deterministic200mJy overshoot,100mJy macro 악화,outer-radial CV failure를 보존.
- 여러 데이터라는 이유로 독립성 또는 공통 physics를 가정하지 않았는가: overlap/calibration 및 native observable를 따로 유지.
-30tests가 통과했다는 사실을 scientific hypothesis pass로 쓰지 않았는가: 분리.
- 결과를 더 좋게 만들기 위한 계속된 model expansion을 멈췄는가: 세 frozen models와 두 matching radii에서 종결.

이 제한들을 지키면 이번 연구 loop는 “출판을 위한 양성 결과를 만들어낸 작업”이 아니라 실제로 새로운 관측 측정을 얻고 그 해석 한계를 좁힌 완결된 연구로 남는다.


## 10. Final revision2 appendix — frozen truncated-Gaussian comparison

추가로 직접 확인한 파일: radio_truncated_gaussian_followup_results.json, radio_truncated_gaussian_checks.json. 이 수정은 앞선 감사 이후 미리 제한한 마지막 비교이며, 결과를 보고 새 residual family·threshold·angular model을 추가하지 않는다.

### 구현·최적화 판정

동일한50–1000mJy parent,6/14차원 두 모델,5/10arcsec match,100/200mJy thresholds를 고정했다. 각 train-fold에서 target-selection interval로 정규화한 truncated-Gaussian likelihood를 적합했다.250fold×2models의500fits가 모두 acceptance를 충족했고 sigma bound hit는0이다. CDF-tail 적분·analytic gradient·probability monotonicity 검산도 통과했다. 최대 projected mean-NLL gradient는2.21e−5로 명시한5e−5 acceptance 안에 있다.

이는 numerical implementation과 정해진 최적화 기준의 통과다. Gaussian residual law, constant scatter, source matching·isolation·다른 band 선택의 정확한 확률모형까지 검증한 것은 아니다. 해당 조건들은 여전히 conditioned selection이며,50–1000mJy target truncation 정규화만 명시적으로 해결했다.

### 직접 비교한 예측 결과

10arcsec, outer_angular 모델:

| 지표 |100mJy|200mJy|
|---|---:|---:|
| Gaussian family 내 source-weighted Brier 상대개선|0.2199%|0.2812%|
| Gaussian family 내 Δlogscore(nats/source)|+0.00016959|+0.00010021|
| Gaussian family 내 equal-block ΔBrier|−0.00009244|+0.00027598|
| Gaussian family 내 equal-block Δlogscore|−0.00054937|+0.00067003|
| Truncated-Gaussian absolute Brier|0.02921325|0.01382159|
| Earlier empirical-CDF absolute Brier|0.02799365|0.01235445|
| Truncated-Gaussian absolute logscore|−0.11724904|−0.05519894|
| Earlier empirical-CDF absolute logscore|−0.10727453|−0.04778823|
| Count error: empirical-CDF→truncated Gaussian|+129.75→+18.74|+92.09→+206.81|

5arcsec에서도 같은 qualitative 결론이다. **두 truncated-Gaussian 모델 모두 두 radius·두 threshold의 absolute Brier/logscore에서 empirical-CDF보다 나쁘다.** Angular terms의 작은 within-family improvement는 남지만, poorer residual family 안에서의 상대 개선이다.

100mJy total count가 가까워졌다는 이유로 이 수정이 global probability calibration을 해결했다고 할 수 없다.200mJy count error는 커지고 proper scores는 두 threshold 모두 악화됐다. 또한 empirical-CDF→truncated Gaussian 비교는 normalization뿐 아니라 residual family와 적합 계수도 함께 바뀌므로,100mJy count 개선의 원인을 truncation correction 하나로 분리해 해석할 수 없다.

### 최종 해석과 중단선

이 수정은 **target truncation의 수학적 처리와 residual-law adequacy를 구분해야 한다는 것을 실제 데이터로 보여준다.** 수렴한 Gaussian model이 더 나쁜 heldout predictive distribution을 제공할 수 있으며, numerical convergence는 scientific model adequacy의 대리 지표가 아니다. 현재 Gaussian family의 적합성에 대한 경고는 강해졌지만, 별도 calibrated hypothesis test 없이 Gaussian residual law가 모든 조건에서 통계적으로 기각됐다고 선언하지 않는다.

선택된 동일 source 표본에서 작은 angular predictive effect가 있다는 좁은 결론은 유지한다. full-population count correction, absolute calibration attribution, cosmological detection으로 확대하지 않는다. empirical-CDF와 최종 truncated-Gaussian 결과를 함께 보존하고, 어느 쪽도 모든 selection·residual-law blocker를 해소한 모형으로 승격하지 않는다.

**이 비교를 마지막 수정으로 종결한다. 추가 model search나 더 유리한 threshold 탐색은 하지 않는다.** 앞선 최종 판정, 즉 한정된 empirical contribution은 지지되지만 decisive cosmological novelty는 미성립이라는 결론은 변경되지 않는다.


