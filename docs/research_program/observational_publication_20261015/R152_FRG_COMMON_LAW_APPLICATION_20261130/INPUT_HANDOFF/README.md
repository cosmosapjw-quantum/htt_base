# HTT_BASE FRG–DAD theory handoff — 2026-11-30

이 패킷은 htt_base에만 적용하는 **단일 이론 연구 루프 R1–R10**의 완결 결과다.
진행 중 추가된 확률분포 diagramm/connection 요청도 같은 루프에 포함했다.

## 먼저 읽을 파일

1. `HTT_BASE_FRG_THEORY_HANDOFF_20261130.md`: 연구 요약, 가정과 결론, 전체 증명 부록, 문헌, 현재 프로젝트 대응을 포함한 완전본.
2. `HTT_BASE_STATISTICAL_LAW_DIAGRAMS_20261130.md`: 확률법칙/허용 법칙 집합, stochastic connection, 5변수의 공동 통계분석에 집중한 문서.
3. `HTT_BASE_LOCAL_HANDOFF_20261130.md`: 실제 프로젝트를 이어받을 사람이 사용할 consumer mapping, 새 모듈 후보, 입출력과 판별 fixture.
4. `HTT_BASE_THEORY_CONTRACTS.json`: 위 제안의 기계 판독용 계약. 기존 API나 실행 가능한 production JSON schema를 뜻하지 않는다.
5. `README_REPRODUCE.md`: 정확한 유한 계산을 새 출력 디렉터리에서 재현하는 방법.

기준 commit은 `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`다. 실제 읽은 파일의
blob identity와 범위는 `source_work/source-provenance.json`에 있다.

## 근거의 위치

- `math_identifiability/`: nuisance quotient, BLUE, compatible-fiber bounds 및 정확한 유한 예.
- `math_moments/`: singular matrix-moment realization, connection, full finite-carrier ambiguity.
- `math_law_diagrams/`: conditional kernels, tree/cycle 접합, memory와 depth coupling.
- `STATISTICAL_METHODS.md`, `COMMON_LAW_AND_LIKELIHOOD.md`: law-region inference, partial mass, likelihood/functional error.
- `checks/`, `computations/`: 실제 계산 코드·출력·실행기록. 실패한 checker 시도와 수정 결과도 함께 보존했다.
- `review/`: 한 차례 독립 논증 검토, 검토한 문서의 byte identity, 별도로 작성한 세 계산.
- `inputs/`: 이번 확장의 기준이 된 이전 FRG–DAD 및 HTT 자료.
- `R1_R10_CLOSEOUT.json`: 이번 루프의 결과와 남아 있는 실제 물리 입력.
- `MANIFEST.sha256`: 패킷의 파일 내용 확인용 checksum.

저자 계산은 총114개 named exact record, 별도 검토 계산은3개 그룹이다. 이 수는
보편 정리의 개수나 실제 저장소 테스트의 개수가 아니다. 정리는 본문의 증명으로,
유한 계산은 해당 명시적 입력에서의 정확한 식별 예·반례로 뒷받침된다.

## 적용 경계

이론에서 사용하는 확률법칙 P와 PSD coherency 측도 M은 서로 다른 타입이다.
현재 signed Q_sigma, sector F, physical F_nu, path G_F와 Π law-functional의
의미를 유지한다. 물리 response·공통 covariance·anchor·support·sampling law는
실제 프로젝트 입력으로 제공해야 한다. 현재 working draws에 관측 confidence를
임의로 부여하지 않았다. 저장소 파일을 변경하거나 관측 inference를 실행한
산출물이 아니라, 그런 적용이 검토 가능하도록 구체화한 이론 전달 문서다.
