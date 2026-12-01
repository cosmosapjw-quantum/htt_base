# R156 로컬 실행: R155-CLOUD 핸드오프 J1–J8 (2026-12-01)

기준: htt_base `d9118cce5`, BASS `c8034749`. 범위는 R155와 같은 정칙 균질(Bianchi) class다.
tilt, vorticity, decaying mode, 비균질성은 밖이다. canonical DAG 상태와 R155 기록은 바꾸지
않았고 노드를 추가하지 않았다.

**BASS 의존 구분.** BASS 코드가 갱신되는 중이라 BASS 산출물(TRANSFER, TWIST,
TWIST_TEMPLATES, REGULAR_HISTORY)에 의존하는 결과는 잠정이며 새 BASS로 다시 실행한다.
이 문서에서 `PROVISIONAL` 또는 `STOPPED`로 적은 것이 여기에 해당한다. 나머지는 BASS와 무관하다.

## 0. 작업별 표

| 작업 | 상태 | BASS 의존 | 이유 |
|---|---|---|---|
| 1절 재현 | DONE | 의존 | pytest 51 pass, cargo 41 suite 327 pass |
| J1 SMICA, Commander 축약과 bank | DONE | 무관 | 자체 FFP10 CMB+noise 각 300개 |
| J1 텐서 한계 | PROVISIONAL | 의존 | R155 TRANSFER.json 사용 |
| J1 Commander L = 3, 4, 6의 한계 | NOT_RUN | 의존 | 새 BASS 뒤에 실행 |
| J1 NILC, SEVEM | PARTIAL | 일부 | 자체 FFP10 bank 없음, 다른 bank를 조건부 기준으로 사용 |
| J2 twisted 배경 | STOPPED | 의존 | 16개 설정 중 완료 0개, 10개가 n = 1.5까지 진행, n = 3 미완, SMICA 설정 일부 미시작 |
| J3 null 처리 | DONE | 무관 | Commander, SMICA 각 L = 2, 3, 4, 6, NILC/SEVEM 조건부 |
| J4 P1 변형 | PROVISIONAL | 의존 | 물리 anchor가 TRANSFER와 REGULAR_OPTICS에서 나옴 |
| J5 cf4_overlap | PARTIAL | 무관 | VizieR 메타 파일 2개 없음, VOT 3개 byte 변경 |
| J5 cf4_joint, cf4_kband | DONE | 무관 | |
| J5 속도장 제거량 | PARTIAL | 무관 | 2M++ 대신 2MRS NN, CORAS 사용 |
| J5 cf4_twompp (공개 real-space 격자) | NOT_RUN | 무관 | `twompp_velocity.npy` 없음 |
| J5 2M++ redshift-space 투영 (pvhub) | DONE | 무관 | 같은 Carrick 2015 장의 적색편이 공간판 |
| J5 CF4, CF4++ cube (2M++ 우회) | DONE | 무관 | CF4 거리로 재구성한 장이라 독립 검정이 아님 |
| J6 | DONE | 무관 | `frame_lie`만 R148 native 응답을 입력으로 씀 (의존) |
| J7 | DONE / PROVISIONAL | 일부 | 적합은 무관, 상한 비율은 의존 |
| J8 | DONE (PROVISIONAL) | 의존 | 새 BASS 뒤 다시 비교 |
| PHY-07 설계 rank (핸드오프 밖) | DONE | 무관 | |
| H05 문헌 대조 (핸드오프 밖) | PARTIAL | 무관 | 다섯 논문 중 두 편은 초록만 읽음 |

입력 SHA-256은 `INPUT_HASHES.json`, 명령과 실행 시간은 `COMMANDS.txt`에 있다.

### 내려받기
- 항목 1 (Planck best-fit 표): 205,647 bytes, SHA-256
  `50eecd4422e22026070bdacf9fa8a7e7ef3badf4fa50fffea040df669715cf51`. 기존 로컬 사본과 같다.
