# R166 관측·통계 좁은 출판 단위 요약 (Post-R165 Closure)

> **권한·범위 (`C0` 관측·통계 진단 단위):** 본 패키지는 완료된 R165 관측·통계 분석을 재실행 없이 byte-identity 검증으로 인계받아, 동일 source 4-카탈로그 라디오 스펙트럼 대비 결과를 중심으로 출판 가능한 좁은 결과 단위(P0)와 기존 local 메타데이터 기반 provenance 점검(P1)만 완결한다. 새 자료 다운로드, BASS/native solver, 이론 원고 수정, 추가 모델 탐색, 교차-프로브 종합 p-value 구성은 수행하지 않는다(P2 중단).

## 1. 기준 commit 및 R165 무결성 검증

- **작업 branch:** `research/r162-frg-observable-closure-20261202`
- **R165 시작 HEAD:** `2da8f5a1879fa1eda58fc5e281150c936abd879f`
- **봉인된 R165 최종 commit:** `8860fab06b761037af2a870631ff37d0aa5165d3`
- **R165 봉인 검증:** `RUN_MANIFEST.json` (`48a6c1bdc4be5b21...`, source `30/30`, artifact `15/15`, mismatch `0`), `CLOSEOUT.json` (`acee85c2dcbecb96...`, document `17/17`, mismatch `0`), `CAMB_LINEAR_PV_COMPONENT.npz` (`5068d3c84e513c6b...` 3자 일치), `R78/INTEGRATED_DAG.json` (`90aba8c1ca9c8e3a...`, 60 nodes / 129 edges / `NEXT_ID=SQ-CF4`), 기존 `STATE.json` 15개 dirty 경로 전원 보존.

## 2. P0 핵심 결과 — 좁은 출판 주장과 경계

1. **동일 source 4-카탈로그 스펙트럼 대비 (`T1`, `T2`, `Fig 1`):** `RACS-low/mid/high + NVSS` 고정 마스크(`21,935` 픽셀) compact/isolated `RACS-mid 50–1000 mJy` 부모표본(`10"` `n=26,047`; `5"` `n=25,962`)에서 고정 대비 $y = \ln(S_M/S_N) - \frac{\ln(\nu_M/\nu_N)}{\ln(\nu_H/\nu_L)}\ln(S_H/S_L)$의 ICRS $z$ 기저 계수는 **`+0.01829766 ± 0.00351037`** (`95%` bootstrap CI `[+0.011630, +0.025460]`), `5"`에서는 **`+0.01827090 ± 0.00355070`**다. 채널 분해상 `RACS-mid − interp`은 `+0.000224 ± 0.003471`, `NVSS − interp`은 `-0.018074 ± 0.003335`이며, 동일 source 상관(`r=0.4685`)을 무시하면 분산이 **`1.8802×`** 과대평가된다. 이 값은 고정 매칭 부모표본의 상대 로그-플럭스 기저 계수이며 전천 gain이나 우주론적 dipole 진폭이 아니다.
2. **Heldout 예측 점수 및 블록 이질성 (`T3`, `Fig 2A`):** `125`개 `NSIDE=4` leave-one-block-out 교차검증에서 `outer_angular (p=14)`는 로그-플럭스 MSE를 **`0.4005%`** (`10"`, `76/125` 블록; `5"` `0.3930%`) 개선하고 `100/200 mJy` source-weighted Brier/log score를 모두 개선한다(단일 블록 제거 시 부호 반전 `0/125`). 그러나 **`100 mJy` equal-block(macro) 평균 점수는 악화**(`10"` empirical-CDF Brier `-2.480e-4`, log `-6.740e-4`; truncated Gaussian Brier `-9.244e-5`, log `-5.494e-4`)하고, `p=17` brightness interaction은 MSE·모든 source-weighted proper score·equal-block Brier에서 이득이 없다.
3. **잔차 패밀리 비교 및 초기 deterministic `200 mJy` overshoot 보존 (`T4`, `Fig 2B–C`):** 산포를 무시한 deterministic plug-in 이동은 `200 mJy` 방향성 mark `z`를 과도보정해 부호를 뒤집는다(`verybright n=11,099`: `+0.00257 -> -0.00940`, `primary n=26,047`: `+0.00164 -> -0.00299`). `50–1000 mJy` source별 정규화를 적용한 truncated Gaussian은 `500/500` fold 수용·bound hit `0`·최대 투영 기울기 `2.21e-5`로 수치적 결함 없이 수렴했으나, `100 mJy` count bias 감소(`+129.7 -> +18.7`)와 맞바꿔 `200 mJy` count bias 악화(`+92.1 -> +206.8`) 및 **모든 8개 cell에서 empirical-CDF보다 나쁜 절대 Brier/log score**를 보였다. 잔차 분포·정규화·계수 추정이 동시에 바뀌었으므로 차이를 정규화만의 인과 효과로 분리하지 않는다.
4. **근접 문헌 차별점·신규성 경계·심사자 대응표 (`T5`, `T6`):** 확인 범위를 넘는 `"first"` 우선권 주장을 배제하고, R161 canonical-correlation cap과 sharp scalar envelope이 `Hanebeck & Horn (2003)`과 동형임을 명시했다. `T6`에서 모든 핵심 문장을 `Observation` / `Descriptive predictive point estimate` / `Conditional calibration` / `Unresolved physical interpretation` / `Secondary branch boundary`로 분리하고 5분류 실패 원인을 태깅했다.

