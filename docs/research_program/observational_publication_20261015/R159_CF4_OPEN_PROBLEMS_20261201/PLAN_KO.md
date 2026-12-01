# R159 계획. CF4 특이속도 분석(R157, R158) 미해결 문제 원인 분리 및 독립 감사

기준 `ee194df4e84e27a8fd6327dcc386cd3fb2fd93e2` (`research/r155-cloud-convergent-closure-20261201`).
로컬 자료만 사용하고 내려받기·BASS 실행을 하지 않는다. 기존 기록(R54–R158), 정식 DAG·상태, `legacy/`, `project/` 및 기존 코드를 고치지 않고, 결함은 `파일:줄`, 재현 명령, 수치 영향으로만 보고한다. 코어 최대 8개(`taskset -c 0-7`), 스레드 4 이하로 제한한다.

## 0. 기준값 재현 게이트 (본 계산 전 필수 통과)

1. **옛 VizieR 입력 R98 재현:** `cf4_release.use()` 밖에서 35,970군에 `scripts.r98.cf4_p1.tomography`를 적용해 `R98_FOURTH_RESEARCH_CYCLE_20261123/CF4_P1_RESULTS.json`과 비교한다. `selected_log_coefficients_4x9` 및 `selected_log_covariance_36x36`의 최대 절대 차이 `< 1e-12`.
2. **EDD 입력 R158 재현:** `with cf4_release.use():` 안에서 35,932군과 `2MPP_redshift`(정의 21,185군), `R158/FIELD/CORAS_H02_EDD.json`으로 `STF 20 chi^2 = 35.8` (`35.84`), `dipole 12 chi^2 = 20.6` (`20.57`), 지도 배율 `s = 1.35 +- 0.12` (`1.346 +- 0.123`) 및 지표별 6행 요약을 재현한다.
- 둘 중 하나라도 재현되지 않으면 즉시 중단하고 보고한다.

## 1. 로컬 자료 부재로 NOT_RUN인 항목

- 2M++ 실공간 3차원 격자, Manticore-Local 3차원 속도 격자, CF4++ZOA 격자, DESI DR1 PV 카탈로그: 로컬에 없음 (`NOT_RUN`).

## 2. 문제별 가설, 예측, 판정 통계량 및 기각 기준

### P1. 지도 배율 불일치 (CF4 `1.35`, CF4 SN `1.29`, Pantheon+ `0.53–0.81`, Manticore `0.72`)
- **H1a (CF4 SN vs Pantheon+ 표본·적색편이·관측량·추정량 차이):** `m_b_corr`(BBC 보정 및 중복 `CID` 행), 개별 숙주 `zCMB` vs 군 `Vcmb`, $1/z^2$ 가중과 4구간 계단 상수 vs 32모드 조화 적합, `STAT+SYS` 공분산, 자유 $\mathbf{V}_{\rm ext}$ 유무가 `1.29`와 `0.53–0.81` 차이를 만든다.
  - *예측:* 공통 초신성에서 동일 추정량+자유 $\mathbf{V}_{\rm ext}$로 거리(`DM_CF4`↔`m_b_corr`)와 적색편이(`z_group`↔`zCMB`)를 맞바꾸면 $\Delta s$의 $70\%$ 이상이 분리되고, 통일 추정량에서 차이가 $1\sigma$ 안으로 줄어든다.
  - *기각:* 동일 초신성·동일 적색편이·동일 추정량에서도 `CF4 DMsnIa`와 `Pantheon+ m_b_corr`의 $s$ 차이가 $>2\sigma$로 남음.
- **H1b (CF4 $s > 1$의 원인: 비균질 Malmquist·오차결합 vs 추정량·선택 편향):** 시선방향 밀도 요동과 거리 오차 $\sigma_\mu$의 결합(비균질 Malmquist 편향) 또는 지도 $\beta^*$/평활화 불일치가 $\sigma_\mu$에 비례해 $\hat{s} > 1$을 만들고, 순수 window 추정량·선택 편향은 $|\mathbb{E}[\hat{s}] - 1| \ll 0.35$다.
  - *판정 통계량:* SDSS mock 2,048개의 참속도 대비 관측 기울기 $\hat{s}_{\rm mock}$, 21,185군 배치에서 $\sigma_\mu$, $R_{\rm smooth}$, $\beta^*$ 합성 주입의 기대값 $\mathbb{E}[\hat{s}]$.
  - *기각:* $|\hat{s}_{\rm mock} - 1| < 0.08$이면 순수 추정량 편향 가설 기각. $\sigma_\mu \approx 0.4\text{ mag}$ 합성 주입에서 $\Delta s < 0.10$이면 비균질 Malmquist 주도 가설 기각.
