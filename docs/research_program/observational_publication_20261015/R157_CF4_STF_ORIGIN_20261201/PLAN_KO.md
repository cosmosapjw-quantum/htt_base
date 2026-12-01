# R157 계획. CF4 겉보기 사중극(STF)의 기원

기준 `a0047251d`. 이미 로컬에 있는 자료만 쓰고 내려받지 않는다. BASS를 쓰지 않는다. 8코어. DAG와 R155·R156 기록을 바꾸지 않는다.

## 물음

R156에서 2M++·2MRS 속도장을 뺀 뒤에도 네 window STF 20개의 chi^2가 51–55 (dof 20)로 남았다. 이것이 흐름인지, 입력·보정·선택에서 온 것인지 나눈다.

## 본 계산 전에 알게 된 것

자료를 대조하다 두 가지를 먼저 보았다. 아래 A0은 이것을 정식으로 다시 계산한다.
- VizieR J/ApJ/944/94 `table2`의 SDSS FP 거리는 Hubble 잔차의 부호가 현재 EDD와 SDSS PV 원자료의 반대다 (기울기 -0.99, 33,999 은하). TF, SN, 6dF는 상수 차이뿐이다.
- VizieR 그룹 적색편이는 Tempel 그룹에 속한 쪽에서 EDD보다 약 z/4 비율로 낮다.
R98부터 R156까지의 CF4 window는 VizieR `table4`를 쓴다.

## 실행 항목

| 항목 | 내용 | 자료 | 상태 |
|---|---|---|---|
| A0 | 입력 검사와 교정. 부호를 TF·SN·6dF 공통 그룹, SDSS PV 원자료, 2M++·2MRS 속도장, mock 참값으로 판정 | VizieR, EDD, SDSS PV, pvhub | 실행 |
| A1 | SDSS PV mock 2,048개로 SDSS 부분표본의 window 추정량 null | `mocks.tar.gz` (Zenodo 6824749 v1.1.0, MD5 일치) | 실행 |
| A2 | 거리 지표·조사별 영점을 주변화한 STF, 지표별 표본, 하늘 절단 | EDD | 실행 |
| A3 | Manticore-Local: 3차원 격자가 없다. 군집 사후 카탈로그(80 realization)로 군집 속도와 그 공분산만 | `manticore_local_posterior_cluster_catalog.h5` | 일부 |
| A4 | CF4++ 수정 격자를 교정 입력에 투영 (in-sample 일관성) | `new_CF4pp_mean_std_grids.npz` | 실행 |
| A5 | CF4++ZOA: 격자 없음. 은하면 절단으로 민감도만 | pvhub, EDD | 대리 계산 |
| A6 | DESI EDR FP: CF4 중복을 빼고 속도장과 CF4 잔차 무늬를 시험 | `DESI_FP_logdists_fiducial` | 실행 |
| A7 | Manticore-Deep, DESI DR1 PV: 없음 | - | NOT_RUN |
| A8 | Pantheon+ z < 0.1 SN Ia, 통계+계통 공분산으로 같은 시험 | Pantheon+ | 실행 |
| - | DESI BGS 밀도장 재구성 | BGS v1.5는 로컬에 있음 | 이번 범위 밖 |

## 통계량과 판정 기준

- window 추정량은 R98과 같다 (z = 0.025, 0.04, 0.06, 0.08, 폭 0.012, 9계수). 입력 네 가지를 나란히 쓴다: V (VizieR), V+부호 (SDSS 거리만 EDD), V+cz (적색편이만 EDD), E (둘 다 EDD).
- 주 통계량: STF 20개의 chi^2 (측정 + CORAS 공분산), 2MPP_redshift를 뺀 뒤, 입력 E. dof 20의 95 % 값 31.4, 99 % 값 37.6을 기준으로 본다.
  31.4 이하이면 R156의 초과는 입력에서 온 것으로 보고, 그 위이면 남은 것으로 적는다. 이 값은 Gaussian 서술 기준이고 보정된 유의도가 아니다.
- A1: 2,048 mock에 자료와 같은 추정량을 적용하고 mock 공분산의 Mahalanobis 거리 순위로 본다 (STF 20, dipole 12). 자료는 공개 부호와 뒤집은 부호 두 가지. mock 분산 대 해석 분산의 비도 적는다.
  SDSS mock을 CF4 전체의 null로 쓰지 않는다.
- A2: 영점 벡터 t_k (SDSS FP, 6dF FP, 나머지 FP, TF, SN, 기타)를 사전 sigma = 0, 0.02, 0.05, 0.1 mag, 무한대로 주변화한다.
- A6, A8: 로그거리비를 [cz 구간별 상수, 속도장 예측 x s, CF4 (E, 2MPP 제거) 잔차 dipole+STF 무늬 x q]에 적합한다. s = 1, q = 0이면 속도장만으로 충분, q = 1이면 CF4 잔차 무늬가 재현된 것이다. CF4와 겹치는 은하는 뺀다 (SN은 CF4 SN 사용과 겹치므로 겹침을 적는다).
- A3: 군집별 80개 시선속도의 평균과 흩어짐을 2MPP·2MRS 예측과 비교한다. 군집이 있는 CF4 그룹만이므로 window 전체 공분산이 아니다.
