# R149: htt_base의 source-conditioned 형태 응답과 실제 자료 분석

## 실행 범위와 결론

R149는 BASS/REC/REI를 htt_base의 관측량 연구에 적용한 다음 이론 R1–R10과 코딩 C1–C10이다. 생산자 저장소의 연구 코드를 변경하지 않고, 검증된 native 실행의 정확한 source identity와 기존 실제 관측 처리 결과를 소비했다. 원래 R78 42개 노드의 acceptance와 통합 60개 노드·129개 edge를 보존했다. 이번 계산·코드 완료와 원래 물리적 추론 조건의 완료를 구분한다. 최종 단계별 push와 실제 작업별 상태는 `STAGE_PUSHES.json`, `EXECUTION_SUMMARY.json`, `C10_FINAL_CHECK.json`에 있다.

주요 진척은 (i) 공통 진폭·회전과 기준 광학깊이를 제거한 기하별 REC/REI 형태 응답, (ii) native 초기자료의 독립 Codazzi flux와 정확한 constrained derivative, (iii) 실제 Commander 300쌍을 이용한 공분산·유한 순위 계산, (iv) 동일 추정기의 SMICA 및 분할 자료 대조, (v) 기존 Gaia 자료로 소실된 입력을 재구성한 프레임 분석이다. 관측 우주론적 significance나 publication readiness를 새로 인증한 결과는 아니다.

## 1. 물리 응답: 공통 회전, 진폭, 기준 광학깊이

복소 T/E/B 전구면 계수는 ell=2,...,8의 모든 m을 포함한다. 물리적 reality 조건을 적용하면 231개 독립 실수 좌표다. 각 성분의 구면 RMS metric은 Re(sum a* b)/(4 pi)다. 서로 다른 ell과 T/E/B에 하나의 SO(3) 회전을 적용한다. 기준 신호 x에서 nuisance tangent를 N=[x,-i J_1 x,-i J_2 x,-i J_3 x]로 만들고, 안정화군이 있는 경우 실제 각운동량 block의 rank를 먼저 결정한다. 이 절차는 미소 회전과 진폭의 국소 소거이며, 전체 유한 orientation에 대한 likelihood 최적화와 다르다.

주어진 양정치 C에서는 Cholesky whitening과 nuisance QR/SVD로 residual과 joint Gram을 구한다. 관측 C를 공급하지 않은 native 결과는 구면 RMS metric의 결정론적 응답이다. 이 고유값을 Fisher 정보 또는 관측 검출률로 해석하지 않는다.

원래 REC/REI 기저 P의 가중 metric G=P^T diag(w) P와 기준 깊이 normal a=1을 사용한다. Z가 a^T Z=0의 직교 기저이고 L L^T=Z^T G Z라면 분석 행렬은

    B = P_N_perp M Z L^{-T}

이다. 우측 singular vector v에서 c=Z L^{-T}v를 회복하면 a^T c=0, c^T G c=1이다. 이것은 고정된 reference optical depth의 제약이다. 서로 다른 기하의 실제 native scalar optical depth와 동일시하지 않는다.

실제 baseline 응답에서 공통 진폭·회전 소거 후 RMS 비율은 다음과 같다.

| 기하 | REC | REI |
|---|---:|---:|
| VIh | 0.394366902439 | 0.271585987045 |
| VIIh | 0.242903982223 | 0.317551791870 |

즉 시험한 소스 이력의 응답은 단순 진폭·공통 방향 변화로 모두 흡수되지 않는다. 제한된 광학깊이 부분공간의 singular spectrum은 independent generalized eigenproblem과 정규화 차이 9.55e-12 이내로 일치했다. 같은 canonical axes에서 기하 VIh의 커널을 VIIh에 직접 이식하면 상대오차가 REC 3.56736, REI 185.47204였고, 반대 방향은 0.70523, 0.99616이었다. 이는 해당 소스·기하·정렬에서 무보정 이식이 실패한다는 결과다. 다른 전역 정렬이나 최적 변환의 존재를 배제하는 no-go 정리가 아니다.

VIh 최세 격자에서 공통 형태 RMS는 REC full 6.19672e-11, REC shape 3.18033e-11, REI full 2.47480e-10, REI shape 6.08728e-12였다. 각도 및 시간 분해능을 실제로 바꾼 차이는 약2.5e-15–9.5e-15였다. 유한 해상도 차이를 연속체 오차상한으로 부르지 않는다. source-depth residual은 2e-15 이하, source metric residual은 9e-16 이하였으며 12개 실제 기하에서 동일한 알고리즘을 적용했다.

