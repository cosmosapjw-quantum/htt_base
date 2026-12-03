# Local coding agent 인계 프롬프트 — R165 관측·통계 연구 종결 이후

너는 `htt_base`의 local coding agent다. 이미 완료된 R165의 관측·통계 cross-analysis를 정확히 이어받아, 출판 가능한 좁은 결과 단위를 정리하고 기존 local 자료로 해소할 수 있는 마지막 provenance 항목만 처리하라. 새 positive discovery가 나올 때까지 반복하는 연구를 시작하지 마라.

## 1. 현재 작업의 권한·범위

- Canonical checkout: `/home/cosmosapjw/Dropbox/bianchi/htt_base`.
- Active branch: `research/r162-frg-observable-closure-20261202`.
- R165 시작 HEAD: `2da8f5a1879fa1eda58fc5e281150c936abd879f`. 최종 R165 commit은 아래 Git 명령으로 현재 branch에서 확인하고 인계 보고에 기록한다. 시작 HEAD를 최신 HEAD로 오인하지 마라.
- 기존 checkout에서 한 명의 production writer로 작업한다. 현재 dirty/untracked 작업을 보존한다. 새 worktree/clone, reset/clean, 다른 작업의 staging을 하지 마라.
- 관측 데이터 분석·통계 방법론·관측 결과보고만 범위에 포함한다. 이론 원고, BASS/native solver는 제외한다.
- **관측 자료 추가 다운로드 금지.** `/mnt/extdrive`의 기존 자료와 provenance가 확인된 기존 local reductions만 사용한다. 미분석 local 자료도 사용 가능하지만 아래의 좁은 질문과 직접 관련되고 기존 결과보다 추가 정보가 있을 때만 사용한다.
- 기존 external code 사용은 허용된다. 이번에 CAMB 2.0.5와 기존 SDSS L-PICOLA/HOD mocks를 실제 활용했다. 설치되지 않은 CLASS 등을 쓰기 위해 환경을 바꾸거나 새 자료를 받는 것은 현재 인계의 필수 작업이 아니다.
- 원 scientific DAG, 기존 42 publication acceptance와 60-node 상태를 변경하지 마라. 최신 source owner는 `scripts/cf4_release.py`의 EDD 35,932 groups다. 이전 VizieR 자료는 역사적 재현에만 쓰인다.
- 이미 owner가 허용한 in-scope 변경은 scoped validation 후 현재 연구 branch에 commit/push한다. main merge/push, force-push, 타인에게 메시지 전송은 하지 마라.

## 2. 시작할 때 읽을 기준 자료

프로젝트 `AGENTS.md`와 현재 요청을 먼저 적용한다. 다음 package가 이번 작업의 증거 기준이다.

`docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203/`

필수 읽기 순서:

1. `README.md`, `RESULTS_KO.md`, `LOOP_LEDGER.md`.
2. `RUN_MANIFEST.json`, `CLAIMS.json`, `REVISION_LOG.md`.
3. `ADVERSARIAL_NOVELTY_REVIEW.md`, `INDEPENDENT_FINAL_REVIEW.md`.
4. 해당 작업에 필요한 `LITERATURE_REVIEW.md`, `THEORY_AND_CONTRACT.md`, 원 결과 JSON.