- 항목 2 (2M++ 속도장): 받지 못함. `cosmicflows.iap.fr`, `git.aquila-consortium.org`의 443, 80
  포트가 매번 시간 초과다. Internet Archive에는 README(1,549 bytes)만 온전하다. `twompp_velocity.npy`
  (407,390,328 bytes)와 `twompp_density.npy`(135,796,824 bytes)는 앞 1 MiB만 보존돼 쓸 수 없다.
- `/mnt/extdrive/workdir/raw/2M++`에는 2M++ 은하 적색편이 카탈로그(Lavaux & Hudson 2011: 은하 72,973행,
  그룹 4,002행)와 EDD판이 있다. Carrick et al. 2015 속도장이 아니다.

## 1절. 재현

**사실.** REGULAR_OPTICS, P1_ANCHOR, NODE_CLOSURE는 정확히 같다. NULL_TREATMENT 최대 상대차 1.3e-15.
COMMANDER_TENSOR는 572개 leaf 가운데 5개가 1e-9를 넘는데, 모두 0에 해당하는 값(1e-32의 chi2_min,
1e-15의 bias)이다. TWISTED_SYNTHETIC은 325개 leaf 가운데 127개가 1e-9를 넘고 최대 5.8e-6이다.
최대값은 0에 가까운 로그 증거비다. 한계, 진폭, 최적적합 chi^2는 1e-7 안이다.

**해석.** 합성 결과의 차이는 선형대수의 마지막 자리와 grid tail에서 온다. 수치 결론에 영향이 없다.

**미해결.** 없음.

## J1. 독립 축약 (P5: B03, B04; P1: SQ-P1-ANCHOR)

**방법.** `scripts/r156/component_reduction.py`. R105와 같은 추정량 (unmasked 원본 Nside 2048 pixel의
최소제곱, 온도는 l = 0–2, 편광은 l = 2 EB)이고 지도·bank 파일명에 대한 제한이 없다. 점수는 l = 0–6까지
계산해 L = 2, 3, 4, 6 결합 적합을 같은 점수에서 얻는다. R105 축약은 이미 pixel 공간 적합이고 l <= 256 cut이
들어가지 않는다. 핸드오프의 kernel 항목(512 또는 pixel 공간)은 이 L 의존성으로 답한다.

**사실.**
- 원 R105 Commander 축약과 observed 1.4e-14, signal과 paired 1.4e-13, noise 1.7e-15 uK까지 같다.
  R149 SMICA 적합과 4.4e-14 uK까지 같다.
- PROVISIONAL (R155 TRANSFER) 온도만 쓴 95 % 한계, 평평한 텐서 prior:

| 지도 (bank) | L = 2 | L = 3 | L = 4 | L = 6 | 개선 순위 (L = 2) |
|---|---|---|---|---|---|
| Commander (R149) | 1.827e-5 | NOT_RUN | NOT_RUN | NOT_RUN | 287/301 |
| SMICA (자체) | 1.827e-5 | 1.831e-5 | 1.858e-5 | 1.849e-5 | 286/301 |
| NILC (조건부 bank) | 1.823–1.824e-5 | | | | |
| SEVEM (조건부 bank) | 1.817–1.818e-5 | | | | |

  SMICA의 개선 순위는 L = 2, 3, 4, 6에서 286, 284, 284, 288/301이고 ln B는 모두 0 이하다.
  SMICA T + E는 1.775–1.787e-5다.
- 관측 T의 l = 2 거듭제곱 평균 186 uK^2, bank 평균 1075 uK^2 (Commander L = 2). 관측이 bank 평균의 약 17 %다.
- 클라우드 값 1.8269e-5 대비: SMICA 자체 bank 1.8274e-5 (+0.03 %).

**해석.** overturn 조건(10 % 이상 이동, 순위 5/301 이하)에 해당하지 않는다. 지도, bank, 적합 범위에 대한
한계의 안정성은 2 % 안이다 (SMICA). 한계는 온도 사중극의 cosmic variance가 정한다.

