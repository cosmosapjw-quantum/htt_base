# R155-CLOUD 결과: 60 노드 수렴 정리 (2026-12-01)

기준: htt_base `3a21b92c` (R154), BASS `4f429764`. BASS 쪽 커밋과 이론 문서는
`research/r155_cloud_convergent_closure/` (branch
`research/r155-cloud-convergent-closure-20261201`)에 있다. 이 문서의 수치는 모두 이
디렉터리의 JSON과 테스트 출력에서 옮겼다. 네트워크 전송은 없었고, 실제 자료는 이미
커밋된 축약본 (R149 `COMMANDER_INPUTS.npz`, P1 `paired_functional_arrays.npz`)만 썼다.
canonical DAG 상태는 바꾸지 않았다. 처분은 제안이고, 수용은 owner가 정한다.

## 1. 사실

### 1.1 환원 (BASS `THEORY.md`, `TRANSFER.json`)

곡률 1차에서 모든 Bianchi type의 정칙 이력은 한 trace-free 텐서의 사중극이다.
Delta T / T = g_T Sigma0:nn, E 텐서 = g_E Sigma0, B = 0, Sigma0 = -c_Sigma S(N_0, A_0).
solver와 코드를 공유하지 않는 ODE가 g_T = -1.861416, g_E = -6.843134e-3, c_Sigma = 0.5270688을
주고, solver (step 외삽)와 1.3e-5, 7.7e-7까지 맞는다. 열 type의 계수 폭은 2e-4 안이다.
다음 차수는 l = 3과 B에서 s의 1차 (0.55 s, 0.6-1.3 s), l = 4에서 s^2 (0.3-0.5 s^2)이다.

### 1.2 실제 Commander 사중극의 텐서 한계 (`COMMANDER_TENSOR.json`)

R105 추정량의 실수 l = 2 계수 15개 (T, E, B 각 5개), FFP10 쌍 300개.

| 양 | 값 |
|---|---|
| 현재 shear 노름 \|Sigma0\|_F, 95 %, T만, 평평한 텐서 prior | < 1.827e-5 |
| 같은 양, 평평한 노름 prior / 99 % | < 1.086e-5 / < 2.133e-5 |
| (sigma/H)_0, 95 % | < 1.29e-5 |
| T + E / E만 | < 1.836e-5 / < 4.27e-5 |
| 축대칭 모양 (type II, III), 95 % | < 1.539e-5 |
| 곡률 텐서 \|S0\|, 95 % | < 3.47e-5 |
| canonical scale 한계 (II, III, VI_0, VI*, VI_h(-0.25), IV, VIII) | 5.98e-3, 2.99e-3, 4.61e-3, 4.28e-3, 4.00e-3, 4.60e-3, 4.61e-3 |
| 교환 가능 개선 순위 (T / TE) | 287/301 / 277/301 |
| ln B (모든 prior 폭) | <= 0 (최대 -5e-4) |
| T-E 일관성 chi^2 (5) | 2.85 |
| tau +-2 sigma에 대한 한계 변화 | 1 % 미만 |
| 주입-복원에서 95 % 한계의 coverage | 1.0, 1.0, 0.987 |

잡음 없는 E 사중극이 있어도 텐서 오차는 2.7 % 줄 뿐이다 (6.505e-6 -> 6.327e-6). 한계는
온도 사중극의 cosmic variance가 정한다.

SMICA 사중극 (R149 `COMPONENT_FITS.npz`, 같은 추정량)을 넣으면 T만 1.8285e-5 (Commander
대비 +0.09 %), T + E 1.776e-5다 (`COMPONENT_CHECK.json`). SMICA 전용 simulation bank는
커밋돼 있지 않아 Commander bank를 조건부 기준으로 썼다.

### 1.3 bank 평균의 처리 (`NULL_TREATMENT.json`)

FFP10 쌍의 평균은 T에서 0과 맞고 (chi^2 7.8 / 5, 최대 1.7 표준오차), E와 B에서는 맞지 않는다
(chi^2 210, 2277; 최대 11.6, 38.6 표준오차). 301행 leave-one-out 순위:

| view | centred (R149) | about zero | free amplitude |
|---|---|---|---|
| B5 (upper count) | 1 | 14 | 10 |
| joint15 | 1 | 84 | 75 |
| T5 (upper / lower) | 287 / 15 | 292 / 10 | 291 / 11 |
| 일곱 view scan | 3 | 49 | 38 |

