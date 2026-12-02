# R162 로컬 분석 인수인계

기존 워크스테이션 체크아웃은 `/home/cosmosapjw/Dropbox/bianchi/htt_base`다. 연구 브랜치는 `research/r162-frg-observable-closure-20261202`다. 현장에 있는 원자료, 이 브랜치의 실행 코드와 프로젝트 가상환경을 사용한다. 다음 명령은 임시 반환 디렉터리에 결과를 쓴다.

```bash
cd /home/cosmosapjw/Dropbox/bianchi/htt_base
export PYTHONPATH=.:htt:htt/src PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
py=.venv/bin/python
program=docs/research_program/observational_publication_20261015
r162=$program/R162_FRG_OBSERVABLE_CLOSURE_20261202
out=$(mktemp -d /tmp/htt-r162-analysis.XXXXXX)
git rev-parse HEAD > "$out/source-commit.txt"
"$py" -m scripts.r162.program_evidence --check "$r162/PROGRAM_EVIDENCE.json"
"$py" -m pytest -q tests/r158 tests/r159 tests/r160 tests/r161 tests/r162
```

## 관측량별 재현

| 분석 | 실행 명령 | 비교할 값 |
|---|---|---|
| EDD 거리·속도 네 창 | `"$py" -m scripts.r162.edd_p1_selection --output "$out/edd.json"` | EDD 35,932개, R158 계수·공분산 일치, 동일 draw 네 창의 결합 초과 |
| Pantheon+ 실제 유동 보정 | `"$py" -m scripts.r162.pantheon_flow --output "$out/pantheon.json"` | 411행, 349개 CID, 보정 진폭 및 프로파일 우도 |
| 지도 RMS로 허용되는 CF4 오차 | `"$py" -m scripts.r162.cf4_cell_bounds --grid /mnt/extdrive/workdir/raw/CF4pp_IP2I_20261013/new_CF4pp_mean_std_grids.npz > "$out/cells.json"` | 21,185개 그룹, 10,191개 셀, 25개 좌표별 범위 |
| 측정–지도 오차 상관 민감도 | `"$py" -m scripts.r162.cf4_correlation_threshold --input "$program/R161_FRG_FIELD_INFERENCE_20261202/R160_STF_INPUT.json" --output "$out/cross.json"` | 95% 참조점에서 가능한 최소 표준화 노름 0.161818 |
| 14개 명명 은하단 공통 posterior | `"$py" -m scripts.r162.cluster_velocity_covariance --fetch /mnt/extdrive/workdir/raw/manticore_named_20261202/clusters.tsv > "$out/clusters.json"` | 공통 SampleID 80개, 5개 분산비. VizieR 응답시각에 따라 원문 바이트 해시가 달라지므로 고정 열의 정렬 해시도 확인 |
| 전파원 밝기 조성 | `"$py" -m scripts.r162.radio_flux_composition --mid /mnt/extdrive/workdir/raw/RACS_mid_25arcsec_v01/racs_mid_25arcsec_v01_20mjy.csv > "$out/radio.json"` | NVSS, RACS-low와 mid의 같은 21,935개 픽셀, 같은 구역 삭제 |
| Gaia 고유운동 곡률 | `"$py" -m scripts.r162.gaia_scan_modes --output "$out/gaia.json"` | 같은 관측 E2, 4가지 모의 스캔 모형의 홀드아웃 분산비 |
| PR3 온도 | `"$py" -m scripts.r162.commander_drift "$program/R156_LOCAL_R155_EXECUTION_20261201/J1" --output "$out/pr3.json"` | 300개 FFP10 실현의 동일 ID를 유지한 15성분 차분 |
| PR4 편광 | `"$py" -m scripts.r162.commander_pr4_b2 /mnt/extdrive/workdir/htt_open_data/r36_pr4_actual/analysis > "$out/pr4.json"` | NPIPE Commander 보관 계수, 마스크·연산자·해시, 홀수 50개 검증 |
| 비가환 광학 | `"$py" -m scripts.r162.verify_ordered_bianchi > "$out/optical.json"` | 보존 운동량 해와 비선형 중앙차분, 유한 응력 상계 |
| VI 예외점 플럭스 | `"$py" -m scripts.r162.flux_identification "$program/R98_FOURTH_RESEARCH_CYCLE_20261123/CROSS_PHY_RESULTS.json" > "$out/flux.json"` | 양 끝점의 모멘트 양성성, 부분관측 및 Codazzi 영방향 |
| BASS·REC·REI | `"$py" -m scripts.r162.pinned_receivers --bass /home/cosmosapjw/bass --rec /home/cosmosapjw/Dropbox/bianchi/rec_bianchi --rei /home/cosmosapjw/Dropbox/bianchi/rei_bianchi > "$out/receivers.json"` | 3개의 커밋, 원시 출력 10개의 SHA-256. 아래 참조 문서에 물리량과 정규화 수록 |

