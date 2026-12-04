# R175 — R32 공통 fibre의 다중 지도 정보손실과 추정 연산자 진단

작성 기준일: 2026-12-04, Asia/Seoul. 저장소 기준은 BASELINE.json의 실제 HEAD/tree이며, 최종 전달 commit은 Git 전달 기록에서 별도로 확인한다.

## 1. 결론

이론 R1–R10과 뒤따르는 코딩 C1–C10을 실행했다. 기존 R32의 사중극–팔중극 수축 기하를 출발점으로, 여러 지도 제품이 같은 사중극 기준에서 공유하는 4차원 kernel, 공동 Gram 실현 조건, 요약량만 주어졌을 때 산란의 달성 가능한 정확한 범위, 기준 사중극 변화의 안정성을 유도했다. 기존 외장하드의 Planck 네 제품과 WMAP9에 실제로 적용했고, 별도의 역사적 FFP 300쌍에서는 소음 반응을 분석했다. 신규 관측 데이터 다운로드는 없었다.

결정적인 독립 우주론 논문의 novelty/significance는 **not_established**다. 다만 이번에는 단순히 더 많은 null test를 쌓거나 또 다른 카탈로그로 이동한 것이 아니라, 원래 R32의 수학적 대상에 유용한 확장과 반례, 실행 코드, 실제 공동 정보의 가치, 처리 선택에 따른 변화의 분해를 추가했다. 권고하는 다음 산출물은 **R32–R175 통합 방법론 원고**다. R175를 새로운 우주 비등방성·chirality 검출로 포장해서는 안 된다.

세 번의 구체적인 수정 라운드를 거쳤다. 마지막 독립 검토는 이론과 구현이 일치하는 조건부 방법론 범위에 PASS를 부여했다. 외부 최초성, 우주론적 유의성, 전경·잡음·기기별 인과 분리는 그 판정에 포함되지 않는다. 전체 근거는 theory/, literature/, review/, MAP_RESULTS.json, JOINT_REFINEMENT.json, OPERATOR_DIAGNOSIS.json과 PAIRED_RESPONSE.json에 보존했다.

## 2. 원 계보에서 무엇을 이어받았는가

핵심 출발점은 기존 R32 원고의 정확한 수축 정리다. 그 원고는 실수 STF 사중극 Q와 팔중극 O의 수축 v=O:Q, 주어진 Q에서의 최소 노름 lift, fibre, ellipsoid와 chirality의 sharp bound를 이미 다룬다. 이번의 주장은 그 결과를 새 이름으로 재발표하는 것이 아니다. 하나의 O에서 여러 O_a로 확장할 때 개별 요약량이 충분하지 않다는 점을 정확하게 정식화하고, 실제 지도간 비교에 필요한 공동 정보를 찾아낸 것이다.

| 기존 자산 | 이번에 실제 사용한 역할 | 기여 상태 |
|---|---|---|
| R32 원고와 수축/adjoint 정리 | 공통 fibre, 최소 lift, 기존 sharp bound의 출발점 | 기존 내부 결과, 원고 불변 |
| scripts/observed_runs/rebuild_mes_tensor_carriers.py | 정규직교 실수 조화함수 계수를 STF Q/O로 변환; 역사적 carrier와 ID 검증 | 기존 이식 코드 재사용 |
| obsstat.r7_cmb_product_response.real_design | 동일 좌표·위상 규약의 pixel 회귀 design | 기존 이식 코드 재사용 |
| 보존된 FFP CMB/CMBNOISE carrier | 동일 ID 300쌍의 실제 차이 분석 | 기존 생성물 재사용, 연산자 한정 |
| R165–R174 분석 코드 | 중심 추론·새 방법의 근거로 사용하지 않음 | 추후 보조 자산으로 유지 |

