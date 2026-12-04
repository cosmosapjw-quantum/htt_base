# R173 — CLASS–WMAP–Planck 공간 예측과 Gaia–NVSS 후보 판별

기준일: 2026-12-04, Asia/Seoul. 대상 저장소: `/home/cosmosapjw/Dropbox/bianchi/htt_base`. 기준 commit `46307e7646fd5831d56495dc144c0928432068b9`, tree `d0b61d18833b3a7b6b00b85690cc2a85b1b7dcd3`, branch `research/r162-frg-observable-closure-20261202`.

## 1. 판정과 범위

**이번 실행으로 다음 독립 논문의 결정적인 scientific novelty/significance는 성립하지 않았다(`not_established`).** 주 연구는 이미 외장하드에 있는 CLASS 40 GHz 관측과 CLASS 응답을 거친 WMAP K/Ka/Q·Planck 353 GHz 관측의 공동 예측 분석이다. 이론 R1–R10, 구현 C1–C10, 실제 200개 잡음 지도 전체의 전파, 별도 구현을 이용한 적대적 검산과 세 차례의 실질적인 CLASS 수정 작업을 수행했다. 추가로 Gaia/Quaia와 실제 NVSS 플럭스 연계의 후보 판별을 실행했다.

이 판정은 “아무 결과도 없다”거나 “보유 자료로 새로운 연구가 불가능하다”는 뜻이 아니다. 재현되는 조건부 예측 개선은 있다. 다만 그 개선을 새로운 주파수 의존 물리, 독립 기기 검증 또는 공동 물리적 유의성으로 승격시키는 식별 조건이 충족되지 않았다. 현재 산출물의 적절한 지위는 **검증 패키지 및 방법론적 부록의 근거**다. 독립 우주론·비등방성·spectral-curvature 발견 논문으로 제출하는 것은 권하지 않는다.

R171–R172의 CF4–SN 결론은 재적합하지 않았다. 사용자가 제공한 R172 manifest의20개 파일을 시작 시 재확인했다. BASS/native solver, 기존 이론 원고, R78 DAG와291-PR backlog를 건드리지 않는다. 관측자료 다운로드는0건이다. 여기서 CLASS는 편광 관측 프로젝트이며 Einstein–Boltzmann CLASS 코드를 뜻하지 않는다. CAMB/CLASS/Cobaya나 N-body 계산은 누락된 관측 응답·기기 잡음 법칙을 공급하지 않으므로 이 조건부 통계 실험에는 도입하지 않았다.

근거 상태는 다음처럼 구별한다.

| 항목 | 상태 |
|---|---|
| 사용한 FITS identity·단위·좌표·공통 support | implementation-verified |
| affine 예측의 두 risk 보정식 | derived, independently numerically checked |
| CLASS 타깃 잡음200개에 대한 실제 실행 | implementation-verified |
| 외부 관측 채널 추가의 조건부 예측 개선 | numerically checked, conditional on observed templates |
| spectral structure와 template-noise averaging의 분리 | unresolved |
| 물리적 공동 다중 기기 likelihood의 완결 | blocked by currently unqualified inputs |
| 독립 논문 수준의 결정적 novelty/significance | not_established |

## 2. 왜 이 자료 조합을 선택했는가

`SOURCE_INVENTORY.md`는 세 후보를 실제 로컬 파일 기준으로 비교한다. CLASS는 외부 관측을 동일 pointing·filter·mapmaking으로 재관측한 제품과200개 coadd 잡음 실현을 갖고 있어, 지금 바로 명시적인 공동 관측 공간의 예측 실험을 구성할 수 있었다. ACT DR6 lensing×DESI/Quaia는 지도와 카탈로그가 있지만 검사한 저장 위치에 reconstruction/input simulation pairs가 없어 물리적 cross-transfer 보정이 닫히지 않았다. Gaia×NVSS는 물리적 astrometric covariance가 없지만 선택된 소스 집단의 기술적 비교가 가능해 보조 후보로 실제 실행했다.

