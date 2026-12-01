# R159 CF4 특이속도 열린 문제 및 독립 감사 보고서

- 저장소·기준: `/home/cosmosapjw/Dropbox/bianchi/htt_base`, 브랜치 `research/r155-cloud-convergent-closure-20261201`, 기준 커밋 `ee194df4e84e27a8fd6327dcc386cd3fb2fd93e2`
- 범위: P1–P7 원인 분리, R157·R158 독립 코드/수식 감사, R54–R94 및 원고 영향 목록
- 비고: 비등방 팽창, Bianchi 기하, 이상 현상에 관한 주장을 하지 않는다. 합성 주입 수치는 모형 조건부 기대값이며, SDSS mock은 CF4 전체의 귀무분포로 사용하지 않는다.

## 0. 요약 표 (P1–P7)

| 문제 | 판정 | 핵심 수치 | 근거 파일 |
|---|---|---|---|
| **P1. 지도 배율 불일치** | 부분 | CF4 전체 `obj_4bin` `s = 0.789 ± 0.044` ↔ `win` `1.346 ± 0.123`; 공통 SN(332) `win` `1.093 ± 0.385` (`2MPP`), `1.323 ± 0.368` (`2MRS`); 숙주→군 `z` `+0.217`; Manticore `+V_ext` `0.722 → 0.937 ± 0.032` | [P1_MAP_SCALE.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P1_MAP_SCALE.json) |
| **P2. TF 단독 dipole 38.0** | 원인 확인 | matched `vc_sub` `34.36`; 정적 ZP dipole(`0.083 mag`, `l=101°, b=+31°`) 적합 시 `34.36 → 13.86` (흐름 적합 `24.72`); `TF_riz_only` `8.08 (s=1.011)` vs `TF_Dec<0` `25.52 (s=1.513)`; 비TF `FP+SN` 반대 dipole `66.95` | [P2_TF_DIPOLE.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P2_TF_DIPOLE.json) |
| **P3. \|b\| > 30° STF 증가** | 원인 확인 | matched `vc_cut` `43.35` (`b>+30` NGC `43.14` vs `b<-30` SGC `9.98`); `cond = 100.8`, dipole-STF max corr `0.561`; 단일 지표는 모두 정체/감소; `0.05 mag` survey ZP 오차 추가 시 `43.35 → 34.05` | [P3_SKY_CUT_STF.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P3_SKY_CUT_STF.json) |
| **P4. 공분산 및 1.24배 초과** | 부분 | `2MPP` STF20 `35.84 → 27.73` (교차항 경계 `27.61–27.87`, `N150+vc_sub(g)+C_hk+C_cal+C_sel+C_map+groupedFP+vgrad`); mock 점별 분산 `0.997`, 은하군 병합 후 `1.241 → 1.175` | [P4_COVARIANCE.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P4_COVARIANCE.json) |
| **P5. CF4++ cube 불일치** | 원인 확인 | 좌표·축 `centre_63.5` 일치(`RMS = 2.83e-13 km/s`); `150–200 Mpc/h` `Dec<0` `vr_mean = -982.0`, `vr_std = 505.4 km/s`; `emu<0.25` 기울기 `cz` `0.301` vs `DM` `0.503` | [P5_CF4PP_CUBE.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P5_CF4PP_CUBE.json) |
| **P6. VizieR 오류 기전** | 원인 확인 | `table3/table4 Vcmb ≈ round(c·d_C(z))` (`Ω_m ≈ 0.305` 단독군 35.3% `≤1 km/s`, `72.4%` `Ω_m=0.30` `≤5 km/s`), `99.975%`가 `kcf4fpgroup Nest=0`; `table2.fp`가 이미 `+5 logdist_corr` 부호 | [P6_VIZIER_MECHANISM.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P6_VIZIER_MECHANISM.json) |
| **P7. R54–R94·원고 영향** | 원인 확인 | R54–R94: `31`개 `값이 바뀜`, `8`개 `판단 불가`; 원고 `docs/manuscript/*.tex`: `12`개 `무관` (주 입력 WFH2009), `main.tex` `판단 불가` | [P7_IMPACT_INVENTORY.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P7_IMPACT_INVENTORY.json) |

---

## 1. 기준 재현 검증