광학 inverse 계보는 수학·물리적으로 중요한 대안이지만, 현재 검증된 절대 intercept 관측 입력이 없는 상태에서 곧바로 새로운 데이터 논문이라고 선언할 수 없었다. R152의 공동 확률/LP 방법도 유용하지만 알려진 일반 기법을 반복하는 것만으로 새 중심 기여가 생기지 않는다. 이번에는 이미 존재하는 정확한 수학과 실제 signed 다중 지도 입력의 접점을 선택했다. CAMB/CLASS 또는 N-body를 새로 도입해도 이 고정된 저차 STF 문제의 정보손실이나 map-level 교차 공분산을 만들어 주지는 않으므로 사용하지 않았다.

## 3. 정식화와 유도된 결과

### 3.1 공통 기준, 단위와 kernel

공통 Galactic 좌표계에서 Q∈STF²(R³), O_a∈STF³(R³)를 사용한다. 내적은 모든 ordered index를 합한 Frobenius 내적이다. 각 Q/O 성분의 단위는 μK, v_a=O_a:Q의 단위는 μK²다. 이하 한 비교 안에서는 모든 a에 같은 비영 Q를 사용한다. 지도별로 서로 다른 Q_a를 사용한 사영들을 빼면 이 공통 fibre의 명제가 아니다.

수축 C_Q와 그 adjoint L_Q에 대해

\[
M_Q=C_QL_Q=\frac{\|Q\|^2}{3}I+\frac25Q^2,
\qquad P_Q=L_QM_Q^{-1}C_Q,
\qquad N_Q=I-P_Q.
\]

Q≠0이면 M_Q는 양의 정부호이고 P_Q는 rank 3인 정사영, N_Q는 rank 4인 정사영이다. O_a=L_QM_Q^{-1}v_a+k_a, k_a∈ker C_Q로 유일하게 분해한다. 서로 다른 고유값이 필수는 아니며 축대칭 Q에서도 성립한다. Q=0에서는 rank가 바뀌므로 별도의 퇴화 경우로 분리하며 API는 이 공통 rank-3 사영의 정의역에서 제외한다.

### 3.2 공동 Gram 실현과 개별 비교의 한계

주어진 v_a와 후보 전체 Gram S_ab=〈O_a,O_b〉에 대해

\[
E_{ab}=S_{ab}-v_a^{\mathsf T}M_Q^{-1}v_b
\]

가 실제 팔중극들의 집합에서 나올 필요충분조건은

\[
E\succeq0,\qquad \operatorname{rank}E\le4
\]

다. 필요성은 E가 공통 4차원 kernel 벡터들의 Gram이라는 사실이고, 충분성은 rank≤4 Gram factor를 그 kernel에 등거리로 넣어 O_a를 구성하면 얻어진다. 이 과정은 일반적인 Gram completion을 STF fibre에 적용한 것이며, 일반 Gram 원리의 최초 발견을 주장하지 않는다.

이 조건에는 pairwise 검사보다 강한 공동 내용이 있다. 대각이 1이고 비대각이 −3/4인 3×3 E는 모든 2×2 principal block이 가능하지만 전체 최소 고유값이 −1/2라 실현되지 않는다. 또 E=I_5는 모든 4개 부분집합이 가능해도 전체 rank가 5라 이 fibre에서는 불가능하다. 반면 실제 완전한 O_a에서 계산한 E가 위 조건을 통과하는 것은 구성상 항등식이다. 따라서 그 통과를 하늘의 발견으로 세지 않는다.

### 3.3 개별 요약량으로 가능한 산란의 정확한 구간

각 제품에서 v_a와 o_a=||O_a||만 남아 있다고 하자. 먼저

\[
r_a^2=o_a^2-v_a^{\mathsf T}M_Q^{-1}v_a\ge0
\]

여야 한다. 고정된 비음수 가중치 w_a, Σ_aw_a=1에 대해 전체 산란과 visible 산란은

\[
S_{\rm tot}=\sum_aw_a\|O_a-\bar O\|^2,
\quad
S_{\rm vis}=\sum_aw_a(v_a-\bar v)^{\mathsf T}M_Q^{-1}(v_a-\bar v)
\]