최초 identity 확인:

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
git branch --show-current
git rev-parse HEAD
git status --porcelain=v1
git log -1 --format='%H %s' -- scripts/r165 tests/r165 docs/research_program/observational_publication_20261015/R165_JOINT_OBSERVATIONAL_CLOSURE_20261203
```

현재 branch가 다르거나 R165 package가 이후 수정되었으면 실제 차이를 읽고 상태를 기록하라. 무조건 이전 상태로 되돌리지 마라. `RUN_MANIFEST.json`의 source/input hashes와 현재 byte identity를 대조하고, 이미 동일한 입력·코드로 실행된 검증은 재사용하라. 숫자에 영향을 주는 변경이 없으면 전체 분석을 습관적으로 반복할 필요가 없다.

최초 세션 보존 기준은 `/home/cosmosapjw/htt_r165_session_20261203/STATE.json`에 있다. 이 파일의 기존 15개 dirty 경로를 정리하거나 commit하지 마라. 해당 파일이 없으면 현재 dirty 상태를 새로운 작업의 기준으로 보존하고 R165 최초 보존 검증은 기존 manifest의 근거로만 진술한다.

## 3. 이미 완료된 결과 — 다시 발견할 필요가 없다

### Radio

Reciprocal four-catalogue source matching, fixed mask, compact/isolated 50–1000 mJy parent, outer-band controls를 사용했다. Primary10arcsec n=26,047;5arcsec n=25,962. Spectral contrast는

\[
y=\ln(S_M/S_N)-\frac{\ln(\nu_M/\nu_N)}{\ln(\nu_H/\nu_L)}\ln(S_H/S_L).
\]

ICRS z 계수0.01829766, paired spatial-bootstrap SD0.00351037. Heldout flux MSE 개선0.4005%. 125 NSIDE4 leave-one-block-out folds가 저장돼 있다. 이 값은 relative log-flux basis coefficient이며 전천 gain이나 cosmological dipole amplitude가 아니다.

두 번의 substantive 수정이 이미 끝났다.

- Empirical residual-CDF: 세 fixed models6/14/17, 두 threshold100/200, 두 matching radius. Angular model의 source-weighted score는 개선하지만100mJy equal-block score는 악화. Brightness interaction은 이득 없음.
- Properly truncated Gaussian: fixed two models6/14, source별50–1000mJy normalization,500fits 모두 acceptance 통과, bound hit0.100mJy count bias는 줄고200mJy bias는 증가. 절대 Brier/logscore는 empirical-CDF보다 모든 radius·threshold에서 나쁨.

마지막 수정은 실패한 solver가 아니라 검증된 계산 아래의 제한된 residual family다. Gaussian normalization과 residual family·fitted coefficients를 동시에 바꿨으므로 결과 차이를 normalization만의 causal effect로 분리하지 마라. 더 많은 threshold·angular terms·residual families를 자동 탐색하지 마라.

### Pantheon+ × CF4

411행/349CID, full STAT+SYS covariance, CID·sky·radial folds를 사용했다. Grouped CF4의 fixed endpoint CID gain+11.915,sky+12.912이나 radial extrapolation−1.072, bulk nuisance 뒤CIDgain+1.049다. STF의 안정적인 추가 예측 이득은 없다. `gp`는 grouped reconstruction이며 Gaussian process가 아니다. Field scale은 성장률 fσ8가 아니다.

302/349의30arcsec·500km/s geometric source candidates는 확정된 동일 distance-observation 중복률이 아니다. No-SNIa evaluation row를 골라도 field를 재학습하지 않으면 원 training 정보를 지울 수 없다. Naive PV subtraction은 non-SPD 및 column-semantics 문제를 드러냈다. Independent confirmation과 actual residual covariance는 해결됐다고 하지 마라.

### CAMB/SDSS/Planck

- CAMB: 같은 Pantheon 위치의 unconditioned linear reference velocity component. 같은 diagonal을 유지한 비교에서 STF SD 기여비2.19–3.05. Released covariance에 추가/제거하지 않았다. 실제 CF4-conditioned covariance나 posterior-error ratio가 아니다.
- SDSS: 기존256L-PICOLA parent×8observers. Grand-mean variance design effect0.98349. Primary parent ranks56/129와101/129. Large universal parent penalty는 지지되지 않음. Mean effective size를 tail/covariance degrees of freedom으로 쓰지 마라.
- Planck: same-ID Commander−SMICA covariance. T L2 independent/paired trace ratio309,644,150train/150cal global16-view rank1/151. Complete foreground law가 없어 physical p-value가 아니다.

### 수학적 신규성

R161 canonical-correlation cap/scalar sharp envelope는 Hanebeck–Horn2003과 동형이다. 새 일반 정리 우선권을 주장하지 마라. Uniform conservative χ² 논증은 fixed known Gaussian covariance 가정 아래에서만 성립한다. Estimated covariance에는 별도 Wishart/F 또는 충분한 calibrated law가 필요하다. Synthetic MC 성공은 actual catalogue null을 인증하지 않는다.

## 4. 이어서 수행할 우선순위

### P0: 좁은 publication unit을 완결

새 numerical model을 기본 과제로 삼지 말고, 동일 source radio 결과를 중심으로 다음 observational result package를 작성·검산하라.

1. Estimand, catalogue release/frequency/epoch·flux-standard genealogy, reciprocal matching·sample selection·mask를 연결한 data/provenance table.
2. Fixed contrast와 angular coefficient·paired uncertainty·5/10arcsec sensitivity.
3. Flux MSE 및100/200mJy source-weighted/equal-block proper scores를 같은 표에 제시.
4. EmpiricalCDF와 truncatedGaussian의 absolute score·count bias·directional residual 비교, 초기 deterministic200mJy overshoot 보존.
5. Closest literature와 정확한 차별점 및 novelty의 범위. “first”는 확인 범위를 넘어서 쓰지 마라.
6. Observation, descriptive predictive point estimate, conditional calibration, unresolved physical interpretation을 문장별로 구분한 referee-response matrix.

출력은 관측 결과 설명, 표·그림, 직접 재생성 가능한 좁은 plotting/export code와 provenance다. 원고를 쓰더라도 관측·방법론 범위로 한정한다. Journal 제출이나 main merge는 현재 task가 아니다.

### P1: 주장에 필요한 경우에만 기존 local provenance를 더 확인

새로운 실제 source 정보를 제공할 수 있을 때만, existing catalogue metadata나 local original release docs에서 source/calibration genealogy를 확인하라. 기하학적 matching을 식별자로 임의 확정하지 마라. CF4 재구성의 actual training lineage 또는 conditional covariance가 현재 local 입력에 없으면 명시적으로 unresolved/blocked로 남겨라. 그 문제를 arbitrary covariance cap, diagonal jitter, CAMB injection 또는 다른 survey의 mock 이식으로 대체하지 마라.

### P2: 확장 주장은 현재 중단

전체 radio population의 cosmic dipole correction, CF4–Pantheon independent cosmological evidence, Planck–Gaia joint discovery는 현재 package로 성립하지 않는다. 공통 physical response·sampling law·selection calibration이 없는 상태에서 종합 p-value를 만들지 마라. 이번 자료로 답할 수 없는 질문을 positive result가 나올 때까지 모델 탐색으로 바꾸지 마라.

## 5. 필요할 때의 실제 재현 명령

Python 실행환경은 core용 `.venv/bin/python`, CAMB용 `/usr/bin/python3`로 구분한다. 기본 venv에서 CAMB import가 실패한 것은 이미 기록된 환경 상태다. 외부 패키지 설치 없이 기존 interpreter를 쓴다.

숫자에 영향을 주는 변경 후, 또는 input identity가 달라져 재현이 필요한 경우에만:

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m scripts.r165.run_all \
  --output-dir /home/cosmosapjw/htt_r165_replay \
  --initial-state /home/cosmosapjw/htt_r165_session_20261203/STATE.json
```