- **H1c (Manticore `0.72`의 원인: 회귀 희석과 속도장 오차):** 잡음이 큰 선형 지도 $u_{\rm map}$에 군집 사후 평균 $v_{\rm Mant}$를 회귀할 때($r \approx 0.68\text{--}0.74$, 두 장의 분산 비슷) errors-in-variables 감쇠로 $s_{\rm OLS} \approx r (\sigma_{\rm Mant}/\sigma_{\rm map}) \approx 0.7$이 나오며, 3D $\mathbf{V}_{\rm ext}$ 대신 상수 절편을 쓴 영향이 겹친다.
  - *기각:* 대칭(Deming) 기울기나 역회귀에서도 진폭 비 $\sigma_{\rm Mant}/\sigma_{\rm map} < 0.8$이 $>2\sigma$로 유지됨.

### P2. TF만의 dipole `38.0` (dof 12)
- **H2a (`riz` 광학 vs `W1` 적외선 영점 dipole):** `kcf4btfdistances`의 북반구 `DM_riz`와 전천 `DM_W1` 결합 또는 적위 의존 교정 차가 적색편이 무관($\Delta y = \text{const}$) 영점 dipole을 만든다.
  - *통계량/기각:* 중복 은하의 `DM_W1 - DM_riz` 공간 기울기, 순수 `W1`/순수 `riz` 표본의 dipole $\chi^2$, 상수 영점($z^0$) vs 흐름($1/z$) 적합의 $\Delta\chi^2$. `W1`·`riz`가 같은 $1/z$ dipole을 보이고 밴드 차 보정으로 $\Delta\chi^2 < 3$이면 기각.
- **H2b (소광·HI 선폭·경사각·부분표본 CORAS 공분산 왜곡):** 저은위 소광, `lgWmxi`/`inc`/`F21` 계통오차, 또는 TF 표본 대신 전천 `vc`를 쓴 공분산 오차가 `38.0`을 키운다.
  - *기각:* `|b|>20°`, 품질 절단 및 TF 투영 `vc_TF` 적용 후에도 dipole $\chi^2 > 26.2$ (99%, dof 12) 유지.
- **H2c (2M++가 놓친 실제 흐름 잔차):** $1/z$ 척도로 변하고, 같은 하늘·같은 군 중복에서 비TF(`FP`, `SN`) 지표가 같은 방향·크기의 잔차 dipole을 보인다.
  - *기각:* 같은 하늘의 비TF 지표와 $>2\sigma$ 불일치하거나 $1/z$ 모형이 상수 $\Delta\mu$보다 열등함.

### P3. `|b| > 30°`에서 STF 증가 (`35.8 → 44.4`)
- **H3a (비매칭 `vc`와 하늘 절단에 따른 조건수 악화·혼합 분산):** `|b|<30°` 제거로 하늘 절반이 빠져 $\text{cond}(X^T W X)$와 절단된 흐름 분산 $\text{Var}(A_{|b|>30} v)$가 커지지만, R158은 전천 `vc`를 그대로 써서 분모를 과소추정했다.
  - *기각:* 절단 맞춤 `vc_{|b|>30}`을 써도 $\chi^2_{\rm STF} > 37.6$이고 동일 절단 합성 흐름의 `p < 0.01`.
- **H3b (고은위 지표 구성·남북 영점 대비 증폭):** `|b|>30°`에서 북반구 SDSS FP 대 남반구 6dF/TF 비중 대비가 커져 지표 간 영점 차가 STF $m=0$ 축대칭 성분을 키운다.
  - *기각:* 단일 지표 내부와 영점 주변화($0.05\text{ mag}$) 후에도 $\Delta\chi^2 > 8$ 상승이 유지됨.

### P4. 공분산 결함과 SDSS mock `1.24x` 잡음 초과
- **H4a (올바른 공분산 구성이 주 통계량 `35.8`과 `92.2`를 유의하게 이동시킴):** `none` 행의 무조건부 $S_{\rm PV}$ 분리, 21,185군 맞춤 CORAS `vc_sub`, $\sigma_{\rm nl}$ 이중계산(`150` vs `250`) 제거, `C_cal + C_sel` 및 지도 매개변수·교차항 반영 시 `35.8`이 $> 5$ 이동한다.
  - *기각:* 보정 공분산에서도 $\chi^2_{\rm STF}(20)$이 `35.8 +- 1.5` 안에 머무름.