이고 S_hid=S_tot−S_vis다. μ=Σ_aw_ar_a², s_max=Σ_aw_ar_a, s_min=max(2 max_a(w_ar_a)−s_max,0)라 놓으면

\[
\boxed{\ \mu-s_{\max}^2\le S_{\rm hid}\le\mu-s_{\min}^2\ }
\]

의 양 끝이 모두 달성된다. weighted kernel 벡터의 resultant 길이가 polygon inequality의 [s_min,s_max] 전 구간을 채우기 때문이다. 필요한 구성은 4차원 kernel 안의 2차원 평면에서도 가능하다. 이는 고전적인 polygon reachability를 적용한 정확한 identified set이며 confidence interval이 아니다.

개별 요약량에 단 하나의 공동 스칼라 g=||Σ_aw_aO_a||²를 더하면

\[
S_{\rm hid}=\mu-g+\bar v^{\mathsf T}M_Q^{-1}\bar v
\]

로 aggregate hidden scatter가 정확하게 정해진다. 모든 개별 residual 방향을 복원할 필요는 없다. 이 결과가 이번 공동 분석의 가장 분명한 질문이다. 어떤 요약량이 충분한지와 무엇을 더 보존해야 하는지가 명시된다.

### 3.4 기준 Q가 바뀔 때의 안정성과 조건수

두 기준 P,Q 사이의 혼합 연산자는

\[
C_PL_Q=\frac{P:Q}{3}I+\frac23QP-\frac4{15}PQ.
\]

순서는 중요하다. 이 식과 3×3 principal-angle 계산으로 7차원 전체 행렬을 직접 구성하지 않고도 d(P,Q)=||P_P−P_Q||₂를 구할 수 있다. 같은 nonzero 산란 ensemble에 대해서는

\[
|f_{\rm hid}(P)-f_{\rm hid}(Q)|\le d(P,Q).
\]

또한 κ₂(M_Q)≤5/3이며, 고유값 비가 (1,−1/5,−4/5)인 경우에 equality가 성립한다. 상대적인 metric 조건수의 이 유계성과 Q→0에서 M_Q^{-1}의 절대 크기가 발산하는 사실은 모순되지 않는다. 계산에서는 Q를 정규화한 뒤 중심화한 차이를 사영한다. 공개 함수는 유한성·대칭성·tracefree·비영 기준을 검사한다.

## 4. 가장 가까운 기존 방법과의 정면 비교

O:Q 자체는 새 harmonic coupling이 아니다. V₂⊗V₃의 L=1 irreducible channel이며, 단일 실현 BipoSH/CG quadratic product의 상수배다. 현재 STF 규약에서

\[
\mathcal P_1[(Q:nn)(O:nnn)]=\frac6{35}(O:Q)\cdot n.
\]

이 정규화는 구면 6차 모멘트와 수치 quadrature로 독립 확인했다. Planck 2013 XXIII §5.7 Eq.(34)에는 전체 BipoSH covariance 표현이 이미 있으며, Eq.(37)의 modulation estimator는 또 다른 추론 대상이다. 단일 실현 값, ensemble covariance, calibrated modulation amplitude를 섞지 않는다.

더 강한 conventional baseline도 구현했다. Pointwise product에는 L=1,3,5가 있으며, bilocal BipoSH의 L=2,4와는 다르다. Q의 주축 좌표에서 O(x)=xyz를 택하면 L1과 L3 모두 보지 못한다. 반면 고정된 비영 Q에 대해 L5 채널만으로 O를 정확하게 결정할 수 있다. Fischer decomposition과 r²의 소인수 성질로 증명되며, 이것은 알려진 Cartan product 구조의 적용이다. 실제 다섯 Q에서 numerical rank는 L1/L3/L5 각각 3/6/7, L1+L3은 6이었다. L5 역문제의 조건수는 1.768–1.812, 복원 상대오차는 최대 3.16×10⁻¹⁵였다.

