# HTT R163 인수인계 (Solver-Free Continuation SSOT)

- **작성 기준일**: 2026-12-03
- **작업 체크아웃**: `/home/cosmosapjw/Dropbox/bianchi/htt_base` (기존 단일 체크아웃 유지)
- **활성 브랜치**: `research/r162-frg-observable-closure-20261202` (`origin/main` `f1007dd3e` 미병합, force-push 없음)
- **기반 커밋**: `3b7f8fb81097f606374739dc143d96b811158f9e` (R162 워크스테이션 검증 완료 시점; Claude Code R160 `e7bf71200` 및 R161 `506529bbb` 선행 포함)
- **실행 제약**: `<= 8` 코어 상한(`taskset -c 0-7`, `OMP_NUM_THREADS`/`OPENBLAS_NUM_THREADS` 명시 제한), 라이브 BASS 솔버 미실행, `edd.ifa.hawaii.edu` 미접속(CAPTCHA 차단), 기존 미추적/수정 15개 파일 보존.

## 1. 완료된 단계별 커밋 및 산출물

| 단계 | 커밋 | 주요 산출물 | 검증 요약 |
|---|---|---|---|
| **S1** | `0706738bf` | `tests/r159/test_r159_open_problems.py`, `scripts/r163/reorganize_inventory.py`, `REORGANIZATION_LEDGER.json` | `/mnt/extdrive` 미마운트 가드 + NVMe 로컬 FITS 폴백, R158–R163 회귀 통과 |
| **S2** | `96ca6ea8b` | `scripts/r163/{twisted_fast,run_twisted_parallel,summarize_twisted_atlas}.py`, `TWISTED_FULL_CAMPAIGN.{json,md}` | PR3 Commander `73/73` + SMICA `37/73` 대조 행 완료(고해상도 `Nside=32`, `n=3` 포함); R162 보관 4행 무변경 복원(`rel = 0`) 및 C++/AVX2 대 Python 참조 정합 검증; Commander–SMICA 최대 차 `0.84%`; `null <= 2/201` 0건 |
| **S3** | `61ab70a23` | `scripts/r163/{planck_multicomponent_closure,pantheon_window_optics}.py`, `PLANCK_MULTICOMPONENT_CLOSURE.{json,md}`, `PANTHEON_WINDOW_OPTICS.{json,md}` | 6개 Planck PR3 번들 `T` `‖Σ₀‖₉₅` Commander 대비 최대 편차 `0.53%`(전체 폭 `0.56%`), pixel OLS `<= 7.90e-14 μK`, `lmax=256/512` (`iter=3`) 안정(`<= 3.86e-6 μK`), S03 적분 `K_L(z)` 편차 `<= 0.1687%`, Pantheon+ CID-분리 홀드아웃 STF2·속도구배 음성 근거, 3D 쉘 다중극 스케일 분리 확인 |
| **S4** | `cc4559ee9` | `scripts/r163/r54_r94_cf4_reconciliation.py`, `CF4_R54_R94_RECONCILIATION.{json,md}` | `R54`–`R94` 39개 아카이브 비파괴 분류(`30` 대체 / `4` 계보·메타 / `5` 무영향), `CF4-REP-01..08` 매핑, `docs/manuscript/*.tex` 13개 파일 미격리 VizieR `35,970` 위반 `0`건 |
| **S5** | `4b394978a` | `scripts/r163/verify_dossiers_viii_x.py`, `DOSSIER_VIII_X_VERIFICATION.json`, `DOSSIER_VIII_X_SUMMARY.md`, `dossier/volume_{VIII,IX,IX_R164,X}.tex` 및 검증 스크립트 16종 | Volume VIII(`2/2`), IX(`7/7`, 40자리 잔차 `3.85e-18`~`5.02e-42`), X(`7/7`, `C1`–`C7 PASS`) 전원 통과 (`80.11s` under `taskset -c 0-7`) |
| **S6** | *본 마감 커밋* | `scripts/r163/program_evidence_r163.py`, `tests/r163/test_program_evidence_r163.py`, `PROGRAM_EVIDENCE.json`, `README.md`, `HANDOFF_KO.md` | R78 60노드 불변 해시(`90aba8c1...`)·R162 부모 해시(`690edbb2...`) 연동, 독립 리뷰 반영, 전체 `tests/r158..r163` + DAG 검사 |

## 2. 로컬 캐시 및 대용량 산출물 위치 (Git 외부 보관)

