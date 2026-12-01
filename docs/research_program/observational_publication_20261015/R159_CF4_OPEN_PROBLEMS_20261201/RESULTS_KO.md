| 문제 | 판정 | 핵심 수치 | 근거 파일 |
|---|---|---|---|
| P1 지도 배율 | 원인 확인(추정량 차이), 부분(물리적 원인) | 같은 CF4 2M++ 대각 잡음·4상수: 직접 0.789, 압축 1.518, 직교 보완 0.525; SN 대응 377행에서 군 z 효과 +0.195, 거리 교체 -0.058 | P1.json, P1_PROJECTION.json, P1_MANTICORE.json, P1_EXTERNAL_AUDIT.json, AUDIT_EDGE_CASES.json |
| P2 TF dipole | 부분 | 맞춤 CORAS proxy 38.0→34.32; 같은 823군 TF-비TF 15.13/12, 같은 1101군 riz-W1 0.57/12 (측정 독립 proxy) | P2.json, P4.json |
| P3 은하면 STF | 부분 | 전체 36.01, b30 43.29; 조건수 4.1–8.2→5.8–10.0, 최대 dipole-STF 상관 0.524→0.464 | P3.json, P4.json |
| P4 공분산 | 원인 확인(투영 오류), 부분(물리 공분산) | CORAS 원 투영 상대 오차 7.56e-16; 21,185군 맞춤 STF 35.84→36.01; 0.02/0.05 mag 가정 32.22/28.17; mock 2048 STF 분산비 1.232–1.257 | P4.json, P4_SDSS_MOCKS*.json, P4_SDSS_CACHE_PARITY.json |
| P5 CF4++ | 부분 | radial identity RMS 2.82e-13, 축 역순 303.48 km/s; s=0.153/0.161/0.243 (cz/100, comoving, noisy modulus proxy) | P5.json |
| P6 VizieR | 부분(군 단계 및 SDSS 부호 확인), 구분 불가(생성 원인) | 20,177/35,968군 Δcz>5; 이차식 -0.231116 cz²/c, 73.1%가 2 km/s 이내; 개별 은하 55,749개 cz 정확히 일치; EDD/옛 SDSS 기울기 -4.988/+4.970 | P6.json, P6_ORIGIN.json |
| P7 이전 기록 | 부분 | 891 텍스트 파일 조사, 500개 파일 3,420행 후보, 751행 옛 입력/표본 명시, 2,669행 판단 불가 | P7.json |

# 사실

**기준 재현.** R98 35,970군 계수 최대차 1.75e-16, 공분산 최대차 0. R158 EDD 35,932군, 지도 21,185군, STF 35.8377014, dipole 20.5722107, s=1.3456902±0.1225305. 모든 chi²는 명시된 가정 아래의 기술적 이차형식이다.

**P1.** 같은 대각 측정오차 및 네 적색편이 상수를 제거한 뒤, whitened 자료공간에서 32개 window 계수의 행공간과 직교 보완을 분리했다. s_direct=f*s_proj+(1-f)*s_perp, f는 지도 템플릿의 해당 행공간 Fisher 정보 비율. 전체 2M++ (0.789±0.044, 1.518±0.086, 0.525±0.051, f=0.266), SN (0.749±0.105, 1.401±0.197, 0.488±0.125, f=0.286). 2MRS 전체 0.903/1.495/0.580, f=0.353. 기존 CORAS 포함 압축 결과와 대각잡음 결과는 구분한다. 이 배율 차이는 서로 다른 공간의 회귀라는 사실로 확인된다. 한 개의 scale을 쓰는 모델의 부적합/모형 의존성을 뜻하며 beta 추정이 아니다.

Pantheon+는 zCMB, zHEL, m_b_corr, mag² 공분산에 (ln10/5)²를 곱한 뒤 4상수, 566행(454 SN)으로 0.535±0.125/0.814±0.131 (2M++/2MRS), V_ext 추가 0.262/0.577. CF4 SN 직접 0.749±0.105/0.907±0.108. HOST_RA/DEC 유효값 없음: 사전등록대로 SN RA/DEC 30″ 및 Δcz<1000, 일대일 후보 420개 중 지도 공통 377행(370군). 동일 초신성 사건임은 확인 불가. 동일 공분산에서 2M++ P+ 개별/군 z 0.470/0.665, CF4 거리 개별/군 z 0.412/0.612; 2MRS 0.750/0.887, 0.724/0.865. 군-개별 cz RMS 273.4 km/s. 관측거리 기준만, 지도 위치만 바꾼 교차시험도 상호작용을 보인다. 깊이·가중치·1/4/2000 km/s 구간 상수·V_ext·Coma 제거 결과 P1.json. 30″ 후보 전부 제외(사후 민감도) P+ 99행, 2M++ 1.128±0.288, 2MRS 1.150±0.281; 10″/60″에 민감, 독립성 확보 아님.