**미해결.** Commander L = 3–6 텐서 한계와 NILC/SEVEM 자체 bank가 없다. BASS 갱신 뒤 전체를 다시 계산한다.

## J2. twisted 배경 (P5: B03) — STOPPED

**사실.** 10개 설정의 중간 줄(`J2/PARTIAL_VALUES.json`, 60줄)만 있다. 최적적합 null 순위와
`grid_resolves_template`은 없다. 지도 입력과 theory 표는 핸드오프대로이며, `I_STOKES_INP` inpainted 열을 썼다.
95 % shear 노름 한계 (mask 0.8, 0.9, 0.95, beam 440, 600 arcmin, 스펙트럼 배율 1):

| n (h = 0) | 0.05 | 0.1 | 0.2 | 0.4 | 0.8 | 1.5 |
|---|---|---|---|---|---|---|
| Commander (6 설정) | 1.31–1.34e-5 | 1.29–1.33e-5 | 1.24–1.28e-5 | 1.03–1.08e-5 | 1.95–2.01e-6 | 6.9–7.5e-7 |
| 기대 중앙값 | 1.71–1.77e-5 | 1.70–1.76e-5 | 1.66–1.71e-5 | 1.34–1.41e-5 | 2.19–2.32e-6 | 7.1–7.7e-7 |

  SMICA 두 설정도 같은 범위다. 60줄의 coverage 최솟값은 0.95다. l = 2..5 스펙트럼을 0.8, 1.2배 하면
  n = 0.05 한계가 1.20e-5, 1.42e-5가 된다 (약 ±9 %).
- 합성 기대치 1.74e-5 (n = 0.05)는 expectation이고 결과가 아니다. 실제 한계는 그보다 낮다.
- 같은 조건의 J1과 비교: J1의 1.827e-5는 평평한 텐서 prior다. 고정 형상 diag(0, 1, -1)과 진폭 prior
  δdδ를 쓰면 J1 온도 한계가 1.354e-5 (PROVISIONAL)이고 J2 n = 0.05의 1.31–1.34e-5와 3.6 % 안에서 맞는다.

**해석.** 잠정으로, n <= 1.5에서 온도 template 신호가 필요하다는 근거가 보이지 않는다. 핸드오프가 정한 수용
조건(coverage와 grid 해상도)은 확인되지 않았으므로 한계를 수용하지 않는다. 사중극이 작은 관측 하늘이
기대치보다 낮은 한계로 이어진다.

**미해결.** 모든 설정 재실행, n = 3 Nside 16과 32 설정, null 순위와 grid 판정.

## J3. bank 평균 처리 (P2: L03, L04)

**사실.** `J3/`에 지도별 `NULL_TREATMENT_*.json`. 301행 상위 count (centred, about_zero, free_amplitude):

| 입력 | T5 | B5 | EB10 | 일곱 view scan |
|---|---|---|---|---|
| Commander L2 (클라우드와 같음) | 287, 292, 291 | 1, 14, 10 | 1, 29, 25 | 3, 49, 38 |
| Commander L3 | 284, 291, 288 | 1, 3, 2 | 1, 10, 9 | 3, 12, 8 |
| Commander L4 | 284, 287, 278 | 1, 2, 2 | 1, 5, 4 | 3, 9, 8 |
| Commander L6 | 286, 288, 278 | 1, 2, 2 | 1, 3, 3 | 3, 9, 9 |
| SMICA L2 (자체 bank) | 286, 292, 287 | 1, 1, 2 | 1, 2, 2 | 3, 5, 8 |
| SMICA L3 | 284, 291, 281 | 1, 1, 1 | 1, 1, 1 | 3, 5, 5 |
| SMICA L4 | 284, 287, 273 | 1, 1, 1 | 1, 1, 1 | 3, 4, 3 |
| SMICA L6 | 288, 289, 278 | 1, 1, 1 | 1, 1, 1 | 4, 4, 4 |
| NILC (Commander bank) | 288, 294, 291 | 1, 79, 60 | 1, 22, 19 | 4, 69, 66 |
| NILC (SMICA bank) | 288, 293, 290 | 1, 39, 39 | 1, 6, 4 | 4, 23, 15 |
| SEVEM (Commander bank) | 291, 295, 291 | 1, 5, 6 | 1, 5, 5 | 3, 17, 18 |
| SEVEM (SMICA bank) | 290, 294, 290 | 1, 1, 1 | 1, 1, 1 | 3, 4, 4 |

  bank 평균의 chi^2 (T, E, B, 5자유도): Commander L2 7.8, 210, 2277; SMICA L2 8.0, 521, 1259.