centred 열은 R149 `COMMANDER_RESULT.json`의 일곱 view score와 순위, 일곱 view scan 3/301을
그대로 재현한다.

### 1.4 1차 광학 (`REGULAR_OPTICS.json`, `htt/obsstat/regular_optics.py`)

d ln D_L = K_L(z) Sigma0:nn (관측 적색편이 고정), dn/dt = H_0 K_D(z) P Sigma0 n.
K_L(0) = -1, K_D(0) = 1. 정칙 이력에서 K_L은 -1.002 (z = 0.06)에서 -0.31 (z = 2.461),
K_D는 1.010에서 0.813이다. 정확한 null ray 계산과 2e-4 (거리), 2e-3 (drift)까지 맞는다.
1.2의 한계를 곱하면 z <= 2.461에서 거리지수 사중극 3.3e-5 mag 미만, 위치 drift
1.86e-4 micro-arcsec/yr 미만이다 (H_0 = 14.22 micro-arcsec/yr).

### 1.5 P1의 물리 anchor (`P1_ANCHOR.json`)

P1의 등록된 2048 draw (가중치 1/2048)를 P1 자신의 함수로 물리 anchor B_j = |K_L(z_j)| L에서
평가했다. 네 window 모두 score > 1인 질량이 1이다. 최소 score는 459 (95 %, 평평한 텐서
prior), 네 anchor 변형에서 393-772다. 겉보기 진폭 중 정칙 shear 몫은 0.22 % 이하다.
선언된 floor는 459 이상이어야 묶인다. 따라서 선언 범위 (0.1-1.5)에서 depth contrast는
단순 비율과 같다.

### 1.6 twisted 배경의 template likelihood (`TWISTED_SYNTHETIC.json`)

`htt/obsstat/lowl_template.py`와 `scripts/r155/twisted_limit.py`: 방향과 handedness를
자유롭게 둔 온도 pixel likelihood (N_side 16, l <= 47). 합성 하늘 (plateau spectrum
D_l = 1000 uK^2, band mask, f_sky 0.81, null 24개)에서 검증했다. 실제 하늘의 결과가 아니다.

| n (h = 0) | 0.05 | 0.1 | 0.2 | 0.4 | 0.8 | 1.5 | 3 |
|---|---|---|---|---|---|---|---|
| 기대 shear 노름 한계 (95 %, 중앙값) | 1.74e-5 | 1.71e-5 | 1.62e-5 | 1.35e-5 | 2.2e-6 | 7.5e-7 | 2.3e-7 |
| 주입 신호 coverage | 1.00 | 0.96 | 1.00 | 0.96 | 0.96 | 1.00 | 1.00 |

template의 홀수 m 비율은 2e-19 이하다 (twist 축 둘레 반 바퀴 대칭). n = 3은 축 격자
상한 (N_side 16)에 걸려 `grid_resolves_template = false`다.

### 1.7 60 노드 처분 (`NODE_CLOSURE.json`)

노드 60, edge 129, 새 노드 0, canonical 상태 변경 0.

| 처분 | 수 | 노드 |
|---|---|---|
| unchanged_completed | 18 | E0-E3, X01-X03, S01, L01, L02, H01, H03, V01-V03, B01, K01, K02 |
| acceptance_review | 11 | SQ-P1-ANCHOR, S02, S04, SQ-CMB-NULL, L03, L04, SQ-NATIVE, B02, B03, B04, SQ-OPTICAL |
| local_data_analysis | 13 | S03, SQ-CF4, H02, H04, H05, SQ-RADIO, SQ-FRAME, V05, SQ-GAIA, K03, K05, PHY-03, PHY-07 |
| ceiling_closed | 9 | SQ-PHOTON-FLUX, SQ-LIE-FLUX, V04, K04, PHY-01, PHY-02, PHY-04, PHY-05, PHY-06 |
| not_needed_for_result | 1 | SQ-CROSS-COV |
| drafting | 8 | S05, S06, L05, L06, H06, V06, B05, K06 |

### 1.8 자료 준비 (`DATA_PREPARATION.json`)

내려받을 것은 둘이다: Planck PR3 best-fit theory spectrum 표 (twisted likelihood의
fiducial C_l), 2M++ 속도장 (CF4 공분산). NPIPE/SRoll2 l = 2 편광과 FFP10 전체 해상도
지도는 필요 없다고 적었다. 이 round에서 내려받은 것은 없다.