따라서 주장할 수 있는 것은 일부러 남긴 특정 요약 채널이 얼마나 잃는지, 어떤 공동 정보로 그 손실을 식별하는지, 처리 선택이 그 답을 어떻게 바꾸는지다. 이미 보유한 full O를 다른 기저로 표현했다고 관측정보가 추가되는 것은 아니다.

직접 대조한 선행·최근 문헌의 경계는 다음과 같다. 세부 접근 수준과 DOI는 literature/SOURCE_INDEX.json에 남겼다.

| 기존 연구 | 이번 주장의 경계 |
|---|---|
| Planck 2013 XXIII, BipoSH | 수축과 off-diagonal harmonic 정보는 기존이다. |
| Desmorat et al., 2105.14930; Pisanty, 2603.26793 | tensor invariant, chirality 자체의 일반 최초성은 주장하지 않는다. |
| Laurent–Varvitsiotis, 1204.0734 | rank-constrained Gram의 일반 수학은 기존이다. |
| Slosar–Seljak; de Oliveira-Costa–Tegmark; Copi et al. | Q/O 복원 오차, full coefficient 정보, 지도간 정렬 비교는 기존이다. |
| BeyondPlanck XI, A&A 675 A11 (2023) | end-to-end posterior와 계통오차 propagation은 이번 deterministic carrier 진단보다 강한 추론 기준이다. |
| Cosmoglobe DR1; Patel–Aluri–Ralston 2025 | Planck–WMAP 공동 처리와 여러 release 비교는 이미 존재한다. |
| Herold et al. 2026, 2509.03720v2; Gandhi 2026 | 저차 multipole anomaly와 대체 지도 비교는 현재도 활발하다. 후자는 초록 수준의 접근 제한을 보존한다. |

문헌 조사에서 부재를 확인하지 못했다는 이유로 이번 STF-specific 결과의 세계 최초성을 단정하지 않는다. 문헌 원리와 직접 유도 결과를 분리한 채 R32의 정확한 정리와 묶어 평가해야 한다.

## 5. 실제 공동·교차 분석

### 5.1 입력과 추정 대상

Planck PR3 SMICA, Commander, NILC, SEVEM 및 WMAP9 ILC의 로컬 FITS만 읽었다. Planck K_CMB를 μK로, WMAP mK를 μK로 변환했다. 모든 지도는 Galactic NESTED다. Planck common intensity mask와 WMAP KQ75를 사용하고, coarse pixel의 모든 fine pixel이 유효한 경우만 포함하는 strict mask를 적용했다.

주 분석은 NSIDE64, 공통 intersection, 실수 조화함수 ℓ=0…5 동시 equal-pixel 회귀다. 그중 ℓ=2,3을 signed Q/O carrier로 보존한다. 이 대상은 **명시된 처리로 얻은 공개 지도 carrier**이며, unbiased true-sky posterior라고 가정하지 않는다. 제거된 고차 구조, 전경, 서로 다른 beam과 component separation의 영향은 남을 수 있다. 저차 beam scalar 보정은 별도 민감도 검사이며 cut-sky의 정확한 역연산이 아니다.

주 mask는 27,117 pixels, f_sky=0.5516968이고 design condition은 4.2525다. QR와 normal-equation 전체 fitted coefficients 차이는 최대 8.53×10⁻¹⁴ μK였다. bandlimited injection은 2.58×10⁻¹⁴ 이내로 복원했다. 이런 구현 검산은 실제 foreground/noise 모형의 적절성을 검증하는 것은 아니다.

### 5.2 개별 분석으로 얻을 수 없는 공동 결과

SMICA Q를 모든 O에 공통으로 적용하고 5개 제품에 같은 가중치를 주면 다음과 같다.

| 양 | 값 |
|---|---:|
| 전체 산란 S_tot | 4.30707775 μK² |
| 수축에 보이는 S_vis | 3.14338003 μK² |
| kernel 산란 S_hid | 1.16369772 μK² |
| hidden fraction | 0.27018266 |
| 다섯 Q 기준을 각각 공통 적용했을 때 범위 | 0.24793–0.29704 |