**해석.** 온도는 지도, bank, 평균 처리, 적합 범위를 바꿔도 평범하다 (상위 273–295/301). 편광 view의 순위는 bank
평균 처리뿐 아니라 어느 지도와 bank, 어느 L을 쓰느냐에 따라 크게 달라진다. 어떤 bank와 처리를 고르느냐로 갈리는
순위이므로 l = 2 편광에서 이상을 주장하지 않는다.

**미해결.** bank에는 CMB와 noise만 있고 foreground 잔차 법칙이 없다. 편광 null은 관측과 교환 가능하지 않다.

## J4. P1의 물리 anchor (S02, S03, S04) — PROVISIONAL

**사실.** 20개 변형 (선언된 depth window 폭, north 가중, 방법 제외, patch 제외). 기준값 459.0, 등록 draw 재현
최대 상대차 1.1e-13. 최소 score: 277.3 (FP 방법 제외, 95 % 텐서 prior), 237.5 (99 %). 다른 변형은 339–1019다.

**해석.** 모든 변형이 10보다 훨씬 크다. overturn 조건에 해당하지 않는다.

**미해결.** anchor가 BASS TRANSFER와 REGULAR_OPTICS에서 나오므로 새 BASS 뒤 다시 계산한다.

## J5. P3: 겉보기 사중극과 속도 (SQ-CF4, H02, H04, H05)

**사실.**
- `cf4_joint`, `cf4_kband`는 R149 기록과 수치가 정확히 같다 (실행 시간 제외). `cf4_overlap`은 348개 수치 가운데 실행 시간을
  뺀 347개가 R108과 같다. VizieR 메타 HTML 2개가 없어 행 수 교차 확인을 하지 못했고, VOT 3개의 byte가 바뀌었다.
- 속도장이 제거하는 양, 공통 표본 21,860군, 2MRS NN과 CORAS 256 realization (`J5/CF4_VELOCITY_REMOVAL.json`):

| window z | dipole 노름 감소 (NN / CORAS) | STF 노름 감소 (NN / CORAS) | STF chi^2 (측정+속도 공분산, dof 5): 없음 → CORAS |
|---|---|---|---|
| 0.025 | 27 % / 80 % | 3 % / 24 % | 18.1 → 9.6 |
| 0.04 | 33 % / 72 % | 19 % / 15 % | 35.1 → 25.3 |
| 0.06 | 23 % / 39 % | -5 % / 2 % | 28.3 → 25.7 |
| 0.08 | 5 % / 14 % | -15 % / -3 % | 8.7 → 8.8 |

  네 window의 STF 20개 결합: 83.5 → 53.8 (dof 20). dipole 12개: 72.6 → 32.2. 빠진 표본의 영향은 window별
  0, 0.9, 25.7, 82.8 %다.
- PHY-07: 선택된 35,970군에서 1, n, STF(5), (100 Mpc/r) n의 가중 설계는 rank 12이고, 반지름이 하나면 9다. 조건수는 6.6
  (전체), 7.5–40 (window). 팽창 dipole과 bulk dipole의 축별 상관은 전체 -0.84, window -0.93에서 -0.97이고, 함께 맞추면
  분산이 window에서 7–20배 커진다.