CLASS 자료는 `/mnt/extdrive/workdir/raw/class_dr1/`의 coadd, m1/m2, reobserved WMAP K/Ka/Q, reobserved HFI353을 사용했다. 모두 RING, NSIDE128, equatorial C, COSMO polarization convention, thermodynamic K다. Q/U를 이름으로 읽어1e6을 곱했다. 첫 열 V와 혼동하지 않았다. QQ/QU/UU는 seconds 단위 hit 정보이며 잡음 분산으로 사용하지 않았다. 외부 reobserved FITS의 FREQ=40 GHz는 처리 파이프라인 표기이고 실제 입력 주파수는 MAP_IN으로 확인했다. 각 원 파일과 잡음 archive/member의 SHA256은 `R173_RESULTS.json`에 있다.

공통 유효 지도 support는144748픽셀이고 주 분석의 s3∩d3 support는121827픽셀이다. 4개 적경 구역으로 spatial holdout을 구성했다. s7/d7, s9/d9, calibration proxy 주변3° 배제,8구역 분할도 함께 보존했다. 모든 비교는 각 설정 안에서 같은 픽셀과 같은 Q/U 손실을 사용한다.

공식 reobservation 설명은 beam 조정, CLASS pointing 투영, time-domain selection/filtering 및 mapmaking의 일치를 뒷받침한다. 그러나 이것이 외부 관측 잡음을 제거하지는 않는다. [공식 reobservation 설명](https://lambda.gsfc.nasa.gov/product/class/class_dr1_reobs_maps_info.html), [공식 noise simulations](https://lambda.gsfc.nasa.gov/product/class/class_dr1_sims_info.html), [공식 masks](https://lambda.gsfc.nasa.gov/product/class/class_dr1_masks_info.html).

QUIJOTE를 단순히 지도에 추가하지 않은 이유도 데이터에 근거한다. 보유 QUIJOTE 지도는 Galactic/COSMO, mK_CMB이며 FDEC의 data-dependent declination median 제거를 거쳤다. 동일 horn 채널 잡음 상관이 있고 공개 spectral-index 제품에는 이미 WMAP/Planck가 들어 있다. 로컬에 CLASS-reobserved QUIJOTE나 동등한 phase/map-level CLASS operator가 없다. 보유한1152×1152 V/E/B transfer matrix는 power-spectrum operator여서 Q/U 위상 응답을 복구할 수 없다. 이는 계산량을 늘려 해결되는 문제가 아니다. [CLASS transfer 설명](https://lambda.gsfc.nasa.gov/product/class/class_dr1_map_xfer_func_info.html).

## 3. 이론적으로 실제 닫은 문제

고정된 관측 외부 템플릿을 U=(rK,rKa,rQ,r353), 기준 예측을 q=rQ, CLASS 타깃을 y=s+n으로 둔다. Q/U에는 같은 계수를 적용한다. CMB 단위합 모형은 다음과 같다.

\[
f_1=rQ+\beta_K(rK-rQ)+\beta_D(r353-rQ),
\]

\[
f_2=rQ+\beta_K(rK-rQ)+\beta_{Ka}(rKa-rQ)+\beta_D(r353-rQ).
\]

정확히 일치하는 응답과 thermodynamic calibration 아래에서는 계수 합1이 공통 CMB를 보존한다. 전역 상수 혼합은 공통 선형 응답과 교환하지만 공간에 따라 달라지는 spectral multiplier는 일반적으로 교환하지 않는다. 따라서 필터 이후의 공간별 적합 계수를 물리적 beta 지도로 동일시하지 않았다. 자유 계수 모형은 비교용 shrinkage predictor이며 물리적 instrument gain 측정이 아니다.

학습/검증 구역을 합친 affine 예측을 f=q+H(y−q), L=I−H로 쓰고 W=I/m, m=평가 Stokes-pixel 수로 정규화한다. 외부 템플릿·support·모형 선택에 조건부로 E[n]=0, Cov(n)=N을 가정하면 다음 두 estimand는 다르다.

\[
R_{\rm noiseless}=\|L(s-q)\|_W^2,
\]

\[
R_{\rm pred}=\|L(s-q)\|_W^2+\operatorname{tr}(WHNH^T).
\]

첫 식은 CLASS 잡음이 없는 학습을 가정한 mismatch이고, 두 번째는 실제처럼 잡음이 있는 학습 자료로 적합한 알고리즘의 latent-sky 예측 risk다. 관측 residual loss에서 첫 식을 추정하려면 tr(WLNLᵀ)를 빼지만, 주 estimand인 두 번째에는 다음 보정을 사용해야 한다.

\[
\widehat R_{\rm pred}=\|y-f\|_W^2-
\{\operatorname{tr}(WN)-2\operatorname{tr}(WHN)\}.
\]

학습/검증 잡음 상관을 임의로0으로 놓지 않았다. 공개된 동일 전체 잡음 실현 n_j를 모든 구역에 사용해 Hn_j까지 계산했다. 은하/픽셀 수를 독립 표본 수로 취급하지 않았고 거대한 경험적 pixel covariance를 역행렬로 만들 필요도 없었다. finite bank 때문에 noise-corrected estimate가 음수가 될 수 있으며 이를0으로 잘라내지 않았다.

관측된 y에 n_j를 더한 perturbation 분포는 관측 하늘에 조건부인 민감도다. 물리적 p-value·신뢰구간이 아니다. Gaussian quadratic contrast D(y)=yᵀAy+2cᵀy+d에 대해 Var(D)=2tr(ANAN)+4(As+c)ᵀN(As+c)이고, y 중심 plug-in variance의 기대 초과분은4tr(ANAN)이다. Monte Carlo 평균 보정값의 작은 표준오차를 실측 효과의 유의성 분모로 쓰지 않았다.

이 항등식은60000개64차원 상관 잡음 draw, 직접 재적합, errors-in-variables 반례, 응답 비가환 반례와 Wolfram symbolic identities로 검산했다. 예를 들어 실제 slope2·latent variance4·external noise variance1인 synthetic 회귀는 기대값1.6으로 attenuation되며 실측 합성 결과는1.60246이다. target noise 보정만으로 이 식별 문제를 없앨 수 없다. 상세식·컨벤션·숫자는 `THEORY_CONTRACT.md`, `INDEPENDENT_THEORY_CHECKS.json`, `WOLFRAM_CHECK_RECEIPTS.json`에 있다.

통계적 항등식 자체의 최초성은 주장하지 않는다. Stein의 unbiased risk estimation과 Rabinowicz–Rosset의 correlated-data CV가 이미 관련 기반을 제공한다. [Stein1981 원문](https://www.stat.yale.edu/~hz68/619/Stein-1981.pdf), [Rabinowicz–Rosset 저자 원고](https://arxiv.org/abs/1904.02438). 두 논문과 R173의 target estimand가 모두 동일하다고 주장하는 것은 아니며 검색·원문 확인 범위는 `LITERATURE_EVIDENCE.json`에 명시했다.

## 4. 실제 CLASS 결과와 세 번의 수정

초기7모형×5support/fold설정을 실제 실행하고, 이후14모형×4filter/support설정에 동일200개 전체 noise bank를 다시 전파했다. coadd와split 적합의 기술적 민감도도 저장했다. m1/m2는 같은 외부 템플릿을 사용하므로 split residual의 cross-product가 template noise를 제거한다고 주장하지 않았다.

아래 수치는 Stokes-pixel당 microK_CMB²다. risk는 외부 관측 템플릿을 고정한 target-noise-corrected estimate다.

| Native primary predictor | 관측 MSE | latent prediction risk estimate |
|---|---:|---:|
| 고정 rQ |31.665913|11.690801|
| CMB 단위합 K/Ka/Q/353 |25.262726|5.287511|
| 영 예측 |21.580771|1.605659|
| 문헌 고정 SED K/353 |20.236381|0.261269|
| 자유2계수 K/353 |20.092833|0.117701|
| 자유4계수 K/Ka/Q/353 |20.017668|0.042436|

단위합 모형은 rQ보다 raw MSE가20.22% 작다. 그러나 native loss에서는 영 예측보다 나쁘다. 이 사실은 foreground 부재의 증거가 아니다. 고정 K/353 reference는 영 예측보다 좋다. 또한 영 예측과 자유 회귀는 CMB 단위합을 보존하지 않으므로, 결과를 설명할 때 비교 모형의 목적 차이를 남겨야 한다. 초기 결과의 정당한 의미는 해당 constraint family 안에서의 조건부 개선이다.

문헌 SED reference는 Shi et al. Table1의 rounded color/SED conversion을 그대로 사용한다. K의 계수0.2065984338,353의 계수0.0033694425이며 beta_s=−3.1, beta_d=1.53,T_d=19.6K를 가정한 foreground reference다. CMB 계수 합은 약0.209968이므로 정확한 full-sky mean model은 아니다. 별도 nominal-frequency 변환을 더 적용하지 않았다. [Shi et al. 원문/Table1](https://arxiv.org/html/2404.17567v2).

처음에는 추가 주파수의 이득과 K/353 자체의 정규화 변경을 구별할 수 없었다. 마지막 수정에서 자유2계수 K/353을 추가해 이를 분리했다.

| 평가 설정 | K/353 risk | K/Ka/Q/353 risk | 추가 Ka/Q의 risk 차이 | raw MSE 감소율 |
|---|---:|---:|---:|---:|
| Native121827픽셀 |0.117701|0.042436|−0.075265|0.374%|
| Native matched core67388픽셀 |−0.041119|−0.098570|−0.057450|0.295%|
| 동일 core, 추가3°필터 |0.136367|0.123120|−0.013247|2.841%|
| 동일 core, 추가5°필터 |0.066937|0.062697|−0.004241|2.152%|

따라서 추가 Ka/Q의 기여가 전부 K/353 재정규화 때문인 것은 아니다. 작은 조건부 예측 기여는 남는다. 하지만 주파수에 따른 새로운 spectral structure와 동일 하늘에 대한 여러 잡음 섞인 측정의 평균화를 구분하지 못한다. 추가5°의 paired observed-sky perturbation SD는0.00199948이며 이를 검출 sigma로 사용하지 않는다.

filter control은 입력 mask를 고정하고 spin2 harmonic transform 뒤 exp[−ell(ell+1)sigma²/2]를 모든 관측·템플릿·잡음 지도에 동일하게 적용한다. 이는 released response에 **추가한** nominal3°/5°필터다. 평가 core는 입력 mask에서 geodesic6.4° erosion과 적경 quadrant edge의6°좌표 간격을 적용한67388픽셀이다. 6°RA guard는6°대권 거리와 같지 않으며 실제 최소 meridian 거리는약2.5199°다. lmax256 대383 비교의 최대 관측 지도 차이는2.76e−7microK 이하지만 이는 harmonic tail 검사일 뿐 전체 pixel quadrature 수렴이나 CLASS response 역산이 아니다.

원래 calibration은 source masking·2°smooth·Nside32 처리에서 정했다. 초기 native mask `valid & ~s1 & d1`의2867픽셀은 그 **기하학적 proxy**다. s3/d3는 이 proxy와 이미 겹치지 않으며3°buffer도 독립 calibration을 만들지 않는다. CLASS의 gain이 WMAP Ka/Q로 정해진 계보는 남는다. [Eimer et al.](https://arxiv.org/html/2309.00675v2), [Shi et al. §II.1](https://arxiv.org/html/2404.17567v2).

세 수정 작업의 기록은 다음과 같다.

| 수정 | 제기된 반론 | 수행한 변화 | 판정 |
|---|---|---|---|
|1|rQ가 너무 약한 기준이며 자유 gain은 attenuation일 수 있다|zero, published SED, fixed-sum0.95/1.05 대조 추가; shrinkage 명칭·calibration proxy 수정|초기20%를 물리적 발견으로 해석할 수 없음|
|2|native pixel loss만 보고 하늘 형태를 평가했다|동일 target/template/noise의 공통 추가3°/5°필터, 동일core nativecontrol, 직접 독립 spin필터 검산|공간 출력의 조건부 효과로 범위를 한정|
|3|추가 채널 효과가 단순 K/D 자유 정규화일 수 있다|free2coefficient K/D ablation 추가, 다른13모형 값 불변 확인|Ka/Q 작은 증분은 남지만 물리 원인은 미식별|

controls는 초기 결과를 본 뒤 반론을 해결하기 위해 선택했다. preregistered discovery가 아니다. 좋은 mask·scale·방향만 선택하지 않았고 검사한 모든 설정을 보존했다.

## 5. Gaia–NVSS 보조 후보의 실제 분석

Gaia/Quaia634233개 qualified source와 NVSS1773488개 행을 실제 좌표·flux로 연결했다. reciprocal5arcsec·integrated flux≥20mJy에서11456개가 연결됐으며3arcsec10175개,10arcsec12679개의 민감도도 기록했다. 이 작업은 기존 R164의 카탈로그 기원 flag 반복이 아니다. δ≥−37° footprint에서 qualifying counterpart가 없는 집단은 **radio quiet가 아니라 no qualifying counterpart**다.

초기 source-composition 조정은 sky×z-shell×G/colour quantile×error bin이었다. full2×2 astrometric measurement precision을 사용해 E1/B1/E2/B2의16계수를 동시에 적합하고 두 집단의 paired spatial delete-one covariance를 계산했다. NSIDE2 조정 후 dipole6D quadratic form10.990, 전체16D27.247이었다. NSIDE4에서는8.880과23.353이었다. spin-z 하나의 크기가 상대적으로 커 보여도 이를 primary endpoint로 새로 선택하지 않았다. coarse-cell 조정 후에도 G 평균약0.113mag 차이가 남았으므로 novelty를 채택하지 않았다.

추가 판별에서는 PM 값을 사용하지 않는 cell-local entropy 규칙을 먼저 정했다. NSIDE2 sky×기존4redshift shell에서 radio≥10,comparison≥50을 요구하고 z,G,BP−RP,log(sqrt(e1e2))의 normalization·1차·2차 모멘트를 일치시켰다. density-ratio cap20,tolerance1e−7를 고정했다.158개 nonsparse cell이 모두 이 별도 조건을 충족했고18개 sparse cell만 제외됐다.11053radio/510786comparison,42patch가 남았고 comparison ESS는250288.49다. 최대 moment residual은2.01e−8, global mean SMD 최대1.14e−10이다.32개 optimizer termination flag는 false였지만 독립 moment acceptance 조건은 충족했으며 이를 숨기지 않았다.

이 조정 뒤 dipole6D Q는6.95214, 전체16D Q는22.96416이었다. spin-z는−3.57185±1.59229microas/yr의 spatial sensitivity였다. support도 바뀌므로 Q감소 전체를 조성 효과의 인과적 분해로 설명하지 않는다. measurement precision을 다시 곱한 colour SMD는0.16289로 남았으며, 일반적인 covariate moment balance가 모든 GLS design moment의 균형을 보장하지 않는다는 점을 표시했다.

마지막으로 동일한 support·entropy 가중치를 그대로 재구성하여 기존 GLS 벡터가 정확히 재현됨을 확인한 뒤, measurement precision 대신 scalar weight×I2를 쓰는 population WLS를 계산했다. 두 집단의 표본·가중치는 같고 추정하는 투영의 metric만 바뀐다. 이 경우 dipole6D Q는3.28563, 전체16D Q는24.04603이며 spin-z는−1.07777±4.31149microas/yr였다. 이것도 더 강한 후보를 만들지 않았다. heteroscedastic measurement noise가 사라진 것이 아니고 projection estimand와 효율이 달라진 것이므로 GLS와의 차이를 특정 공변량의 인과적 효과로 동일시하지 않았다. 이 두 보조 수정 뒤 추가 matching·방향 선택·모의실험 증설 없이 종료했다.

각 entropy objective는 해당 patch×shell 안에서만 정의된다. jackknife가 NSIDE2 patch전체를 삭제하므로 남은 cell의 target·standardization·objective는 바뀌지 않는다. 따라서 그 cell의 가중치는 각 replicate에서 다시 최적화한 것과 동일하며 이후 normal equations는 실제로 재적합했다. 이는 일반적인 estimated-weight bootstrap에서 가중치를 고정해도 된다는 주장이 아니다.

이 보조 분석은 선택된 관측 소스의 기술적 집단 비교다. 외부 AGIS/scan/AGN-centroid 공동 법칙, selection의 인과적 식별, 우주론적 null을 공급하지 않는다. finite spatial jackknife의 Q를 chi-square 유의확률로 변환하지 않았고, 표본이 크다는 이유로 체계오차가 없어졌다고 주장하지 않았다.

## 6. 문헌 조사와 차별성

Exa bounded scout60검색, Parallel34개 검색/열기 동작, SciSpace2검색과4논문 extraction을 시행했고 중요한 주장은 원 논문·공식 release로 확인했다. 기준일은2026-12-04다. Parallel은 high를 요청했으나 반환된 effort가medium이었고 Exa는 iteration limit에서 완료했다. 완전한 전수검색이라고 표현하지 않는다. 비공개 프로젝트의 결과 숫자를 외부 문헌 서비스로 보내지 않았다.

| 가까운 문헌 | 이미 수행된 일 | 이번 연구의 함의 |
|---|---|---|
|Li2023;Eimer2024|CLASS mapmaking/reobservation, synchrotron SED·beta·power spectra, WMAP calibration|새 cross-correlation이나 beta map만으로 차별화 안 됨|
|Shi2024|CLASS+WMAP Q harmonic combination과 K-band 기반 spatial beta 분석|단순 sensitivity improvement·multiband combination은 선행 결과|
|de la Hoz2023/QUIJOTE VIII|QUIJOTE+WMAP+Planck joint spectral modeling|curvature parameter 추가 자체는 novelty가 아님|
|Adak2026/QUIJOTE XIX|21region moment/cPILC 처리|moment 기반 분리 자체는 선행 방법|
|Vansyngel2026/QUIJOTE XII,2026-10-24|다중 주파수 EE/BB, dust correlation 및 running 검토|running이나 dustcross를 재적합하는 것만으로 부족|

원문: [Li](https://arxiv.org/abs/2305.01045), [Eimer](https://arxiv.org/html/2309.00675v2), [Shi](https://arxiv.org/html/2404.17567v2), [de la Hoz](https://arxiv.org/abs/2301.05117), [Adak](https://www.aanda.org/articles/aa/full_html/2026/03/aa57772-25/aa57772-25.html), [Vansyngel](https://academic.oup.com/mnras/article/553/3/stag2031/8997908). 세부 source/조회 성공·실패/사후 해석은 `LITERATURE_REVIEW.md`와 `LITERATURE_EVIDENCE.json`에 보존했다.

가능한 차별화 방향은 “외부 관측에서 정한 물리 모형이 CLASS 관측 공간의 편광 형태를 독립적으로 예측한다”는 강한 결과였다. 이번 계수는 CLASS의 다른 구역에서 학습했다. 따라서 **공간 holdout을 독립 기기 검증 또는 외부 채널만으로 학습한 예측으로 부르지 않는다.** 이 강한 차별화 목표는 달성되지 않았다.

## 7. 독립 감사와 실제 완료 상태

독립 검토자는 생산 fitting/helper 모듈을 가져오지 않고 raw FITS→직접QR→heldout residual vector로 계산했다. followup은 production의 map2alm_spin/alm2map_spin과 다른 polarized T/Q/U API를 사용했다. 실제3개 검산 실행의 exit0을 확인했다.

| 검산 | 범위 | 최대 MSE 차이 |
|---|---|---:|
|native|7모형×4fold,noise000–002|5.68e−14|
|추가5°|13모형×4fold,noise000–002|1.23e−14|
|최종K/D추가|4fold,noise000–002|7.69e−15|

이는 명시한 설정·잡음 subset의 별도 검산이다. 독립 reviewer가200개 전체 bank를 다시 실행했다는 뜻이 아니다. 주 생산 run은200개 전체를 처리했다. 검토한 범위에서 재현되는 구현 오류는 없었다. 수학/수치 검증은 관측 모형의 물리적 진실이나 외부 잡음 법칙을 증명하지 않는다. `audit/INDEPENDENT_REVIEW.md`, `audit/FOLLOWUP_REVIEW.md`, 원 script·raw receipts·JSON을 함께 보존했다.

| 단계 | 구체적 수행·산출 |
|---|---|
|R1|R172동결 범위와 다음 관측 예측 질문 정의|
|R2|CLASS/Gaia/ACT3후보의 실제 입력·문헌 비교|
|R3|response·units·noise·calibration 계보와 조건부 estimand 고정|
|R4|CMB단위합/자유계수/문헌 reference의 경쟁 설명 구성|
|R5|두 risk estimand와 전체 train/test 상관 보정 유도|
|R6|Wolfram 항등식·독립 직접 재적합|
|R7|60000synthetic draws,EIV·비가환 반례 검산|
|R8|QUIJOTE/ACT/external noise 식별 한계 판정|
|R9|자료 입력·출력·failure·acceptance contract 작성|
|R10|이론 구현 인계 및 물리적 주장 상한 확정|
|C1|HEAD/tree/15dirty파일·보호자산 snapshot|
|C2|FITS/header/masks/archive/member identity 검증|
|C3|직접 벡터·least-squares reference와 edge-case 테스트|
|C4|scaledSVD·sufficient-statistics affine fitting 구현|
|C5|200개 완전 잡음 지도 실제 streaming 전파|
|C6|12개 핵심 unit test 및 독립 rawQR 검산|
|C7|mask/fold/split/normalization/filter/KD-ablation 실행|
|C8|single-thread·CPU≤8·streaming 메모리 및 exit/resource 기록|
|C9|독립 적대적 감사와 반론별 실제 수정, 메타인지적 claim 점검|
|C10|최종 보고서·근거 manifest·인계문·보호파일 검증 및 scoped repo checkpoint|

## 8. 닫힌 문제, 남은 blocker, 다음 작업의 우선순위

**이번에 닫은 것:** 적법한 common-response CLASS/WMAP/Planck 데이터 결합; target-only correlated noise 전파; noisy-training risk와 noiseless closure 혼동; 약한 rQ 기준선; 자유 gain의 물리적 오독; calibration proxy의 과장; 스무딩 support 차이; K/D 정규화와 추가 Ka/Q 기여의 분리; Gaia 연속1·2차 source moment 불균형. 닫힌 범위는 각각 코드·실행·감사 근거가 있다.

**남은 것:** reobserved WMAP/Planck의 실제 외부 잡음 및 cross-instrument/calibration 법칙, CLASS–QUIJOTE map-level response 연결, 선택·scan·AGN-centroid를 포함한 Gaia physical joint law, source-only/instrument-heldout 검증, 관측적 효과의 기존 연구 대비 결정적 과학적 의미. 임의 covariance, 독립성 선언, 추가 MC반복, CAMB/N-body 출력으로 이를 대체하지 않는다.

최종 권고는 R173을 조건부 검증 패키지로 동결하고, 동일 CLASS mask/모형·CF4 데이터에 대한 추가 유의성 탐색을 끝내는 것이다. 즉시 출판 산출물이 목적이면 이미 성립한 R170 radio 논문 또는 R171–R172 검증 부록의 문장·표·저널 형식을 마무리하는 것이 우선이다. 서로 다른 CF4·CMBforeground·Gaia 통계량을 물리적 공통 likelihood 없이 더해 하나의 새 검출로 만들지 않는다.

새 독립 논문을 계속 찾으려면 하나의 명시적 후속 질문과 그 질문을 식별하는 기존 로컬 입력을 먼저 선택해야 한다. 현재 감사를 끝없이 반복하는 것이 그 선택을 대신하지 않는다. `LOCAL_CODING_AGENT_PROMPT.md`는 재실행해야 할 것과 재실행하면 안 되는 것을 나누고, 변경된 실제 로컬 입력이 없으면 검증 부록/기존 원고 완성으로 수렴하도록 한다. 이 결론은 원자료의 변경이나 새로운 식별 가능한 후속 질문이 생기면 새 패키지에서 재검토할 수 있다.
