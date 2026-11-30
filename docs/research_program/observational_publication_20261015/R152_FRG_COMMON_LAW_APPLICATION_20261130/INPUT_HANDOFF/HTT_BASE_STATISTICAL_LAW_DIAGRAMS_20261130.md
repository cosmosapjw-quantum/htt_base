# HTT_BASE — 확률법칙 diagramm과 connection에 기초한 5변수 통계방법론

날짜: 2026-11-30, Asia/Seoul. 단일 htt_base 이론 루프 R1–R10에서 완결한 통계방법론 발췌본이다.

핵심 객체는 tensor/path 공동법칙 P 또는 admissible law region Γ이며, connection은 실제 coupling·조건부 법칙·Markov kernel이다. 같은 공동법칙에서 x, Q, F, G_F의 종속 readout을 만들고 Π를 law-functional로 계산한다. 이 문서에는 유한 문맥의 confidence/compatibility 정리, 접합·memory·cycle·depth 정리와 공동 completion/likelihood 유도를 모두 포함했다.

관측 quotient 및 R151 positive matrix-moment 실현의 전체 증명, 현재 프로젝트 consumer별 전달안은 `HTT_BASE_FRG_THEORY_HANDOFF_20261130.md`에 함께 있다. 현재 source commit은 `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`다.


---

# I. 방법론과 simultaneous inference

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


---

# II. Diagramm/connection의 구성과 판별 정리

# Probability-valued diagramm and stochastic connections for HTT

Date: 2026-11-30. Task owner: `/root/htt_identifiability`, second bounded construction packet. This extends the SAME htt_base R1–R10 theory loop after the user's explicit request to actively use distributions and related quantities as diagramm/connection objects. No repository changes or new loop are performed.

## L1. The statistical objects

A context `c` specifies a physical carrier space `E_c` together with frame, congruence, epoch/depth, normalization, sky support, selection, source law, calibration and missing-domain conventions. The carrier retains the sample-by-functional tensor indices, signs, parity and any history needed by the selected functional. Finite-dimensional tensor arrays with declared constraints are standard Borel spaces; all general measure-theoretic results below assume standard Borel spaces and measurable maps. Exact examples use finite alphabets.

A probability-valued diagram assigns a law

\[
c\longmapsto P_c\in\mathcal P(E_c)
\]

and a stochastic connection along a declared arrow assigns a Markov kernel

\[
K_{cd}:E_c\rightsquigarrow E_d,
\qquad P_d=P_cK_{cd},\qquad
(P_cK_{cd})(A)=\int K_{cd}(z,A)P_c(dz). \tag{L1}
\]

The equality in (L1) is a testable law-consistency requirement, not a definition that manufactures a missing physical law. A coupling `J_cd` with marginals `P_c,P_d` supplies such a kernel by disintegration,

\[
J_{cd}(dz,dw)=P_c(dz)K_{cd}(z,dw). \tag{L2}
\]

Marginals do not determine `J_cd`. The conditional kernel is defined only `P_c`-almost surely. Its version can be reused for a new law absolutely continuous with respect to `P_c`; off the old support, a learned conditional is extra information rather than a consequence of disintegration.

A deterministic physical map `T_cd` is the special connection `K_cd(z,.)=delta_{T_cd(z)}`. A retrodictive conditional, an information-discarding map, a frame change and a physical depth transport have different scientific meanings even when all admit kernel notation. A depth coordinate is not automatically physical time, and a stochastic connection is not automatically a causal dynamics or an invertible geometric connection.

For the original FRG occurrence/region construction, the new statistical objects enrich the region labels by laws and conditional relations. If two occurrences have the same typed region label, a single law-valued connection on labels exists only when their assigned laws agree; otherwise the label must retain the source/context information that distinguishes them. This is the original fiber-constancy descent criterion applied to a probability-valued target, not a replacement of all overlapping diagrams by partitions.

### L1a. Observable-side description and the point-free distinction

The dual connection acts on bounded measurable observables by

\[
(T_{cd}f)(z)=\int f(w)K_{cd}(z,dw).
\]

It is linear, positive, unital and preserves bounded monotone limits. Expectations obey

\[
E_{P_d}f=E_{P_c}(T_{cd}f),\qquad
T_{ce}=T_{cd}T_{de}
\]

when the kernels compose. Conversely, a positive linear unital operator on bounded measurable functions that preserves bounded increasing limits defines a kernel by `K(z,A)=T 1_A(z)`: positivity gives nonnegative masses, linearity gives finite additivity, unitality gives unit total mass, and monotone continuity gives countable additivity. Pointwise measurable outputs give the kernel's measurability. In a finite state space, linearity, positivity and unitality are exactly the row-stochastic matrix conditions.

This description starts from events/observables and their expectations instead of from a distinguished point. It is related to point-free thinking but includes numerical probability weights, conditional dependence and countable-additivity structure. A sigma algebra of measurable events is not automatically the frame of opens of a locale. Nor is a general stochastic pullback an algebra or Boolean homomorphism: for a fair binary output, `T(1_A^2)=1/2` but `(T1_A)^2=1/4`. Deterministic pullbacks have the stronger product-preserving property. These distinctions specify what the extra probabilistic connection contributes.

Fritz's Markov-category formulation is a primary comparator for kernels, conditioning and categorical probability; this note supplies the specific HTT construction and finite proofs rather than claiming novelty of the general framework.[LIT1]

## L2. Five-view readout of one diagram

Fix the analysis contract `alpha`: physical anchor, source/null law identity, thresholds, floor, estimator, frame and transport. On a common admitted path carrier `Z`, the marked readout can contain per-draw tensor `x`, the applicable `q`, admitted `f` and path `g`:

\[
\Phi_\alpha:Z\longrightarrow\mathcal X\times\mathcal Q\times\mathcal F\times\mathcal G.
\]

Its joint distribution is the SINGLE pushforward `Phi_alpha# P`. The exceedance surface is a law functional,

\[
\Pi_{P,\alpha}(t)=P\{T_\alpha(Z)>t\}, \tag{L3}
\]

with the current P1 strict `>` convention. It is not automatically a fifth independent random coordinate. If a fixed reference law supplies a pointwise tail transform, that transform may be added to `Phi_alpha`; its reference identity remains part of `alpha`. A product of five marginal likelihoods is not introduced.

