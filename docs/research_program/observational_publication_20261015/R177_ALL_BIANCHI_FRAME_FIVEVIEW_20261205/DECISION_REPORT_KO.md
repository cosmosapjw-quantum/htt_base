# R177 연구 판정 — 일반 Bianchi, 물질 제약, 기존 5변수 프레임워크

기준일: 2026-12-05 KST. 실제 시작 커밋은 `bd6c8128ec99418c9cbec91bbe76088a695a3f4b`, tree는 `738e48b2e0df68dea52c6e4404006052314731f9`이다. 사용자가 전달했던 R174에서 머물러 있지 않았으며, R175의 공통 하늘 분석을 합친 R176 방법론 원고가 현재 기준이었다.

## 결론

이번에 중심으로 삼을 결과는 **같은 순간 광자 수송을 주는 Bianchi 기하의 모호성을 물질 조건과 시간 정보로 판별하는 정리**다. 기존 R69/R70/RKTE의 식과 코드를 직접 재사용해 모든 Bianchi 유형의 초기자료·제약·순간 수송을 구현했고, class A의 두 trace 가지가 허용하는 전단 시간미분 집합의 교집합을 정확히 판정하는 조건을 얻었다. 기존 5변수는 signed carrier x와 이에 의존하는 Q, Π, F, G_F로 사용했으며, 새 difference-body 물리 게이지와 유한 수송량을 연결했다.

독립 검토와 실제 실행은 조건부 수학·운동론 방법론 논문 후보를 지지한다. **결정적인 외부 최초성이나 독립적인 우주론 발견의 scientific novelty/significance는 아직 established가 아니다.** 행렬 부등식의 기반은 이미 알려져 있고, 현재 관측 지도는 정리에 필요한 전체 수송 연산자와 그 시간미분을 측정하지 않는다. 따라서 이번 결과를 관측된 Bianchi 유형 선택으로 바꾸면 안 된다.

## 기존 계보와 이번의 차이

| 기존에 있던 것 | 이번에 추가·실행한 것 | 유지해야 할 주장 범위 |
|---|---|---|
| R69의 일반 Lie 구조, Einstein 제약, tilt, kinetic gauge | 유형·metric stratum별 Codazzi rank, 고정 에너지·H의 dust flux 허용체와 구성, 16개 대표 검증 | 새로운 일반 Bianchi 방정식을 발견했다는 주장 제외 |
| R70의 E1/E2/B2 scalar streaming, trace N 비가시성 | 역상의 완전한 trace 자유도 정리, class B Jacobi 복원, class A의 signed Gauss 두 근, 실제 VIII/IX 쌍 | 전체 순간 연산자를 안다는 이론적 입력 |
| RKTE observer-adapted mass-shell Liouville와 frame horizontal term | 모든 type의 순간 scalar generator API, 정확한 Kasner finite G_F 및 rate 검산 | arbitrary-type 전역 Einstein–Boltzmann 적분기는 아님 |
| R69의 정확한 flux–stress radial Q | 곡률 두 가지의 물리 응력 차이에 대한 difference-body QΔ와 공통 shear-jet 존재 조건 | Qγ, QΔ, statistical Q의 몸체·법칙을 각각 표시 |
| R175/R176의 고정된 Planck·WMAP signed carriers | 공동 F, paired FFP conditional Π, Landau frame, 공유 VII_h perturbation | 5개 제품은 한 하늘; 합산 유의도 없음 |

RKTE는 이름만 인용하지 않았다. canonical Paper와 별도 mass-shell 문서, observer-sphere bundle, Kasner `simpson_oracle.cpp`의 실제 식을 확인했다. 식·파일·provider revision의 식별자는 `SOURCE_REUSE.json`에 있다. 명확히 식별되지 않은 별도 BHIF 자산의 내용을 대신 추정하지 않았다.

## 핵심 정리와 물리적 의미

N=N₀±tI, κ=8πG/c⁴, 동일한 정상계 에너지 ε>0와 플럭스 j를 고정한다. 이미 Gauss/Codazzi 조건을 만족하는 후보들에서

\[
d=\epsilon-|j|^2/\epsilon,\qquad
\Delta=2tN_0/\kappa
\]

라 두면, 두 기하가 **공통으로 허용할 수 있는 전단 시간미분 Y가 하나라도 존재할 필요충분조건**은

\[
\frac12\|\Delta\|_*\le d,
\qquad\text{즉}\quad
t\|N_0\|_*\le\kappa(\epsilon-|j|^2/\epsilon)
\]