- **H4b (`1.24x` 초과 = 은하군(halo) 상관 + mock별 전역 FP 적합 변동):** 은하를 부모 halo(`z_obs_cen`, halo 속도) 단위로 묶어 halo당 1회 `250 km/s` 분산을 부여하고 mock별 전역 FP 매개변수 요동을 제거하면 초과 `0.24`의 $50\%$ 이상이 사라진다.
  - *기각:* 고립 중심은하(`cen_flag==1`, richness=1)에서 전역 FP 적합 변동을 빼도 분산 비 $\ge 1.20$.
- **H4c (`1.24x` 초과 = 개별 은하 FP 오차·선택·skewness 과소평가):** 고립 중심은하·고정 FP에서도 $\text{Var}(\text{logdist} - \text{logdist}_{\rm true}) / \text{logdist\_err}^2 \ge 1.18$.
  - *기각:* 중심은하 점별 잡음 분산 비가 $1.00 \pm 0.05$ 이내.

### P5. CF4++ cube 불일치 (`s = 0.16 +- 0.04`)
- **H5a (좌표축 순서·단위·격자 중심 규약 오류):** `CF4_new_128-z008_velocity.fits`의 FITS C-순서 `(SGZ, SGY, SGX)` 전치 오류나 격자 중심 오프셋이 상관을 망가뜨린다.
  - *기각:* `cf4pp`는 `v_mean . r_hat == vr_mean`이 성립하고, 축 규약을 교정해도 바깥 window cosine이 음수로 남음.
- **H5b (실공간 격자 vs 적색편이 공간 평가 + Wiener 감쇠 + 외곽 북반구 편중 표류):** HMC 실공간 격자의 불확실도 영역 Wiener 억제(`vr_std ~ 160 km/s`)와 외곽 북반구 SDSS 편중으로 생기는 $+372\text{ km/s}$ 방사상 유출·반전 dipole이 `s = 0.16`과 바깥 음의 상관을 만든다.
  - *기각:* 실공간 위치+Wiener 역보정을 적용한 안쪽 window(`z = 0.025, 0.04`)에서도 양의 상관·기울기 회복 실패.

### P6. VizieR 오류 기전 (로컬 파일만 사용)
- **H6a (`-0.23 z` 적색편이 오차 = 공변거리 $H_0 d_C(z)$를 $cz$로 오인한 변환):** Tempel+ 2017 우주론($\Omega_m \approx 0.308$)에서 $c\int_0^z dz'/E(z') / (cz) - 1 = -\frac{3}{4}\Omega_m z \approx -0.231 z$이므로 `V_VizieR`이 정수 반올림 오차($\sim 1\text{--}2\text{ km/s}$) 내로 일치한다 (대안 **H6b:** 광학/상대론 속도식 $-0.50 z$ 또는 $V/f(z)$ $-0.80 z$).
  - *기각:* 영향받은 군에서 $c\int_0^z dz'/E(z')$와의 잔차 RMS가 `> 10 km/s`.
- **H6c (영향 군 규칙 및 SDSS 부호 반전 단계):** `T17 > 0` 또는 특정 군 카탈로그 합병 규칙이 `Vcmb` 교체를 유발하고, VizieR `table2.DMfp`가 `zcmb` 기준 $+5\,\text{logdist\_corr}$ 단계에서 생성되어 `table3·table4`로 일관 전파된 반면 EDD는 `zcmb_group`과 $-5\,\text{logdist\_corr}$로 재생성했다.
  - *기각:* VizieR `table3/table4`가 `table2` 가중평균과 불일치하거나 `table2.DMfp`와 `SDSS_PV_public.dat`의 잔차 흩어짐이 일치하지 않음.

### P7. R54–R94 및 원고(`docs/manuscript/`) 영향 목록
- CF4 관련 수치·문장·표가 읽은 원천(`selected_source_observables.npz`, `H03_SOURCE_TOMOGRAPHY.json`, `table2–4`)을 추적하여 `값이 바뀜 / 부호만 / 무관 / 판단 불가`로 분류한다. 수정은 하지 않는다.

### 독립 감사 (4절 7개 항목)
- Jacobian `(1+fV/c)/fV` vs `(1+cz/c)/cz` vs `-MAG*j64` vs `frame_cf4_joint.bulk_rows`, `pvhub` 좌표, EDD 3표 정합·228 무오차군·`Vhel` 62군 오염(`frame_cf4_joint` 유입 여부), `r100` 열2(`TFR`) 버그의 R158 재실행 여부 및 `method_fractions` 대 `magnitude_weights`, Pantheon+ 구성, mock `shift`·`mahalanobis(-x) == mahalanobis(+x)` 대칭성, 부분표본 `vc` 재사용·영점 기준(`other`) 특이성, R157 부호 판정 순환성(10개 경로 분류)을 반례로 검증한다.