## 3. P1 기존 local provenance 확인 결과 및 미해소 경계

- **라디오 4-카탈로그 local 메타데이터 확인(해소):** `RACS-low` local VOTable 헤더(`AS110.racs_dr1_sources_galacticcut_v2021_08_v01`, `887.5 MHz`, `v1`, `Oayda et al. 2026`의 `RACS-low3 943.5 MHz`와 구별), `RACS-mid`/`RACS-high` CASDA 쿼리·`flag` 분포·`dec_corr - dec` 범위(`RACS-mid [-0.36", +0.50"]`, `RACS-high [-0.29", +0.59"]`), `10"` 매칭 부모표본의 아크초 미만 중앙 이격거리(`0.66"–0.89"`, `p95 <= 2.05"`), 그리고 `RACS-mid/high`의 NVSS flux-scale 연계(`Duchesne et al. 2025 §3.1`)를 확인·문서화했다.
- **CF4–Pantheon+ 미해소 항목 (`missing-input/provenance`로 명시 유지):** EDD owner 릴리스(`scripts/cf4_release.py`, `35,932` selected groups = `854` SNIa 포함 + `35,078` 미포함)와 `kcf4sniagroup.csv`(`945`행)에는 `pgc`/`Nest`만 있고 SN `CID`/IAU 명칭 열이 없으며, `Pantheon+SH0ES.dat`에는 `PGC`/`Nest` 열이 없다(`HOST_RA/HOST_DEC` 유효쌍도 `411`행에서 `0`). `CF4gp_new_64`/`CF4_new_128` FITS 헤더는 최소 8개 shape 카드뿐이고 `CF4pp` NPZ는 주변 평균·표준편차 격자만 담고 있어 학습 lineage 제거 및 실제 CF4-조건부 잔차 PV 공분산 복원은 현재 local 입력으로 불가하다. 임의 jitter, 공분산 cap, CAMB 주입, SDSS mock 이식은 명시적으로 거부한다.

## 4. 보조 분기 요약 및 P2 중단 선언 (`Fig 3`)

- **`Pantheon+ × CF4` (`411`행 / `349` CID):** `fixed_cf4_gp64` (`gp`=grouped reconstruction, Gaussian process 아님; field scale $\neq f\sigma_8$)는 `CID +11.915`, `sky +12.912`이나 radial 외삽 `-1.072`, bulk nuisance 뒤 CID `+1.049`로 축소되며 안정적 STF 추가 이득이 없다. `302/349`는 `30"/500 km/s` 기하학적 후보 수일 뿐 확정 중복률이 아니다.
- **`CAMB 2.0.5` / `SDSS` / `Planck`:** CAMB(`kmax=0.2`) 비조건부 선형 PV의 동일-대각 대비 STF SD 비는 `2.19–3.05`이며 released 공분산에 가감하지 않았다. SDSS(`256×8`) grand-mean 분산 설계효과는 `0.98349`, primary parent rank는 `56/129`, `101/129`다. Planck(`Commander−SMICA` same-ID)는 `T L=2` trace 비 `309,644×`, 16-view global rank `1/151`이나 완전한 foreground 잔차 법칙이 없어 물리적 p-value가 아니다.
- **P2 중단:** 전천 라디오 우주 dipole 보정, CF4–Pantheon+ 독립 우주론 확증, Planck–Gaia 결합 발견 및 교차-프로브 종합 p-value는 현재 local 자료로 성립하지 않으므로 중단 상태를 유지한다.
