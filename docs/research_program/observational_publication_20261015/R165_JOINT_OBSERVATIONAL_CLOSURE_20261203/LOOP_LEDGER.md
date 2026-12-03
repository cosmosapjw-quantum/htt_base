# R165 R1–R10 / C1–C10 실행 원장

기준일2026-12-03 Asia/Seoul. 시작 commit `2da8f5a1879fa1eda58fc5e281150c936abd879f`. 과학적 주장과 구현의 완료는 별도로 기록한다. 이론 원고·BASS와 새 관측자료 취득은 제외한다.

## 이론 연구 10단계

| 단계 | 실제 수행 | 증거·결론 |
|---|---|---|
| R1 질문·scope | 기존 local 자료로 apparent low-order anomaly와 shared response/selection/covariance를 구분하는 질문 고정 | `THEORY_AND_CONTRACT.md`; positive discovery를 acceptance로 삼지 않음 |
| R2 근거 재사용·문헌 | 현재 repo/branch/DAG/CF4 owner 확인, 기존 데이터 inventory, Exa·SciSpace·Parallel 및 primary sources 대조 | `CROSS_DATA_INVENTORY.md`, `LITERATURE_REVIEW.md`,24-source ledger |
| R3 가정·법칙 | known Gaussian/estimated covariance, conditional survey law, source/calibration overlap 분리 | `STATISTICAL_DERIVATION.md`, claim ledger |
| R4 estimand | same-source four-band contrast, velocity endpoint magnitude, paired map difference, parent-aware mock statistic 정의 | `THEORY_AND_CONTRACT.md`의 formula-to-code 계약 |
| R5 유도 | envelope domination·least-favourable witness, Wishart F, Gaussian Schur prediction, spectral cancellation/curvature, common block covariance 유도 | 수식·단위·부호·경계가 각 source와 연결됨 |
| R6 독립 검산 | Wolfram/SymPy/SciPy 통계식 확인과 별도 reviewer의 linear algebra·source-law 검토 | `STATISTICAL_DERIVATION.md`, independent review records; 원정리와동형확인168cases |
| R7 판별 계산 | 원자료·local reductions에 실제 exploratory matching/CV/paired difference 실행 | 초기 favorable·unfavorable 결과 모두 보존; final production과 구분 |
| R8 신규성·반론 | Hanebeck–Horn 선행에 따라 new-theorem priority 철회, conditional prediction과 cosmic detection 분리 | `LITERATURE_EQUIVALENCE_CHECK.json`, `CLAIMS.json` |
| R9 계산 계약 | source SHA, coordinate/units, matched IDs, nuisance/holdout, test conditions와 실패 상태 고정 | `THEORY_AND_CONTRACT.md`, 각 implementation module |
| R10 이론 종결 | 가능한 관측 질문을 구현으로 인계; missing physical law는 typed unresolved로 보존 | 원 contract 및 아래 C-stage 실행; 강한 no-go theorem은 주장하지 않음 |

추가 사용자 지시로 기존 외부 코드·미분석 local 자료도 고려했다. 이 확장은 동일한 observational question 아래 CAMB velocity component와 기존 SDSS N-body parent/view 분석으로 구체화했다. 해당 유도·단위·입력 계약은 `EXTERNAL_CODE_PROVENANCE.md`와 `INDEPENDENT_ADDED_REVIEW.md`에 있다. 별도 이론 원고 또는 solver 개발로 범위를 넓히지 않았다.

## 코딩 연구 10단계

| 단계 | 실제 수행 | 검증·산출물 |
|---|---|---|
| C1 baseline·보존 | canonical checkout, branch/HEAD, 원래15tracked dirty paths/hash 저장 | outside-repo `STATE.json`; final manifest에서 모두보존 |
| C2 식–코드 추적 | derived/known formulas를 scripts/r165의 실제 연산에 연결, 기존CF4 owner/inputs 재사용 | exact source hashes와 source-law metadata |
| C3 안정적 수치법 | Cholesky/Schur, PSD checks, cancellation-free zero-velocity endpoint, normalized directional statistic, stable tail log-CDF | tight tests를 느슨하게 바꾸지 않고 표현식을수정; illegal covariance는 실패로 유지 |
| C4 실행 설계 | core1thread/CAMB2threads, 고정seeds, existing interpreters, bounded original/local reductions | 새설치/관측다운로드없음; 기존optionalABIwarning로그보존 |
| C5 구현 | calibrated_stats, MC, Pantheon, radio, Planck, SDSS, CAMB, source_audit, integration, runner 구현 | `scripts/r165/`; 위임작성 source를 root만 production 반영 |
| C6 의미 검증 | known limits, matching/ID, CID nonleakage, Schur conditioning, covariance kernels, rank calculations, survival/gradient | 최종34scoped tests 실제통과; 독립QR/Cholesky/적분검토별도 |
| C7 실제 실행 | 최초 core+SDSS/CAMB/sourceaudit7analyses+tests, 이후scatter/truncated/integration 포함11jobs | `RUN_MANIFEST_PASS1.json`, `RUN_MANIFEST.json`; 실제exitstatus기록 |
| C8 비교·감도 | radii/cuts/block resolution, prior/nuisance/radial splits, kcut·matched diagonal, same-parent controls, all-foldscore집계 | unfavorable cases 보존, universalinflation/transport반론을실제계산 |
| C9 독립 검토 | 원core, 추가CAMB/SDSS, 최종probability/integration/runner의별도검토 | `INDEPENDENT_CORE_REVIEW.md`, `INDEPENDENT_ADDED_REVIEW.md`, `INDEPENDENT_FINAL_REVIEW.md` |
| C10 종결·인계 | 결과·claim ledger·수정원장·완전한localagentprompt, 범위한정Gitpublication | `RESULTS_KO.md`, `CLAIMS.json`, `REVISION_LOG.md`, `LOCAL_CODING_AGENT_PROMPT.md`; exactfinalcommit은Git및최종응답 |

첫 계산 package를 닫은 뒤 적대적 검토에서 count transport 반론을 받아 두 substantive 수정 round를 수행했고 최종 C9/C10 packaging에 반영했다. C10의 Git seal은 최종 수정과 검증 뒤에 이루어진다. 처음부터20단계가 모두완료됐다고 소급하지 않는다.

## 루프 후 적대적·근거 감사와 종료

독립 검토는 raw source/implementation 검토와 novelty/claim 검토로 나누어 수행했다. `ADVERSARIAL_NOVELTY_REVIEW.md`는 긍정적 측정과 실패 조건을 동시에 평가한다. 사용자상한5회 가운데 substantive 수정은 **2회**이며 나머지를 채우기 위한 반복은 하지 않았다. 상세는 `REVISION_LOG.md`.

종료 판정:

- Implementation and scoped numerical validation: 완료.
- Same-source radio empirical measurement: supported, conditional.
- Universal count transport: 지지되지않음.
- Independent CF4/Pantheon confirmation 및 실제residualcovariance: unresolved.
- Complete Planck foreground null: unresolved.
- General covariance theorem priority: known prior result로수정.
- Decisive new cosmological novelty/significance: not established.

이것은 모든 가능한 물리학을 배제하는no-go가 아니다. 이번 local input·estimand·frozen family에서 허용되는결론을 명시적으로종결한것이다.