- **사실:**
  - 옛 VizieR 입력(`selected_source_observables.npz`, `n = 35,970`)에서 `R98 cf4_p1` 4×9 창 계수 최대 절대차 `1.0018e-16` (`< 1e-12`), 36×36 공분산 최대 차이 `0.0` 재현.
  - 정식 EDD 입력(`edd_20261201`, `n_selected = 35,932`, 지도 정의 `n = 21,185`)에서 `all`: `STF(20) = 35.8377`, `dipole(12) = 20.5722`, `s = 1.3457 ± 0.1225`, 및 `SDSS FP (32.17 / 19.83 / 1.106)`, `6dF FP (12.46 / 1.89 / 1.286)`, `TF (31.00 / 38.00 / 1.477)`, `SN (19.11 / 8.58 / 1.285)`, `non_SDSS (24.19 / 19.18 / 1.406)` 정확 재현. ([BASELINE_REPRO.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/BASELINE_REPRO.json))

---

## 2. 문제별 분석 (P1–P7)

### P1. 지도 배율 불일치 (CF4 `1.35` / CF4 SN `1.29` / Pantheon+ `0.53–0.81` / Manticore `0.72`)
- **사실:**
  1. **추정량 통일:** 동일한 CF4 21,185군에 Pantheon+식 4구간 객체 GLS(`obj_4bin`)를 적용하면 `all` `s = 0.789 ± 0.044` (`2MRS` `0.903 ± 0.048`), `SN` `0.749 ± 0.105` (`0.907`), `TF` `0.767 ± 0.059` (`0.845`), `6dF` `0.810 ± 0.157` (`0.941`), `SDSS_FP` `0.411 ± 0.129` (`0.451`)로 내려가며 `z < 0.0663` 제한과 차이가 없다 (`0.789` 동일). 반대로 공통 초신성 `332`개(`Pantheon+` `m_b_corr`, `zCMB`)에 CF4 32모드 창 조화 GLS를 적용하면 `s = 1.093 ± 0.385` (`2MPP`), `1.323 ± 0.368` (`2MRS`)이다.
  2. **공통 SN 332개 2×2 교환 (`obj_4bin`, `2MPP`):**
     - `Pan dist + Pan z` (`STAT+SYS`): `0.450 ± 0.167` (`STATONLY`: `0.387 ± 0.144`, `CF4 가중`: `0.465 ± 0.152`).
     - `CF4 dist + Pan z`: `0.428 ± 0.167` (`CF4 가중`: `0.407 ± 0.152`) → 거리 치환 효과 `-0.022`.
     - `Pan dist + CF4 군 z`: `0.667 ± 0.175` (`CF4 가중`: `0.661 ± 0.161`; `2MRS`: `0.835 → 0.998`) → 은하 vs 은하군 적색편이 치환 효과 **`+0.217`** (`2MRS` `+0.163`).
  3. **전체 Pantheon+ 중복 제거 454 SNe:** `zCMB_orig` `0.542 ± 0.134` (`2MRS` `0.831 ± 0.140`) → `z_CF4_grp` `0.674 ± 0.139` (`2MRS` `0.931 ± 0.142`) → `z_2MPP_grp` `0.631 ± 0.138` (`2MRS` `0.887 ± 0.142`). 부유은하단 제외(`n = 435`, 사후) 시 `0.626 ± 0.141`. `0.01–0.03` 구간은 `0.407 ± 0.154` (`n=268`), `0.03–0.05` 구간은 `1.186 ± 0.272` (`n=150`). 자유 `V_ext` 추가 시 `0.542 → 0.250` (`V_ext,SGX = -248 km/s`), `2MRS`는 `0.831 → 0.571`.
  4. **Manticore 군집 (`n = 362`):** `2MPP` 정방향 `s(v|u) = 0.722` (`corr = 0.778`), 역방향 `1/s(u|v) = 1.193`, 기하평균 `0.928`, 잡음 보정 표준편차 비 `sd_v_debiased / sd_u = 0.793`, 자유 3차원 `V_ext` 추가 시 **`s = 0.937 ± 0.032`** (`V_ext,SG = [157, -11, 41] km/s`; `2MRS` `0.668 → 0.886 ± 0.031`).
  5. **합성 주입 기대값 & mock 편향:** SDSS 2,048 mock의 `obs on true` 창 GLS 평균 기울기 `1.016 ± 0.163`, 앙상블 교차분산비 `1.119` (`1.056–1.150`). CF4 시선상 평활화 불일치(`R = 8, 12 Mpc/h`) 기대값 `s = 1.087, 1.126`. 거리조건부 균질 Malmquist의 순수 속도항 기대값은 `0.689–0.948`, `2MPP` 비균질 Malmquist 순수 속도항 기대값은 `0.746–0.944`이나, 비균질 밀도 바이어스 전체항 포함 시 `1.027–1.129` (`CF4_actual_emu`는 하늘별 `emu` 이방성 때문에 `u=0` 기준값 자체가 `1.359`로 편향, 속도항만 분리 시 `0.845`). 적색편이조건부(Kaiser) Malmquist(`150 km/s`) 기대값 `1.068` (`속도항 1.101`). 방사 선택 기울기 `α_sel = -0.20, +0.20, +0.43 mag` 시 기대값 `1.185, 0.815, 0.603`.
