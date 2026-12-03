# R164 한국어 핸드오프 요약 — `/mnt/extdrive` 전수조사, 공개 외부 데이터 확보 및 다중 프로브 마감

- **활성 브랜치**: `research/r162-frg-observable-closure-20261202` (`main` 푸시·병합·강제푸시 없음)
- **자원 제약**: 전 과정 `taskset -c 0-7` (`<= 8` CPU 코어), 단일 스레드 BLAS/OpenMP (`OMP_NUM_THREADS=1`), 원시 외부 다운로드 전면 `/mnt/extdrive/htt_downloads/htt_r164/` 저장
- **BASS 솔버 정책**: 라이브 BASS 솔버 실행은 사용자 지시에 따라 전면 생략(transfer-conditional / diagnostic-only / morphology compatibility 범위 유지, `R78/INTEGRATED_DAG.json` 불변 `canonical_state_changes = 0`, `canonical_next = "SQ-CF4"`)

## 1. 완료 산출물 요약 (`R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203/`)

1. **Stage 1 (`EXTDRIVE_FULL_INVENTORY.{json,md}`)**:
   - `/mnt/extdrive`(`/dev/sda2`, `4.001 TB` 중 `1.530 TB` 가용) 전수조사 완료(`htt_downloads` 388.06 GB, `workdir/raw` 1,710.89 GB, `workdir/htt_open_data` 244.88 GB, `workdir/data` 73.73 GB).
   - 사전 핀 고정 5개 입력 SHA-256 일치 검증(추가 6개 핵심 아카이브 신규 해시 기록), `/mnt/extdrive` 의존 R162 5개 모듈 수치 재현 오차 `0.000`–`4.619e-14`, `tests/r158..r163` `97 passed (0 skipped)` 확인.
2. **Stage 2 (`PUBLIC_DATA_ACQUISITION.{json,md}`)**:
   - `/mnt/extdrive/htt_downloads/htt_r164/`에 총 `112.21 MB` (`112,214,876` B = `112.215 MB`) 공개 천문 데이터 원자적 확보 및 `RECEIPTS.jsonl` 기록:
     - `radio/racs_high_v01_15mjy.csv` (CASDA TAP RACS-high DR1 `1655.5 MHz`, `264,080`행, `27.47 MB`)
     - `frame/vizier_J_ApJ_902_145_table{1,4}.tsv` (CfA VizieR CF4 W1-TF `10,737`/`9,792`행), `frame/vizier_J_ApJS_199_26_table3.tsv` (2MRS `44,599`행, `/mnt/extdrive/workdir/raw/jwst_sn/2mrs/cds_2mrs_table3.dat.gz`와 행 수 일치 확인)
     - `cosmicflows_ip2i/` (IP2I 그룹화 CF4 HMC `CF4gp_new_64` 3종, 비그룹화 CF4 HMC `CF4_new_64` 3종, `CF4_new_128-z008_watersheds-fits.zip` 4개 분지 큐브, 총 `79.74 MB`)
     - `desi_fp_dr1/` (Zenodo `17784593` 메타데이터 및 `README.md`)
3. **Stage 3 (`RADIO_THREE_BAND_COMPOSITION.{json,md}`, `CF4_GP_W1TF_MANTICORE.{json,md}`)**:
   - **RACS 3-밴드+NVSS (`21,935` 공통 픽셀, `125` 잭나이프 블록, `103` 적위 링)**: 적분 플럭스 `Δz` vs NVSS는 주파수에 대해 비단조(`low +0.05461`, `mid -0.00031`, `high +0.03293`; `high − mid = +0.03324 ± 0.01153`), 피크 플럭스에서는 RACS 3개 밴드 모두 0 부근(`high − mid = -0.00166 ± 0.01749`)이며 링 프로파일 `(Δx, Δy)`는 모두 0과 일관됨.
   - **그룹화(`CF4gp_64`) vs 비그룹화(`CF4_64/128`) CF4 HMC / W1-TF / Manticore**: `CF4gp_64`–`CF4_64` `l=1,2` 상관은 `+0.921..+0.988`인 반면 `CF4gp_64`–`2MPP`는 `140–180 h⁻¹ Mpc`에서 `+0.065 / -0.516`으로 붕괴(EDD 35,932개 그룹은 `6,811`개 고유 `64³` 복셀 점유; 독립 그룹 및 삼선형 누적 독립 복셀 오차 하한 모두 산출). W1-TF(`3,538`개 선택) 4-창 결합에서 `M0 256.87/12` → `MB 30.05/9`, `MH 27.25/9`, `MBH 24.00/6` 및 bulk–`h` ICRS 상관 `[-0.9693, -0.9599, -0.9699]` 확인. Manticore 48개 완결 드로우(`80/80`) 클러스터 쌍/독립 5D STF 분산비 `[0.634..1.770]`, 3D 속도 기울기(bulk/shear/vorticity) 분산비 산출.
