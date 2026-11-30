# 분포 diagramm에서 5변수 텐서 통계방법론으로

2026-11-30. 사용자의 진행 중 추가 요청을 같은 단일 R1–R10 이론 루프에 통합했다. 이 문서는 실제로 유도한 분석 절차와 필요한 데이터 계약이다. 관측 데이터 분석을 실행했다는 보고가 아니다.

## 1. Diagramm의 객체를 법칙과 법칙의 집합으로 확장한다

문맥 \(c\)는 probe, frame, depth, mask, scale, selection, calibration 및 source identity의 명시된 조합이다. 문맥의 carrier \(Z_c\)는 scalar 하나가 아니라 signed tensor·functional·path 공간이다. 법칙은 \(P_c\in\mathcal P(Z_c)\), 아직 확정되지 않은 경우는 admissible law 집합 \(\Gamma_c\subseteq\mathcal P(Z_c)\)다.

FRG 원형의 줄어드는 region diagramm은 여기서
\[
\Gamma_{n+1}\subseteq\Gamma_n
\]
라는 더 정밀한 관측·source 제약 아래의 법칙 집합으로 실현된다. 한 distribution을 일찍 고르는 대신 가능한 law들의 region을 먼저 유지할 수 있다. 연속 공간에서는 weak topology, 측도 정칙성, tightness가 추가 입력이고 이 문서의 실행 가능한 추론 정리는 유한 공간에서 완결한다.

확률 connection \(K_{cd}:Z_c\leadsto Z_d\)는 normalized Markov kernel이다. 그 law 및 observable 방향은 각각
\[
P_d=P_cK_{cd},\qquad
K_{cd}^*f(z)=\int f(z')K_{cd}(z,dz'),\qquad
E_{P_d}f=E_{P_c}K_{cd}^*f.                                   \tag{S1}
\]
\(K^*\)는 positive unital map이다. 결정론적 frame/coordinate 변환은 Dirac kernel인 특별한 경우다. 깊이 간 joint coupling의 disintegration은 일반적으로 확률 kernel이며 결정론적 transport와 구분한다. Bayes reverse kernel은 forward kernel만으로 정해지지 않고 prior/joint law가 필요하다.

이 표현에서는 점들을 먼저 식별하지 않고 사건·bounded observable과 그 기대값의 보존으로 연결을 정의할 수 있다. 그러나 locale의 열린집합 격자만으로 probability, covariance, conditional dependence 또는 positive coherency realization이 따라오지는 않는다. 확률법칙·조건부 법칙·물리적 support가 추가 구조다. Cho–Jacobs의 disintegration과 Fritz의 Markov-category formulation이 직접적인 기존 비교 대상이다. 별도의 보편적 point-free 통계이론을 완성했다는 주장은 하지 않는다.

법칙이 같다는 등식, kernel이 거의 모든 점에서 같다는 등식, 선택한 관측들에서만 같다는 등식도 다르다. 실제 HTT에서 필요한 최소 비교는 protected tensor/path functionals \(\mathcal A\)에 대한
\[
E_{P_cK_{cd}K_{de}}f=E_{P_cK_{ce}}f\quad(f\in\mathcal A)
\]
일 수 있다. 이것만으로 전체 kernel의 equality를 주장하지 않는다. `math_law_diagrams/probability_diagram_connections.md`는 tree gluing, cycle witness, memory cost와 connection defect를 구체화한다.

### 1.1 다섯 view의 통계적 위치

