# R171 이후 local coding agent 인계

## 목표와 시작점

htt_base에서 다음 논문의 관측·통계 연구를 이어가라. 이번 목표는 **기존 외장하드의 raw distance-indicator 자료로 CF4 source pattern의 calibration/selection 불확실성을 제약하여, R171의 예측 전송 판정을 실제로 개선할 수 있는지 결정하는 것**이다. 단순한 추가 STF fit, 반복 감사, 같은 문헌 재검색으로 대체하지 말라.

Repo: `/home/cosmosapjw/Dropbox/bianchi/htt_base`
Branch: `research/r162-frg-observable-closure-20261202`
R171 시작 commit: `9874d2b15f82ab663936173b66c8c92710de3ac9`.
현재 R171 commit은 이 프롬프트와 함께 제공된 commit 및 `git log -- scripts/r171`로 확인한다. 최신 HEAD를 추측하지 않는다.
결과 폴더: `docs/research_program/observational_publication_20261015/R171_CF4_SN_METHOD_TRANSPORT_20261204/`.

우선 `AGENTS.md`, `BASELINE.json`, `RESEARCH_REPORT_KO.md`, `THEORY_CONTRACT.md`, `INDEPENDENT_REVIEW.md`, `LITERATURE_REVIEW.md`, `R171_RESULTS.json`, `R171_FOLLOWUP_RESULTS.json`, `R171_UNCERTAINTY_RESULTS.json`, `LOOP_RECORD.json`을 읽어라. 실제 입력 identity가 같으면 완료한 검증을 재사용한다.

## 범위

- 새 관측자료 다운로드 금지. 이미 있는 외장하드 자료 및 그로부터 만드는 계산·mock만 허용한다.
- R165–R170 전파 논문, BASS/native solver, 기존 이론 원고, R78 과학 DAG는 보존한다.
- 새 원격 worktree/clone을 만들지 않는다. 기존 checkout, 단일 production writer, 별도 read-only reviewer를 쓴다.
- 기존15개 tracked dirty 파일은 `BASELINE.json`과 비교해 보존한다. `git add -A`, reset/clean/force-push/main merge 금지. 검증된 새 작업만 현재 research branch에 scoped commit/push한다.
- 새로운 package는 기존 R번호 충돌을 확인한 후 생성하라. 이 연구를 또 전체60-node science DAG의 START로 승격하지 말라.

## 이미 확정한 결과

CF4 owner release는 `scripts/cf4_release.py`, EDD `edd_20261201`이다. 구 VizieR35970군은 역사재현 전용이다.

- selected35932; SNIa 포함854군 제거; noSN FP-only26799, TF-only7679, bridge571.
- 주 공통범위 .023<zCMB≤.05, NSIDE2,47cells: FP4817, TF2222, Pantheon239행/196CID.
- TF 고정예측 CID score−28.4126, FP+0.9307. bulk추가 TF−19.2006, FP+0.4174.
- 같은170행/140CID에서7개 support설정을 비교해도 TF 점수는 모두음수.
- 비선형 CF4 source fit+SN endpoint도 TF−28.2388. 단순 선형화가 실패의 원인은 아니다.
- Bridge angular model은 PGC CV+0.6878이나 interleaved-sky CV−2.0484. 보정전송은−55.4548; shrinkage도 개선하지 못했다. Angular bridge correction은 채택하지 않는다.
- E[log score]와 log E[p]를 혼동하지 않는다. Source계수 적분 시나리오는 FP+2.8120/TF−2.9265, freebulk추가 FP−2.3004/TF−8.2936. 모든 값은 명시된 working source law에 조건부다.
- 작은 실제 패턴을 주입해도 source-template noise 때문에 음수score가 나올 수 있다. Negative transfer를 물리적 isotropy 검출로 바꾸지 않는다.
- 94개 method×cell offset을 허용한 minimax radius0.0477575mag는 거리2.2237%에 해당하는 **존재증인**이다. 실제 영점오차, 인과 귀속, 전천selection보정 또는 물리적 confidence bound가 아니다.
- 결정적인 scientific novelty/significance 및 독립 joint likelihood는 아직 미성립이다.

## 다음 실제 작업 — source-only calibration/selection

1. 다음 이미 있는 EDD 파일의 schema·원문 ReadMe·실제 selection/provenance를 확인하라. 존재만으로 forward likelihood가 충분하다고 가정하지 말라.

   `/mnt/extdrive/workdir/raw/2M++/EDD/kcf4btfdistances.csv`
   `/mnt/extdrive/workdir/raw/2M++/EDD/ksdssfpdistvpub.csv`
   `/mnt/extdrive/workdir/raw/2M++/EDD/k6dfgsrev.csv`
   `/mnt/extdrive/workdir/raw/2M++/EDD/kallcf4.csv`
   `/mnt/extdrive/workdir/raw/2M++/EDD/kcf4allgroup.csv`

   재사용 코드: `scripts/r159/p2_tf_dipole.py`, `scripts/r157/cf4_input.py`, `scripts/r157/stf_windows.py`, `scripts/r160/verify.py`. R159의 이미 해결한 method zero-point 및 member/selection 문제를 새 발견으로 보고하지 말라.