- **해석:**
  - CF4(`1.35`)와 Pantheon+(`0.53–0.81`) 괴리의 주원인은 **추정량 차이**다. `obj_4bin`은 `1/z^2` 및 `σ_μ^-2` 가중으로 저적색편이(`0.01–0.03`) 손가락효과·적색편이공간 지도 오차에 민감해 `s`가 `~0.4–0.8`로 감쇠되며, Pantheon+ 숙주 적색편이를 은하군 적색편이로 바꾸면 약 `+0.16–0.22` 회복된다. 반면 32모드 창 조화 투영은 고다중극 소규모 오차를 거르며, 지도 평활화·비균질 Malmquist·추정량 편향(`~1.12`)으로 `s_win`이 `> 1` 쪽으로 이동한다. Manticore `0.72`는 `V_ext` 누락과 오차변수 감쇠 때문이다.
- **미해결 / NOT_RUN:**
  - `2M++` 실공간 격자 부재(`NOT_RUN`): 적색편이공간 보간 잔여 감쇠와 물리적 `β` 과소평가의 정밀 분리가 불가능하다.
  - `Manticore` 3차원 격자 부재(`NOT_RUN`): 군집 위치 이외 공간 보간·다중유체 비선형 편향 분리 불가.
  - `DESI DR1 PV` 부재(`NOT_RUN`): `R157`의 DESI EDR (`n = 337`, Coma 제거 사후 표본 `0.72 ± 0.66`) 통계력은 불충분하다.

### P2. TF 단독 dipole `38.0` (dof 12)
- **사실:**
  - 일치 CORAS `vc_sub` 적용 시 `TF_all (n = 8,431)` `2MPP` `dipole_12`: `38.00 → 34.36` (창별: `12.09, 21.82, 9.42, 1.79`).
  - 동일 잔차에 정적 영점 dipole(`-MAG · n`) 적합 시 `34.36 → 13.86 (dof 9, Δχ² = 20.50)`, 진폭 `0.0825 mag`, 방향 `(l = 100.8°, b = +30.5°)`; 반면 잔차 벌크흐름(`~ q_WF · n`) 적합은 `34.36 → 24.72 (dof 9, Δχ² = 9.64)`. Literature W1 영점 dipole 축 투영값은 Boubel+(2025) `0.0659 mag`, Stiskalek+(2026) `0.0701 mag`.
  - 광학 `TF_riz_only (n = 3,786)`은 `dipole_12 = 8.08 (s = 1.011)`, `TF_riz_band (4,893)`은 `13.52 (s = 0.951)`로 이상이 없다. 반면 `TF_W1_band (2,930)`은 `20.02 (s = 1.101)`, `TF_W1_only (1,823)`은 `14.52 (s = 1.427)`이다.
  - 적위 분할 시 `TF_Dec > 0 (5,962)`는 `15.57 (s = 1.061)`이나 `TF_Dec < 0 (2,469)`는 `25.52 (s = 1.513)`. 은하면 절단 `|b| > 20°`는 `37.91` (`>34.36`)로 줄지 않는다. HI 선폭 정밀도 컷 `elgWi <= 0.025 (4,164)`는 `34.36 → 24.42`.
  - 동일 은하군 내 중첩 비교: `DM_TFR - DM_FP (n = 651)`의 dipole은 `0.0737 mag` (`χ² = 8.04`, dof 3, `(l=299°, b=+28°)`); `DM_TFR - DM_SNIa (n = 214)`는 `χ² = 2.39`.
  - 비TF 지표만으로 묶은 `FP_SN_all (n = 13,513)` 역시 `dipole_12 = 66.95`이며, 정적 ZP dipole(`0.0957 mag`, `l=112°, b=-9°`) 적합 시 `11.50`으로 떨어진다 (`FP_SN_Dec > 0`: `48.48` vs `Dec < 0`: `13.54`).