- **Twisted PR3 전체 행 캐시 (`110`개 JSON: Commander `73` + SMICA `37`)**: `/home/cosmosapjw/htt-r156-run-20261201/j2_r163/`
- **로컬 NVMe 검증 입력**:
  - Planck PR3 맵/마스크/이론 스펙트럼/pvhub: `/home/cosmosapjw/htt-r156-run-20261201/data/`
  - Planck J1 축약 번들 (`L2..L6`, `NILC/SEVEM`): `/home/cosmosapjw/htt-r156-run-20261201/j1/`
  - Pantheon+ SH0ES (`dat`, `stat_sys.cov`): `/home/cosmosapjw/.cache/sqs_ledger/`
  - CF4++ 보정 격자 및 CF4 `128³` FITS: `/home/cosmosapjw/workdir/htt_external_physics_20261015/raw/`

## 3. 남은 차단 항목 (Solver-Free 범위 밖)

1. **`ITEM-09` (`/mnt/extdrive` 미마운트)**: `/dev/sda2` (`3.6T ntfs SAMSUNG`)가 2026-12-02 재부팅 후 마운트 해제됨(대화형 관리자 권한 필요). EDD 원본 CSV(`kallcf4`, `kcf4allgroup`, `kcf4allvel`), `SDSS_MOCK_WINDOWS.npz`, `RACS-mid` CSV, Gaia `scan_null`, PR4 `r36_pr4_actual` 재실행은 마운트 복구 후 수행한다. **`https://edd.ifa.hawaii.edu/*`는 사람 인증(CAPTCHA) 게이트가 있으므로 자동 조회를 금지한다.**
2. **`ITEM-10` (외부 상류 공개/수집 대기)**: CF4++ HMC 동기화 셀 실현, Manticore N256 전장(원격 타임아웃), DESI DR1 물체별 FP VAC(공식 DR1 VAC 인덱스 미등재), PR4 공통 foreground+기기 잔차 오차법칙, 소유자 인간 판정 노드(`GR-CAS-04/11/18`).
3. **`ITEM-11` (네이티브 BASS 솔버 및 가족 식별 게이트)**: 라이브 BASS Rust/Python 볼츠만 솔버 실행, 신규 편광/고다중극 네이티브 전달함수 생성, Bianchi 계열 식별 판정은 솔버 가동 승인 후 별도 라운드에서 수행한다. (`R78` 정본 `NEXT_ID = SQ-CF4` 유지.)

## 4. 재개용 표준 검증·후속 명령 (`<= 8` 코어 준수)

### 4.1 현재 상태 재검증 (NVMe 전용, 외장 디스크 불필요)

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
  .venv/bin/python -B -m pytest -p no:cacheprovider -q \
  tests/r158 tests/r159 tests/r160 tests/r161 tests/r162 tests/r163
taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -B -m scripts.r163.program_evidence_r163 \
  --check docs/research_program/observational_publication_20261015/R163_SOLVERFREE_CONTINUATION_20261203/PROGRAM_EVIDENCE.json
taskset -c 0-7 env PYTHONPATH=. PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -B scripts/codex_harness/validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml
```

### 4.2 `/dev/sda2` → `/mnt/extdrive` 마운트 복구 후 즉시 실행

```bash
# 소유자가 대화형으로 /dev/sda2 를 /mnt/extdrive 에 마운트한 뒤:
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  .venv/bin/python -B -m pytest -p no:cacheprovider -q tests/r159/test_r159_open_problems.py
taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 \
  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  .venv/bin/python -B -m scripts.r162.program_evidence \
  --check docs/research_program/observational_publication_20261015/R162_FRG_OBSERVABLE_CLOSURE_20261202/PROGRAM_EVIDENCE.json
```

### 4.3 (선택) SMICA 잔여 36행 보충 (동일 8코어 가속기)

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 \
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B -m scripts.r163.run_twisted_parallel \
  --component smica \
  --templates docs/research_program/observational_publication_20261015/R155_CLOUD_CONVERGENT_CLOSURE_20261201/TWIST_TEMPLATES.npz \
  --twist docs/research_program/observational_publication_20261015/R155_CLOUD_CONVERGENT_CLOSURE_20261201/TWIST.json \
  --data-root /home/cosmosapjw/htt-r156-run-20261201/data \
  --output-dir /home/cosmosapjw/htt-r156-run-20261201/j2_r163 \
  --threads 8
```
