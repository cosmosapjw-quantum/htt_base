# R153-CLOUD 결과 기록: 정칙 초기 자료, 질량 있는 종, 재결합 이전 시작

이 디렉터리는 클라우드 세션의 native Rust 개발 기록이다. 과학적 의미와 수치의
소유자는 BASS/REC/REI 코드, 테스트, 계약 문서이며, 이 기록은 그것을 가리킬 뿐
권위가 아니다. pin과 해시는 `NATIVE_PINS.json`, 로컬 에이전트 작업 지시는
`LOCAL_AGENT_HANDOFF.md`, 유도와 검증은 BASS
`research/r153_cloud_regular_massive_sky/` (`THEORY.md`, `README_KO.md`, `RESULTS/`)에 있다.

## 사실

- BASS `bf6de53` (코드 커밋 `9300e5d`, base `3382562`, R118-C4AS): 초기 자료 계약 `bass.initial/1`
  (`--initial`), 모든 Bianchi type에 같은 식으로 적용되는 정칙 모드
  Sigma = -c_Sigma(y, f) S(N, A), 운동량 구속 closure `check | shear | balance X`,
  질량 있는 무충돌 종 (`--massive-species`), `solve_extended`. 기존 진입점은 그대로다.
  `cargo test --release --locked` 326 passed (기준선 302). R153 이전 CLI 14개 경우의
  모든 출력 파일이 부모 커밋 바이너리와 byte-identical.
- REC `b4e5017` (base `237721a`): `saha`와 `rec_early_history` (z > 8000 Saha, 아래는
  HyRec 이력 그대로). Saha - HyRec은 z = 8000에서 -8.6e-9. 150 passed.
- REI `bf254ce` (base `974d430`): `bass_ionization --f-he`, 헬륨 규약 차이 보고
  (REC 0.08188 대 AX08 0.08130; 기본값이면 표의 Saha 고원과 z = 0 끝이 1.17e-3 다름).
  358 passed.
- z = 1e5에서 0까지: Thomson 깊이 합 1.95e4, 1280 step 20초, type과 h 보존, Gauss
  잔차 2차 수렴 (1536 step 8.0e-6, 3072 step 2.0e-6), Codazzi 3e-15 이하.
- 시작 시각 사다리 (z = 1e5 정칙 이력 대비, l = 2..32, 성분별 상대 차이): 온도
  모드는 어떤 시작에서도 3.6e-4 이하. E, B는 z = 1100 shear 0 시작에서 0.68,
  z = 3000 shear 0에서 2.9e-2, 정칙 시작은 z >= 1500에서 1e-4 이하, z = 1100에서 0.37.
- 12개 type 정칙 atlas (z = 1e4 -> 0, 회전된 대표): I와 V는 반올림 수준 (정확히
  FLRW), 나머지는 max abs a_lm 4e-5 - 4e-4; rays와 harmonic의 T 모드 차이 1e-10 - 1e-9.
- 질량 중성미자: H(z)가 Friedmann 구적과 2차로 수렴 (2048 step 1.5e-6), 0.06 eV
  상태의 오늘 Omega 1.4201e-3이 독립 구적과 -2.6e-6. VII_0 C_2^TT는 질량 0 대비
  0.9933 (0.06 eV 한 상태), 0.9659 (0.1 eV 세 상태).
- 긴 적분에서 Raychaudhuri 팽창식은 Gauss 잔차 3.8e-2 (z = 1e4 -> 0), gauss-reduced는
  1.2e-5.
- `BianchiGroup::classify`가 작은 구조 상수 (노름 2e-5)의 VII_h를 VI*_{-1/9}로
  표시하던 것을 고쳤다. 표시만 바뀌고 수치 경로는 그대로다.
- push 상태: 기록 작성 시점에는 로컬 커밋만 있었고, owner 승인 뒤 2026-11-30에 네 브랜치를
  push했다 (force 없음, main 변경 없음; `NATIVE_PINS.json`).

## 해석

- 온도 비등방은 늦은 시각의 shear가 만들고, 편광은 decoupling과 재이온화 시각의
  quadrupole이 만든다. z = 1100에서 shear 0으로 시작한 실행의 T 모드는 정칙 이력과
  4e-4 안에서 같지만 E와 B는 초기 선택에 좌우된다. 임의 shear로 시작한 실행은
  (초기 shear - 정칙 shear) 크기의 비정칙 모드를 담는다. 그 기여는 그 크기에
  비례하며 이 라운드에서 따로 재지 않았다. 초기 shear가 곡률이 정하는 값보다 훨씬
  큰 실행은 감쇠 모드가 지배하는 다른 모형이다. 편광을 쓰는 분석은 정칙 시작
  (z_i >= 3000, 기본 1e4 - 1e5)으로 다시 만들어야 한다.
- 이른 slice에서는 구조 상수가 작아 shear가 순 운동량을 실으려면 O(1)이 된다.
  정칙 상태에서는 곡률 차수에서 종별 flux가 생기지 않으므로, 이른 시각의 tilt는
  순 flux 0의 상대 속도 모드다 (`codazzi balance`). CDM 상대 속도는 1/a로 준다.
- 위 수치는 한 이력의 결정론적 template이다. 관측 자료와의 비교가 아니다.

## 미해결

- 정칙 상태의 1/tau' 차수 (재결합 안쪽 시작), stiffly accurate Thomson cell
  (tight coupling 구간 shear 원천의 0.024 d_eta 잔여), 곡률 2차와 class B의 줄지 않는
  tilt, 질량 종의 matched 기준 팽창 반영, REC/REI 헬륨 규약 통일, z < 4 재이온화 꼬리.
- 독립 리뷰는 하지 않았다 (같은 세션의 재검토뿐). 로컬 F0 단계에 맡긴다.