- **해석:**
  - `TF` 단독 dipole `38.0`은 은하면 소광이 아니라 주로 **남반구(`Dec < 0`)·WISE `W1` 대역의 약 `~0.08 mag` 규모 방향성 영점/교정 경향과 저품질 HI 선폭(`elgWi > 0.025`)**에서 나온다. 전체 표본의 dipole(`20.6`)이 작았던 이유는 `TF`의 남반구 계통 dipole과 `FP+SN`(`66.95`, 북반구 주도)의 반대 방향 계통 dipole이 부분 상쇄되었기 때문이다.
- **미해결:**
  - `TF_W1_band`에서 벌크흐름(`χ²=5.40`)과 영점 dipole(`χ²=6.16`)의 적합도는 거의 동등해, 순수 WISE W1 광도 영점 오차인지 남반구 `Dec < 0` HI/Parkes·영점 결합 오차인지는 독립 남반구 SNe/DESI 표본 없이는 `구분 불가`.

### P3. `|b| > 30°`에서 증가하는 STF (`35.8 → 44.4`)
- **사실:**
  - 일치 CORAS `vc_cut` 적용 시 `|b| > 0` (`36.08`) → `|b| > 10` (`34.99`) → `|b| > 20` (`35.95`) → `|b| > 30` (`43.35`, `2MRS` `41.88`) → `|b| > 35` (`34.22`).
  - `|b| > 30°` (`n = 16,383`, 사후 컷 비교 포함)의 창 조건수 최대값은 `100.8` (`|b| > 0` `67.3`), 최대 dipole-STF 상관은 `0.561` (`|b| > 0` `0.576`보다 작음). 동일 컷 합성 대칭 잡음(256회) 기대분포는 중앙값 `18.9`, 95% `31.2`, 최대 `39.0` (`p_look-elsewhere(4 cuts) = 0.000`).
  - 남북 반구 분리 시 **`b > +30° (NGC, n = 11,666)` `stf20 = 43.14` (`vc_all 48.06`), `b < -30° (SGC, n = 4,717)` `9.98`** (단, 반구 단독 적합은 `cond ≈ 29,000`).
  - 단일 지표별 `|b| > 0 → |b| > 30` (`vc_cut`): `SDSS_FP` `30.85 → 30.88`, `TF` `30.96 → 26.16`, `6dF_FP` `12.30 → 10.35`, `non_SDSS` `24.37 → 27.90`.
  - 지표 간 `0.05 mag` 독립 영점 불확도를 추가하면 `|b| > 30` `STF20`는 `43.35 → 34.05` (`-9.30`), `NGC (b > +30)`는 `43.14 → 29.78` (`-13.36`)로 감소한다.
- **해석:**
  - `|b| > 30°` 증가는 작은 하늘 조건수 붕괴나 dipole-STF 혼합 때문이 아니다. 어떤 단일 지표도 `|b| > 30`에서 크게 오르지 않는데도 결합 표본만 오르는 것은, 저은위 TF/6dF 가교(`|b| < 30`) 제거로 **북반구(`b > +30`, SDSS FP 비중 증가 `36.9% → 45.0%`)와 남반구(`b < -30`, SDSS 0%) 간 서베이 영점 차이 + NGC 외곽 창 `Q_xy` 잔차가 사중극 모드로 투영**되었기 때문이다.
- **미해결:**
  - `b > +30°` NGC 외곽 창(`z=0.06, 0.08`)에 남는 잔차 중 SDSS FP 내부 보정 오차와 실제 국소 지도 오차의 정량 분리는 `DESI DR1 PV` 및 `2M++ 실공간 격자` 부재로 `NOT_RUN`.