이 native 관측자는 z=4이고 emission=1600, history join=20이다. bolometric T 및 Q/U 정규화도 실제 Planck 열역학 microkelvin 추정기와 다르다. 따라서 현재 source response를 z=0 Planck likelihood에 바로 넣지 않는다. 동일 관측자/소스 frame, 후기 이력, 단위 및 masking operator를 갖춘 전방 사상이 다음 물리 구현 조건이다.

## 2. 독립 normal-flux 구성

signature (-,+,+,+), N=c n/H, A=c a/H, S=sigma/H를 사용한다. E가 에너지밀도일 때 Omega_E=8 pi G E/(3 c^2 H^2), f=q/(c E)다. 독립 commutator–Koszul connection으로

    K = [tr(N^2) - (tr N)^2/2]/6 + A^2,
    Omega_E = 1 - tr(S^2)/6 - K - Omega_Lambda,
    F = 3 S A + ax(N S),
    div S + F = 0,       f = F/(3 Omega_E)

를 평가했다. 모든 입력은 Jacobi N A=0, trace-free shear, 양의 Gauss energy와 native admissibility를 검사한다. 63개 frozen 초기자료에서 connection/Codazzi 최대 상대 residual은 7.98e-17이고, 실제 R148 실행 40건·12개 기하의 초기 K, Omega_E, f, Jacobi norm은 최대 절대차0으로 재현됐다. 63개 모두 새 시간 진화를 실행했다는 뜻은 아니다.

정규화 분모의 변화까지 포함한 derivative는

    delta f = delta F/(3 Omega_E) - f delta Omega_E/Omega_E

이다. 네 chart 방향의 기존 0.04/0.02 finite stencil 오차비는 약4.00024였다. 이는 이 초기자료 함수의 central difference 결과다. radiation time solver의 정확도 차수를 새로 측정한 결과는 아니다.

STF5→flux3 선형사상의 SVD는 접근 가능한 flux, left-null, 최소 shear norm과 미식별 성분을 분리한다. exceptional N=diag(0,k,-k), A=(k/3,0,0)에서는 rank2와 F2+F3=0을 확인했다. rank는 각 정확한 Lie point의 성질이다. isotropic N의 IX 대표점 rank0을 전체 IX family에 일반화하지 않는다. 관측된 독립 normal stress/flux와 group-to-sky orientation은 여전히 필요하다.

## 3. 실제 Commander 300쌍: 계산된 순위와 물리적 null의 구분

로컬에 남아 있던 299개 reduction receipt에는 index00000–00299의 실제300개 signal+noise 쌍이 들어 있었다. 기존 과거 요약의30개보다 큰 실제 입력을 확인했다. 관측·모의15D 벡터는 동일한 R105 estimator, mask, beam/pixel convention을 사용한다. 원본307개 파일의 정확한 바이트를 보존했고, 압축 snapshot만으로 모든 배열의 bitwise replay를 통과했다.

관측을 포함한 N=301개 pooled 행에서 centered scatter A와 leverage h_i=y_i^T A^{-1} y_i를 계산하면, 각 행을 제외한 unbiased covariance의 Mahalanobis 값은

    T_i = [N/(N-1)]^2 (N-2) h_i / [1 - N h_i/(N-1)]

이다. 필요한 SPD 및 deletion rank 조건은 실제로 검사한다. 모든301행·7개 view의 점수를 직접 삭제 QR fit과 대조했다. 두 계산의 최대 상대 차이는4.36e-15, 2107개 주변 순위 및301개 전역 순위는 전부 같았다.

| 고정 view | 관측 T | 관측 이상 값의 수 / 301 |
|---|---:|---:|
| joint15 | 49.681369 | 1 / 301 |
| T5 | 1.095639 | 287 / 301 |
| E5 | 4.506701 | 141 / 301 |
| B5 | 40.820944 | 1 / 301 |
| TE10 | 6.125731 | 249 / 301 |
| TB10 | 42.010257 | 1 / 301 |
| EB10 | 46.601012 | 1 / 301 |

같은 pooled bank에서 일곱 view를 결합한 전역 순위는3/301이다. Exchangeability 아래 순열 등변 점수의 inclusive rank에 대한 유한 표본 보장은 성립한다. 현재 자료의 물리적 source law, 공통 foreground, noise simulation 잔차와 과거 statistic 선택 전체가 보장된다는 뜻은 아니다. 따라서 이 표는 조건부 경험 순위이고, Gaussian sigma나 검증된 우주론적 이상 검출로 변환하지 않았다. 독립 150/150 분할의 양방향 점검도 각각1/151이지만 이를 곱하거나 독립 증거로 합치지 않는다.

