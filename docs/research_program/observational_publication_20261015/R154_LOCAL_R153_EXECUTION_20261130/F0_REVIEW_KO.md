# R154 F0: R153-CLOUD 독립 읽기 리뷰

대상: BASS `3382562..bf6de53`, REC `237721a..b4e5017`, REI `974d430..bf254ce`.
리뷰어는 R153 코드를 쓴 클라우드 세션과 다른 로컬 세션이다. 식은 R153 코드를 호출하지
않는 별도 계산(`scripts/r154/f0_independent_checks.py`)으로, 경계 동작은 핀 바이너리
실행(`scripts/r154/f0_edge_probes.py`)으로 확인했다.

## 항목별 판정

| 항목 | 확인 방법 | 결과 |
|---|---|---|
| (a) 기본 경로 연산 순서 | `source`, `evolve_cell`, scale match, coflow 조건 diff 읽기 + V1 | 새 항은 `+ 0.0`과 빈 목록뿐. 14/14 명령의 모든 파일 byte-identical |
| (b) `regular_coefficients` | DOP853 (rtol 1e-13), sigma/k 변수로 다시 적분 | c_Sigma 차 -6e-12, r_Psi 차 3e-11. 극한 1/(3+4f/5), 1/2, 2/5, 1 일치. pi/E = -(8/15) Psi 확인 (잔차 9e-6 = 진폭 1차 비선형) |
| (c) Codazzi 부호와 정규화 | 무작위 Jacobi 대수 500개에서 d/deta(3 Omega F - L(Sigma)) | 채택 부호에서 최대 7.8e-16, 반대 부호에서 최소 4.9e-2. Gauss 전파 1.4e-10 (유한차분 한계). L(S) = 0: 7.6e-16 |
| (d) 입자 법칙 | 운동량 공간 발산 유한차분 | -3 + 2 v A.e와 8e-11. screen 초기화 shift = Theta, area = 3 Theta, 초기 에너지 정규화는 읽기로 확인 |
| (e) balance closure | 속도 3e-4 - 0.9, 운반체 4종, z = 1e5와 3000 | 수렴 2 - 34회, 초광속 해는 거부. 상대론적 속도에서도 1e-15 정지 조건이 걸리지 않음 |
| (f) 화면 있는 LoS와 거부 | 세 spectral replay에 비등방 화면 | 세 경우 모두 거부 |
| (g) 라벨 소비자 | `lie_type_initial/final`을 읽는 파일 전부 (R111, R114, R120-R134, R145, R146, R150) | 모두 기대 라벨과 비교하는 검사뿐이고 수치 경로 없음. 기록된 계획점 중 class B의 가장 작은 초기 노름은 1.41e-4 (R121 l01)라서 바뀐 판정 구간(약 1e-4 아래)에 들어가는 점이 없다 |
| (h) Saha | CODATA 상수와 brentq로 독립 풀이 | z = 1e5: 0, 2e4: 4e-16, 1e4: 1.5e-11, 8000: 3.5e-9 (H 이온화 에너지 환산질량 차). 통계 인자 1, 4, 1 확인. 8000에서 이력을 그대로 잇는 join 확인 |

## 지적

| ID | 정도 | 내용 | 처리 |
|---|---|---|---|
| F0-1 | 중 | `codazzi check`의 허용치 1e-13과 solver 게이트 1e-10은 절대값이다. z = 1e5 slice에서는 abs(N) abs(Sigma)가 1e-14 이하라서 L(Sigma) != 0을 100 % 어긴 shear (abs Sigma <= 1e-9, 정칙 shear 7.7e-11보다 큼)가 통과한다. 실제 위반량은 3 Omega F 단위로 1e-13 이하라 물리적으로 작다 | BASS R154 커밋: 모든 종이 대칭으로 flux 0이면 abs L(Sigma) <= 1e-2 abs(N) abs(Sigma) (+ 반올림 바닥)를 추가로 요구. 거부만 늘리는 검사이고 기존 시험은 그대로다. 327 passed, V1 14/14, 정칙 atlas 108개 파일 byte-identical, 12개 type의 진화된 shear 재시작 통과. 첫 초안은 type V의 반올림 shear (1e-16)를 잘못 거부해서 커밋 전에 바닥항을 넣었다 |
| F0-2 | 하 | 정칙 시작의 z 하한 (3000 권장, 1500 금지)을 코드가 막지 않는다. z = 1100, 50도 받는다 | 문서 규칙으로 둔다. `chain` 단계가 z = 1100 재시작을 대조군으로 쓰므로 거부하면 재현이 깨진다 |
| F0-3 | 하 | `final_state.txt`의 n, a, shear 행은 `--initial` 형식과 달리 `key=` 꼴이라 그대로 넣을 수 없다 (HELP는 재사용 가능하다고 적음) | 기록만 |
| F0-4 | 하 | 질량 종은 `radiation-total` 틀과 matched 기준 팽창에서 빠지는데 run.txt에 표시가 없다 | R153 T4와 같은 항목. 기록만 |
| F0-5 | 정보 | 인수인계 C2는 이전 template이 z = 1100 부근에서 시작한다고 적었으나, 기록된 R119-R151 계획은 모두 z = 1600에서 시작한다 | 저장소 기록을 따름 |
| F0-6 | 정보 | 재현용 checkout은 BASS에서 `generated/`, `runtime/`, REI에서 `docs/fastest_track_chat`, `configs`, `research/flrw_covariant_transport_20261015` 등을 요구한다 (README에 없음) | 기록만 |

막는 결함은 없다. F1-F3이 끝난 뒤 네 저장소에 `--no-ff`로 병합했다.
