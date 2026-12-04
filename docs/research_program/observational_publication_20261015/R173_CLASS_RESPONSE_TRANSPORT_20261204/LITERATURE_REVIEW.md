# R173 literature assessment: CLASS–WMAP–Planck–QUIJOTE polarized-sky transport

검색 기준일: 2026-12-04 (Asia/Seoul). 범위: 이미 공개된 문헌과 공식 release 문서. 관측 자료를 추가로 다운로드하지 않았다. 이 문서는 실제 R173 데이터 분석 결과와 독립된 문헌 검토다.

## 1. 연구 방향의 판정

CLASS 40 GHz를 포함하는 다중 주파수 편광 분석은 실행 가치가 있지만, “여러 지도를 결합했다”, “synchrotron spectral index의 공간 변화가 있다”, “curvature를 적합했다”, “dust–synchrotron 상관을 측정했다”는 주장만으로 차별성이 생기지 않는다. 이 항목들은 이미 직접적인 선행 결과가 있다. 특히 2026년 10월 QUIJOTE XII는 공개 DR1의 저주파 자료, WMAP, Planck를 함께 사용해 EE/BB 스펙트럼, spectral running, dust 상관까지 다루었다.

현재 남는 구체적 후보는 **다른 주파수에서 정한 모형이 CLASS 관측 공간의 편광 형태를 실제로 예측하는지, calibration을 제거한 성분과 독립된 검증 영역에서 평가하는 연구**다. 이것은 문헌 검색으로 확인된 최초성 주장이 아니라, 가까운 논문들과 비교했을 때 시험할 만한 차별화 방향이다. 물리적 curvature의 식별은 그 예측 성공보다 더 강한 결과이며 별도로 검증해야 한다.

## 2. 가장 가까운 1차 문헌