- H05 대조 (겉보기 dipole과 STF는 이 프로그램의 로그 거리 계수, 문헌은 각자의 추정량):

| 분석 | 겉보기 dipole | 축 (l, b) | 사중극 | 속도 처리와 공분산 |
|---|---|---|---|---|
| 이 프로그램, z = 0.025 / 0.04 / 0.06 / 0.08 window | 0.0438 / 0.0379 / 0.0301 / 0.0285 (ln D) | (287, 0) / (297, -9) / (325, -40) / (329, -73) | STF 노름 0.027 / 0.040 / 0.046 / 0.024 | 위 |
| Kalbouneh et al. 2510.02510v1 (CF4, Pantheon+) | η (2.2 ± 0.15) e-2 | (295, 5) | dipole의 약 절반, 축 공유 (요약) | CF4 자체 공분산 없음 |
| Salzano et al. 2512.02526v1 (CF4) | a10 = 6.35 km/s/Mpc (요약) | (311 ± 4, 24 ± 2) | a20 = 3.46 (요약) | 공분산과 mock 없음 (요약) |
| Stiskalek et al. 2509.14997v2 (CF4 TF) | 0.087 ± 0.019 mag, 4.1 ± 0.9 % | (127, 10) | 기재 없음 | Carrick 2015 재구성, Bayes factor |
| Boubel et al. 2412.14607 (CF4 TF, 초록) | 0.063 ± 0.016 mag | (142 ± 30, 52 ± 10) | 기재 없음 | bulk flow 대조 |
| Nusser & Tully 2608.14265 (CF4, 초록) | 628 ± 82 km/s (120–160 Mpc/h) | 기재 없음 | 기재 없음 | LCDM 속도 공분산 포함, 2.3 sigma |

  영점 이방성과 속도 dipole은 부호·추정량이 다르므로 양이 직접 같지 않다.

- 2M++ 적색편이 공간 시선속도 (`J5/PVHUB_FIELD.json`, pvhub commit `2b016e9a`, SHA-256은 LFS 포인터와 일치): `2MPP_redshift`는 Carrick et al. 2015
  (beta* = 0.43, V_ext 포함)를 적색편이 위치로 옮긴 장이고 밀도만으로 예측한 것이다 (맞춘 자유도는 beta와 V_ext의 몇 개). 격자는 초은하 좌표, cz_CMB, 312.5 km/s 간격
  129^3이고 cz < 19,900 km/s에서 정의된다. `2MRS_redshift`는 Lilow & Nusser 2021, `2MPP_SDSS`, `2MPP_SDSS_6dF`는 SDSS(와 6dF) 거리로 beta와 V_ext를 다시 맞춘 것이다.
  사용 군은 21,482 (네 window에서 빠진 영향 0, 1.2, 28.4, 85.0 %). 지도 사이 시선속도 상관 0.82–1.00, 로컬 2MRS NN과 2MPP 0.88. `growth` 전이는 결과를 바꾸지 않는다.