## 그다음 데이터 작업

1. **CF4 물리적 오차 분리.** 보정된 CF4++ 셀에 대해 정렬된 공통 속도 실현이 확보되면 위 `cf4_cell_bounds` 명령에 `--posterior FILE.npz`를 붙인다. 정확한 식별자와 가중치는 `/mnt/extdrive/workdir/derived/htt_r162/CF4PP_SIGNED_OPERATOR.npz`에 있다. SHA-256은 `3f337d7cfff8e2f3a0c109c18caee3f0595f121456c482dbea8eb75f41147ee4`다. 공개 표준편차만으로는 셀 사이 상관, 측정–지도 오차 상관, 방법별 영점과 선택 효과가 결정되지 않는다. 새 은하단 posterior는 14개 지점에 대해서만 이 빈틈을 메운다. 입력 형식, 평균·표준편차 비교, 투영과 사슬 수렴 조건은 [셀 불확실도](CF4_CELL_UNCERTAINTY.md)에 있다.
2. **Bianchi 지도 우도.** Commander 전용 조건에서 73개 행 중 4개의 완전한 결과를 보관했다. 남은 69개 행에는 고해상도 및 가장 강한 twist가 포함된다. [실행·재개 명령](TWISTED_HANDOFF.md)은 먼저 남은 설정을 출력한다. 실제 분석에서는 같은 명령에 `--run`을 붙여 설정별 JSON을 원자적으로 저장한다. 완료 행은 입력 해시와 설정이 일치할 때 재사용한다. 전단 상한, 모의주입 회수율, 방향 격자 분해능을 같은 행에서 검토한다. 다른 생산자 템플릿은 별도 계산이다.
3. **독립적인 거리 표본과 속도장.** DESI DR1 FP는 98,292개 천체의 거리·오차·선택 플래그가 있는 물체별 VAC가 필요하다. R161의 공식 인덱스와 논문의 공개 조건을 재확인했다. 워크스테이션의 4,191행 EDR와 출판용 그림 입력은 별개다. 자료가 공개되면 CF4와 같은 집단을 먼저 표시한다. Manticore N256 전장 두 객체는 이번 제한된 현장 요청에서 데이터 바이트를 받기 전에 시간 초과됐다. `scripts/r103/manticore_cf4_pv.py`의 해시·용량 제한을 둔 취득 기능과 R161 수령 명세를 재사용하고, 새 EDD 집단에 쓸 때 역사적 VizieR 표본 고정을 확인한다. [취득 기록](DATA_ROUTE_PROBE.json) · [기존 명세](../R161_FRG_FIELD_INFERENCE_20261202/ACQUISITION.json) · [DESI 공식 공지](https://data.desi.lbl.gov/doc/releases/dr1/#value-added-catalogs)
4. **전파원·측성·광자.** RACS-mid 원본 조각은 이미 받았고 실제 분석했다. 다른 기기에서 복구할 때 `"$py" -m scripts.r162.prepare_racs_mid DIRECTORY`로 CASDA 질의·행 수·파일 해시를 확인한다. 다음 분석은 모태 카탈로그에서 완전도와 군집 효과를 함께 보정하는 일이다. Gaia는 외부 스캔 오차 세기와 공통 좌표계, PR4는 공통 foreground·기기 잔차가 포함된 오차법칙이 있어야 더 넓은 주장을 검정할 수 있다. 이번 PR4의 50개 검증 하늘은 최소 순위 간격이 1/51이다. 다중 유체 PHY-02/05에는 동일 프레임의 독립적 총 플럭스·분압 및 예외점으로부터의 기하학적 거리와 전단 한계가 필요하다.

관측 히스토리, 공변량, 귀무가설을 바꾼 새 결과는 해당 입력 identity와 표본 선택을 반환한다. 관측 기준계 또는 동일 draw가 정의되지 않는 결합에는 하나의 결합 p값을 부여하지 않는다.