Manticore 401 기준 군집의 16,033 posterior sample에서 ICRS 방향 오차 1.27e-6, vr와 내적 RMS 1.92e-14 km/s. 원 회귀 0.722/0.668; target vr를 써서 만든 redshift 위치 대신 실공간 반경을 redshift 좌표로 넣는 민감도 0.642/0.645; 근접 CF4 후보의 관측 군 z 0.651/0.643 (232군). posterior 재구성과 관측거리 회귀는 동일 통계량이 아니다. 80개 realization 공통 21군에서 window 정규행렬 조건수 60.8/54.0/536.8, 가중 설계 조건수 7.8/7.3/23.2; 모두 rank 9, SVD-정규방정식 차 1.1e-14 이하. z=.06 유효 군집 수 5.07, dipole-STF 최대 상관 .743. 큰 조건수는 통계적 불충분함이며 그 자체가 부동소수점 오류라는 증거는 아님. DESI EDR 비CF4 1134개에서 동일 4상수 s=-.674±.333, 2000 km/s 상수 -.798±.353; Coma 제외 사후 1048개 .698±.641/.723±.658.

합성 s=1에서 지도 진폭 0.75→1.333, 추가 Gaussian 평활 1/2격자→1.088/1.182. 국소 log-distance 밀도 기울기 3 또는 3±u/300 가정→1.055/1.662/0.447; 거리 관측값 절단 120 Mpc 및 방향항 0/±0.15 u/300→0.843/0.449/1.266. 이는 주입 기대값이고 실제 선택함수나 beta 보정치가 아니다.

**P2.** 원 TF 단독 및 공식 거리의 측정오차만 사용하면 dipole 67.26/12, b30 40.10; CORAS 맞춤 proxy 34.32/12. 독립오차 가정 TF-비TF 공통 823군 15.13/12, STF 22.65/20; 평균 거리모듈러스 차 0.0246 mag. BTF riz(광학 합성, i 단독 아님)과 W1의 비대응 지도 잔차 dipole 14.56/38.08; 양쪽 측정이 있는 같은 1101군에서는 14.84/15.83, 거리차 dipole 0.57/12, STF 1.06/20. 공통 대상에서는 map/군 z가 상쇄되나 두 밴드 오차 상관 미상. 선폭 중앙값 아래/위 측정 dipole 29.86/73.02(사후 절단), 적위·은하면 및 적색편이별 norm은 P2.json. 자료원/소광에 대한 인과 귀속 불가.

**P3.** 각 절단의 실제 CORAS 256개 residual에 해당 A를 적용. 맞춤 STF 36.01/34.93/35.89/43.29; 같은 조건부 합성 흐름·잡음 256개에서 평균 19.54–19.76, 95% 분위수 30.61–31.29. 이 모형에서 E[chi²]=20이고 옛 covariance 이식 시 b30 기대 20.31. 절단에 따른 증가 8.55 중 1.27만 감소(사전 판정 기준 절반 미달). b30 최대 상관은 오히려 감소. 신호 원인으로 확정하지 않는다. EDD의 window별 지도 밖 역분산 weight 손실 0.030%, 1.425%, 33.49%, 88.32%: 특히 z=.08을 지도 내 자료만으로 일반화할 수 없다.

**P4.** CORAS 21,530사이트 중 지도 21,185 전부 포함, 345 제외. 잔차 벡터의 ID/해시/좌표와 원 투영을 재현했다. 같은 A의 2MRS 조건부 proxy로 STF 36.015, dipole 20.399, s=1.3451±.1224; 측정만 56.772/93.886. SDSS 우세군에만 대각 잡음 24% 추가 가정 STF 33.84. 독립 영점 0.02/0.05 mag 가정 32.22/28.17. 기존 '장 제거 전' 92.20은 조건부 residual 공분산에서 평균 0으로 놓은 기술값; 해당 조건부 CORAS 평균을 빼면 47.46(맞춤 proxy), 무조건부 null은 아님.

잔차 r=A(y-Ku)의 공분산은 A[C_y+K C_u K^T-C_yu K^T-K C_uy]A^T. C_y에는 측정·선택·거리 보정·군집·영점 간 공분산, C_u에는 비교하는 지도 자체의 예측오차가 있어야 한다. 2MRS 조건부 잔차를 2M++에 적용한 수치는 대리 진단. 250 km/s 대각 항 제거만으로 36.015→38.170(고정 A); 중복 여부 미정.