4. **Stage 4 (`CMB_AND_GAIA_EXTDRIVE_CLOSURE.{json,md}`)**:
   - **PR3 Commander 300-쌍 (`00000..00299`)**: 단일 추정기 SHA-256으로 300쌍 완전 병합(`600`개 원시 FITS `603,987,840 B` 검증, 겹침·선형분리 오차 `0.000e+00 μK`). `T, E, B` 비백색 순위 `[0.9867, 0.4385, 0.2126]`(`1/301` 해상도), `B` 노이즈 트레이스 비율 `92.16%`; 보유분할(`1/151`)에서 PR3 Commander `B`가 `about_zero d²=11.13 (p=0.0530)` → `centred d²=40.86 (p=0.0066)`로 급증해 PR3 DX12 `B` 노이즈 시뮬레이션 평균 편향(최대 `38.09σ`, R162 PR4에서는 부재)을 진단.
   - **다중 릴리스 `ℓ=2` 분할 반차**: Commander 32-FITS 영수증 검증 완료; PR3 SMICA `hm1-hm2` 및 PR4 NPIPE `100/143/217 GHz` `ringhalf` 모두 마스크 내 제외 픽셀 `0`개, `T` 반차 평균제곱 `<= 4.74e-5 × T_obs`, `E/B` 반차 `0.00397–0.01570 μK²`.
   - **Gaia DR3 `D10` `agn_cross_id`**: `1,971`개 샤드(`1,614,173`행) 전수 매칭으로 R106 Quaia `634,233/634,233` (`100%`) 소속 확정(`D10` 마감). `d10_allwise_vs_other` (`339,932 / 294,301`, `all48` 차이 검정 `p = [0.1294, 0.1940, 0.3632]`, `excl_8_47` `[0.0348, 0.2488, 0.4826]`) 및 `d10_optical_radio_vs_wise_only` (`67,098 / 567,135` — WISE/unWISE 외 Milliquas v6.5 `31,414`·LQAC5 `933` 포함으로 R108 `ident`와 구분됨, `all48` `p = [0.6617, 0.6766, 0.4030]`, `excl_8_47` `[0.7114, 0.7214, 0.8109]`) 모두 192개 셀 완충 `RUN`으로 강한 카탈로그 기원 차이 없음.
5. **Stage 5 (`PROGRAM_EVIDENCE.json`, `README.md`, `HANDOFF_KO.md`)**:
   - 불변 `R78/INTEGRATED_DAG.json` 및 `R163/PROGRAM_EVIDENCE.json`에 R164 6개 산출물 SHA-256 연결 완료.

## 2. 남아 있는 외부/솔버 차단 항목 (다음 라운드 인계)

- **라이브 BASS 볼츠만 솔버 캠페인**: 이번 라운드 정책에 따라 보류됨(네이티브 저-ℓ 편광·비대칭 전이 아틀라스 구축 시 별도 실행).
- **미공개·비접속 외부 데이터**:
  - DESI DR1 개별 은하 Fundamental Plane VAC (`data.desi.lbl.gov/public/dr1/vac/dr1/` 미게시, Zenodo `17784593` 논문 채택 후 공개 예정)
  - IAP Manticore-Local N256 전체 3D 장 (`data-2-osu.iap.fr` 타임아웃) 및 2M++ IAP 포털 (`cosmicflows.iap.fr` 타임아웃)
  - 하와이 EDD 포털 (`edd.ifa.hawaii.edu`: CAPTCHA 정책상 자동 접근 금지; 로컬 소유자 릴리스 `edd_20261201` 사용)
- **물리적 `SQ-CF4` 게이트**: 원시 영점 교정/선택함수/특이속도 공분산 및 독립 홀드아웃 부재로 `canonical_next = "SQ-CF4"` 유지.

## 3. 재현 및 검증 명령 (`<= 8` 코어)

```bash
taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
  .venv/bin/python -B -m pytest -p no:cacheprovider -q tests/r158 tests/r159 tests/r160 tests/r161 tests/r162 tests/r163 tests/r164

taskset -c 0-7 env PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -B -m scripts.r164.program_evidence_r164 --check \
  docs/research_program/observational_publication_20261015/R164_EXTDRIVE_CENSUS_AND_ACQUISITION_20261203/PROGRAM_EVIDENCE.json

taskset -c 0-7 env PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -B scripts/codex_harness/validate_pr_dag.py docs/codex_handoff/pr_backlog.yaml
```