hidden은 관측되지 않은 새 물리 신호라는 뜻이 아니다. 현재 선택한 수축 요약에 보이지 않지만 full octupole 차이에는 이미 들어 있는 성분이다.

각 지도별 v와 ||O||만 보존했을 때 S_hid는 [0.10665605,273.29071821] μK² 어디에나 있을 수 있다. hidden fraction의 달성 가능한 범위는 [0.032817,0.988629]다. 실제 공동 정보를 사용하면 1.16369772 μK², 0.27018266으로 결정된다. 이것이 여러 지도를 따로 분석하는 것과 공동 분석하는 것의 차이다. 큰 구간은 통계적 불확실성이 아니라 선택한 요약에서 지워진 식별 정보다.

같은 five-product weighting에서 전체 산란의 **83.8106%**는 WMAP와 네 Planck 제품 평균 사이의 차이에서 나온다. 네 Planck 제품만의 hidden fraction은 0.36143962, Planck mission 전체와 WMAP에 각각 1/2를 주는 가중치에서는 0.26036461이다. 한 하늘을 공유하는 제품들을 독립 데이터 다섯 개처럼 해석하지 않는다.

열 쌍의 지도에서 octupole power-axis 각도 차이는 0.180°–1.272°지만, pair별 hidden fraction은 0.140–0.783에 걸친다. 작은 전체 차이를 가진 쌍과 큰 전체 차이를 가진 쌍은 별개로 읽어야 한다. 비율만 비교해 어느 제품이 더 나쁘다고 순위를 매기지 않는다.

![공동 정보의 역할](figures/joint_information.png)

그림의 오른쪽 구간은 개별 요약량만으로 가능한 deterministic set이며 신뢰구간이 아니다. 왼쪽은 관측 하늘의 분산 추정이 아니라 정해진 다섯 제품의 가중 제곱차 분해다.

### 5.3 실패한 안정성을 보존하고 원인을 분리했다

회귀 cutoff L을 바꾸면 N64의 hidden fraction은 L5에서 0.27018, L8에서 0.64271, L12에서 0.051745로 크게 변한다. 따라서 27%라는 숫자를 하늘의 보편적 성질로 제시할 수 없다.

같은 L에서 기준 제품을 바꾸는 것과, L을 바꾸면서 Q 자체가 변하는 것은 다르다. 행에는 Q를 적합한 L, 열에는 O ensemble을 적합한 L을 놓으면 다음을 얻는다.

| Q 기준 L / O ensemble L | 5 | 8 | 12 |
|---|---:|---:|---:|
| 5 | 0.270183 | 0.168814 | 0.279738 |
| 8 | 0.519099 | 0.642708 | 0.484461 |
| 12 | 0.204152 | 0.163587 | 0.051745 |

Q 기준 L5–L8 projector distance는 0.996986, L5–L12는 0.871884다. 비교하는 부분공간 자체가 크게 움직인다. 이 표는 O 변화와 기준 부분공간 변화가 함께 섞인 원래의 세 숫자를 분리한다. 특정 foreground 또는 noise 성분에 대한 인과 귀속은 아니다.

또 strict mask를 해상도별로 다시 만들면 f_sky가 N64에서 55.17%, N128에서 62.61%로 달라진다. 이것을 단순한 해상도 수렴 검사로 부를 수 없었다. N64의 허용 영역을 그대로 N128의 네 child pixel로 확장한 대조를 추가했다.

| 회귀 L | N64, 원래 영역 | N128, N64 영역 고정 | N128, 자체 영역 |
|---|---:|---:|---:|
| 5 | 0.270183 | 0.273040 | 0.279998 |
| 8 | 0.642708 | 0.637653 | 0.637042 |
| 12 | 0.051745 | 0.050885 | 0.363832 |

L12에서는 영역을 고정하고 grid만 바꾼 차이가 −0.000860인 반면, N128에서 mask support를 바꾼 차이는 +0.312947이다. 후자의 경로에서 total scatter도 59.20836에서 8.09075 μK²로 바뀐다. 이는 이 처리 경로에 대한 정량적 분리이며 보편적인 mask 효과 크기는 아니다. 동일 footprint에서도 L dependence는 남는다.