저장된 SDSS 2048개 mock의 noise=obs-true STF 분산비 [1.241,1.232,1.235,1.257], 관측/참 slope 평균 1.040, noise-flow 교차 trace/noise 0.104. 처음 16개 및 사후 자원제한 확장 128개 archive member를 직접 읽음(전체 무작위 표본 아님). 128개 raw noise 계수와 저장값 최대차 6.03e-13. 참 logdist의 ln(chi(z_obs)/chi(z_true))와 RMS 1.24e-9, 따라서 군 중심 이동 +ln(chi(z_cen)/chi(z_obs)) 부호 정상. 후보 군(동일 z_cen, 중심 속도 및 halo mass) 표준화 pair 교차 0.031, 개별 STF 분산비 [1.022,1.027,1.171,1.103], 군 평균 후 [0.942,0.989,1.155,1.091]; FP 입력 r/s/i perturbation 선형 R² 평균 0.042. 정확한 halo ID, 선택/FP likelihood 및 모수 공분산 부재로 1.24의 원인 분해는 불가. SDSS를 CF4 전체 null로 쓰지 않는다.

**P5.** NPZ 50,000점 vr_mean과 v_mean의 radial 내적 일치, 축 뒤집기 반례 실패. 절대 frame, 속도 단위, grid 좌표의 출처 문서 없음(CF4 FITS BUNIT 없음). R156 규약으로 cz/100, 공변거리, 관측 modulus 기반 반경을 비교했을 때 압축 s=0.153/0.161/0.243(마지막 4군 제외). 마지막은 noisy distance와 지도 좌표가 같은 입력에 의존하는 대리 실공간 민감도. voxel 독립 표준편차도 정확한 joint posterior가 아니다. in-sample.

**P6.** 차이 있는 군 중 이차식이 가장 강한 후보(-0.231116 cz²/c), 73.1%만 2 km/s 이내로 사전 기준 95% 미달. comoving conversion Ω_m=0.303327 사후 median fit 67.9%, RMS 146 km/s. Tempel flag 85.24%, non-Tempel 38.25% 변화; SDSS 포함 84.45%, 미포함 38.57%. 개별 은하 55,749개 공통 양의 cz에서 최대 차이 0 km/s; VizieR t3/t4 군 Vcmb 일치, fV는 자체 cz 공식과 RMS 0.291 km/s. Vhel/Vls도 같은 정도로 낮다. 따라서 단순 CMB boost, fV 계산 오류나 개별 은하 입력 차이로 설명되지 않는다. 군 집계 이후 변환의 정확한 규칙과 생성 경로는 구분 불가. SDSS 34,044개에서 DM-mu_H vs 공개 logdist_corr 기울기 EDD -4.988, VizieR +4.970, 올바른 -5 관계의 EDD RMS 0.0252 mag. EDD와 SDSS 공개표는 독립 거리 측정이 아니다. Mock의 참 logdist가 정의상 부호를 확립하고, 별도 DESI EDR에서 겹친 FP 951개의 상관 +0.816/-0.722 (EDD/VizieR), SDSS FP 926개만 +0.828/-0.747로 재현했다. 독립적인 관측 지표 대조이나 공유 FP/측광 계통은 배제 못 한다. 발행 단계 원인은 미확인.

**P7.** P7.json의 파일:줄은 원 기준 commit의 텍스트 목록이다. '값이 바뀜'은 명시적으로 옛 입력/35,970 표본에 결박되어 EDD 전환 시 수치 재평가가 필요한 후보(개별 값 변경 확인이라는 뜻 아님). 단순 문장 참조는 판단 불가. 바이너리 그림 및 전이적 의존성의 완전한 의미 분석 NOT_RUN. 옛 기록을 소급 수정하지 않는다.

# 독립 코드 감사: 결함 및 범위