### P4. 공분산 구성 및 `1.24배` mock 잡음 분산 초과
- **사실:**
  1. **공분산 사다리 (`2MPP_redshift`, `n = 21,185`, `dof = 20`):**
     - `R158 (N250 + vc_all)`: 제거 전(`none`) `92.20`, 제거 후 `35.84`.
     - 정합 `N150 + S_pv(R=5)`: 제거 전 `30.12`, `C_cal + C_sel` 추가 `27.40`, grouped FP 인자 추가 `26.55`.
     - 제거 후 사다리: `C1b (N250 + vc_sub(g))` `36.01` → `C2 (N150 + vc_sub(g) + C_hk(5-15))` `36.30` → `C3 (+C_cal + C_sel)` `29.55` (`Tr(C_sel)=0.00401`, `Tr(C_cal)=3.55e-5`) → `C3b (+서베이 ZP 0.02mag)` `25.42` → `C4 (C3 + C_map_par)` `29.40` → `C5 (+grouped FP 1.175)` `28.04` → `C6 (+vgrad 교차항)` **`27.73`** (in-sample SFI++/A1SN 교차항 `±C_map_par` 경계: **`27.61–27.87`**; `2MRS`: `34.67 → 28.03`, `27.88–28.21`; `CORAS_mean`: `47.11 → 39.78`).
  2. **SDSS mock 잡음 분산 초과 분해 (`256`개 독립 박스 observer-0 스트리밍):**
     - 점별 표준화 분산 `var((logdist - logdist_true)/err)`: 전체 은하 **`0.9967`**, 고립 중심은하 **`0.9200`**, 위성은하 **`0.9960`** (개별 오차 과소추정 없음).
     - 창 STF 분산 / 해석 공분산 비: 은하 단위 **`1.2414`** (`tot`), **`1.2518`** (`meas_only`; 2,048 전체 `1.2535`); 은하군(halo `z_obs_cen`) 병합 후 **`1.1749`** (`tot`), **`1.2119`** (`meas_only`); 순열 셔플(`perm`) 시 `0.951` (32박스 서브테스트).
- **해석:**
  - `R158`이 뺀 장(`none`, `92.20`)에 조건부 `C_CORAS`만 넣은 것은 무효이며, 무조건부 `S_pv(R=5)` 적용 시 `30.12` (누락항 포함 `26.55`)로 이미 정상 범위에 가깝다. 제거 후(`2MPP`) 역시 `C_cal`·`C_sel`·은하군 FP 상관 인자·속도구배 교차항을 반영하면 `35.84 → 27.73` (`p ~ 0.12`)으로 감소한다.
  - SDSS mock `1.24x` 초과는 단일 은하 분산 오차가 아니라 **공간/은하 간 양의 상관**이며, 그중 약 **`28%`** (`1.241 → 1.175`)는 동일 halo 내 다중 은하 공분산(은하군 병합으로 제거)이고 나머지(`1.175`)는 mock 하늘 전체 FP/선택 상관에서 기인한다. (`rtrue`를 회귀변수로 넣은 `gal_fp_detrended=0.177`은 관측 불가능한 내재 크기 `rtrue`가 측정 잡음을 직접 흡수한 것이므로 FP 전역 적합 분산의 척도로 해석할 수 없다.)
- **미해결:**
  - 은하군 병합 후 남는 `1.175` 배 초과에서 전역 FP 적합 파라미터 분산 대 sky/선택 잔여 상관의 정밀 기여 분리는 mock 내부 FP 기울기 fit 공분산 행렬이 공개되지 않아 `구분 불가`.

### P5. CF4++ cube 불일치 (`R157 s = 0.16 ± 0.04`)
- **사실:**
  - `new_CF4pp_mean_std_grids.npz` 자체 정합성: 격자 중심 `63.5`일 때 `v_mean · r_hat - vr_mean` RMS = **`2.83e-13 km/s`** (max `7.28e-12`; 중심 `64.0`은 `4.46 km/s`, 축 전치 `zyx`는 `308.9 km/s`).
  - 위치 규약 변경 시 `s` (`sub_n21185`): `cz/100` `0.182 ± 0.053`, `comoving χ_h` `0.195 ± 0.053`, 반복 실공간 `cz - vr` `0.135 ± 0.047`, 최근접 복셀 `0.180 ± 0.052`, 선형 성장보정 시 `0.181`. 외곽 창 dipole cos은 모든 위치 규약에서 음수 (`-0.38, -0.78`).
  - 반경 껍질별 구조 (`CF4++`): `100–150`, `150–200 Mpc/h`에서 평균 `vr_mean = -382.3, -487.6 km/s` (특히 **`Dec < 0` `150–200 Mpc/h` `vr_mean = -982.0 km/s`, 사후표준편차 `vr_std = 505.4 km/s`**), `200–300 Mpc/h`는 `+157, +564 km/s`로 반전.
  - 저오차군(`emu < 0.25`, `n = 1,521`) 점별 회귀 기울기: `cz/100` 위치 `0.301` → 거리모듈러스 `d_mod` 위치 **`0.503`**.