이 명령은11jobs를 실행하고 새 결과를 지정한 replay 경로에 쓴다. 기존 committed evidence를 덮어쓰지 않는다. Core는1thread, CAMB CLI는2threads이며 실제 시간은 기계 부하에 따라 달라진다. Truncated family는480s fit budget과 fail-closed acceptance를 갖는다. Timeout을 결과에 맞추어 늘리거나 실패 fold를 조용히 빼지 마라.

변경한 범위의 의미 있는 테스트만 추가한다. 문서·링크 수정에 불필요한 테스트를 만들지 마라. 현재 scoped suite는34tests다. 이것을 repository 전체 또는 physical null의 PASS라고 표현하지 마라.

## 6. Acceptance criteria와 실패 분류

인계 작업이 완료되려면:

- 모든 headline number가 실행 artifact의 명시된 estimand·행·모형으로 추적된다.
- Radio matched-parent identity와 source/sky block estimands가 보존된다.
- Deterministic200mJy failure,100mJy equal-block failure, radial CV failure가 표/본문에서 사라지지 않는다.
- Conditional score·rank·Monte Carlo estimate가 cosmological p나 독립 evidence로 승격되지 않는다.
- CAMB NPZ SHA가 source JSON과 일치하고 integration manifest에 포함된다.
- 실제 input/code change가 있을 때만 검증을 반복하고 source/exit/input identity를 기록한다.
- 모든 pre-existing dirty files와 original science DAG가 보존된다.
- 변경 경로를 검토한 후 이번 범위만 stage/commit/push하고 exact commit과 remote ref 성공을 보고한다.

실패는 theory/physical assumption, numerical method, implementation, runtime/environment, missing-input/provenance로 구분하라. Negative scientific result를 software blocker로 분류하지 말고, tested implementation을 physical identification으로 승격하지 마라.

사용자에게 최종 보고할 것은 무엇을 바꿨고 어떤 직접 근거로 검증했는지, 좁은 publication claim, 남은 한계, exact paths/commit이다. 새로운 연구 루프를 계속하겠다는 약속으로 끝내지 마라.