| window z | dipole 노름 감소 (2MPP / 2MRS) | dipole cos (2MPP) | STF 노름 감소 (2MPP / 2MRS) | STF chi^2, 측정+CORAS (dof 5): 없음 → 2MPP → 2MRS |
|---|---|---|---|---|
| 0.025 | 46 % / 58 % | 0.95 | 12 % / 37 % | 18.1 → 13.0 → 6.9 |
| 0.04 | 55 % / 62 % | 0.99 | 18 % / 21 % | 35.1 → 22.7 → 21.9 |
| 0.06 | 43 % / 49 % | 0.93 | 4 % / -5 % | 29.9 → 26.4 → 30.8 |
| 0.08 | 20 % / 28 % | 0.70 | -6 % / -11 % | 13.4 → 14.7 → 15.6 |

  네 window의 STF 20개 (측정+CORAS): 없음 81.1 → 2MPP 51.6, 2MRS 55.3, 2MPP_SDSS 52.8, 2MPP_SDSS_6dF 52.0. dipole 12개: 69.1 → 32.3, 22.9, 31.9, 31.9. window monopole은 거리 영점이라
  빼고 dipole과 STF 32개에 배율 s만 맞추면 s = 0.98 ± 0.13 (2MPP), 0.96 ± 0.12 (2MRS), 1.37 ± 0.17 (2MPP_SDSS), 1.28 ± 0.16 (2MPP_SDSS_6dF)이고 chi^2는 160.4 → 100.7, 98.3, 92.6, 94.2 (dof 31)다.
  균일 V_ext만 더하면 128.7 (dof 29), 배율과 V_ext를 함께 맞추면 84.9–88.2 (dof 28)다. STF는 어떤 적합에서도 51–55 (dof 20) 밑으로 내려가지 않는다 (V_ext만은 83).
  6dFGSv 5-fold 점수 (v_pred만, pgc): 2MPP 35.3, 2MRS 59.8, 2MPP_SDSS 48.3, 2MPP_SDSS_6dF 44.6, 로컬 2MRS NN 25.5, 무흐름 기준 0 (nat). 2MPP_redshift는 6dFGSv 거리를 쓰지 않는다.

- CF4와 CF4++ 재구성 cube로 같은 투영 (`J5/CF4_INTERNAL_FIELD.json`). 두 cube는 이 window들의 자료인 CF4(++) 거리로 재구성된다.
  자료로 정한 규약: 배열 `[성분, SGX, SGY, SGZ]`, 셀 중심, 원점이 cube 중심, CF4++는 km/s (v·r̂이 공개 반경 성분과 일치), CF4는 52 km/s 단위
  (발산–밀도 비). 2M++ 군 4,002개 위치의 평균 과밀도는 이 축 순서에서 가장 크다. CF4 공개 velocity FITS는 R104 입력과 SHA가 같다. 위치 규약 두 가지
  (cz/100, 공변 반경)와 성장률 전이 두 가지 (없음, g/g0) 여덟 변형은 결론이 같다. 공변 반경, 전이 없음, 공통 표본 21,860군:

| window z | dipole 노름 감소 (CF4++ / CF4) | dipole 방향 cos | STF 노름 감소 (CF4++ / CF4) | STF 방향 cos |
|---|---|---|---|---|
| 0.025 | 30 % / 47 % | 0.76 / 0.87 | -66 % / -28 % | -0.01 / 0.21 |
| 0.04 | 11 % / 20 % | 0.51 / 0.61 | -2 % / -2 % | 0.10 / 0.25 |
| 0.06 | -102 % / -83 % | -0.48 / -0.49 | -38 % / -50 % | -0.36 / -0.41 |
| 0.08 | -208 % / -184 % | -0.94 / -0.96 | -90 % / -94 % | -0.48 / -0.64 |

  measurement 공분산만 쓴 chi^2: STF 20개 125.9 → 234.2 (CF4++), 195.6 (CF4). dipole 12개 258.3 → 401.4, 287.6. cube 시선속도는 2MRS 시선속도와 상관 0.43.
  구각별 벌크 (Galactic): CF4++ 0–150 Mpc/h에서 (294–303, 18–37) 방향 152–342 km/s다. 150 Mpc/h 밖에서는 (128–157, 69–80) 방향 400–510 km/s로 뒤집히고 반경 평균은
  -488에서 +564 km/s까지 바뀐다. 6dFGSv 5-fold 점수 (6dFGSv는 CF4에 포함되므로 holdout이 아님): CF4++ field만 -49.0, CF4 field만 +1.8, 2MRS NN +25.5 nat.