### 1.9 테스트

htt_base `tests/r155`: 51 pass (사중극 추정량 28, 광학 11, template likelihood 12).
BASS: 41 suite, 327 pass, legacy identity 14/14.

## 2. 해석

- 정칙 균질 class 전체가 CMB 온도 사중극 하나로 묶인다. 그 한계는 CF4의 겉보기 진폭보다
  2.6 자릿수 이상 아래이고 (1.5), 위치 drift와 거리지수 ceiling은 1.4의 값이다. P5가 중심
  결과이고, P1은 물리 ceiling을 얻으며, P3, P4, P6는 이 class에 대해 자료 주도 null test가
  된다.
- R149의 B 순위 1/301은 bank 평균과의 불일치다. 평균을 nuisance로 두면 일곱 view scan이
  38/301-49/301이다. l = 2 편광에서 이상을 말할 근거가 없다. bank 평균이 생기는 원인
  (고정된 fiducial 하늘에 대한 end-to-end simulation의 반응)은 Planck 2018 문서에 기댄
  해석이고, 여기서 따로 검증하지 않았다.
- CF4의 겉보기 STF는 정칙 균질 shear일 수 없다. 남은 설명은 peculiar velocity, 비균질성,
  tilt, survey 계통오차다.
- twisted regime에서는 같은 현재 shear가 더 큰 온도 신호를 만든다 (n = 3에서 T rms /
  shear가 n = 0.05의 18배). 그래서 한계가 강해진다. Saadeh et al. 2016의 정칙 텐서 한계
  1.0e-6 (twist 자유)과 같은 크기 영역이다. 정의가 같은지는 확인하지 않았다.

## 3. 미해결과 한계

- 범위는 정칙 균질 class다. tilt, vorticity, decaying mode, 비균질성은 다루지 않았다.
- 1.2의 한계는 R105 축약 (l <= 256 kernel)에서 나왔다. SMICA 전용 bank와 정확한 kernel로
  local 재현이 필요하다.
- 1.6은 합성 검증이다. 실제 지도와 Planck fiducial spectrum으로 local에서 돌려야 결과가
  된다. fiducial C_l을 고정한 것도 가정이다.
- novelty는 판정하지 않았다. 비교 대상은 Saadeh et al. 2016, Pontzen & Challinor 2011이다.
- 독립 세션 리뷰가 없었다. `NATIVE_PINS.json`의 `review` 항목 참조.
- R154 감사 A2, A4, A8과 A1의 Saha 상수는 다루지 않았다 (BASS `THEORY.md` Phase 10).

## 4. 재현

```sh
export PYTHONPATH=.:htt:htt/src
R=docs/research_program/observational_publication_20261015
python3 -m pytest tests/r155 -q -p no:cacheprovider
python3 -m scripts.r155.commander_tensor --commander $R/R149_SCIENCE_COMPLETION_BRIDGE_20261130/COMMANDER_INPUTS.npz \
    --transfer $R/R155_CLOUD_CONVERGENT_CLOSURE_20261201/TRANSFER.json \
    --p1-arrays $R/CONTINUATION_20261018/P1/results/paired_functional_arrays.npz \
    --twist $R/R155_CLOUD_CONVERGENT_CLOSURE_20261201/TWIST.json --output-dir NEW_DIR
python3 -m scripts.r155.null_treatment --commander $R/R149_SCIENCE_COMPLETION_BRIDGE_20261130/COMMANDER_INPUTS.npz --output NEW.json
python3 -m scripts.r155.regular_optics --history REGULAR_HISTORY.json --tensor COMMANDER_TENSOR.json \
    --p1-arrays $R/CONTINUATION_20261018/P1/results/paired_functional_arrays.npz --output NEW.json
python3 -m scripts.r155.p1_anchor --tensor COMMANDER_TENSOR.json --optics REGULAR_OPTICS.json --output NEW.json
python3 -m scripts.r155.twisted_limit --templates TWIST_TEMPLATES.npz --twist TWIST.json --synthetic \
    --n-sim 24 --axis-nside-cap 16 --output NEW.json
python3 -m scripts.r155.node_closure --dag $R/R78_UNIFIED_SCIENCE_DAG_20261119/INTEGRATED_DAG.json \
    --record-dir $R/R155_CLOUD_CONVERGENT_CLOSURE_20261201 --output NEW.json
```