이다. QΔ>1이면 두 가능한-Y 집합이 분리된다. QΔ≤1이면 교집합이 존재하지만, 주어진 Y가 그 교집합에 있다는 뜻은 아니다. 그 Y에 대해 기존 R69 Qγ를 각각 계산해야 한다. 등호는 일반적으로 singular beam 측도의 접촉이고, 매끄러운 양의 각분포를 양쪽에 요구하면 strict inequality가 필요하다. d=0, ε=0은 별도 경계다.

증명의 핵심은 알려진 PSD trace-norm 기하다. 이를 Bianchi 기하가 요구하는 응력 차이 및 Einstein shear 식에 연결한 것이 이번의 기여 후보다. 형식이 새로워 보인다는 이유만으로 새 통계방법으로 포장하지 않았다.

명시적 예는 N±ℓ₀=diag(−3,1,2)±5I/2다. +는 VIII, −는 IX이며 같은 R=−37/(8ℓ₀²)와 같은 순간 scalar streaming을 갖는다. σ=0, H=c/ℓ₀, Λ=0에서 κεℓ₀²=11/16이다. Y를 + 가지에서 등방 복사가 되는 값으로 정하면 − 가지는 Qγ=480/11이어서 실패한다. 사전 Gauss 허용 구간은 τℓ₀∈[229/96,371/144]이며 +5/2만 남는다.

이 낮은 에너지 예제에서는 IX가 복사뿐 아니라 **모든 total DEC completion**에서 배제된다. j=0일 때 π의 고윳값 폭이 2ε보다 크기 때문이다. 그러나 κεℓ₀²=14로 H를 조절하면 같은 IX 전단 jet가 적절한 평균압력에서 DEC를 만족하면서도 positive kinetic realizability에는 실패한다. 이렇게 물질 가정을 구분하는 반례를 같이 제공했다.

더 많은 시간 정보가 있으면 쉬운 경우도 있다. 전체 수송 연산자의 첫 시간미분을 알고 σ≠0이면 N₀ 진화식에서 τ를 직접 복원할 수 있다. 새 물질 판별 정리는 그보다 약한 shear-only jet 입력이나 σ=0인 경우의 의미를 분명히 해야 한다.

## 전 시간 반례와 물질 조건부 유일성 — 마지막 수정 결과

마지막 다섯 번째 수정에서는 순간 결과를 넘어서는 두 결과를 도출했다. 먼저 N̄±ℓ₀=diag(−3,1,2)±5I/2인 VIII/IX 공간에 A=t/t₀, t₀=ℓ₀/(3c)를 주면 모든 t≥t₀에서 동일한 정상계 균질 스칼라 광자 수송이 일어난다. 임의의 같은 초기 시험광자 분포에 성립한다. 총물질은 ε=395/(16κℓ₀²A²), p=−ε/3이고, 두 가지의 주압력은 각각 (−113,−209,−73)/(16κℓ₀²A²), (127,−289,−233)/(16κℓ₀²A²)여서 엄격한 DEC를 만족한다. 4차원 곡률 불변량 RμνR^μν/R₄²는 54451/156025와 77491/156025로 달라 국소 등거리 관계가 없다. 단, 총응력은 Einstein 텐서에서 정의한 보존되는 현상론적 물질원이다. 같은 미시적 물질 작용이나 Einstein–Vlasov 해를 구성한 것은 아니다.

둘째, 전체 스칼라 생성자 이력이 같은 두 class-A 기하의 trace가 다르면 δτdot=−Hδτ와 2δτσ=0으로부터 σ=0, N=(D+sI)/A가 따른다. 비등방응력을 별도로 보존되는 균질·무충돌·무질량 복사가 담당하고, 나머지는 정상계에서 등방적이라고 제한하면 A⁴D:π_rad가 보존된다. Einstein 식과 합치면 D≠0이고 A가 구간 안에서 두 값 이상을 취할 때 s=−2tr(D³)/tr(D²)가 필요하다. 따라서 이 물질 조건 아래서는 서로 다른 두 trace가 동시에 살아남을 수 없다. 조건을 통과한 기하의 해 존재는 별도 문제다. D=0, 상수 A, 상호작용 복사 및 일반 massive/anisotropic matter는 제외된다. 이 필요조건은 유한한 시간 구간에도 성립한다.