**해석.** 속도장의 배율이 발표된 값 1과 맞고 (s = 0.98 ± 0.13, Carrick 장), 6dFGSv 거리에 대한 예측 점수도 양수다. 따라서 안쪽 두 window의 dipole은 대부분 2M++ 또는 2MRS의 밀도장 속도로 설명된다 (2MPP 46–55 %, CORAS 72–80 %). 반면 겉보기 STF는 어떤 속도장으로도 사라지지 않는다: 합친 chi^2가 81에서 52–55로 줄지만 dof 20을 웃돈다 (서술용, 보정되지 않은 tail). 남은 STF는 z = 0.04, 0.06에 몰려 있으며 0.06 window는 표본의 28 %가 빠져 있다. 이 잔차가 비균질 흐름의 미해결 성분인지, 방법·선택·교차 공분산인지 현재 자료로 구분하지 못한다.
2MRS 기반 CORAS 속도장은 dipole을 더 크게 (80, 72 %) 줄인다. STF는 안쪽에서 조금 (24, 15 %)만 줄고
바깥에서 줄지 않는다. 바깥 window의 결과는 빠진 표본이 커서 속도장의 검정이 아니다. z < 0.05 dipole 축은 Kalbouneh et al.의 축과
10도 안팎으로 가깝다. CF4와 CF4++ cube로는 겉보기 STF가 줄지 않고 커지며 (모든 window에서 노름 감소가 0 이하), 바깥 두 window에서는 cube의 dipole이 관측과 반대다. 이는 cube가 150 Mpc/h 밖에서 관측 window의 값과 다른 흐름을 갖기 때문이다. 같은 자료로 만든 장이 자료의 겉보기 계수를 재현하지 못하므로 cube는 속도 효과의 증거도 반증도 아니다. R104 기록의 CF4 cube 축 (SGZ, SGY, SGX)과 달리 실제 축은 (SGX, SGY, SGZ)다. R104의 낮은 상관 (0.09–0.18)은 이 축 해석에서 온다.
겉보기 STF를 정칙 균질 shear로 읽을 수 없다는 것은 R155의 결과이며 여기서 새로 시험하지 않았다.

**미해결.** real-space 2M++ 원본 격자 투영은 NOT_RUN이며 pvhub의 적색편이 공간판으로 대신한다 (지도 사이 차이가 추정값이다). CF4/CF4++ cube는 2M++의 대체가 되지 않는다 (아래 해석). 보정, 선택, 교차 공분산이 없다. chi^2 값은 서술용이며 보정된 유의도가 아니다.
Carrick 속도장을 받으면 `scripts/r108/cf4_2mpp_field.py`를 `--vext 0 0 0`으로 돌려야 한다. README는 V_ext가 이미 더해졌다고
쓰고, 기본값은 V_ext를 한 번 더 더한다. README는 "i running fastest"라 적으므로 `--axis-order zyx`도 알려진 구조로 확인해야 한다.

## J6. P4: 전파 dipole (SQ-RADIO, SQ-FRAME, V05, PHY-03)

**사실.** `radio_c1`은 R149 기록과 같다. `radio_racs`의 수치는 R108과 1e-9 안에서 같고, VOTable 파일과 캐시의 byte 해시는 바뀌었다.
`frame_registry`, `frame_lie`는 R149와 수치가 같다 (`frame_registry`는 실행 시간과 git 정보를 제외). 정칙 class의 |Q| <= 3.4e-5에 대한
d = b - (4/5) Q b 의 차이는 2.7e-5 이하다.
운동학 기대 대비 개수 dipole (`J6/RADIO_TABLE.json`, mono + dipole 적합, integrated 선택):

| 표본 | 진폭 | 기대 대비 | CMB dipole과의 각 | (측정 - 기대)의 Poisson chi^2 (3) |
|---|---|---|---|---|
| RACS 전체 mask | 0.0198 | 4.4 | 33도 | 27.4 |
| RACS, 유량 경계 1.5배 | 0.0203 | 4.3 | 30도 | 19.0 |
| RACS, NVSS mask 겹침 | 0.0200 | 4.4 | 34도 | 23.3 |
| NVSS 전체 | 0.0176 | 3.9 | 28도 | 17.1 |
| NVSS, RACS 겹침 | 0.0134 | 3.0 | 18도 | 6.5 |