Full-sky complement의 N128/L5와 L8 hidden fraction은 0.424818724와 0.424818307로 가깝다. 이 사실은 처리 민감도의 비교 자료지만, 결과를 본 뒤 더 안정적인 full-sky를 새로운 primary로 바꾸지 않았다. 전경이 포함된 공개 map의 full-sky carrier를 foreground-free 하늘로 재해석하지도 않는다.

![연산자와 영역 대조](figures/operator_controls.png)

## 6. 기존 FFP 소음 실험을 어떻게 통합했는가

역사적 CMBNOISE와 CMB-only carrier의 ID 00000–00299를 정확하게 대응시켰다. 평균 ||δO||는 0.759059 μK다. 같은 δO를 고정 observed Q, 각 realization의 clean Q, noisy Q로 사영한 hidden fraction 평균은 각각 0.606582, 0.571036, 0.570764다. noisy-minus-clean Q 선택에 따른 fraction 변화의 이 유한 pool 중앙 95% 범위는 [−0.008992,0.010520]이다.

이 결과는 Q가 데이터에서 추정될 때 reference uncertainty가 어떻게 들어오는지를 별도 연산자에서 보여 준다. 그러나 이 FFP carrier는 full-sky harmonic bandlimit 후 낮은 해상도에서 masked fit한 역사적 생성물이다. 새 다섯 지도는 coarse pixel을 직접 masked fit했다. 둘을 동일 연산자라고 할 수 없으므로 FFP pool로 새 관측 fraction의 cosmological p-value나 Planck–WMAP joint covariance를 만들지 않았다.

2048회의 Haar 상대 회전에서는 fixed observed scatter에 대한 평균이 0.57705±0.00459(Monte Carlo mean SE)였고, 해석적으로 기대되는 평균은 4/7이다. 관측 fraction은 이 기하학적 benchmark의 특이한 꼬리에 있지 않다. 이 회전 distribution은 cosmological null도, 일반적인 Beta law도 아니다. 어떤 sigma 검출로 환산하지 않았다.

## 7. 검증, 적대적 감사와 남은 blocker

최종 19개 테스트는 1.48초에 통과했다. 추가적인 독립 Cartesian collocation reconstruction은 실제 7개 초기 configuration × 5개 Q 기준의 hidden fraction을 최대 2.95×10⁻¹⁵ 차이로 재현했고, 300쌍의 세 기준 비교도 최대 1.66×10⁻¹⁴ 차이였다. 독립 reviewer는 production 파일을 변경하지 않았다.

두 실제 수치 결함도 발견하고 고쳤다. 첫째, 전체 데이터의 최대 크기로 만든 tolerance가 작은 행의 불가능한 contraction을 허용했으므로 행별 feasibility scale로 바꿨다. 둘째, 큰 공통 평균 주변의 작은 산란이 두 second moment의 차에서 상쇄됐으므로 먼저 중심화한 뒤 metric을 적용하도록 고쳤다. 반례를 그대로 테스트에 넣었다. NASA가 지정한 WMAP mask 열 N_OBS로 loader를 수정했고, 기존에 쓴 TEMPERATURE와 exact member의 3,145,728개 모든 값이 byte-identical임을 보존해 원 결과의 정당성을 확인했다.