VIII/IX 예에서는 필요한 sℓ₀=18/7이어서 ±5/2 둘 다 탈락한다. 탈락하는 것은 그 비등방응력 전부를 무충돌 복사로 공급한다는 해석이며, 위의 DEC 배경은 그대로 유효하다. 독립 Koszul 접속 적분은 비주축 Jacobi-elliptic 궤도 두 개와 separatrix 하나에 대해 최대 방향 오차 1.12×10⁻¹³을 보였다. 생산 구현도 SI를 포함한 두 단위계의 12개 상태에서 최대 무차원 잔차 2.28×10⁻¹³으로 확인됐다.

이 결과에도 가까운 선례가 있다. Coley–McManus, eFLRW, Pailas–Christodoulakis는 무전단 비등방 기하와 물질의 조합을 다뤘으며, de la Cruz 등의 Euler–Nambu 연구에는 VIII/IX 사이의 동일 각운동이 이미 나타난다. 따라서 신규성 후보는 구체적인 4차원 반례와 물질 조건부 역문제 정리의 결합이다. 일반 무전단 배경이나 trace-shift 자체의 최초 발견은 아니다. 세부 증명은 THEORY.md §6.1–6.2, 독립 증명은 review/full_history/PROOF.md, 비교 원전은 literature/FULL_HISTORY_PRIOR_AUDIT.md에 있다.

## 5변수 프레임워크의 실제 사용

| 뷰 | 이번 구현 | 무엇을 주장하지 않는가 |
|---|---|---|
| x | 부호를 보존한 텐서·조화 계수, 정상계 flux/stress와 기하 | 양의 세기나 한 요약값으로 원장을 대체하지 않음 |
| Q | 기존 photon/kinetic moment gauge, 새로운 trace-d PSD difference-body gauge, 별도의 covariance norm | 서로 다른 Q를 하나의 물리량처럼 합하지 않음 |
| Π | 동일 역사적 SMICA 연산자의 FFP ID 짝수 training/홀수 calibration | 현 공통 마스크 5제품의 joint likelihood나 global discovery p-value가 아님 |
| F | 동일한 방향에서 5제품의 joint strict sign events | 주변확률 곱을 joint occupancy로 쓰지 않음 |
| G_F | 정확한 Kasner에서 유한 F(end)−F(start), rate와 endpoint jump를 함께 검증 | observer response나 임의 redshift slope를 physical G_F로 부르지 않음 |

관측자의 Lorentz boost와 물질 tilt도 코드에서 분리했다. 동일한 T의 관측자 성분은 크게 바뀌지만 Landau 압력비는 불변이다. 이 에너지 프레임은 geometric normal을 측정한 결과가 아니다. Type I의 single ordinary fluid tilt 금지와 multi-fluid counterflow 가능성, 모든 type에서 임의의 timelike observer 가능성을 각각 검증했다.

## 실제 로컬 분석과 최소 공개 입력

공통 N64 마스크 27,117픽셀에서 이미 고정된 다섯 제품을 공동 분석했다. 적합 상한 L=5/8/12에 따른 재구성 ℓ=2,3장의 부호 불일치 면적은 각각 약 6.60%/3.36%/1.80%다. 독립 longitude-root 적분은 약 6.62%/3.38%/1.81%를 주므로 추세는 안정적이고, 마지막 자릿수는 구적법에 의존한다.

과거 SMICA의 150 training/150 held-out FFP에서는 Q²=7.6589433, strict Π=132/150=0.88이다. 행별 boost tangent를 선형 대수적으로 제거하면 Q²=7.4509952, Π=111/150=0.74다. 그러나 최적 선형 β 계수는 관측행에서 약 0.0879, calibration에서 최대 약 0.904까지 가므로 실제 finite deboost로 해석할 수 없다. F 초과수 55/150은 별도 longitude-root 검산에서도 재현됐다.

추가 다운로드는 다음 두 파일, **총 410,127바이트**다. 원자료와 실행 환경을 구분했다. Lean 4.31 검증에 쓴 기존 로컬 mathlib archive 복원은 새 데이터 다운로드가 아니다.

| 입력 | 크기 | 역할 |
|---|---:|---|
| Planck PR3 R3.01 fiducial spectrum | 205,647 B | full-sky 이론적 reference metric; 실제 noise/joint covariance로 사용하지 않음 |
| 고정 commit의 McEwen VII_h 온도 모의 지도 | 204,480 B | 같은 masked operator를 통과시키는 독립 모델 fixture |