| 문헌 | 실제 선행 결과 | R173이 넘어야 할 차이 |
|---|---|---|
| Li et al. 2023, *CLASS Data Pipeline and Maps for 40 GHz Observations through 2022*, ApJ 956,77; arXiv:2305.01045v2; DOI 10.3847/1538-4357/acf293 | Mapmaking, time-domain filtering, reobservation, response와 잡음 모형. 저해상도 pixel response와 정확한 reobservation은 구별된다. | 단순한 response 적용이나 map 차이의 계산은 방법론 신기여가 아니다. [원문](https://arxiv.org/abs/2305.01045) |
| Eimer et al. 2024 (2023 preprint), *CLASS Angular Power Spectra and Map-Component Analysis for 40 GHz Observations through 2022*, ApJ 963,92; arXiv:2309.00675v2 (2024-02-14); DOI 10.3847/1538-4357/ad1abf | CLASS×WMAP/Planck synchrotron SED, EE/BB, spectral-index 지도, reobserved-map 비교와 calibration. CLASS 절대 편광 calibration은 WMAP Ka/Q의 밝은 diffuse synchrotron에 맞춰졌다. | WMAP와의 전체 amplitude 일치를 완전히 독립된 기기 검증으로 세면 안 된다. 절대 gain을 nuisance로 처리하고 원래 calibration 영역을 고려한다. [원문](https://arxiv.org/html/2309.00675v2) |
| Shi et al. 2024, *Sensitivity-Improved Polarization Maps at 40 GHz with CLASS and WMAP data*, ApJ 971,41; arXiv:2404.17567v2 (2024-08-05); DOI 10.3847/1538-4357/ad5313 | CLASS40+WMAP Q의 harmonic inverse-noise combination, 30–100 multipole의 개선, K 대비 spectral-index 공간 변화, simulation 검증. | 같은 combination 또는 beta map을 재현하는 것만으로 독립 논문이 되지 않는다. 합성 지도에 들어간 WMAP를 독립 test로 재사용하지 않는다. [원문](https://arxiv.org/html/2404.17567v2) |
| Rubiño-Martín et al. 2023, *QUIJOTE scientific results IV. A northern sky survey in intensity and polarization at 10–20 GHz with the Multi-Frequency Instrument*, MNRAS 519,3383; arXiv:2301.05113; DOI 10.1093/mnras/stac3439 | DR1 survey, calibration, half maps, correlated horn noise, bandpasses, FDEC. | 공통 beam만 맞추어 전체 지도 response가 같다고 가정할 수 없다. [원문](https://arxiv.org/abs/2301.05113) |
| de la Hoz et al. 2023, *QUIJOTE scientific results VIII. Diffuse polarized foregrounds from component separation with QUIJOTE-MFI*, MNRAS 519,3504; arXiv:2301.05117v1; DOI 10.1093/mnras/stac3020 | QUIJOTE11/13+WMAP K/Ka+Planck polarized channels. 공간 beta 변화, uniform-curvature 조건부 fit. c_s=-0.0797±0.0012를 보고하지만 power law 대비 통계적 선호는 확보하지 못했다고 명시한다. | 작은 조건부 오차를 모형 선택이나 물리적 curvature 검출로 읽지 않는다. 공개 component map의 입력 계보를 따라야 한다. [원문](https://arxiv.org/abs/2301.05117) |
| Adak et al. 2026 (2025 preprint), *QUIJOTE scientific results XIX. New constraints on the synchrotron spectral index using a semi-blind component separation method*, A&A707,A282; arXiv:2510.17761; DOI 10.1051/0004-6361/202557772 | Moment expansion+cILC와 T–T 추정, 21 영역 및 공간 변화; QUIJOTE11/13, WMAP K/Ka, Planck30을 사용. 고차 curvature moment는 남은 확장이다. | Moment-map 복원 자체는 새로운 방법이 아니다. 이 지도들을 독립 관측이나 독립 정답으로 취급하지 않는다. [원문](https://www.aanda.org/articles/aa/full_html/2026/03/aa57772-25/aa57772-25.html) |
| Vansyngel et al. 2026, *QUIJOTE scientific results XII. Characterization of the polarized synchrotron emission at the power spectrum level in the QUIJOTE-MFI wide survey*, MNRAS553,stag2031; arXiv:2610.31469v1 (2026-10-22), online2026-10-24; DOI10.1093/mnras/stag2031 | 30≤ell<130, QUIJOTE11/13+WMAP K/Ka+Planck30/100/143/217/353. EE/BB, dust cross-correlation와 running까지 분석. AppendixC의 running은 0과 양립하며 모델선택도 우열이 없다. CLASS는 입력에 없다. | “처음 multi-frequency running을 시험했다”는 주장을 배제한다. CLASS를 실제 외부 예측 검증 채널로 사용하는 점을 보여야 한다. [원문](https://academic.oup.com/mnras/article/553/3/stag2031/8997908) |
| Almeida et al. 2026, *Forecasting synchrotron spectral parameters with QUIJOTE-MFI2 in combination with Planck and WMAP*, A&A710,A110; DOI10.1051/0004-6361/202558148 | 향후 MFI2를 위한 모의 예측이다. 현 관측 자료의 픽셀별 curvature 민감도가 제한됨을 보여준다. | Forecast를 현재 DR1의 실제 검출로 인용하지 않는다. [원문](https://doi.org/10.1051/0004-6361/202558148) |

위 표의 정량적 결과는 서로 다른 sky mask, smoothing, prior, likelihood에 의존한다. beta나 curvature의 숫자만 직접 비교하여 tension을 선언할 수 없다.

## 3. 실행을 바꾸는 release 사실

### CLASS response

공식 harmonic transfer는 $C_{\ell,\mathrm{out}}=F_{\ell\ell'}C_{\ell',\mathrm{in}}$ 관계의 **power-spectrum response**다. VV/EE/BB의 9개 384×384 block, 전체1152×1152이고 uniform 및 survey-weighted 버전이 있다. 임의 Q/U 지도의 phase를 운반하는 map operator로 사용할 수 없다. [공식 transfer 설명](https://lambda.gsfc.nasa.gov/product/class/class_dr1_map_xfer_func_info.html)

공개 rWMAP K/Ka/Q 및 rPlanck353은 원래 관측 지도를 beam 조정한 뒤 CLASS pointing/time stream/filter/mapping을 통과시킨 결과다. 따라서 실제 pixel 비교에는 이 이미 reobserved된 지도를 우선 활용할 수 있다. 원지도에 포함된 잡음도 같은 연산을 통과한다. **원자료 (s+n)에 연산 (R)을 적용하면 (Rs+Rn)** 이므로 reobserved map을 noiseless truth로 놓는 것은 문헌의 정의와 맞지 않는다. 이 마지막 관계는 선형성으로부터의 직접 추론이다. [공식 reobservation 설명](https://lambda.gsfc.nasa.gov/product/class/class_dr1_reobs_maps_info.html)

CLASS는 coadd/m1/m2 각200개의 time-domain noise-model 기반 realization을 제공한다. 이 수는 source WMAP/Planck template uncertainty를 추가로 포함한다는 뜻이 아니다. Target-noise-only 조건부 검정과 전체 물리적 공동 likelihood의 오차는 구별한다. [공식 noise 설명](https://lambda.gsfc.nasa.gov/product/class/class_dr1_sims_info.html)

### QUIJOTE response와 계보

DR1 supplement v1.2 §3.1의 FDEC는 동일 declination pixel들의 **median**에서 얻는다. Galactic plane 및 밝은10%를 빼는 채널별 mask를 사용하며, 편광은 equatorial basis로 회전한 후 처리한다. External map에도 대응 필터를 적용하라고 문서가 명시한다. 데이터 의존 median 연산을 보편적 선형 projector로 대체하려면 별도 검증이 필요하다.

11/13GHz는 horn3을 공유하고 correlated1/f noise가 있다. 17/19도 공통 잡음이 있으므로 네 밴드를 독립 관측으로 곱하면 안 된다. 최종 지도는 Galactic RING Nside512, mK_CMB, COSMO 편광 convention이다. 공개 weight는 one-point noise와 맞춰져 있으며 전체 공간 covariance를 제공하는 것은 아니다. [공식 supplement](https://lambda.gsfc.nasa.gov/data/suborbital/QUIJOTE/QUIJOTE-MFI-Release1/QUIJOTE_MFI_DR1_Explanatory_Supplement_v1.2.pdf)

QUIJOTE component-separated polarization은 WMAP K/Ka와 Planck까지 사용하며, cPILC moment map도 WMAP K/Ka, Planck30을 포함한다. 따라서 이 derived map의 fit을 같은 입력 밴드로 검증하면 독립성이 없다. 원밴드 fit, derived-map comparison, 독립 target prediction을 명확히 분리한다. [공식 release](https://lambda.gsfc.nasa.gov/product/quijote/quijote_mfi_data_info.html)

### Calibration과 단위

CLASS DR1의 WMAP 기반 calibration 및 band-centre uncertainty를 두고 단일 “40GHz” 중심값만으로 절대 spectral curvature를 추론하면 기기 오차와 혼동된다. Bandpass는 여러 observing era를 합친 채택 응답이다. FITS header 단위와 thermodynamic↔RJ 변환, 유한 bandpass 적분을 실제 코드에서 검사해야 한다. [공식 bandpass](https://lambda.gsfc.nasa.gov/product/class/class_dr1_bandpass_info.html)

## 4. 과학적으로 의미 있는 판별 질문

1. **추가 자유도가 보유하지 않은 target을 예측하는가?** Source frequencies에서만 계수를 정하고 CLASS의 amplitude nuisance를 제거한 morphology를 평가한다. 같은 sky를 보므로 cosmic signal은 공유되고, calibration과 template noise도 명시적으로 처리한다.
2. **개선은 특정 영역·basis·mask의 우연인가?** 밝은 calibration region 밖의 고정 영역 및 실제 spatial holdout을 사용한다. 반복 scan 후 좋은 영역만 보고하지 않는다.
3. **추가 성분이 무엇을 뜻하는가?** 실수 spectral-index variation, complex angle rotation, dust residual, CMB leakage, gain/bandpass, filter mismatch는 모두 Q/U residual을 만든다. 예측력 개선은 곧 특정 physical cause의 식별이 아니다.
4. **노이즈 broadening과 mean prediction을 분리했는가?** 오차 폭을 늘려 score가 좋아진 경우와 mean morphology가 실제 옮겨간 경우를 구별한다.
5. **CLASS와 QUIJOTE를 잇는 response가 실제 보유되어 있는가?** 동등한 pixel response를 만들 수 없으면 CLASS–WMAP의 직접 비교와 QUIJOTE source-side 검증을 각각 실행하고, 양자를 완전한 공동 likelihood로 합쳤다고 주장하지 않는다.

이 기준에서 완결된 새로운 결과는 “닫힌 표준모형의 cosmic novelty”일 필요가 없다. 실제 target prediction이 실패하거나 기존보다 제한된 유효범위를 얻었다면 재현 가능한 validation 결과로 남긴다. 다만 독립 논문으로서 significance는 그 실패가 실제 CMB foreground inference나 instrument calibration 선택을 바꾸는 정도에 달려 있다.

## 5. 초기 대안 검토와 선택 이유

Exa의 별도 broad scout는 Gaia×radio/Quaia, ACT/Planck lensing×DESI, Planck/WMAP/Cosmoglobe를 조사했다. 각각 이미 최신 VSH/scan-systematics 연구, DESI DR1 joint clustering–lensing 연구, nearly-full-sky low-ell cleaning 연구가 있어 단순 재분석의 신규성은 낮다. 이 결론은 대안의 불가능성을 뜻하지 않는다. 현재 선택은 **보유한 CLASS split/noise/reobserved 제품이 구체적인 cross-instrument 검증을 바로 가능하게 한다는 입력 조건**에 근거하며, R172 CF4 fit을 재시작하지 않는다.

## 6. 도구 provenance와 검토 한계

- Exa Agent `agent_run_ef024b9fce3f4c158793b8d2d45d2baa`: completed, 60 searches, iteration_limit_reached. 초기사전 후보3개에 대한 bounded scout다. 전수 priority search가 아니다.
- Parallel Research `resp_3ed6a1bb-118f-445c-b881-433372eb82a6`: completed. Requested high, returned effort_used=medium. 34 recorded search/open actions. CLASS/QUIJOTE를 중점 검토했다.
- SciSpace: 초기 Gaia search1, CLASS/QUIJOTE search1, 주요4논문의 custom extraction1. 일부 extraction은 abstract만 확보했음을 명시했으므로, 누락된 방법 세부사항은 원문과 공식 문서로 보완했다. SciSpace 부재를 부정적 문헌 증거로 사용하지 않았다.
- 검색 서비스의 공식/1차 원문 검색 및 Parallel primary fetch로 중요한 calibration/FDEC/transfer/running 주장을 확인했다.
- 검색 서비스에서 일부 OUP/A&A/arXiv 링크가 실패했으나 Parallel fetch에서 실제 원문을 확인했다. 재시도 성공이 전체 웹의 완전성을 증명하지 않는다.
- Parallel 생성 요약의 “nominal reobserved map source noise가 확인되지 않아 signal template로 취급” 해석은 채택하지 않았다. 실제 관측지도 reobservation 정의와 선형성에 따라 source noise가 남는다고 처리한다.
- 새 관측자료 취득, 비공개 프로젝트 결과의 웹서비스 전송, 사람에게 보내는 메시지는 수행하지 않았다.

**문헌 기준 판정:** 가까운 선행 결과와의 중복은 확인됨(literature-supported). 위 후보의 decisive novelty/significance는 실제 R173의 response/noise-aware heldout 결과가 나오기 전에는 unresolved다. 반복 검색만으로 이 상태를 승격하지 않는다.


## 7. 통계방법 자체의 선행 연구와 실제 실행 후 판정

Stein (1981), *Estimation of the Mean of a Multivariate Normal Distribution*, Annals of Statistics9,1135–1151, DOI10.1214/aos/1176345632는 제곱오차 risk의 불편추정을 다룬다. [원 논문](https://www.stat.yale.edu/~hz68/619/Stein-1981.pdf). Rabinowicz & Rosset (2022), *Cross-Validation for Correlated Data*, JASA117,718–731, DOI10.1080/01621459.2020.1801451는 상관 자료의 CV 편향과 보정 추정량을 다룬다. [저자 원고](https://arxiv.org/abs/1904.02438). Stein 원문의 검색 반환 본문 발췌를 확인했으며 직접 PDF 열기는 실패했다. 두 번째 자료는 초록과 출판 메타데이터를 확인했으며, 그 논문의 target estimand가 R173과 완전히 같다고 주장하지 않는다.

R173에서 직접 유도한 tr(WN)−2tr(WHN) 보정은 이 확립된 risk-estimation 계열의 고정 affine predictor 적용이다. 따라서 식을 재유도하고 200개 전체 하늘 잡음 지도로 구현한 것만으로 새로운 일반 통계 정리를 주장할 수 없다. 차별성은 독립된 관측적 발견 또는 물리적으로 의미 있는 예측 효과를 통해 입증해야 한다.

실제 R173 후속 실행과 독립 감사까지 반영한 최종 판정은 `not_established`다. Ka/Q 추가의 조건부 예측 개선은 존재하지만, 단순한 K/353 predictor가 대부분의 성능을 설명하고, 추가 주파수의 새로운 스펙트럼 구조와 기존 관측 잡음의 평균화는 식별되지 않는다. 현재 검증은 CLASS의 다른 하늘 영역에서 계수를 학습한 공간 holdout이다. 외부 채널만으로 학습한 독립 기기 검증이라는 후보 목표는 달성하지 않았다. 앞 절의 unresolved 후보는 이 실측 평가로 승격되지 않았으며 문헌 검토 자체의 최초성 보증도 없다.