- **해석:**
  - 좌표·축 규약 오류는 아니다. CF4++는 in-sample Wiener 평균장인데, `r > 100 Mpc/h` 특히 남반구(`Dec < 0`)·은하면 공백에서 측정 오차가 사전분산(`~300 km/s`)을 초과해 Wiener 억제가 강하게 걸리고(`vr_std ~ 418–505 km/s`) 대규모 인위적 음의 유입(`-982 km/s`)이 생긴다. 여기에 CF4 적색편이공간 보간과 Malmquist/Wiener 억제가 겹쳐 `s ≈ 0.15–0.19` 및 외곽 음의 dipole 상관이 발생한다. (`CF4++`는 in-sample이므로 독립 검증에 사용할 수 없다.)
- **미해결 / NOT_RUN:**
  - `CF4++ZOA` 및 2M++와의 ZOA 보간 직접 비교는 로컬 자료 부재로 `NOT_RUN`.

### P6. VizieR J/ApJ/944/94 오류 기전
- **사실:**
  - **적색편이 식:** 영향을 받은 `20,183`군(`|V_viz - V_edd| > 5 km/s`)의 `V_viz`는 평탄 `ΛCDM` 공변거리-속도 `c ∫_0^{V_edd/c} dz'/E(z')`와 일치하며, 대안 식(`c·(1+z)^2 도플러 RMS 534.7`, `V/f_curv 949.1`, `cz/(1+z) 1307.1 km/s`)을 기각한다. 단독군(`n_mem = 1`, `n = 17,670`)에서 `Ω_m = 0.305` 기준 `35.3%`가 `≤ 1 km/s` (`48.4%` `≤ 2 km/s`, `Ω_m = 0.30` 기준 전체 영향군의 `72.4%`가 `≤ 5 km/s`). 다중군 잔차 꼬리(`RMS = 188 km/s`)는 EDD vs VizieR의 군 평균 `Vcmb` 재정의 차이다.
  - **영향 군 규칙:** `kcf4fpgroup` 소속이면서 `Nest == 0`인 **`22,715`군 중 `20,178`군 (`전체 영향군 20,183의 99.975%`)**이 영향 받음 (`T17 > 0` `11,652` + `T17 = 0` FP 단독 `8,529`). `VizieR table2.dat` (은하 단위 `Vcmb`)는 EDD와 `0.0 km/s` 일치하며, `table3.dat`/`table4.dat` (군 단위)에만 오류가 존재한다.
  - **SDSS FP 부호 반전 단계:** `SDSS_PV_public.dat` 대조 (`n = 34,044`):
    - `VizieR table2.fp - (μ_fid(zcmb) + 5·logdist_corr)` = `-0.0052 ± 0.0330 mag` (`VizieR table2` 단계에서 이미 `+5` 부호로 뒤집힘).
    - `EDD kallcf4.DMfp - (μ_fid(zcmb_group) - 5·logdist_corr)` = `-0.0280 ± 0.0252 mag` (`EDD`는 정상 `-5` 부호 복원; `R157`의 부호 판정은 물리적 `μ_fid - 5·ldc`와 `zcmb` 호환성 및 2M++/비SDSS 대조로 비순환적임).
    - 부차적 불일치: `EDD kcf4allgroup.DM_FP` vs `kallcf4` 역분산 가중 `DMfp`는 `283`개 군에서 `> 0.02 mag`, 최대 `0.560 mag` 차이 (outlier/가중치 재집계 차이).
- **해석:**
  - VizieR 공개 과정에서 `table2` 은하 단위의 `fp` 값 부호가 이미 `+5·logdist_corr`로 반전되었고, `table3/table4` 생성 시 FP 비-`Nest` (`Nest == 0`) 군집의 `Vcmb` 자리에 `c·d_C(z)`가 잘못 기록되었다.

### P7. R54–R94 기록 및 원고 영향 목록
- **사실:**
  - **R54–R94 디렉터리 (39개 적중):** `31`개 `값이 바뀜` (직접 `selected_source_observables.npz`, `table4.dat`, `A_RAW_36x35970.npz`, `R27/R36` 사용: `R54, R58, R60–R67, R69, R73, R77, R80–R85, R87–R94`), `8`개 `판단 불가` (`R68, R70–R72, R74–R76, R78, R79, R86` 등 문헌/게이트 혼합 또는 간접 참조; `부호만` 바뀌는 파일 0건).
  - **원고 (`docs/manuscript/*.tex`):** `12`개 `무관` (주 채널이 `WFH2009` `β = 1.334 ± 0.267 × 10^-3`로 VizieR CF4 표와 독립; 단 `ch06_pipeline.tex:187`, `ch08_robustness.tex:868`, `ch09_discussion.tex:875`의 `Watkins+2023`·`CF4++` 민감도 값은 출판 논문 수치이므로 원표본 SDSS 포함 여부 확인 권장), `main.tex` `판단 불가` (격리 매크로 `HTTCF4PZeroLegacyReproduction`이 비인가 빌드 차단 중).