Current pinned source `htt/obsstat/publication_functionals.py` at commit `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`, blob `ba20b4d9707de94011fc9e3f8e3d18f93905e5d7`, was directly read in the preserved excerpts. It supplies the signed `Q_sigma`, sign-clean sector utilization, strict partial exceedance and the depth contrast

\[
\log G_F=\log\max(F_{\rm cmp},\delta)-\log\max(F_{\rm ref},\delta),\qquad0<\delta\le1, \tag{L4}
\]

with common congruence, normalization, sky support, selection and covariance contracts. Thus the relevant depth diagram contains a coupling of the two `F` instances, not just their separate marginal laws. General body-typed gauges and physical occupancy variants retain their separate declared domains.

Partial domains can be encoded as marked outcomes `E_c disjoint-union {bottom_unmeasured,bottom_domain}` with their original masses. This is bookkeeping of known/unknown status, not an assignment of physical values to the markers. The kernel of a marker into another context is unspecified unless actual evidence supplies it; declaring all missing markers absorbing would add a scientific assumption. Conditioning on the defined subset and renormalizing changes the source law and discards the missing mass. The common-law completion set should instead preserve all draw IDs, weights and separator marginals, including typed status where shared.

The diagram can carry a set of compatible laws or kernels when an input is missing. The parent's common-completion linear program supplies extrema over ONE such compatible family. A working Gaussian/source-summary law remains a working law after gluing; the construction does not turn it into a physical posterior.

## L3. Constructive gluing on a tree

Let `T=(V,E)` be a finite tree of standard Borel variables `X_i`. Suppose each edge has a joint law `P_ij` and that all its vertex marginals agree with prescribed `P_i`. Choose a root `r`, orient edges away from it, and disintegrate each edge as

\[
P_{ij}(dx_i,dx_j)=P_i(dx_i)K_{j|i}(x_i,dx_j).
\]

Then the iterated kernel product

\[
\boxed{P_T(dx_V)=P_r(dx_r)\prod_{i\to j}K_{j|i}(x_i,dx_j)} \tag{L5}
\]

is a joint law with every prescribed edge marginal. It is the unique extension in the following explicitly specified local-Markov class: in a parent-first ordering, the conditional law of each nonroot variable given all previously introduced variables is `K_{j|parent(j)}(X_parent,.)`, almost surely. Equivalently, for every oriented edge, the whole child subtree is conditionally independent of the remaining variables given its separating parent. Independence only between different child subtrees at a vertex is insufficient, since it is vacuous along a chain with one child at each vertex.

**Proof.** Order vertices so parents precede children. At each step attach one normalized kernel; repeated integration shows total mass one. Induction gives the parent's marginal `P_i`; adjoining its child gives `P_i K_{j|i}=P_ij`. Integrating all descendants removes normalized kernels, so earlier marginals remain unchanged. In the stated conditional-independent class, repeated conditional factorization forces exactly (L5), proving uniqueness there. Kernel versions on `P_i`-null sets do not change the resulting law. Other joint laws with the same edge marginals can exist if conditional independence is not imposed.

For finite alphabets, on the supported configurations this is

\[
p_T(x_V)=\frac{\prod_{ij\in E}p_{ij}(x_i,x_j)}
{\prod_{i\in V}p_i(x_i)^{\deg(i)-1}}. \tag{L6}
\]

The kernel construction defines zero-marginal cases without `0/0`; the displayed quotient is not used there. The one-vertex case is simply `P_r`.

### Junction-tree version

Let the nodes of a tree be cliques `C_a` of a finite variable family. Require the running-intersection property: all cliques containing any one variable form a connected subtree. Give clique laws `P_Ca` whose marginals agree on each separator `S_ab=C_a intersect C_b`.

Starting at a root clique, attach the law of each new block `C_b minus S_ab` conditionally on `S_ab`, using the child's clique law. Running intersection guarantees that the overlap with all previously attached variables is contained in that separator, so no new step overwrites a different already-declared coordinate. The same normalized-kernel proof yields a common joint extension. Uniqueness is restricted to laws whose conditional distribution of each new block given all previous variables equals this separator-conditioned kernel, equivalently whose two sides of each tree edge are conditionally independent given the separator. For finite alphabets,

\[
p_T(x)=\frac{\prod_a p_{C_a}(x_{C_a})}
{\prod_{ab\in E(T)}p_{S_{ab}}(x_{S_{ab}})} \tag{L7}
\]

on supported configurations. Adding triangulation edges to a cyclic diagram does not supply the larger clique laws needed by this construction; those remain extra input.

Dependence-tree probability models and their information approximation are established; Chow–Liu's original paper is a primary comparator.[LIT2] The present use is a typed HTT law-completion method conditional on actual separator laws and explicit conditional-independence assumptions.

## L4. The information cost of choosing a Markov section

Take any joint law `P_012`. Let its adjacent pair laws be `P_01,P_12`, with common `P_1`, and construct their conditional-independent extension

\[
Q_{012}=P_1(dx_1)P(dx_0|x_1)P(dx_2|x_1). \tag{L8}
\]

Then

\[
\boxed{D(P_{012}\|Q_{012})=I_P(X_0;X_2\mid X_1).} \tag{L9}
\]

This is an equality in extended nonnegative reals, with natural logarithms. In finite alphabets, insert `q=p_01 p_12/p_1` into `sum p log(p/q)`; the result is
`H(P_01)+H(P_12)-H(P_1)-H(P_012)`, exactly conditional mutual information. For standard Borel variables, disintegrate both measures over `X_1` and apply the conditional relative-entropy chain rule: the integrand is the divergence of `P_02|1` from the product `P_0|1 P_2|1`. A singular conditional law can make both sides infinite; finite information is an additional condition for useful quantitative bounds.

For any fixed measurable HTT readout `Phi_alpha`, deterministic data processing and Pinsker imply