| 파일:줄 (기준 commit) | 재현 | 결과/영향 |
|---|---|---|
| scripts/r157/stf_windows.py:64–81; scripts/r158/recompute.py:209–224 | covariance.py | 하나의 vc를 다른 A/표본/지도에 사용. STF 35.84→36.01, b30 44.39→43.29, TF dipole 38.0→34.32. 2MRS residual을 2M++로 이식하는 의미론적 문제는 남음. |
| scripts/r157/stf_windows.py:71–76 | covariance.py | 장 제거 전의 0-평균 unconditional 해석에 conditional covariance를 씀. STF 92.20 vs 맞춤 CORAS 평균 제거 47.46은 다른 질문. |
| scripts/r157/stf_windows.py:79–84; scripts/r157/external_checks.py:59–80,147–168,171–201 | scale.py; audit.py; source_checks.py manticore | 서로 다른 scale estimand의 비교. 같은 CF4 SN 대각오차, 상수 제거 후 직접 .749 vs 압축 1.401, 2M++ 전체 .789 vs 1.518. 원 코드는 각각의 정의를 계산하나 공통 beta로 비교하면 오류. Manticore 위치가 target vr에 의존. external_audit.py: 공통 21군 정규행렬 조건수 54–537, SVD와 직접해 일치. |
| scripts/r157/stf_windows.py:54–55; scripts/r98/cf4_p1.py:83–96 | audit.py | 고정 거리에서 z_obs=(1+z_cos)(1+u/c)-1의 정확한 ln fV 미분은 K=(1+z)/c[1/z+f'(z)/f(z)]. 현 근사 대비 평균 +5.50%, 최대 +9.90%; 같은 A/C에서 s 1.3451→1.2879, STF 36.015→35.197; 유한 z 변환 34.431. 완전한 flux Doppler 모델과는 구분. 250 항도 같은 근사. |
| scripts/r157/stf_windows.py:101–121 | edge_cases.py | non_SDSS 명칭과 달리 SBF/SNII/직접 거리 등 제외. 모든 비SDSS 거리 포함 시 지도 13,511→13,539군, 측정 STF 39.81→42.70, dipole 87.74→85.64, 직접 s .804→.805. CORAS exact 새 표본 수치는 NOT_RUN. |
| scripts/r157/cf4_input.py:120–126; scripts/cf4_release.py:56–70 | audit.py; edge_cases.py | 옛 edd_selection은 무오차 2선택군 제외, 새 adapter는 228 anchor 보충(그중 2선택), 38,057군 모두 보존. EDD 두 군 표 Vcmb 7행 차이 최대650 km/s, 선택 경계 이동 없음. group DM 동일. |
| scripts/r157/cf4_input.py:59–78; scripts/r98/cf4_p1.py:55–62; scripts/r157/stf_windows.py:85–94 | audit.py | R98 열 SNIa/FP/TFR; R157 SDSS/6dF/otherFP/TF/SN/other. 현재 열 교환 결함 재발 없음; 구성원 vs 군 가중치 소수 차이(FP RMS .0073). T=-MAG AF finite difference 7.7e-15, 0.05 mag prior STF 28.168→28.209. 과거 R100의 TFR/FP 혼동은 R158 정정에 따름. |
| scripts/r157/sdss_mocks.py:57–82 | mock_audit.py; cache_parity.py | 군 z 이동 부호 정상; 모형/군 상관과 선택 미포함. 조건수 SDSS 131–148, dip-STF .978; 6dF 21.5–23.9, .971. 단일 survey 계수 해석 주의. |
| scripts/r156/pvhub_field.py:40–75; scripts/r157/stf_windows.py:58–61 | audit.py; test_independent_audit.py | SG 방향 독립 astropy 대비 최대 1.47e-7, 지도 radial dot RMS 3.1e-7 km/s. affine 보간/경계 테스트 통과. 축/부호 결함 확인 안 됨. |
| scripts/r157/external_checks.py:147–168 | scale.py | P+ zCMB,zHEL,m_b_corr와 mag² 단위/4상수 원 회귀 재현. 전체 공분산 비대칭 3e-8 mag², 저z 사용 블록 대칭. 후보 중복 467/566행(30″), 독립 검정으로 확정 불가. 외부 DESI sign 대조는 external_audit.py (P1_EXTERNAL_AUDIT.json). |

# 해석 및 남은 결정

- 정식 결과: CORAS 적용 시 표본·가중치별 투영으로 교체해야 함. 조건부 평균과 무조건부 null 구분, scale을 압축/직접/군집으로 구분, 'non_SDSS' label 수정 또는 모든 지표 포함 재계산, P+ 중복과 군 z 명시, z=.08 지도 지지집합 명시. 이는 이전 파일을 변경하라는 자동 결정이 아니다.
- 소유자 결정: fV 선형 응답·250 km/s 및 완전한 관측거리 Doppler 모델의 통일, 지도별 matched covariance와 영점/selection/cross term 수집, TF의 실제 band/linewidth/extinction/error model, VizieR 군 표 생성 코드 확보. 현재 35.8을 대체할 보정 유의도는 산출할 수 없다.
- NOT_RUN: 2M++ 실공간 격자/지도 고유 residual ensemble 및 cross covariance, Manticore 3D 격자, CF4++ZOA, DESI DR1 PV, 정확한 CF4++ posterior 입력·joint voxel covariance, 정확한 SN event 대응·교차 공분산, TF 개별 i-band 거리 및 독립 소광/광도자료원 효과, SDSS 전체 2048 raw 재투영/군-ID 및 FP 오차성분 분해, P7 전이 의존성 수치 재생성. 필요한 자료가 없거나 실행 범위를 넘는다.