**해석.** 두 표본의 dipole이 운동학 기대보다 크다. Poisson chi^2는 clustering, 계통, mask 항을 포함하지 않아 보정된 유의도가 아니다.
peak 선택이나 사중극을 더한 적합에서는 비가 2.9–5.7배, 각이 18–55도로 표본과 적합에 따라 달라진다 (`RADIO_TABLE.json`). 정칙 사중극에서 오는 보정은 설명이 되지 못한다.

**미해결.** null mock, 전파와 CF4의 공통 beta, 겹침 하늘의 교차 공분산. V06의 비식별성 진술은 바뀌지 않는다.

## J7. P6: l = 2 고유운동 (SQ-GAIA, K03, K05; K04)

**사실.** `gaia_replay` 최대 상대차 3.5e-14, `gaia_frame`과 `gaia_agn_split`은 참조 수치와 같다. AGN 대 비AGN 비교는 R106 표본 안에
비CRF3 표본이 없어 BLOCKED이다. redshift shell별 E형 l = 2 (`J7/GAIA_SHELL_E2.json`, patch jackknife):

| z | K_D (잠정) | tensor 노름 (uas/yr) | 성분 오차 rms | chi^2 (5) | 노름 / CMB 상한 (잠정) |
|---|---|---|---|---|---|
| 0.596 | 0.991 | 6.26 | 2.75 | 3.7 | 2.4e4 |
| 1.171 | 0.933 | 7.48 | 2.06 | 14.2 | 3.1e4 |
| 1.761 | 0.873 | 7.16 | 2.44 | 8.7 | 3.2e4 |
| 2.461 | 0.813 | 8.22 | 2.61 | 11.2 | 3.9e4 |

**해석.** 상한 (1.49–1.82e-4 uas/yr)보다 약 네 자릿수 위의 값과 오차다. 정칙 class의 검정이 아니고 null 검정의 감도 진술이다.
이 값이 우주론적 drift라는 근거가 없고, frame과 계통오차를 먼저 봐야 한다.

**미해결.** 비방사 관측량의 공분산과 여러 sector의 결합은 기존 작업이 하지 않는다 (K03, K05). D10 자료는 BLOCKED다.

## J8. 코드 확인 (SQ-NATIVE, B02, SQ-OPTICAL) — PROVISIONAL

**사실.** BASS 로컬 빌드와 R155 `RESULTS/` 비교: g_T, g_E 차이 최대 9e-9 (기준 1e-6), twist 템플릿 13개 배열 완전 일치 (기준 1e-6),
audit 최대 상대차 4.9e-11. 바이너리 SHA-256은 빌드 환경이 달라 다르다. R100 광선 추적 (48 rays, 작은 shear 1e-4): K_L, K_D와의 차이 최대
4.9e-6, 2.1e-6.

**해석.** R155의 BASS 결과가 로컬에서 재현된다.

**미해결.** BASS 갱신 뒤 다시 비교한다.

## 결함과 우회

- `scripts/r105/commander_transfer.py`의 `reduce_files`는 Commander 파일명과 METHOD에 고정돼 SMICA 등에 쓸 수 없다. 고치지 않고 같은 추정량을
  `scripts/r156/component_reduction.py`에 구현했다. 테스트는 `tests/r156`에 있다 (8개).
- `scripts/r108/cf4_2mpp_field.py`의 V_ext 기본값 (J5 미해결 참조). 고치지 않았다.

## 새 BASS 뒤 다시 실행할 목록

1. J2 전체 (16 설정 + n = 3 Nside 32 두 개). 2. J1 텐서 한계 (모든 bundle, L = 2–6). 3. J4. 4. J7 상한 비율. 5. J8. 6. 합성 재현.