\[
\operatorname{TV}(\Phi_{\alpha\#}P,\Phi_{\alpha\#}Q)
\le\operatorname{TV}(P,Q)
\le\sqrt{\frac{I_P(X_0;X_2|X_1)}2}. \tag{L10}
\]

Consequently a fixed strict exceedance probability differs by at most this bound; for bounded scalar `h`, the expectation difference is at most `osc(h)` times the bound. For vector/tensor components one applies the inequality to the actual dual test function with its units. Unbounded raw tensor moments need additional moment/tail assumptions. Fitting a new anchor, null, threshold, estimator or transport between `P` and `Q` changes `Phi_alpha`; (L10) alone does not cover that extra change.

For (L4), `F in [0,1]` and a fixed positive floor give
`log G_F in [log delta,-log delta]`. Thus the bounded-log-contrast expectation error is at most `2 log(1/delta) TV(P,Q)`. The tail event `G_F>g` has the simpler coefficient one. This explicitly connects the connection approximation to HTT outputs.

For a full chain `X_0,...,X_n`, the first-order Markov section built from its actual adjacent laws is

\[
Q=P_0\prod_{j=1}^n P(dX_j\mid X_{j-1}),
\]

and conditional factorization gives

\[
\boxed{D(P\|Q)=\sum_{j=2}^n I_P(X_j;X_0,\ldots,X_{j-2}\mid X_{j-1}).} \tag{L11}
\]

An order-`h` section retains the initial `h`-block and conditionals given the previous `h` variables; the lost information is the corresponding sum of conditional mutual informations with the older past, given that block. Therefore an adequate connection state may need a path/history carrier instead of one depth slice. This turns the DAD memory question into a concrete statistical criterion. Its information terms require actual joint data or proved bounds; they are not estimated from the adjacent marginals alone.

For finite alphabets, the tree extension also maximizes Shannon entropy among extensions of its prescribed edge laws. Indeed, the expectation of `log q_T` is fixed by those edge and vertex marginals, so `D(P||P_T)=H(P_T)-H(P)`. Equality holds only at `P=P_T`. This is a completion rule, not evidence that nature selected it. In general continuous settings a coordinate-independent maximum-entropy assertion needs a declared reference measure; D6's reference-dependent relative-entropy section provides the appropriate alternative.

## L5. A cycle obstruction with a sharp repair distance

Let `X_0,X_1,X_2` be binary. Give each pair the law

\[
J=\begin{pmatrix}0&1/2\\1/2&0\end{pmatrix}.
\]

All single-variable separator marginals are uniform, so the pair laws are pairwise consistent. They have no common joint extension. For every binary triple,

\[
W=1_{X_0\ne X_1}+1_{X_1\ne X_2}+1_{X_2\ne X_0}\le2, \tag{L12}
\]

whereas the three proposed pair laws demand `E W=3`. Equivalently, the first two perfect anticorrelations force equality of `X_0` and `X_2`, contradicting the third.

If a candidate common law has edge marginals `J_e'`, put `epsilon_e=TV(J_e',J)`. Since an event probability changes by at most TV,

\[
\sum_e\epsilon_e\ge1,
\qquad \max_e\epsilon_e\ge1/3. \tag{L13}
\]

This is sharp: the uniform distribution on the six nonconstant binary triples has each pair law

\[
J'=\begin{pmatrix}1/6&1/3\\1/3&1/6\end{pmatrix},
\qquad TV(J',J)=1/3.
\]

Thus exact agreement of overlapping one-variable summaries does not suffice for a common law on a cycle; a quantitative error budget below (L13) cannot repair this particular diagram. This is a classical finite marginal-compatibility obstruction, not a quantum-contextuality claim or a new universal no-go theorem. Vorob'ev's original marginal-extension problem is the primary historical comparator.[LIT3]

## L6. Explicit HTT depth-law family

Let an admitted, same-contract `F` take values `a=1/4`, `b=3/4` with uniform marginal at each of two depths, and let

\[
J_t=\begin{pmatrix}t&1/2-t\\1/2-t&t\end{pmatrix},\qquad0\le t\le1/2. \tag{L14}
\]

Choose the predeclared floor `0<delta<1/4`, so it is inactive on this example. Then `G_F=F_1/F_0` and

\[
P(G_F=1)=2t,\quad P(G_F=3)=P(G_F=1/3)=1/2-t,
\]
\[
\boxed{P(G_F>1)=1/2-t,\quad E\log G_F=0,\quad
\operatorname{Var}(\log G_F)=(1-2t)(\log3)^2,}
\tag{L15}
\]
\[
\operatorname{Cov}(F_0,F_1)=t/4-1/16. \tag{L16}
\]

The stochastic connection is

\[
K_t=2J_t=\begin{pmatrix}2t&1-2t\\1-2t&2t\end{pmatrix}.
\]

Its eigenvalues are `1` and `r=4t-1`. The uniform law is invariant. Compositions obey

\[
K_{t_1}K_{t_2}=K_{t_*},\qquad
t_*=[1+(4t_1-1)(4t_2-1)]/4. \tag{L17}
\]

For a homogeneous Markov section across `n` transitions, the endpoint correlation parameter is `r^n`; hence
`P(G_F(endpoint)>1)=(1-r^n)/4` and
`Var(log G_F(endpoint))=(1-r^n)(log 3)^2/2`.
These predictions use the Markov-section assumption. The parameter `t` is a coupling input to constrain or infer from actual paired depths; one cannot infer it from the two uniform marginals. In particular all marginals and all mean log contrasts in (L15) agree across the family, while the tail and variance differ.

Even knowing two adjacent pair laws is insufficient for a three-depth path. Let `X_0,X_1` be independent fair bits and set `X_2=X_0`; map bits to the two `F` values. Both adjacent pairs are independent (`t=1/4`), exactly as in the independent Markov section. The true endpoint contrast is identically one, while the Markov section gives `P(G_F(endpoint)>1)=1/4`. Here `D(P||Q)=I(X_0;X_2|X_1)=log 2`. This finite example detects hidden path memory which a one-step connection discards.

## L7. Connection errors and their output-specific propagation

Let two sets of kernels `K_j,L_j` act on the same chain of spaces with the same initial law `mu_0`. For a bounded terminal observable `f`, direct telescoping gives

\[
\mu_0K_1\cdots K_nf-\mu_0L_1\cdots L_nf
=\sum_{j=1}^n\mu_0K_1\cdots K_{j-1}(K_j-L_j)L_{j+1}\cdots L_nf. \tag{L18}
\]

This order is important for noncommuting kernels. Define

\[
e_j=\int TV(K_j(x,.),L_j(x,.))\,(\mu_0K_1\cdots K_{j-1})(dx),
\quad
\tau(L)=\sup_{x,x'}TV(L(x,.),L(x',.)).
\]

For zero-mass signed differences, `|integral g d(P-Q)|<=osc(g)TV(P,Q)`. Also `osc(Lg)<=tau(L)osc(g)`. Apply these two elementary inequalities to each term in (L18):

\[
\boxed{|E_K f-E_L f|\le\operatorname{osc}(f)
\sum_{j=1}^n e_j\prod_{k=j+1}^n\tau(L_k).} \tag{L19}
\]

If the target is a history functional such as `G_F`, augment the state by the required history. The same proof holds, but the augmented kernel often has `tau=1` because distinct pasts remain distinguishable. A small terminal-state contraction must not be used as a bound on a path event without this step. The always-valid path bound is `|E_K h-E_L h|<=osc(h) sum_j e_j`, with the actual prefix laws in `e_j`.

For competing paths between the same contexts, comparing their composed kernels on the required tensor/event test class gives a connection-path defect. Equality after averaging under one `P_c` is weaker than equality of the kernels on all states. A direct long-depth conditional and a composition of adjacent conditionals can disagree precisely because the retained separator forgot history, as (L9) and (L11) quantify. A geometric holonomy interpretation would require additional structure beyond the stochastic composition used here.

## L8. Concrete methodology to hand off

1. Specify contexts using full physical and source contracts. Store tensor/path carriers rather than replacing them by marginal scalar summaries.
2. Record clique or paired-depth laws, shared IDs/weights, separator projections and domain markers. Compare separator marginals before attempting a common-law construction.
3. On a tree or declared junction tree, construct the conditional product (L5)/(L7). Tag it as an admitted physical CI model, a working Markov completion, or a reference-dependent completion according to the actual evidence.
4. On cycles, test the marginal constraints jointly. Preserve an explicit incompatibility witness such as (L12), or retain the feasible completion family for output bounds. Do not separately maximize each edge or threshold using inconsistent completions.
5. Push the common law or completion family through the SAME typed HTT readout. Report fixed-threshold strict tails, tensor-valued means only with integrability, and complete depth/path dependence. Keep partial mass in place.
6. Assess any memory compression by (L9)/(L11), and any connection approximation by (L19). If the needed information is unavailable, retain coupling sensitivity or completion intervals, as (L15) concretely demonstrates.

These steps are a statistical-method development, not a second implementation loop. Current code offers `DepthContract`, partial draws and explicit floor/strict-tail semantics; a future integration can add adjacent law-diagram and compatibility modules without redefining those quantities. No physical posterior or Bianchi-family identification is produced in this theory task.

## Literature and evidence

[LIT1] Tobias Fritz, *A synthetic approach to Markov kernels, conditional independence and theorems on sufficient statistics*, Advances in Mathematics 370 (2020), arXiv:1908.07021v8. Primary full text opened: https://arxiv.org/html/1908.07021v8 . §§2,4,7,11–14 identify the categorical comparator. Retrieved source `turn262695290view0`; parent must reopen before citing in its own web-citation format.

[LIT2] C. K. Chow and C. N. Liu, *Approximating Discrete Probability Distributions with Dependence Trees*, IEEE Transactions on Information Theory 14(3) (1968), 462–467, DOI10.1109/TIT.1968.1054142. Original PDF opened and §§II–III read: https://cs.nyu.edu/home/people/in_memoriam/roweis/csc2515-2006/readings/chowliu.pdf . Retrieved source `turn262695290view1`.

[LIT3] N. N. Vorob'ev, *Consistent Families of Measures and Their Extensions*, Theory of Probability and its Applications 7(2) (1962), 147–163, DOI10.1137/1107014. Journal/Steklov primary record and stated extension theorem read: https://www.mathnet.ru/php/archive.phtml?jrnid=tvp&option_lang=eng&paperid=4710&wshow=paper . Retrieved source `turn262695290view2`. This record, rather than a claimed full-paper translation, was inspected. The binary obstruction above has its own complete elementary proof.

Exact script `law_diagrams_exact.py` checks specified finite gluing examples, the conditional-information identity, the sharp cycle repair, the two-depth HTT law family, noncommuting telescoping and the difference between endpoint and path observables. The universal statements rely on their written proofs and stated hypotheses. No novelty claim for general Markov, marginal-extension or information inequalities is made.


---

# III. Partial mass와 likelihood 전달

# 공동 completion과 관측 likelihood로의 전달

2026-11-30. htt_base 전용 단일 THEORY loop의 R4–R7 구성. 이 문서의 정리는 명시한 모형에서 직접 유도한다. 기존 코드의 실행이나 관측 자료에 대한 적합 결과가 아니다.

## 1. 두 종류의 측도를 먼저 구분한다

물리적 상태를 \(z\), 표본·선택·깊이·관측자·source 정보를 포함하는 문맥을 \(c\), 실제 관측사상을 \(O_c\)라 한다. FRG의 공동 witness는 모든 문맥의 기록을 동시에 실현하는 같은 \(z\)다. HTT의 다섯 view는 이 상태와 선언한 확률법칙의 함수이며 다섯 독립 likelihood가 아니다.

여기서 \(P(dz)\)는 상태의 posterior/null/working-source law 중 명시한 하나다. 각 광선의 양의 coherency 측도 \(\mathsf M_z(du)\)는 다른 종류의 객체다. 후자의 trace는 밝기 질량이며 일반적으로 1이 아니다. \(\mathsf M_z\)가 존재한다는 사실로 \(P\)를 정하거나, working law를 물리 posterior로 승격할 수 없다.

현재 P1 코드의 `PartialMeasure`는 모든 draw의 원래 질량을 유지한다. `unmeasured_defined`와 `domain_uncertified`를 구분하고, strict \(>\) 사건의 알려진 질량에 unknown mass를 더한 점별 상한을 제공한다. 아래 구성은 이 점별 결과를 **같은 물리적 completion에서 동시에 가능한 사건 벡터**로 확장한다. 기존 점별 구간의 증명을 새 결과라고 세지 않는다.

## 2. C1 — 유한 공동 completion 정리

각 partial-data cell \(i\)의 유지할 무게를 \(w_i\ge0\), \(\sum_iw_i=1\)라 하자. 저장 draw 하나를 cell로 쓰는 경우에도 아래에서는 그 미확정 잠재 성분에 대한 conditional completion kernel을 허용한다. 알려진 부분은 고정하고, 미확정 부분에 대해 허용된 **공동** witness 목록
\[
\mathcal W_i=\{z_{i1},\ldots,z_{in_i}\}
\]
을 명시한다. 각 witness는 같은 draw의 모든 depth/frame/view를 동시에 지정한다. 독립 좌표들의 임의 Cartesian product는 이 목록을 대체하지 않는다. 목록이 실제 연속 물리 집합을 유한 표본으로 근사한 것이라면, 아래 sharpness는 그 목록 안에 한정된다. 연속 문제의 엄밀한 상한으로 사용하려면 outer completion 또는 별도 approximation certificate가 필요하다.

각 witness에 배정하는 질량을 \(p_{i\alpha}\)라 하며 \(w_i>0\)에서 \(p_{i\alpha}/w_i\)는 조건부 completion kernel이다. 따라서 이 정리는 질량분할을 허용하는 law completion 정리다. 각 저장 draw를 불가분 atom으로 해석하고 하나의 deterministic witness만 고르려면 추가 이산 제약이 필요하며, 그 경우 아래 LP는 일반적으로 convex relaxation이다. 여러 cell에 걸쳐 하나의 고정 nuisance/anchor를 공유해야 한다면 전체 assignment를 하나의 후보 열로 만들거나 그 공통성이 정확히 표현된 제약을 사용한다. cell별 독립 선택만으로 global witness를 만들었다고 하지 않는다.

cell 질량, 관측된 선형 calibration, 공통 moment 등의 조건을 모아
\[
\Lambda=\{p\ge0:Ap=b\},\qquad
\sum_\alpha p_{i\alpha}=w_i                                    \tag{C1}
\]
로 쓴다. 이미 알려진 atoms의 기여는 \(b\)에서 빼거나 고정 변수로 포함한다. 사건 \(E_j\)가 모든 후보에서 정의되어 있을 때
\[
H_{j,i\alpha}=\mathbf1_{E_j}(z_{i\alpha}),\qquad
\mathcal P=p^{\rm known}+H\Lambda                             \tag{C2}
\]
를 정의한다.

**정리 C1.** \(\Lambda\ne\varnothing\)이면 \(\mathcal P\)는 가능한 사건확률 벡터들의 정확한 compact convex polytope다. 임의 선형 조합 \(c\)에 대해
\[
\begin{aligned}
U(c)&=c^Tp^{\rm known}+\max_{p\ge0,Ap=b}(H^Tc)^Tp\\
&=c^Tp^{\rm known}+\min_{A^Ty\ge H^Tc}b^Ty,                  \tag{C3}\\
L(c)&=c^Tp^{\rm known}+\min_{p\ge0,Ap=b}(H^Tc)^Tp\\
&=c^Tp^{\rm known}+\max_{A^Ty\le H^Tc}b^Ty.                  \tag{C4}
\end{aligned}
\]
유한 문제의 primal 최적값은 달성되며 dual 최적값도 유한 LP duality에 의해 달성된다. \(\Lambda\)가 비어 있으면 확률구간 대신 불일치 상태를 반환한다. Farkas certificate \(A^Ty\ge0,\ b^Ty<0\)는 그 불일치를 확인한다.

**증명.** 비음 질량과 각 draw의 질량 등식 때문에 \(\Lambda\)는 닫히고 유계다. 모든 completion은 이 질량들로, 모든 이러한 질량은 후보 atoms의 양의 측도로 표현된다. 따라서 (C2)는 정확하다. (C3)의 weak duality는 \((H^Tc)^Tp\le y^TAp=y^Tb\)이다. 비어 있지 않은 compact polytope에서 선형 최적값은 달성되고 finite-dimensional linear programming duality가 등식을 준다. (C4)는 \(-c\)에 같은 논증을 적용한다. □

이 결과의 최적화 뼈대는 고전적 LP 및 moment-bound duality다. Bertsimas–Popescu (2005) §2의 확률측도 primal/함수 majorant dual과 직접 대응한다. 여기서는 유한 후보에 대해 증명을 완결했으며 무한차원 strong duality를 추가 정칙성 없이 주장하지 않는다.

### 2.1 문맥을 추가할 때의 단조성과 연결

새로운 실제 관측·support·calibration 조건은 같은 latent 후보 공간에서 \(\Lambda'\subseteq\Lambda\)를 만든다. 그러므로 \(L'(c)\ge L(c)\), \(U'(c)\le U(c)\)다. 이것은 물리 입력을 추가했을 때 구간이 왜 좁아지는지에 대한 정확한 계약이다. 후보 몇 개를 임의로 삭제하는 것은 이 정당화를 대신하지 않는다.

결정론적 frame/context map \(T\)가 허용 witness를 옮기고 \(\phi'\circ T=\phi\)를 만족하면, 같은 질량의 pushforward는 해당 사건확률을 보존한다. 반대 방향에서도 모든 admissible law가 lift될 때만 completion 집합 전체의 equality가 성립한다. 순방향 사상만 있을 때는 image inclusion만 얻는다. 이는 D10의 common-witness 조건을 유한 통계 계약으로 옮긴 것이다.

### 2.2 미정 domain은 값의 결측과 다르다

`unmeasured_defined`는 정의된 \(\phi(z)\)의 값이 아직 없다는 뜻이다. 물리적으로 정당한 \(\mathcal W_i\)가 주어지면 위 completion에 넣을 수 있다. `domain_uncertified`는 \(\phi\)의 물리 정의역 자체가 인증되지 않았다는 뜻이므로 임의의 숫자를 채워 physical admission을 만들지 않는다.

후자를 다루려면 정의역 지시자 \(D\)와 cemetery 값 \(\dagger\)를 보존한다. 수학적으로 \(P(D\cap\{\phi>t\})\)의 bound는 만들 수 있지만 \(P(\phi>t)\)를 무조건적인 physical probability로 표기하지 않는다. \(P(D)>0\)에서 조건부 확률을 따로 정의할 수 있으나, 그것이 전체 원래 질량의 결과를 대체하지 않는다. 원래 draw의 unknown/domain mass는 별도 필드로 남는다.

### 2.3 정확한 HTT형 예제

알려진 질량 \(1/4\)에서 \((F_r,F_c)=(1/2,1/2)\), 나머지 질량 \(3/4\)에서 허용된 공동 값은
\[
A=(1/4,3/4),\qquad B=(3/4,1/4)
\]
두 개라고 하자. 이는 설명용으로 선언한 sign-clean sector utilization이며 관측 데이터가 아니다. P1의 사전 선언 floor \(\delta=1/8\)를 쓰면
\[
G_F=\frac{\max(F_c,\delta)}{\max(F_r,\delta)}
=1,\;3,\;1/3
\]
가 각 알려진 값, A, B에 대응한다. 사건은
\[
E_r=\{F_r>1/2\},\quad E_c=\{F_c>1/2\},\quad E_g=\{G_F>1\}.
\]
따라서
\[
P(E_r)+P(E_c)=3/4,\quad P(E_g)=P(E_c),\quad
P(E_r\cap E_c)=0.                                             \tag{C5}
\]
각 확률의 독립 점별 구간 \([0,3/4]\)의 곱에는 불가능한 점 \((3/4,3/4)\)가 포함된다. 같은 completion에서의 union 확률은 \(3/4\)이며 두 upper endpoint의 합이 아니다.

실제로 공급된 추가 calibration이 \(E[F_r]=1/2\)라면
\[
p_A+p_B=3/4,\qquad \tfrac14p_A+\tfrac34p_B=3/8
\]
이므로 \(p_A=p_B=3/8\)이고 세 사건확률도 모두 \(3/8\)이다. \(P(E_c)\)에 대한 dual multiplier \(y=(3/2,-2)\)는 \(A^Ty=(1,0)^T\), \(b^Ty=3/8\)을 주어 상·하한을 동시에 인증한다. 알려진 tie 질량은 strict \(>\)에서 제외되며 \(\ge\)로 바꾸면 각 F-tail에 \(1/4\)가 추가된다. event convention을 provenance에서 보존해야 하는 이유다.

## 3. C2 — 스펙트럼 오차에서 관측법칙 오차로

R151의 spectrum 또는 tensor carrier를 \(s(z)\), 실제 bandpass/beam/mask/selection/estimator를 모두 포함하는 선형 관측 연산자를 \(K\)라 하자. 이 모형에서 평균은 \(\mu(z)=Ks(z)+\mu_{\rm other}(z)\)다. 별도 moment-witness/dual certificate가 \(s\)의 admissible range를 주면 그 **같은 공동 range**를 \(K\)로 보낸다. 행별 오차 \(|\delta\mu_j|\le b_j\)는 conservative box이며 상관된 원래 range를 알고 있으면 직접 사용할 수 있다.

양의 definite covariance \(C\)가 실제로 선언되었을 때
\[
\epsilon=\sup_{\delta s\in\mathcal E}
\|C^{-1/2}K\delta s\|_2                                      \tag{C6}
\]
가 관측 단위에서의 오차다. \(\mathcal E\)의 norm bound만 알면
\(\epsilon\le\|C^{-1/2}K\|\sup_{\mathcal E}\|\delta s\|\).
\(K\), \(C\), spectral error가 다른 source/frame에서 왔다면 이 식의 물리 적용은 성립하지 않는다. Whitening은 단위를 없애지만 물리적 covariance를 만들어 주지 않는다.

### 3.1 Gaussian law의 상대엔트로피

고정된 물리 모수에서 실제 비교할 두 Gaussian law를
\[
P=\mathcal N(\mu,C),\qquad \widetilde P=\mathcal N(\mu+\Delta\mu,\widetilde C)
\]
라 선언한다. Gaussian 가정은 별도 observation model이며 moment positivity로부터 도출되지 않는다. 정의
\[
v=C^{-1/2}\Delta\mu,\quad
E=C^{-1/2}\widetilde C C^{-1/2}-I,\quad
\|v\|\le\epsilon,\quad\|E\|_{\rm op}\le\rho<1                 \tag{C7}
\]
에서 상대엔트로피는
\[
D(P\|\widetilde P)=\frac12\left[
\operatorname{tr}(I+E)^{-1}-m+\log\det(I+E)
+v^T(I+E)^{-1}v\right].                                     \tag{C8}
\]
이는 두 정규밀도의 log-ratio를 \(P\)로 적분하면 나온다. 표준화 잔차의 평균은 0, covariance는 I다.

고유값 \(\lambda\in[-\rho,\rho]\)에 대해
\[
f(\lambda)=(1+\lambda)^{-1}-1+\log(1+\lambda),\quad
f'(\lambda)=\lambda/(1+\lambda)^2,
\]
이므로 \(0\le f(\lambda)\le\lambda^2/[2(1-\rho)^2]\). 또한 \((I+E)^{-1}\preceq(1-\rho)^{-1}I\)이므로
\[
\boxed{D(P\|\widetilde P)\le
\frac{m\rho^2}{4(1-\rho)^2}+\frac{\epsilon^2}{2(1-\rho)}.}    \tag{C9}
\]
관측 vector의 차원은 \(m\)이다. covariance가 같으면 정확히 \(D=\epsilon_{\rm actual}^2/2\)다. 따라서 D6의 Pinsker/data-processing을 적용하여 모든 **고정된 공동 통계사상** \(\Psi\)에 대해
\[
\|\Psi_\#P-\Psi_\#\widetilde P\|_{\rm TV}
\le\min\{1,\sqrt{D(P\|\widetilde P)/2}\}.                   \tag{C10}
\]
특히 covariance가 같은 경우 고정 사건의 확률 차이는 \(\epsilon/2\) 이하이다. 여기서 \(\Psi\)는 실제 per-state/per-data tensor·path readout이다. \(\Pi_P(t)=P(T>t)\)는 원칙적으로 그 법칙의 functional이며, 이를 자동으로 다섯 번째 per-draw 좌표라고 부르지 않는다. 고정 calibration 아래의 readout과 그 law-functional들을 함께 계산하면 된다. 다섯 view를 따로 곱하거나 정보를 다섯 번 더할 필요가 없다. 이 bound는 관측법칙의 비교이며, 아래 posterior 비교와 구분한다.

### 3.2 같은 자료에서의 log-likelihood와 posterior

고정 자료 \(d\)에서 \(r=C^{-1/2}(d-\mu)\)라 두면
\[
\Delta\ell=-\tfrac12\log\det(I+E)
-\tfrac12(r-v)^T(I+E)^{-1}(r-v)+\tfrac12r^Tr.                \tag{C11}
\]
\(\|r\|\le R\)일 때 triangle inequality와 (C7)로
\[
\boxed{|\Delta\ell|\le \delta_\ell:=-\frac m2\log(1-\rho)
+\frac{\rho R^2+2R\epsilon+\epsilon^2}{2(1-\rho)}.}          \tag{C12}
\]
증명은 \(\|(I+E)^{-1}-I\|\le\rho/(1-\rho)\), \(\|(I+E)^{-1}\|\le1/(1-\rho)\), \(|\log\det(I+E)|\le-m\log(1-\rho)\)를 (C11)의 네 항에 적용하면 된다. \(\rho=0\)에서는 \(\Delta\ell=r^Tv-\|v\|^2/2\), 따라서 \(|\Delta\ell|\le R\epsilon+\epsilon^2/2\)다.

같은 proper prior, 같은 parameter support에서 \(a\le\Delta\ell(z)\le b\)가 **uniform하게** 성립하고 두 evidence가 유한·양수이면
\[
a\le\log\widetilde Z-\log Z\le b,\qquad
\boxed{\|\widetilde P(\cdot|d)-P(\cdot|d)\|_{\rm TV}
\le\tanh\frac{b-a}{4}.}                                    \tag{C13}
\]
\(|\Delta\ell|\le\delta_\ell\)이면 우변은 \(\tanh(\delta_\ell/2)\). 모수 공간이 unbounded라 uniform R이 없으면 해당 전역 bound는 적용되지 않는다. 적절한 compact 범위의 조건부 결과나 tail 밖의 질량 bound가 추가로 필요하다. Unnormalized profile likelihood를 proper posterior로 대체하지 않는다.

**TV 부등식의 증명.** \(W=e^{\Delta\ell-a}\in[1,K]\), \(K=e^{b-a}\), \(\bar W=E_PW\)라 하자. \(d\widetilde P/dP=W/\bar W\)이므로
\[
\operatorname{TV}=E_P(W-\bar W)_+/\bar W
\le\frac{(K-\bar W)(\bar W-1)}{(K-1)\bar W}
\le\frac{\sqrt K-1}{\sqrt K+1}.
\]
첫 부등식은 convex 함수 \((w-\bar W)_+\)를 [1,K] 양 끝을 잇는 chord로 제한한 것이다. 마지막 함수는 \(\bar W=\sqrt K\)에서 최대이며 두 원자 law가 equality를 준다. \(K=1\)은 두 posterior가 같은 극한이다. □

서로 다른 family의 evidence ratio를 비교할 경우 각 family의 uniform bound를 별도로 확보하여 log-Bayes-factor 오차에 더한다. 이는 family를 식별했다는 결론이 아니라, 이미 선언한 모형 비교가 근사에 얼마나 민감한지에 대한 제한이다.

## 4. C3 — law와 view 이동을 함께 기록하는 출력 계약

고정된 null law, posterior 또는 working source law 중 어떤 law를 비교하는지 반드시 표시한다. 한 종류의 law에서 얻은 bound를 다른 law의 \(\Pi\)로 부르지 않는다. 같은 관측공간 위에서 \(\|P-\widetilde P\|_{\rm TV}\le\eta\), \(|\phi-\widetilde\phi|\le\tau\)가 성립하면
\[
|P(\phi>t)-\widetilde P(\widetilde\phi>t)|
\le\eta+\widetilde P(|\widetilde\phi-t|\le\tau).              \tag{C14}
\]
오른쪽은 1로 cap할 수 있다. 첫 항은 법칙 변화, 둘째는 사건 경계 이동이다. 이는 D6의 event-band 정리를 실제 관측법칙 certificate에 합성한 것이며, tail ties가 있는 이산 법칙에서도 안전한 닫힌 band를 사용한다.

P1의 고정 floor \(\delta>0\)에서 \(g_\delta(f)=\log\max(f,\delta)\)는 [0,1]에서 Lipschitz constant \(1/\delta\)다. 따라서
\[
|\log G_F-\log\widetilde G_F|
\le\frac{|F_c-\widetilde F_c|+|F_r-\widetilde F_r|}{\delta}.    \tag{C15}
\]
이는 same-system transport와 source/calibration 계약이 먼저 성립할 때만 적용된다. Floor를 변화시키거나 자료에서 고르면 그 선택도 공동 통계사상에 포함해야 한다. 저진폭에 큰 sensitivity가 남는 것은 clipping으로 없애지 않는다.

현재 signed scalar \(Q_\sigma=x_C/U_\sigma\)에서 두 실제 anchor가 \(U_\sigma,\widetilde U_\sigma\ge u_*>0\)이면
\[
|Q_\sigma-\widetilde Q_\sigma|
\le\frac{|x_C-\widetilde x_C|}{u_*}
+\frac{|\widetilde x_C|\,|U_\sigma-\widetilde U_\sigma|}{u_*^2}.\tag{C16}
\]
\(U_\sigma=0\)이면 이 계약은 적용되지 않고 현재 코드처럼 undefined가 된다. 이 signed ratio는 별도의 convex-body gauge \(p_K\)와 동일한 정의가 아니다.

## 5. 선택한 출력, exact check와 후속 구현 경계

새로 필요한 객체는 `CommonCompletion`(후보 공동 witness·질량·선형 제약), `EventFamily`(사건·threshold·tie policy·law), `DualBoundWitness`(primal/dual·잔차·domain), `ObservationDiscrepancy`(K,C,epsilon,rho,R 및 source binding)다. 모두 이 문서의 수학적 인터페이스 제안이며 프로젝트에 구현하지 않았다.

`checks/htt_common_law_checks.py`는 (C5)의 exact rational extrema와 dual certificate, common-Gaussian likelihood 항등식, covariance-KL 표현, TV 최적 envelope, strict tie와 floor 반례를 유한 범위에서 검사한다. 유한 출력은 일반 정리의 증명과 구분된다. 원래 physical unknown mass1 상태는 실제 admissible witness와 공통 법칙이 공급될 때까지 유지된다.


---

# IV. 문헌 및 선행 연구 재사용

# 문헌과 선행 결과의 재사용

조회일: 2026-11-30. 아래 외부 원전의 필요한 위치를 읽고, 프로젝트 적용은 별도 유도했다. 관련 문헌을 모두 조사하거나 신규성을 확정한 결과가 아니다. 원문 전체는 이 패킷에 복제하지 않는다.

| ID | 실제 확인한 원전/위치 | 이번에 사용한 범위와 분류 |
|---|---|---|
| L1 | Tobias Fritz, *A synthetic approach to Markov kernels, conditional independence and theorems on sufficient statistics*, Advances in Mathematics370(2020), arXiv1908.07021v8. [원문](https://arxiv.org/html/1908.07021v8), §§2,4,7,11 | Markov kernels, observable/conditional semantics와 diagram categories의 기존 비교. known after translation; HTT의 물리 calibration을 보장하지 않음. |
| L2 | Kenta Cho, Bart Jacobs, *Disintegration and Bayesian Inversion, Both Abstractly and Concretely*, author manuscript received2017-09-01. [읽은 PDF](https://www.cs.ru.nl/B.Jacobs/PAPERS/disintegration.pdf), §3, Example3.5, Theorem3.7/Corollary3.8. Published related title *Disintegration and Bayesian inversion via string diagrams*, MSCS29(7)(2019). | Joint law의 disintegration, prior-dependent Bayes inversion, standard Borel 조건 및 a.s. version. 정리 적용은 해당 조건 아래 verified. |
| L3 | C.K.Chow, C.N.Liu, *Approximating Discrete Probability Distributions with Dependence Trees*, IEEE TIT14(3)(1968),462–467, DOI10.1109/TIT.1968.1054142. [원문](https://cs.nyu.edu/home/people/in_memoriam/roweis/csc2515-2006/readings/chowliu.pdf), §§II–III | Tree probability product와 relative-entropy approximation의 기존 틀. 본문의 fixed-tree completion/CMI는 직접 증명. |
| L4 | N.N.Vorob'ev, *Consistent Families of Measures and Their Extensions*, Theory Probab.Appl.7(2)(1962),147–163, DOI10.1137/1107014. [Steklov record](https://www.mathnet.ru/php/archive.phtml?jrnid=tvp&option_lang=eng&paperid=4710&wshow=paper) | Original marginal-extension 문제의 역사적 comparator. Journal record를 읽었으며 전체 번역본을 읽었다고 주장하지 않음. Binary cycle와1/3거리 결과는 독립적인 유한 증명. |
| L5 | B.Fritzsche, B.Kirstein, C.Mädler, *The Matricial Szegő Mapping from the Perspective of Schur Analysis*, CAOT19,21(2025), published2024-12-28, DOI10.1007/s11785-024-01629-8. [원문](https://link.springer.com/article/10.1007/s11785-024-01629-8), §5,(5.1),Thm5.3/5.11 | Matrix Hausdorff interval criterion와 extension. known after translation. 본문은 singular finite spectral construction과 HTT same-witness contract를 직접 제시. |
| L6 | Cyril Pitrou, Albert Stebbins, *Parameterization of temperature and spectral distortions in future CMB experiments*, GRG46(2014)1806; [arXiv1402.0968v2](https://arxiv.org/html/1402.0968v2), revised2015-01-05; Eqs5–8 및 polarization 설명 | Log-temperature moments와 polarized matrix carrier의 기존 과학적 맥락. 원전 notation의 normalization을 현재 R151에 맞춰 별도 명시. 중앙 polarization1차 모멘트는 일반적으로 남음. |
| L7 | Dimitris Bertsimas, Ioana Popescu, *Optimal Inequalities in Probability Theory: A Convex Optimization Approach*, SIAM J.Opt.15(3)(2005),780–804, DOI10.1137/S1052623401399903. [저자 PDF](https://www.mit.edu/~dbertsim/papers/MomentProblems/Optimal-inequalities-in-probability-theory-A-convex-optimization-approach-SIAM15.pdf), §2,(2.1)–(2.2),Thm2.1–2.2 | Moment-law primal과 function-majorant dual. Finite LP strong duality와 continuous weak-dual certificate를 구별. 무한차원 strong duality의 interior 가정을 생략하지 않음. |
| L8 | Wassily Hoeffding, *Probability Inequalities for Sums of Bounded Random Variables*, JASA58(301)(1963),13–30, DOI10.1080/01621459.1963.10500830. [원문 scan](https://userpages.cs.umbc.edu/lomonaco/f08/643/hwk643/Hoeffding.pdf), §1,(1.7)–(1.8) exponential-moment mechanism | 원문은 Exa OCR로 초기 exponential factorization을 확인. 일부 scan은 web text parse 불가/RPI mirror timeout. 본문 S1은 필요한 bounded-variable mgf bound와 union bound를 직접 증명하므로 해당 식의 유효성이 미열람 theorem에 의존하지 않음. |

## FRG–DAD 재사용 지도

FRG는 이 프로젝트의 **Filtered Relational Geometry** 작업명이다. Functional renormalization group과 혼동하지 않는다.

| 기존 결과 | 현재 적용 | 추가한 입력 |
|---|---|---|
| D1 fiber descent | N={v:Av∈imB}와 physical target quotient | 실제 response A, nuisance B, 공통 covariance |
| D2 common witness와 memory | 문맥 marginals의 접합, tree/cycle, history state | 실제 coupling과 separator law |
| D3 deformation/precision 구분 | 순간 rank/PSD boundary와 finite physical change의 차이 | kernel range와 실제 signed perturbation |
| D5 positivity와 operator-system 관측 | PSD coherency measure, supported moment realization | Hermitian moments, support, same B3/B4 witness |
| D6 entropy/score/law-error | CMI memory loss, entropy section, GaussianKL-to-tail | 명시된 reference/null/posterior law |
| D7 admissible infinite realization | weak law continuity와 threshold/tightness 구분 | 현재 주정리는 finite/compact에서만 사용 |
| D10 common-witness completion 및 connection defects | common-law polytope, noncommuting path defect, moment-frame congruence | map 종류와 관측 class 보존 |

현재 source identity와 읽은 범위는 source_work/source-provenance.json에 있다. 전제의 반복 표기는 실현·추론 조건이며 project acceptance를 대신하는 별도 통과표가 아니다. 개별 사례의 exact computation은 보편 정리나 실제 데이터 결과로 확장하지 않는다.

## 사용한 검색 경로

Exa: moment probability bounds, Hoeffding original source. Parallel: polarized log-temperature moment literature. SciSpace: Pitrou–Stebbins/Stebbins 계열의 출판 기록 확인. 웹 원문: 위 primary theorem/definition 위치 확인. Wolfram: finite moment ambiguity, completion weights 및 Gaussian log-likelihood identity의 독립 exact expression. 과거 문헌의 재진술과 이번 프로젝트를 위한 구성적 합성을 구분하며 publication priority는 미평가다.