다운로드 코드는 `scripts/r177/acquire_minimal.py`에 있고 HTTPS, 바이트 상한, exact size, 고정 SHA-256, fixture의 Git blob identity, 스펙트럼 단위/열, FITS/NSIDE를 검사한다. 캐시 재실행은 새 바이트를 받지 않았다. 하나의 고정 VII_h 모형을 다섯 축소 지도에 공통으로 더하고 다시 적합한 결과는 coefficient-level 응답과 최대 7.1×10⁻¹¹ μK 차이로 일치했다. 이는 전체 detector/selection injection-recovery를 수행했다는 뜻이 아니다.

## 실행·수정·검증 상태

마지막 표적 테스트는 37개와 28 subtest가 통과했다. 초기 32개 테스트 실행과 마지막 추가 5개 테스트 실행을 모두 보존했다. 실제 geometry runner, historical-data runner, fixed-template controls, 획득 재검사, 그림 생성의 명령과 exit code는 `EXECUTION_RECEIPTS.json`, `EXECUTION_FINAL.json` 및 stdout/stderr에 있다. 독립 검토는 생산 코드와 다른 경로로 contour 면적, 픽셀 주입 QR, exact rational 예제, 경계 반례를 확인했다.

네 계산축은 동일한 A1–A4 성분 대수 계약을 각각 실제 실행했다: Wolfram Engine 15.0.0+xAct, SymPy 1.14.0, SageMath 10.9+Singular 4.3.2, Lean 4.31.0+일치하는 기존 mathlib. Lean은 11개 정리의 compile/reimport/axiom audit를 통과했다. **공식 `cas_gate run-adjudicate`의 종합 상태는 CAS_BLOCKED**다. Wolfram/SymPy/Lean은 공식 경로에서도 PASS였지만, 공식 `sage -c` preflight는 editable Meson 재생성에서 시간초과가 났다. 단독 Sage/Singular 검산의 실제 성공과 canonical 진입점 실패를 분리했다. gate를 수정하거나 예외를 사후 등록하지 않았다.

수정은 최대치인 다섯 묶음으로 닫았다. (1) 예제만 남던 주장을 sharp overlap 조건, 전체 generator time jet 및 DEC/kinetic 반례로 보강했다. (2) 작은 PSD margin을 좁은 구간으로 오판한 오류와 complex-input truncation을 수정했다. (3) G_F의 유한 정의·방출면 jump·tangent projection의 비물리적 크기를 복원/표시했다. (4) 작은·큰 에너지 척도와 거의 null인 flux에서 body 판정이 잘못되는 오류를 수정했다. (5) 엄격한 DEC의 전 시간 VIII/IX 반례와 무충돌 질량 없는 응력 아래의 trace 필요조건을 실제 구현·독립 검증했다. 추가 감사 반복을 예약하지 않았다.

## 다음 논문의 우선순위

1. 본문 중심은 `THEORY.md`의 inverse fibre, sharp overlap, temporal information 및 matter-class counterexamples로 고정한다. generic all-Bianchi forward equations와 photon moment cone은 선행 결과로 명시한다.
2. 기존 R176 contraction-geometry 원고와 이 결과를 억지로 하나의 관측 발견으로 합치지 않는다. 기존 원고는 보존하고, R177을 별도 조건부 이론/방법론 원고로 작성한다. 5제품/FFP/VII_h controls는 방법 검증 또는 부록으로 제한한다.
3. 출판 독창성을 더 강하게 만들 다음 계산은 **이미 해결한 massless 필요조건을 넘어서는 massive kinetic 또는 명시적 미시 물질원의 유한 이력**이다. 먼저 현재 정리를 원고로 수렴하고, 한 가지 물질 모형에서 이력의 존재 또는 배제 조건을 증명한다. 이미 완성한 현상론적 DEC 쌍과 massless trace 필요조건을 다시 해결 대상으로 돌리지 않는다. 같은 하늘에서의 새 카탈로그 피팅은 이 문제를 해결하지 않는다.
4. 공식 CAS 진입점의 Sage runtime를 정상화하고 계약을 그대로 재실행한다. 수학적 부등식이나 수용 기준을 바꿔서 환경 실패를 감추지 않는다.

현재 결과는 연구 방향을 원래의 수리·운동론·텐서 계보로 되돌리는 실질적 진전이다. 아직 보이지 않는 관측 입력을 만들어내거나, 알려진 수학의 재표현만으로 결정적 novelty를 선언할 근거는 없다. 다음 local agent는 이 분명한 claim contract에서 집필과 아직 남은 한 가지 물질모형 이력 질문을 진행하면 된다.