---

## 3. 독립 코드·수식 감사에서 찾은 결함 목록

*(제약에 따라 기존 코드는 수정하지 않고 위치·재현·영향만 보고함.)*

| # | 위치 (`파일:줄`) | 결함 내용 | 재현 명령 | 수치 영향 |
|---|---|---|---|---|
| 1 | `scripts/r100/cf4_upstream_and_kband.py:315` (`scripts/r158/recompute.py:153`) | `W_sel[has_sdss_sel, 2]` (TFR 2열 사용, FP 1열 아님). R158 `KBAND` JSON이 수정 없이 미패치 함수를 재실행함 | `.venv/bin/python -m scripts.r159.audit_r157_r158` | `4×9` 최대 변화 `0.00119` (기록) vs **`0.01672`** (정정 1열), `z=0.06` STF 노름 `0.0351 → 0.0517` |
| 2 | `scripts/r108/frame_cf4_joint.py:84` | `bulk_rows`가 `((1+z)*(1/z + dlnf_dz)/c)*n` 반환, 광도거리 빔항 `-1/c` (`-MAG*j64`) 누락 | 동일 (`audit_1`) | `pvhub` `s`: `1.346 → 1.290` (`STF20: 35.84 → 35.04`); `joint` MBH bulk: `197.44 → 197.44 km/s` (차이 `<0.01`) |
| 3 | `scripts/r108/frame_cf4_joint.py:283` + `scripts/r158/recompute.py:189-190` | `Vhel`이 62군에서 최대 `709.5 km/s` (`RMS 18.7 km/s`) 왜곡되어 있는데, 이를 `cf4_t4_helio_to_cmb`에 그대로 입력 및 `release_id=table4` 유지 | 동일 (`audit_2`) | `joint` 벌크이동 최대 `0.006 km/s`, `h` `< 1e-6` (`z_cmb` 재계산 분자 상쇄 영향 작음) |
| 4 | `scripts/r157/stf_windows.py:71,148,155` & `scripts/r158/recompute.py:220-224` | 단일 지표·하늘 컷에서도 전체 21,530군 `vc_all (Tr=0.00075)` 재사용 | 동일 (`audit_4`) | `SDSS_FP Tr=0.02619` (`35배` 차, `STF20 32.17 → 30.85`); `TF dip 38.00 → 34.36`; `|b|>30 STF20 44.39 → 43.35` |
| 5 | `scripts/r157/stf_windows.py:90` | `zero_point_fit_relative_to_other`가 극소 가중치 `"other"`를 기준 지표로 선택 | 동일 (`audit_3`) | `cond(U) = 106.4` (`SDSS_FP` 기준 시 `32.2`), ZP 불확도 `~0.25–0.29 mag` 팽창 |
| 6 | `scripts/r157/cf4_input.py:59-79` | `method_fractions`가 `DM_av`만 쓰는 혼합군 9개에서도 `kallcf4` 교정자(SBF 등)를 `"other"`에 합산 | 동일 (`audit_3`) | `27`개 군에서 분율 차이 `> 0.01` (최대 `0.914`) |
| 7 | `scripts/r157/cf4_input.py:123` | `edd_selection()`이 `kcf4allvel`의 `eDM` 결측 2개 앵커군(`PGC 20679, 59927`)을 탈락 (`n=21,183` vs `21,185`) | 동일 (`audit_2`) | `STF20: 35.838 → 35.895`, `s: 1.3457 → 1.3463` |
| 8 | `R157_.../RESULTS_KO.md:89,93` (`scripts/r157/sdss_mocks.py:113-128`) | `d2(-x) - d2(+x) = 0.075` (`12.11 vs 12.19`)를 "사분구 하늘 dipole-STF 혼합"으로 잘못 해석 | `.venv/bin/pytest -q tests/r159` | 이차형식 대수학 항등식 `4 x^T S^-1 μ_mock = 0.0753` (`‖μ_mock‖ = 0.0095`) 때문임 |
| 9 | `scripts/r104/cf4_2mrs_field.py:150-152` | CF4 FITS 속도 격자를 `zyx_idx`로 전치(실제는 `raw_idx` `(SGX,SGY,SGZ)`가 `corr(∇·v, δ) = -0.99982`) | 동일 (`audit_5`) | `zyx_idx` `corr = -0.309`, `2MPP` 상관 `0.396 → 0.130` (`r156`/`r157`/`r158`은 정상 `raw_idx`) |
| 10 | `scripts/r157/external_checks.py:155,163,183` | (a) Pantheon+ `digitize([0.02,0.03,0.045])` 4구간만 사용, `V_ext`·host `z` 비교 누락; (b) Manticore `h=0.681`, `V_ext` 생략 (`0.06` 창 `n_eff=5.07`) | [P1_MAP_SCALE.json](file:///home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/R159_CF4_OPEN_PROBLEMS_20261201/P1_MAP_SCALE.json) | `s` 차이를 물리적 불일치로 오인 유도; Manticore `+V_ext` `0.722 → 0.937` |
| 11 | `scripts/r157/input_audit.py:98-99` | 미사용 죽은 코드 `qv = q.merge(v, on="pgc")` | 코드 검사 | 수치 영향 `0` |
| 12 | `scripts/r156/cf4_internal_field.py:128`, `scripts/r98/cf4_p1.py:373` | EDD 실행 시에도 `"common_21860"`, `"selected_35970"` 옛 라벨 하드코딩 | `audit_r157_r158` | 라벨 혼동(수치 영향 `0`) |

- **비순환성 확인 (`SDSS sign`):** `R157`의 부호 판정은 `EDD`를 순환 기준으로 삼은 것이 아니라 `SDSS_PV_public.dat`의 정의(`logdist_corr = log10(D_z / D_H)`)와 `VizieR table2.fp = μ_fid(zcmb) + 5·ldc`(`-0.005 mag`), 2M++/비SDSS 속도장 상관의 부호 일관성에서 독립 검증됨.

---

## 4. 정식 결과 수정 필요 항목 및 소유자 결정 사항

### 정식 결과를 바꿔야 할 항목
1. **`R158_CF4_EDD_RELEASE_20261201/KBAND/CF4_UPSTREAM_KBAND_RESULTS.json`:** `R100` `col 2`→`col 1` 패치 후 재계산 필요 (`4×9` 최대 변화 `0.00119 → 0.01672`).
2. **`R158/JOINT/CF4_BULK_HDIPOLE_JOINT.json`:** `Vhel` 대신 `Vcmb` 기반 `zh_clean` 및 정확한 `-MAG*j64` 빔항과 `CF4_RELEASE_ID = edd_20261201` 메타데이터 정정 필요.
3. **`R158/WINDOWS/STF_WINDOWS_EDD.json` (단일지표·하늘컷) & `FIELD/CORAS_H02_EDD.json`:** 부분 표본마다 `vc_sub` 사용 및 `none` 비교 행에 무조건부 `S_pv(R=5) + C_cal + C_sel` 분리 보고 필요 (`35.84 → 27.73`).
4. **`R157/RESULTS_KO.md`:** `mahalanobis(-x) ≈ mahalanobis(+x)`의 "dipole-STF 혼합" 해석 철회 및 `0.08 mag TF dipole`·`s_win` 추정량 차이 반영 필요.
5. **`R54–R94` 중 `31`개 `값이 바뀜` 디렉터리:** `R158 edd_20261201` 기준 재계산 또는 `superseded` 표기.

### 소유자의 결정이 필요한 항목
1. **`R54–R94` 옛 `VizieR CF4` 산출물 처리:** `superseded_by_edd_20261201` 배너/메타데이터 일괄 부여 vs 주요 `R54/R58/R62/R80/R87/R88` 노드만 재실행 범위 지정.
2. **외부 미보유 자료(`NOT_RUN`) 획득 여부:** `2M++` 실공간 격자, `Manticore` 3차원 격자, `DESI DR1 PV`, `CF4++ZOA` 중 P1/P3/P5 종결을 위해 우선 확보할 데이터 지정.
3. **`Watkins+2023`·`CF4++` 원고 민감도 인용 처리:** `docs/manuscript/ch06, ch08, ch09`의 문헌값(`1.318`, `1.051`)에 대해 VizieR J/ApJ/944/94 표 오류와의 독립성/영향 주석 추가 여부.