B covariance trace에서 noise 비율은0.921622, signal0.082664, twice-cross -0.004286이었다. 이 구조는 공통 residual과 noise/source model을 우선 확인해야 한다는 판단을 뒷받침한다.

## 4. 동일 추정기와 분할 자료의 반례 점검

기존 masked harmonic RHS와 저장된9x9/5x5 Gram을 풀어 Commander 계수를 최대5.16e-14 microkelvin 이내로 재현했다. real harmonic basis의 imaginary 부호와 T monopole/dipole nuisance를 포함했다. 같은 연산을 SMICA에 적용하고 각 source beam/pixel response를 구분했다. SMICA−Commander 상대 벡터 차이는 T0.07107, E0.55149, B0.17114이고 cosine은 각각0.99752,0.87773,0.98595였다. B의 유사성은 같은 하늘·공통 입력을 공유하는 component 제품의 결과이며 독립 검증으로 세지 않는다. 별도의 source-qualified SMICA null이 필요하다.

HM/OE half-difference 자료에는 각각7개 noise sample만 있다. 두 centered15D covariance의 실제 rank는6이다. 관측의 sample-support 밖 residual norm은 HM0.204393, OE0.0504684 microkelvin, centered 제곱 norm 중 비율은0.58645/0.33177이었다. 이 complement를 물리적으로 분산0인 영역으로 해석하지 않는다. 원래 B power upper rank는 둘 다8/8이었다. half-difference에서는 fullmap 공통 residual이 상쇄될 수 있으므로 fullmap null의 충족을 추론하지 않는다.

추가 S6 분석은8개 signed template·384개 orientation의 기존96개 요약을 정확히 재현하고,7개 비대조 template의21개 pair를 비교했다. 같은 orientation에서 signed amplitude만 profile한 cut-sky joint residual fraction의 median은 I–V0.001542에서 VIIh(+)–VIh(+)0.745554까지였다. 이 비교는 관측·noise weighting·서로 다른 orientation 최적화를 사용하지 않았다.

## 5. 실제 Gaia 입력 복구와 여섯 주제의 연결

과거 D08G counterpart FITS는 없어졌지만, 이미 받은 DR3 자료를 이용해 재구성할 수 있었다. membership FITS와 full CRF3 위치 및277개 AIP slice를 해시로 검증하고 S/X3,142개 source_id를 일대일 join했다. 위치는 독립 FITS와 대조했고, 원래 VOTable의 오차·상관계수 정밀도를 유지한 새7열 FITS를 실제로 생성·readback했다. 출력 SHA는 d8d37bf4810fb9021e770d8d4a3199e576eee19a8ea96e257b43a1d71b4c9db1이다. 원래 D08G의 정확한 바이트·개별 값 비교는 불가능하므로 새 source version으로 기록했다.

이 입력으로 실제 프레임 누설 분석도 실행했다. Radio–optical 정적 offset을 EDR3 기간으로 나눈 수치는 proper-motion의 물리적 상한이 아니다. 실제 해당 Q도 관측 spin6 Q보다 커 NON_CONSTRAINING이다. G/BP-RP 의존 frame model의 계산은 그 가정 아래 남는다. AGN 분할, 기존 Gaia sufficient-statistic replay, P1 공동2048draw, 일곱 PHY route, CF4 joint GLS, radio C1 조건부 분석과 frame registry도 실제 현재 환경에서 재실행했다. 각 출력의 과학적 제한은 결과 자체에 보존했다.

CF4에서 실제 선택·Malmquist·coherent velocity covariance와 공유 W1 물체의 cross covariance는 여전히 부족하다. 기존 working joint fit의 bulk/expansion dipole 간 강한 반상관은 두 sector를 독립 추정으로 취급하지 말아야 함을 보여준다. CF3 overlap의14개 입력 중9개는 exact,3개 VOTable은 changed bytes,2개 원래 metadata HTML은 missing이다. 과거 결과를 보존하고 새 source version 비교/재취득 준비로 남겼다. 2M++ velocity grid와 해석 convention도 미확보다.

## 6. 선행연구와 이번 novelty 후보