고정된 과학적 calibration \(\mathfrak c\)에서 per-state readout을
\[
\Phi_{\mathfrak c}(z)=\bigl(x(z),q_{\mathfrak c}(z),f_{\mathfrak c}(z),g_{\mathfrak c}(z_{\rm path})\bigr)
\]
라 쓰고 그 공동법칙 \(\Phi_{\mathfrak c\#}P\)를 먼저 만든다. \(\Pi_{P,T}(t)=P(T>t)\)는 이 법칙으로 계산하는 **law-functional**이다. Occupancy \(F_\nu\)도 지정한 측도와 사건의 functional이며, 현재 P1의 per-draw sector utilization과 같은 정의가 아니다. 자료에서 anchor·null·transport를 fit하면 그 fit 자체를 input law/selection procedure에 포함시킨다.

이 정의는 tensor 방향·부호·parity·frame을 x에 남기고, Q의 body/ratio 종류, F의 support/occupancy/sector 종류, G_F의 depth coupling을 따로 기록하면서 하나의 inference를 제공한다. 현재 단일 하늘의 tensor slope는 별도 G_x일 수 있으며 physical G_F로 바뀌지 않는다.

## 2. S1 — 문맥별 관측에서 공통 law의 confidence region을 만든다

유한 latent alphabet \(\Omega\), 문맥별 유한 outcome 공간 \(\mathcal Y_e\)와 크기 \(k_e\), 알려진 row-stochastic measurement kernel \(K_e\)를 고정한다. latent law p를 column vector로 쓰면 문맥 law는
\[
q_e=K_e^Tp.                                                  \tag{S2}
\]
결정론적 관측은 K의 각 행이 one-hot인 경우다. 선택·검출에서 탈락하는 사건은 필요하면 \(\dagger\) category로 추가하여 전체 질량을 보존한다. 서로 다른 selection의 조건부 표본들을 같은 marginal이라고 억지로 두지 않는다. Conditional-selection likelihood를 쓰면 그 정규화와 target population을 별도로 정의한다.

실제로 과학적으로 정당한 latent laws의 닫힌 집합을 \(\mathfrak G\subseteq\Delta(\Omega)\)라 한다. 선형 moment/support constraints이면 convex polytope다. 이 공통 domain, calibration 및 response kernels는 이 정리에서 고정되어 있어야 한다.

각 문맥 e에서 \(n_e\)개의 iid outcome이 law \(q_e^*\)에서 관측되었다고 가정하고 empirical law를 \(\widehat q_e\)라 하자. 서로 다른 문맥 간 표본이 겹치거나 의존해도 된다. 필요한 iid 가정은 각 문맥 내부의 해당 sampling statement다. 가중 posterior draws, MCMC, 공분산을 fit한 같은 자료, 비정상 depth series는 이 가정을 자동으로 만족하지 않는다.

m개의 문맥과 \(0<\alpha<1\)에 대해
\[
\eta_e=\min\left\{1,\sqrt{\frac{\log(2^{k_e}m/\alpha)}{2n_e}}\right\},
\quad
\Gamma_\alpha(D)=\{p\in\mathfrak G:
\operatorname{TV}(K_e^Tp,\widehat q_e)\le\eta_e\ \forall e\}.   \tag{S3}
\]

**정리 S1.** 실제 공통 law \(p_*\in\mathfrak G\)가 모든 문맥을 (S2)로 생성한다면
\[
\Pr\{p_*\in\Gamma_\alpha(D)\}\ge1-\alpha.                   \tag{S4}
\]
그러므로 \(\Gamma_\alpha(D)=\varnothing\)인 경우에만 공통 law를 기각하는 검정의 type-I error는 \(\alpha\) 이하이다.

**증명.** 사용한 bounded-variable bound도 직접 확인할 수 있다. \(0\le X\le1\)에 대해 \(g(h)=\log E\exp[h(X-EX)]\)라 두면 \(g(0)=g'(0)=0\), \(g''(h)=\operatorname{Var}_{h}(X)\le1/4\)이다. 마지막 부등식은 tilted law에서도 \(E_h(X-1/2)^2\le1/4\)이고 variance가 그보다 작다는 사실에서 나온다. 두 번 적분하여 \(g(h)\le h^2/8\). 독립 표본의 moment-generating functions를 곱하고 exponential Markov inequality에서 \(h=4\eta\)를 선택하면 \(e^{-2n\eta^2}\)를 얻는다. 이는 Hoeffding의 고전적 bound이며 원 논문 §1의 exponential-moment 경로와 일치한다.

유한 alphabet에서 TV는 모든 subset A에 대한 \(\widehat q_e(A)-q_e^*(A)\)의 최대다. 각 A의 표본 indicator에 이 one-sided bound를 쓰면
\[
\Pr\{\widehat q_e(A)-q_e^*(A)>\eta\}\le e^{-2n_e\eta^2}.
\]
최대 \(2^{k_e}\)개 subset에 union bound를 적용하여
\[
\Pr\{\operatorname{TV}(\widehat q_e,q_e^*)>\eta\}
\le2^{k_e}e^{-2n_e\eta^2}.                                  \tag{S5}
\]
\(\eta_e<1\)이면 우변은 \(\alpha/m\); cap이1이면 실패사건은 불가능하다. 문맥들에 한 번 더 union bound를 적용한다. 이 단계는 문맥 간 independence를 사용하지 않는다. \(p_*\)가 모든 구 안에 있으면 intersection은 비어 있지 않다. □

이 bound는 보수적이며 큰 k에는 느슨하다. 더 좋은 source-matched confidence region을 공급할 수 있으면 동일한 downstream theorem에 교체할 수 있다. 이번 연구는 n 또는 k가 실제 HTT의 현재 sampling design과 맞는다고 주장하지 않는다.

### 2.1 실제로 계산 가능한 finite formulation

각 e,j에 대해 비음 slack \(t_{ej}\)를 도입하여
\[
t_{ej}\ge (K_e^Tp)_j-\widehat q_{ej},\quad
t_{ej}\ge \widehat q_{ej}-(K_e^Tp)_j,\quad
\sum_jt_{ej}\le2\eta_e                                      \tag{S6}
\]
를 추가하면, \(\mathfrak G\)가 polytope일 때 (S3)은 유한 선형 제약이다. 후보 latent state의 유한화가 원래 물리 문제의 exact reduction인지 outer approximation인지 구분한다. 단순 grid는 일반적으로 원래 연속 문제의 confidence set을 보존하지 않는다.

선택한 양의 \(\eta_e\)에서
\[
T_{\rm compat}=\inf_{p\in\mathfrak G}\max_e
\frac{\operatorname{TV}(K_e^Tp,\widehat q_e)}{\eta_e}          \tag{S7}
\]
는 가장 작은 상대 불일치다. 적절한 compactness 아래 (S3) empty와 \(T_{\rm compat}>1\)이 대응한다. 원인이 sampling fluctuation인지, 잘못된 frame/selection identity인지, physical model의 실패인지는 별도 scientific diagnosis가 필요하다.

## 3. S2 — 같은 confidence diagramm에서 다섯 view를 동시에 제한한다

정의된 사건 \(E\) 또는 bounded latent functional a에 대해
\[
\underline\Pi(E)=\inf_{p\in\Gamma_\alpha}p(E),\quad
\overline\Pi(E)=\sup_{p\in\Gamma_\alpha}p(E),
\]
\[
\underline A=\inf_{p\in\Gamma_\alpha}E_pa,\quad
\overline A=\sup_{p\in\Gamma_\alpha}E_pa.                      \tag{S8}
\]
\(p_*\in\Gamma_\alpha\)인 같은 사건 위에서는 **모든** 이러한 출력이 동시에 참값을 포함한다. 따라서 각 view를 독립 likelihood로 재적합하거나 각각에 alpha를 다시 소비하지 않는다. tensor 성분·방향별 contraction·Q threshold·F threshold·G_F path event를 같은 law region에 질의한다.

이는 point estimate의 고유성을 요구하지 않는다. law-functional이 식별되지 않으면 그 폭 자체가 출력이다. 새로운 정당한 문맥을 추가하면 feasible set이 줄어들고, 이전 Γ와 중첩되는 방식으로 구성한 경우 기존 bounds는 좁아진다. 새 sampling campaign에서 alpha allocation을 바꾸어 만든 confidence region이 자동으로 nested라고 하지 않는다.

사후에 표시할 event를 선택해도 (S8)의 동시 포함 성질은 유지된다. 그러나 **선택한 statistic의 null p-value**는 별개다. 그 p-value를 원하면 null law 아래에서 selection rule을 포함한 전체 데이터 절차를 정의해야 한다. Confidence envelope의 포함성과 post-selection p-value calibration을 혼동하지 않는다.

누락 domain은 \(D\) 또는 \(\dagger\)로 보존하여 \(P(D\cap E)\), \(P(D)\), 미정 질량을 함께 출력한다. undefined 값을 숫자로 대입한 curve가 physical Π가 되는 것은 아니다.

## 4. S3 — 대표 law를 선택해야 할 때의 entropy section

Γ가 유한 상태공간 위의 비어 있지 않은 닫힌 convex law 집합이고, 참조 law \(r_\omega>0\)가 선언되어 있다고 하자. 대표를
\[
p^\star=\arg\min_{p\in\Gamma}D(p\|r)                        \tag{S9}
\]
로 선택할 수 있다. 유한 simplex의 compactness와 KL의 연속성(0log0=0), strict convexity로 minimizer가 존재하고 유일하다. 이 유일성은 **지정된 r과 Γ에 대한 규칙의 유일성**이며 물리 law가 식별되었다는 뜻이 아니다. r은 기준 simulation/working model/prior 등 무엇인지 명시하고 (S8)의 전체 범위와 함께 보고한다.

Γ가 affine equality constraints \(Ap=b\)이고 relative interior에서 모두 양수인 해를 갖는 경우, stationarity는
\[
p^\star_\omega=r_\omega\exp[-1-\lambda^TA_{:\omega}]
\]
를 준다. 정규화는 A의 질량 행 또는 별도 log-partition으로 포함된다. Boundary이면 모든 feasible law가 사용할 수 있는 최소 face로 제한하여 support를 처리한다. 차별 없는 작은 양의 mass를 억지로 추가하지 않는다.

동일 face의 affine constraints에서
\[
D(p\|r)=D(p\|p^\star)+D(p^\star\|r),\quad p\in\Gamma.       \tag{S10}
\]
증명은 세 KL의 차 \(\sum(p-p^\star)\log(p^\star/r)\)가 affine constraints로 0이 됨을 사용한다. 일반 convex inequalities에서는 대응 Pythagorean inequality만 얻고 equality를 요구하지 않는다.

따라서 같은 r에서 affine law regions \(\Gamma_{n+1}\subseteq\Gamma_n\)를 순차 추가하고 \(p_n\)이 이전 I-projection이면
\[
\arg\min_{p\in\Gamma_{n+1}}D(p\|p_n)
=\arg\min_{p\in\Gamma_{n+1}}D(p\|r).                        \tag{S11}
\]
이것은 nested diagramm에서 entropy section의 일관된 update다. 참조 변경, nonnested constraints, inequality boundaries 또는 approximate projection에는 (S11)을 자동 적용하지 않는다. 기본 entropy projection은 D6에서 재사용하며, 이번 기여는 current HTT law-region과 conditional connection의 전달 계약이다.

## 5. S4 — weakly continuous distribution에서도 strict Π는 뛸 수 있다

실수선에서 \(P_n=\delta_{1/n}\)이면 \(P_n\Rightarrow\delta_0\)이지만
\[
P_n(X>0)=1,\qquad\delta_0(X>0)=0.                            \tag{S12}
\]
따라서 diagramm의 weak continuity나 connection의 연속성만으로 모든 Π curve의 연속성을 보장하지 못한다. 해당 threshold의 boundary mass가0인 경우, 또는 COMMON_LAW_AND_LIKELIHOOD.md (C14)의 boundary-band control을 확보한 경우에 적용 범위를 정한다. Finite alphabet에서 실제 law coordinates의 TV convergence를 쓰면 모든 사건확률은 연속이다.

이 구분은 사용자의 pointless analysis 관심과 연결된다. 사건·관측 algebra를 우선해 정의하더라도 어떤 topology와 어느 observable class를 보존하는지 지정해야 한다. 분포를 point-free한 이름으로 바꾸는 것으로 불연속 threshold나 미정 coupling이 없어지지 않는다.

## 6. HTT 분석 절차로 채택할 제안

1. **문맥과 typed carrier 고정:** 원래 tensor·frame·units·source와 각 selection operator를 기록한다. 현재 signed Q_sigma, sector F, physical F_nu는 각각 정의역을 유지한다.
2. **법칙 diagramm 구성:** 측정된 joint law와 그 marginal, 측정/가정한 coupling, 결정론적 screen map, fitted conditional kernel을 구별한다. 법칙이 미확정이면 Γ를 유지한다.
3. **접합 가능성 확인:** shared witness와 overlap law를 검사하고, cycle mismatch는 최소 TV 수정량으로 보존한다. Tree-Markov completion은 명시적인 conditional-independence 모델로 채택한다.
4. **관측 식별성과 positive realization 연결:** nuisance quotient로 실제 측정 가능한 target을 정하고, R151 radiative carrier에는 같은 모멘트 witness를 요구한다. 수학적 completion과 native source qualification은 별도 상태다.
5. **공동 통계 출력:** 같은 Γ 또는 같은 source law에서 Q/F threshold, tensor projection, G_F path를 계산하고 Π에는 law/event/selection identity를 붙인다. Unknown mass를 다시 정규화하지 않는다.
6. **추가 관측 선택:** 가장 중요한 target interval을 줄이는 관측·source·transport 정보를 선택한다. 분류 label의 개수를 늘리는 것이 식별성을 늘리는 것은 아니다.

이 순서는 이번 연구의 구현 전달안이다. 실제 관측 confidence의 숫자는 source-matched sampling law가 들어온 후 계산한다. 현재2048 working source-summary draws를 iid 물리 posterior로 간주하여 (S3)을 적용하지 않는다.

## 7. 최소한의 실제 인터페이스

`LawContext`: carrier schema, physical domain, measure kind, source, normalization, missing-domain mass, observation kernel.

`StochasticConnection`: joint coupling or conditional kernel, direction, source/target law identity, physical or statistical meaning, fitted/fixed status, reference prior for Bayesian inversion.

`LawRegion`: common latent candidate/witness model, normalization and moments, confidence/compatibility meaning, simplex constraints, finite reduction or outer-approximation status.

`JointViewQuery`: exact tensor/path functional, body/ratio/F namespace, strict event rule, threshold, shared draw IDs, law and selection rule.

`LawDiagramResult`: feasible/incompatible/unresolved, compatible law region, source-preserving representative if explicitly selected, observable bounds, cycle/path defects, memory-cost evidence and physical input gaps.

이들은 새 모듈 후보의 계약이며 기존 repository API나 node acceptance를 변경한 결과가 아니다. 가장 직접적인 기존 소비 지점은 publication_functionals.py, depth_path.py, spectral_moments.py와 HTT posterior_pushforward.py다.
