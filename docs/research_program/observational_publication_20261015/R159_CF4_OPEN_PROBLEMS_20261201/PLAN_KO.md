# R159 CF4 독립 감사: 사전등록 (2026-12-01)

기준 ee194df4e84e27a8fd6327dcc386cd3fb2fd93e2. 로컬 자료만, BASS 금지, 최대 8코어, 새 worktree/branch. 기존 결과·DAG를 수정하지 않는다. 계획에 기재한 수치는 판정 조건이지 결과가 아니다. 추정량의 원래 정의를 재현한 후에만 시험한다. R98 저장 계수와 절대차 <1e-12, R158 EDD n=35932, 지도 n=21185, STF 35.8/dipole 20.6/s 1.35 (공개 반올림 구간) 실패 시 중단. R98 원 추정량은 fV, R158의 EDD 입력은 cf4_release.use()로 한정. 동일 공분산의 재현은 그 공분산의 타당성을 의미하지 않는다.

| 문제 | 경쟁 가설과 예측 | 판정 통계량/기각 기준 |
|---|---|---|
| P1 | H1: 적색편이(개별/군), 깊이/가중치/압축·영점 차이로 배율 차이가 생김. H2: 거리 보정·선택 또는 지도 정규화의 차이. | P+ 및 CF4 SN 동일 객체/행/군 대응, 개별/군 cz, 거리와 cz 교환 2x2, 동일 지도/마스크/상수·공분산으로 GLS s. 고유 위치 매칭 우선, host 좌표 없으면 SN 좌표 30arcsec 및 |Δcz|<1000 km/s, 10/60arcsec 민감도. 모호 대응 제외, 반복 SN 행 표시. 순서 교환 시 배율 차이의 절반 이상 설명되면 해당 효과를 주요 기여 후보, 나머지는 구분 불가. 대응 표본은 본 표본과 별개. 4 bin z=0.02,0.03,0.045 및 2000 km/s bin/단일 상수, V_ext, 1500–19900/공통 z 범위 및 사전 명시한 Coma 8도 4500–9500 km/s. 차이와 표준오차를 보고하되 공통 객체 교차공분산 없이는 독립성 가정의 유의도 금지. 합성 s=1, 영점·선택·평활·정규화 반례(기대값/민감도만). mock truth가 있으면 참속도-관측 기울기, 독립 null 금지. |
| P2 | H1: TF 지표 영점/소광/선폭/광도 자료원. H2: 동일 흐름 또는 마스크 혼합. | i/WISE/출처 확인 후 동일 위치 비교, TF-비TF 잔차, dipole 12의 차이, 조건수; |b|10/20/30, 적위 남북 및 사전 z 구간. 동일 하늘·거리에서 영점/흐름 대조 차이의 크기와 불확실성 보고; 교차공분산 없으면 귀속 금지. |
| P3 | H1: 컷별 설계 및 공분산 불일치·혼합으로 STF 증가. H2: 컷의 자료가 다른 잔차 포함. | 컷 0/10/20/30 각 window whitened design cond, dip-STF corr, 맞춤 CORAS 투영 및 합성 noise/flow draw 256개 이상. seed 고정 159. 동일 공분산 생성/평가 시 chi2 기대값/분포 및 옛 공분산 비교; 44.4 증가분 중 절반 이상 제거 시 H1 기여. 합성 null을 관측 유의도로 읽지 않음. |
| P4 | H1: 서로 다른 사이트/마스크/영점/지도 조건부 공분산 재사용. H2: 잔차 자체 또는 미지 교차항/거리·선택. | 실제 CORAS 256 residual ID·SHA 확인, 공통 지지집합에서 A_mask를 다시 적용, 동일 A로 전/후와 측정·조건부 covariance 분리. STF, dipole, trace, eig/condition, mask 교차. 2MRS residual의 2M++ 이전은 proxy. 2M++ 자체 residual/교차항 없으면 정식 covariance NOT_RUN; calibration/selection은 명시적 시나리오만. SDSS noise-only mock 참조와 관측-참 logdist의 그룹/은하 및 FP 단계별 분해 가능성 확인, 1.24를 전체 CF4에 외삽 금지. |
| P5 | H1: 좌표/단위/실공간 vs 적색편이. H2: Wiener attenuation/재구성 입력 차이. | cube metadata, 축·벡터 회전/단위, 좌표 및 interpolation 반례, 동일 마스크 예측 회귀. 원 규약 외 민감도만, s 변화와 잔차 비교; 입력 posterior/실공간 지지집합 없으면 구분 불가. in-sample. |
| P6 | H1: Tempel 군 집합 또는 거리/적색편이 변환. H2: 출판 표의 별도 정의/오류. | 공통 PGC, T17 flag, 구성원 평균, z 차이와 Δz/z² (z>0), 선형·이차식 및 반올림 잔차. 후보 식이 95% 이상을 2 km/s 이내 설명해야 '규칙 확인'; 아니라면 부분. SDSS logdist의 정의상 기울기, EDD 재사용 독립성 및 타지표 비교. |
| P7 | H1: 옛 거리/적색편이 의존. H2: 위치만/독립 표본. | git grep R54–94 및 manuscript, 파일/줄/표/의존 경로. 값 변경/부호만/무관/판단 불가. 코드 사용을 추적하지 못한 문장은 판단 불가. |

감사: ln(fV/H)-MAG*(DM-25)의 양의 vpec 부호, fV와 cz 변환 및 luminosity distance derivative, 표본 경계, EDD table keys, anchor 228, method 열 순서/가중치, 영점 변화의 finite difference, P+ zCMB/zHEL/cov 단위 및 상수 bin, SDSS mock 군 redshift 보정, ill-conditioning(whitened design SVD), 부호 순환성. 합성 반례는 실제 자료 귀속과 구분. 결과 사실/해석/미해결, 사후 선택 표기. 사용 불가 자료 및 미실행 시험 NOT_RUN. 보고서에는 물리/통계만. 기존 파일 수정 없음.
