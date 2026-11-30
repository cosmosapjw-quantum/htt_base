# Exact-check reproduction

이 entrypoint는 완료된 HTT 전용 이론 루프의 유한 exact 검산을 새 디렉터리에서 재실행한다. 기존 저자 검산 **114개**와 이미 완료된 독립 검토의 유한 검산 **3개**를 구분해 집계한다. 새로운 수학 심사를 실시하거나 보편 정리를 유한 테스트로 증명하는 작업은 아니다.

## 실행 환경

Python 3.10 이상과 SymPy가 필요하다. 실제 패키징 smoke 실행 환경은 Python **3.12.14**, SymPy **1.14.0**이다. 표준 라이브러리 이외의 의존성은 SymPy뿐이며, 각 대상 script의 import 목록을 entrypoint가 확인한다.

```bash
python3 -m pip install sympy==1.14.0
```

설치할 환경은 사용자가 선택한다. Entry point 자체는 패키지를 설치하거나 시스템 환경을 변경하지 않는다.

## 실행

전달 패키지 루트에서 다음을 실행한다. `--output`에는 **아직 존재하지 않는 디렉터리**를 지정한다.

```bash
python3 reproduce_exact.py --output ../htt_exact_reproduction
```

기존 출력 디렉터리는 빈 디렉터리라도 거부한다. 재실행할 때는 다른 새 경로를 사용한다. 필요하면 각 script의 wall-clock 제한을 바꿀 수 있다.

```bash
python3 reproduce_exact.py --output ../htt_exact_reproduction_second --timeout-seconds 180
```

각 author script와 기존 reviewer script를 출력 디렉터리의 전용 하위 디렉터리로 먼저 복사한 뒤 subprocess argv로 실행한다. `--output`을 지원하는 세 script에는 새 JSON 경로를 전달하고, `__file__` 옆에 저장하는 나머지 세 script는 복사본 옆에만 출력한다. 원본 source와 기존 evidence JSON의 실행 전후 SHA-256도 비교한다.

## 실제 집계 대상

| 구분 | 원본 script | 유한 기록 수 |
|---|---|---:|
| 저자 | `math_identifiability/identifiability_exact.py` | 27 |
| 저자 | `math_moments/moment_exact_checks.py` | 27 |
| 저자 | `checks/htt_common_law_checks.py` | 24 |
| 저자 | `math_law_diagrams/law_diagrams_exact.py` | 28 |
| 저자 | `checks/statistical_methods_exact.py` | 8 |
| 기존 독립 검토 | `review/independent_checks.py` | 3 |

저자 합계는 **114**이다. 기존 독립 검토의 **3개**는 이 합계와 별도이며, 재실행 횟수를 더해 검증 수를 부풀리지 않는다. 코드 내부의 primitive assert 개수가 아니라 각 JSON의 named finite assertion record를 센다. 선언된 count만 믿지 않고 실제 record list 길이와 각 `passed` 값, reviewer의 세 named result, 프로세스 exit status를 확인한다.

## 결과 확인

`REPRODUCTION_RECEIPT.json`에는 다음이 들어 있다.

- Python·SymPy·platform 정보와 entrypoint SHA-256.
- 원본/복사본 script SHA-256, 실제 subprocess argv, 시작시각, runtime, exit status.
- 각 실행의 stdout/stderr 로그 경로·hash와 결과 JSON 경로·hash.
- 실제 저자 record 수와 기존 독립 검산 수, 결과 검증 상태.
- 원본 source 및 기존 evidence JSON의 실행 전후 hash 비교.

성공한 실행은 `status: completed_verified_finite_records`, `observed_author_records: 114`, `observed_existing_independent_checks: 3`, `original_sources_and_evidence_unchanged: true`를 기록하고 exit 0으로 종료한다. 실패·timeout·결과 누락·count 불일치는 해당 실행의 receipt에 보존하고 전체를 성공으로 표시하지 않는다.

## 과학적 의미와 한계

계산은 유리수 행렬, 정확한 다항식·로그 식, 명시된 유한 확률법칙과 경계 사례를 검산한다. 관측 quotient, convex dual, matrix-moment 실현, common-law completion, 깊이 coupling, tree gluing, cycle incompatibility, 통계적 law-region 등 **보편 명제의 근거는 별도 증명 문서**에 있다. 여기의 finite checks는 그 증명의 특정 identity·반례·경계 사례를 뒷받침한다.

실제 htt_base repository test suite, native solver, empirical dataset 분석, physical posterior, 실제 데이터의 confidence interval 또는 Bianchi family identification은 실행하지 않는다. 이미 완료된 독립 검토의 세 계산을 복제해도 새로운 독립 심사 pass가 생기는 것은 아니다. 데이터 의존성·물리적 anchor·source law·transport의 적용 조건은 본문과 project handoff의 계약을 그대로 따른다.