| 주장 또는 작업 | 상태 | 남은 조건 |
|---|---|---|
| R32에서 유도한 공통 fibre, sharp identified set, reference stability | derived, numerically checked, implementation-verified | 외부 최초성은 별도 미확정 |
| 다섯 실제 제품의 정해진 estimator 아래 산란/공동정보/영역 효과 | implementation-verified descriptive result | 보편적 하늘 값으로 외삽 불가 |
| R32–R175 방법론 원고 작성 | 실행 가능 | full BipoSH 기준과 제한을 본문에 포함 |
| 일반적인 새 BipoSH 또는 CG coupling 발견 | 성립하지 않음 | 기존 구조를 명시적으로 인용 |
| 우주 chirality/anisotropy 검출 | not_established | joint map/noise/foreground/calibration 전파가 없음 |
| 기기·전경·잡음의 인과 분리 | blocked for physical attribution | 해당 처리와 맞는 joint generative covariance 필요 |
| 역사적 FFP로 새 masked estimator의 유의성 계산 | 허용되지 않는 전이 | 연산자가 다르며 cross-mission noise block이 없음 |

따라서 no-download 목표는 **이 수학적·조건부 방법론 연구의 완결**로 충족된다. 현재 입력으로 완결할 수 없는 물리적 likelihood까지 완결했다고 주장하지 않는다. 새로운 데이터가 없다는 이유로 새로운 이론과 deterministic joint analysis도 불가능하다고 일반화하지 않는다.

## 8. 다음 원고의 중심과 stop condition

제안 제목은 **Sharp contraction geometry and information loss in joint low-multipole CMB summaries**다. 원 R32의 정확한 수축/최적 경계 → 다중 fibre와 식별 구간 → reference stability → conventional BipoSH 비교 → 실제 Planck/WMAP의 처리 의존성 순서가 적절하다. 이 제목은 새 우주론 신호를 전제하지 않는다.

새 원고의 핵심 표는 (i) 주장과 기여의 계보, (ii) summary-only 구간과 실제 joint 값, (iii) reference-by-carrier crossed matrix, (iv) fixed-footprint 비교다. 불필요하게 여러 카탈로그의 Q나 p값을 합칠 이유가 없다. 기존 이론 원고는 보존하고 새 working copy에 통합해야 한다.

추가 관측 fit, 더 많은 mock 수, 또 다른 임의 mask의 탐색은 현재 결론을 바꿀 명확한 질문이 없다면 중지한다. 남은 일은 원 R32 대비 정확한 수학적 증분을 독자가 검증할 수 있게 서술하고, 가까운 선행연구와 직접 비교하며, 표와 그림을 보존된 JSON에서 생성하는 것이다. 외부 최초성이 부정되는 구체적인 선행 정리가 발견되면 그 정리를 재인용해 기여 범위를 줄인다. 본문이 processing-dependent diagnostic 이상을 요구하게 되면 물리 주장 gate를 다시 열지 말고 미완결 조건을 명시한다.

## 핵심 공개 출처

- Planck Collaboration, *Planck 2013 results. XXIII. Isotropy and statistics of the CMB*, A&A 571 A23, DOI: https://doi.org/10.1051/0004-6361/201321534 ; https://arxiv.org/abs/1303.5083
- Colombo et al., *BeyondPlanck XI. Bayesian CMB analysis with sample-based end-to-end error propagation*, A&A 675 A11 (2023), https://arxiv.org/abs/2208.14276
- Patel, Aluri & Ralston, *CMB low multipole alignments across WMAP and Planck data releases*, MNRAS 539, 542–556 (2025), https://arxiv.org/abs/2405.03024 ; https://doi.org/10.1093/mnras/staf461
- Herold et al., *Nearly Full-Sky Low-Multipole Cosmic Microwave Background Temperature Anisotropy: III. CMB Temperature Anomalies*, ApJ 1005, 146 (2026), https://arxiv.org/abs/2509.03720 ; https://doi.org/10.3847/1538-4357/ae6860
- Laurent & Varvitsiotis, rank-constrained Gram completion, https://arxiv.org/abs/1204.0734
- Desmorat et al., https://arxiv.org/abs/2105.14930 ; Pisanty, https://arxiv.org/abs/2603.26793
- NASA LAMBDA, WMAP9 mask coordinates, ordering and authoritative N_OBS field: https://lambda.gsfc.nasa.gov/product/wmap/dr5/masks_info.html

문헌별 실제 접근 범위는 SOURCE_INDEX.json과 문헌 보고서를 우선한다.