2. FP/TF/bridge PGC disjointness와 엄격한 SN-group exclusion을 유지한다. 공유 calibration과 group depth는 별도 dependence다. 원자료의 instrument/survey/indicator/그룹별 보정항을 source에서 추정하고, Pantheon 밝기를 사용해 nuisance model·prior·cut을 선택하지 않는다.

3. 가장 먼저 판별할 질문은 **TF의 source angular pattern이 자체 source held-out region/indicator에서 재현되는가, 재현되면 SN 전송 실패가 왜 남는가**다. 선택변수·거리오차·group membership의 동일한 source-only 모델로 최소한 한 가지 구체적 설명을 검증하라. 필요한 raw selection/rejected population이 없으면 해당 likelihood만 BLOCKED_INPUT으로 기록하고, 가능한 released-source sensitivity 결과를 계속 산출한다.

4. Source에서 검증된 새 보정 또는 계수법칙만 frozen primary SN rows와 common140CID subset에 전송한다. 이전 plug-in, Gaussian-integrated, bulk-nuisance baseline을 함께 유지한다. 새원자료가 제공하는 cross-covariance가 없으면 zero cross block을 사실로 사용하지 말라. 조정값을 target에서 고른 경우 탐색 결과로 분리하고 별도 holdout을 확보한다.

5. 기존 mock/N-body 활용은 관측된 sky/redshift/method/group/selection과 연결되는 경우에만 한다. 같은 nuisance family에서 signal injection의 크기·방향·radial response와 실패율/coverage를 검증하라. Released covariance에서 임의PV subtraction, eigenvalue clipping 또는 CAMB covariance 추가로 missing decomposition을 숨기지 않는다.

## 수용 기준과 종료 조건

- 코드·단위: metric(-,+,+,+), c 유지, chi무차원, primaryzCMB, 고정zHEL endpoint. Source y와 targetmu의 부호 및 Frobenius-STF 좌표는 R171 계약대로 한다.
- 검증: source-only nuisance 선택, PGC/CID leakage0, 동일평가표본, 실제spatialholdout, positive-definite 실제사용covariance, sourceuncertainty 포함한 predictive logdet, injection/sign/rotation/limit 검사.
- 과학적 진전은 새 검증을 통과한 설명·제약·반례가 기존 판정을 얼마나 바꾸는지 숫자로 보여야 한다. 테스트 수·문서 수·추가fit 수는 진전으로 세지 않는다.
- 기존보다 좋은 score 하나만으로 채택하지 않는다. 새 parameter/selection의 source근거와 target uncertainty를 함께 설명한다.
- 독립 검토 후 증거가 바뀌는 수정만 최대5회 시행한다. 같은 blocker를 표현만 바꿔 반복하지 않는다.
- 로컬 자료가 realistic calibration/selection 범위를 결정하지 못하면 그 정확한 경계에서 멈추고, R171을 검증 노트/부록으로 보존할지 독립 논문을 계속할지 명시적으로 결정한다. Missing calibration의 부재로 새로운 일반 no-go 정리를 주장하지 않는다.

## 재실행 명령 — identity 변화나 구현 수정이 있을 때만

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 .venv/bin/python -m scripts.r171.run_joint
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 .venv/bin/python -m scripts.r171.followup
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 .venv/bin/python -m scripts.r171.uncertainty
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/r171/test_transport.py -q
```

현재 검증은12 passed이고 세 관측실행exit0, independent theory checks도exit0이다. Repo-wide PASS로 확대하지 않는다. 반복 실행은 결과파일을 갱신하므로 frozen checkpoint를 대체하려는 목적이 아니면 새 출력경로/새 package를 사용하라.

## 최종 반환물

새 입력·식·코드·검증의 대응, 실제 추가 관측결과, 실패 기작 및 남은입력, closest literature 대비 달라진 결론, 독립 review, 정확한commit/tree/push receipt를 남겨라. 최종 대답에는 **novelty가 성립했는지/아직아닌지**를 먼저 쓰고 결과와 다음 한 가지 최소 작업을 설명하라. Handoff prompt는 다운로드링크와 별개로 본문에서 복사 가능하게 제공하라.


명칭의 정확한 범위: 이 패키지의 `no_SN`/SN-free는 `Nsn=0` 및 양의 `DM_SNIa` 없음으로 정의한 **SNIa distance exclusion**을 뜻한다. 사용한 source 관측량은 각각 `DM_FP`와 `DM_TFR`이다.