`LITERATURE_COMPARISON.json`은26개 1차 자료를 비교한다. 이온화 이력 PCA, 재결합 principal components, nuisance-hardened compression, exchangeable finite ranks는 이미 성립한 방법이다. 이들을 새 원리로 주장하지 않는다. 대표 원전은 Hu–Holder(2003, https://arxiv.org/abs/astro-ph/0303400), Hart–Chluba(2020, https://arxiv.org/abs/1912.04682), Alsing–Wandelt(2019, https://arxiv.org/abs/1903.01473), Shafer–Vovk(2008, https://jmlr.org/papers/v9/shafer08a.html)다.

현재의 구체적인 novelty 후보는 native constrained Bianchi manifold 위에 실제 REC/REI source operator, 공통 회전·진폭, 기준깊이 제약과 관측 추정기 조건을 결합하여 검증 가능한 형태 판별 문제로 만든 적용이다. 그 안에서 실제 소스 형태 잔차, 기하에 따른 커널 이식 실패, independent Codazzi image/derivative, 실제 source-bank와 component/split 차이를 수치로 연결했다. 독립성·출판 우선권을 확정한 문헌 전수조사나 전체 물리 모델의 검증은 아니다.

다음 수렴 목표는 하나의 지정된 기하·source history·observer에서 withheld perturbation의 관측 estimator 예측을 검사하는 것이다. z=4→0 및 thermodynamic/unit/mask bridge, 물리적으로 source-qualified joint null, 실제 selection/cross covariance가 들어오기 전에는 공동 Bayes evidence나 검증된 global-tilt/anisotropic-Hubble 검출을 주장하지 않는다. 내부 native code로 이 조건을 구성하는 연구는 계속 허용된다. 'external'이라는 과거 노드 문구 자체를 내부 개발 금지 사유로 사용하지 않는다.

## 7. 코드, 성능, 재개

새 core는 `htt/obsstat/morphology_response.py`, `htt/obsstat/ensemble_response.py`이고 실행 모듈은 `scripts/r149/`에 있다. `program_plan`은 원래60노드와129edge를 읽어 source·input·output identity를 확인한다. 로그와 실패를 남기고 fresh output directory를 사용한다. 모든 data dependency를 완전히 등록하지 못한 과거 job은 cache reuse를 금지하고 명시적인 fresh execution만 허용했다.

Commander의 동일7view 전체 계산을 실제 장치에서9번 교대로 측정했다. 공유 분해 median2.666976ms, 직접 삭제 QR130.822386ms로49.0527배였다. 파일I/O와 검증·메모리 계측은 timing에서 제외했다. 추적 할당 peak는268,323/220,361bytes로 공유 방식이 임시 메모리를 조금 더 쓴다. 최적화가 전체 분석49배 가속이라는 뜻은 아니다. 추가 Gaia 결과 동일성·실행시간과 실제 전체 regression은 `C8.md`, `C9.md`에 기록한다.

로컬 작업자는 `LOCAL_ANALYSIS_HANDOFF.md` 및60개 원노드의 `SCIENCE60_HANDOFF.md`에서 분석 job을 선택하면 된다. 데이터 취득 도구의 기본값은 offline plan이다. pinned Pantheon+/SDSS peculiar-velocity/Planck source와 Gaia query의 다운로드 준비를 포함하되 이 cycle에서 대용량 다운로드는 실행하지 않았다. 새 데이터가 필요한 경우 source ID·행 선택·단위·frame·covariance를 먼저 고정한 후 명시적으로 취득한다.

R148 임시 사본 삭제는 앞선 자동 승인 검토에서 추가 확인이 요구되어 실행하지 않았다. 원본을 보존한 채 검증된85,385,861byte archive로 closeout했다. 새 worktree는 만들지 않았다. R149의 최종 backup 및 상태 보존 확인은 `C10_BACKUP.json`, `C10_FINAL_CHECK.json`에 있다.


### 최종 기존 자료 대조

Pantheon+ 카탈로그와 두 covariance, SDSS randoms, 전체 SMICA FITS의 다섯 제품은 manifest checksum과 일치하여 재다운로드가 필요 없다. SMICA2,013,312,960bytes의 전체 SHA도 R95 source pin과 일치한다. 기존 SDSS PV 카탈로그는 요청한 release checksum과 달라 source-version/row 비교가 필요하고, mock archive는 이번 경로 조사에서 검증하지 못했다. `C10_DOWNLOAD_READY.json`과 `EXISTING_DATA.json`에 exact identity를 기록했다. 네트워크 데이터 전송은0건이다.
