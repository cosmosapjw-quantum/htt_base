# R152 — 공통 확률법칙, law diagram, likelihood 전달: R2–R5 구성 결과

2026-11-30. Owner: `/root/r152_law_math`. 적용 기준: `htt_base`, branch `research/r69-observable-physics-bridges-20261118`, 부모가 고정한 source commit `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`. 이 패킷의 범위는 **R2–R5의 문헌 재사용, 정의 정렬, 대안 구성과 실제 유도**다. Production 구현·원격 변경·native solver 실행은 수행하지 않았다. 원래 original6/7PHY/60-node 과학 수용 기준은 유지한다.

**결론.** 첨부 C1–C16, S1–S12, L1–L19는 명시된 유한/standard-Borel 가정 아래 구현할 수 있다. 공통 law region의 선형 최적화, 조건부 kernel과 tree join, cycle compatibility, paired-depth law, Gaussian 오차 전달을 작은 세 모듈로 연결하는 것이 적절하다. 이번 구성에서는 전역 nuisance의 고정/확률 의미를 분리하고, strict-tail 경계 band와 covariance KL envelope를 더 정확한 계산식으로 좁혔다. `law_math_exact.py`의 26개 rational/symbolic assertion이 실제로 통과했다. Physical law, 공통 covariance, 실제 anchor/null이 미제공인 상태는 이 결과로 바뀌지 않는다.

## 1. R2: 읽은 근거와 재사용 범위

첨부 `COMMON_LAW_AND_LIKELIHOOD.md`, `STATISTICAL_METHODS.md`, `HTT_BASE_STATISTICAL_LAW_DIAGRAMS_20261130.md`를 전부 읽었다. 마지막 문서에는 `math_law_diagrams/probability_diagram_connections.md`가 원문 그대로 포함되어 있으며 실제 문자열 포함을 확인했다. 세 exact script, 본 handoff §§0–10과 local handoff, P1 publication functionals의 두 보존 excerpt도 읽었다. 전체 첨부 문서의 논증을 재사용하고 이번 범위에서 추가되는 전이만 계산했다.

| 근거 | 실제 확인한 위치 | 현재 계산으로 옮기는 조건 |
|---|---|---|
| 첨부 C1–C5 | 공동 finite witness, cell mass, primal/dual proof | 후보 목록이 실제 admissible joint support인지, exact/outer/inner인지 명시한다. |
| 첨부 S1–S12 | fixed measurement kernels, per-context iid confidence, entropy section | sampling statement와 kernel/calibration 고정이 공급되어야 confidence 해석이 성립한다. |
| 첨부 L1–L19 | disintegration, tree/junction join, CMI, cycle, path errors | shared marginal, local Markov 선택, 실제 history support를 유지한다. |
| P1 `publication_functionals.py` | blob `ba20b4d9707de94011fc9e3f8e3d18f93905e5d7`의 보존 excerpt | signed Q, sector F, positive fixed floor, strict `>`, 두 missing reason과 원질량을 유지한다. |
| Bertsimas–Popescu [P1] | §2, (2.1)–(2.2), Thm 2.1–2.2 | 확률법칙과 majorant dual의 기존 틀. 이 패킷은 유한 LP를 사용하므로 무한차원 interior 조건을 몰래 생략하지 않는다. |
| Cho–Jacobs [P2] | arXiv v3, Example 3.6, Thm 3.11, §5 | standard-Borel disintegration과 source-a.s. uniqueness. 2017 manuscript의 theorem 번호와 v3 번호를 구분한다. |
| Chow–Liu [P3] | 원문 §§II–III, (1)–(4) | tree probability product와 relative-entropy approximation의 선행 구조. fixed-tree join과 CMI 식은 아래에서 직접 확인한다. |
| Vorob'ev [P4] | Steklov 원 논문 record/abstract와 stated extension theorem | marginal consistency와 extendability의 구분. 아래 cycle witness는 완결된 별도 유한 계산이다. |
| Weissman et al. [P5] | 원 report Thm 2.1, (7)–(8), proof (14)–(16) | iid finite-alphabet L1 concentration. TV가 L1의 절반이라는 convention을 명시한다. |
| Fritz [P6] | §§2,4,7과 abstract | kernel/conditional/diagram 표현의 기존 비교. 물리 source나 covariance를 공급하는 정리로 사용하지 않는다. |

Exa, Parallel, SciSpace를 실제로 사용했다. SciSpace에서는 finite-alphabet concentration 문헌의 기록을 찾았고, 정리 내용은 원 report에서 확인했다. Source identity와 열람 상태는 `SOURCE_PROVENANCE.json`에 기록한다. 외부 서비스로 private 파일을 전송하지 않았다.

## 2. R3: 한 법칙과 종속 view의 정의

확률법칙은 \(P\), 양의 coherency 측도는 \(\mathsf M(du)\)다. \(P\)의 총질량은 1이고 \(\operatorname{tr}\mathsf M\)의 총질량은 일반적으로 밝기/occupation normalization을 따른다. 두 측도의 존재·정규화 조건을 섞지 않는다.

고정된 분석 계약 \(\alpha\)에는 source/null identity, frame/congruence, selection, estimator, anchor, F namespace, depth transport와 floor를 넣는다. 같은 admitted tensor/path carrier \(Z\)에서

\[
\Phi_\alpha(z)=\bigl(x(z),Q_\alpha(z),F_\alpha(z),G_{F,\alpha}(z_{\rm path})\bigr),
\qquad \Pi_{P,T}(t)=P\{T_\alpha(Z)>t\}.
\tag{1}
\]

Inference의 입력은 \(\Phi_{\alpha\#}P\) 또는 그 가능한 law region이다. \(\Pi\)는 이 법칙의 functional이다. 기존 \(F_{\rm cert},F_{\rm sup},F_\nu\), 그리고 P1 sign-clean sector utilization은 각각의 namespace와 정의역을 보존한다. 새 law 모듈에서 이름만 보고 이들을 동일하게 처리하지 않는다. 현재 \(Q_\sigma=x_C/U_\sigma\)는 signed ratio이고 별도 body gauge \(Q_K\)와 구분한다.

법칙의 종류는 working source, matched null, posterior 등 실제 공급된 뜻을 기록한다. 기존 `PartialMeasure`는 diagnostic source만 허용한다. 이 객체를 새로운 코드에서 자동으로 physical posterior로 해석하는 adapter는 만들지 않는다.

`unmeasured_defined`는 값은 정의되어 있으나 미측정이라는 상태이고 `domain_uncertified`는 물리 정의역 인증이 없다는 상태다. 원래 draw ID와 질량을 유지한다. Domain 지시자 \(D\)를 공급한 경우 \(P(D\cap E)\)와 \(P(D)\)를 함께 질의할 수 있다. \(P(E\mid D)\)는 양의 분모와 별도의 조건부 대상이 있을 때만 계산하며 원래 law를 대체하지 않는다.

이 확률 계산의 로그는 natural logarithm이고 KL/entropy 단위는 nat이다. \(Q\), 해당 normalized \(F\), \(G_F\)와 확률은 무차원이다. Tensor contraction에는 원래 물리 단위를 남긴다. GR에 연결할 때 signature는 \((-+++ )\), \(c,\hbar,k_B\)는 유지한다. 여기서 새 spacetime 근사, IC/BC, causal time interpretation을 추가하지 않는다.

## 3. R4–R5: 유한 공동 completion의 계산식

### 3.1 원질량과 하나의 witness를 유지하는 LP

Cell \(i\)에 원래 질량 \(w_i\ge0\)와 admissible **joint** candidates \(z_{i\beta}\)가 있다고 하자. 알려진 cell도 하나의 고정 candidate로 넣을 수 있다. 또는 알려진 기여를 완전히 분리하여 objective offset \(k\)와 right-hand side에 넣을 수 있다. 두 표현을 중복 적용하지 않는다.

\[
\Gamma=\{p\ge0:A p=b,\ Bp\le d\},\qquad
\sum_\beta p_{i\beta}=w_i.
\tag{2}
\]

모든 column에 같은 draw의 depth/frame/tensor/view가 함께 들어 있다. \(w_i>0\)일 때 \(p_{i\beta}/w_i\)는 conditional completion kernel이다. 따라서 이 모델은 cell의 미확정 질량을 분할할 수 있다. 불가분 deterministic draw를 요구하면 선택 변수 또는 assignment별 모델이 필요하다.

사건 \(E_j\)가 candidate마다 정의되면 \(H_{j,i\beta}=1_{E_j}(z_{i\beta})\)이고 사건 벡터의 가능한 집합은

\[
\mathcal R=k+H\Gamma.\tag{3}
\]

Finite support와 cell mass 때문에 \(\Gamma\)는 compact이다. 따라서 feasible일 때 모든 선형 query의 extrema는 달성된다. \(g=H^Tc\)에 대해

\[
\max_{p\in\Gamma}g^Tp
=\min_{A^Ty+B^Tz\ge g,\ z\ge0}(b^Ty+d^Tz).
\tag{4}
\]

Lower bound는 \(-g\)의 upper bound를 부호 반전하여 계산할 수 있다. 각 bound에는 실제 primal law와 dual vector를 함께 반환한다. 두 개별 upper endpoint가 같은 law에서 가능한지는 추가 joint feasibility query로 판정한다. Union/intersection은 먼저 candidate별 \(1_{E\cup F}=\max(1_E,1_F)\), \(1_{E\cap F}=1_E1_F\)를 계산한 뒤 같은 \(\Gamma\)에 질의한다.

\(A^Ty+B^Tz\ge0\), \(z\ge0\), \(b^Ty+d^Tz<0\)인 vector는 infeasibility certificate다. 증명은 feasible \(p\)가 있다면
\(0\le p^T(A^Ty+B^Tz)\le b^Ty+d^Tz<0\)라는 모순이다. Solver 실패와 이 certificate가 확인된 incompatibility는 다른 상태다.

### 3.2 부정확한 dual의 잔차를 계산식으로 보정한다

조건 \(z\ge0\)는 유지하지만 dual coefficient inequality가 정확히 맞지 않는 후보에 대해

\[
e_i=\max\left(0,\max_\beta[g-A^Ty-B^Tz]_{i\beta}\right)
\]

라 두면, 모든 feasible law에서

\[
g^Tp\le b^Ty+d^Tz+\sum_iw_i e_i.\tag{5}
\]

각 cell의 잔차 내적을 \(w_i e_i\)로 제한한 weak-duality 결과다. 모든 변수가 mass \(M\)을 공유하면 \(M\|(g-A^Ty-B^Tz)_+\|_\infty\)로 약하게 묶을 수도 있다. Numeric dual tolerance를 숨기는 대신 이 correction과 원래 residual을 함께 남길 수 있다. Floating-point로 평가한 식 자체의 roundoff는 별도이며, 정확 유리수/interval 검산이 없으면 `numerically_checked`로 표기한다.

첨부의 unknown mass \(3/4\), candidates \((F_r,F_c)=(1/4,3/4),(3/4,1/4)\), known tie mass \(1/4\) 예제에서 mean constraint는 \(p_A=p_B=3/8\)을 준다. Exact dual은 \(y=(3/2,-2)\). 이를 \(y'=(149/100,-2)\)로 바꾸면 raw dual value는 \(147/400\), positive residual은 \(1/100\)이다. (5)는

\[
147/400+(3/4)(1/100)=3/8
\]

을 반환한다. Prototype은 이를 정확히 검산했다.

### 3.3 Fixed global nuisance와 randomized nuisance를 구분한다

고정되어 있으나 미지인 전역 nuisance \(\theta\in\Theta\)에 대해 각각 \(\Gamma_\theta\)가 있다면 정확한 attainable region은

\[
\mathcal R_{\rm fixed}=\bigcup_{\theta\in\Theta}(k_\theta+H_\theta\Gamma_\theta).
\tag{6}
\]

이는 일반적으로 nonconvex이다. 전체 assignment를 하나의 column으로 두고 그 column 질량을 자유롭게 혼합하면

\[
\mathcal R_{\rm mixture}=\operatorname{conv}\mathcal R_{\rm fixed}
\tag{7}
\]

를 얻는다. 이는 전역 nuisance를 law의 random variable로 두는 모델에 맞는 표현이다. 하나의 fixed nuisance를 뜻하는 입력에서 (7)을 (6)의 joint region으로 보고하면 범위가 달라진다.

**명제.** 임의 집합 \(S\subset\mathbb R^m\)와 선형 query \(c\)에 대해 \(\sup_{S}c^Tx=\sup_{\operatorname{conv}S}c^Tx\), infimum도 같다. 각 convex combination의 query 값은 원래 query 값들의 convex combination이므로 첫 부등식이 나오고, \(S\subset\operatorname{conv}S\)가 반대 부등식을 준다. 그러나 attainable vector, 신규 calibration과의 intersection, nonlinear query는 일반적으로 보존되지 않는다.

**정확한 판별 예제.** 질량 \(1/2\)인 두 cell에 전역 binary nuisance가 하나 있고, 두 사건의 가능한 확률벡터가

\[
\theta=0:(0,1/2),\qquad \theta=1:(1/2,0)
\]

라고 하자. Fixed region은 두 점이다. Random mixture는 그 선분이고 \((1/4,1/4)\)를 포함한다. 추가 calibration \(P(E_1)=P(E_2)=1/4\)는 fixed model과 양립하지 않지만 mixture와는 양립한다. 각 cell의 nuisance까지 독립 선택하면 \((1/2,1/2)\)를 만들어, 전역 mixture에서도 유지되는 \(P(E_1)+P(E_2)=1/2\)를 위반한다.

**채택할 계산 방식.** Finite \(\Theta\)에서 fixed mode는 \(\theta\)별 LP를 풀고 feasible branch의 union과 bound-attaining branch ID를 반환한다. Random mode는 공유 latent \(\theta\)의 mixture law를 명시한다. 연속 fixed \(\theta\)에는 별도 global optimization 또는 인증된 outer bound가 필요하다. 단순 nuisance grid의 최적값은 그 grid에 관한 결과다. 이는 attachment §2의 global assignment 문장을 구현할 때 필요한 의미론적 명료화이며 원래 physical acceptance를 변경하지 않는다.

## 4. Kernel, tree와 path의 구현 가능한 구성

### 4.1 유한 conditional과 null row

Law는 column \(p\), kernel은 row-stochastic \(K\)로 저장하면 \(q=K^Tp\), observable pullback은 \(Kf\)다. 연속한 kernel은 \(K_{01}K_{12}\)의 순서로 합성한다. Joint law \(J_{ab}\)에서

\[
p_a=\sum_bJ_{ab},\quad K_{ab}=J_{ab}/p_a\quad(p_a>0).\tag{8}
\]

\(p_a=0\)인 row는 disintegration이 정하지 않는다.[P2] 수치 API는 해당 row를 `unassigned`와 support mask로 보존할 수 있다. 이 객체는 전체 state-space에 완성된 kernel과 구분한다. 새로운 law가 그 row에 양의 질량을 주면 별도 conditional input을 요구한다. 임의 absorbing state나 uniform row를 추정 결과로 채우지 않는다. 사용자가 명시적으로 null-row version을 공급한 경우에는 완전한 stochastic matrix가 된다.

Deterministic coordinate/screen map은 Dirac kernel이다. Statistical conditional, physical transport, Bayesian reverse는 각각의 의미를 기록한다. Reverse kernel은 \(J_{ab}=p_aK_{ab}\)와 target marginal을 사용하므로 prior/source law가 바뀌면 함께 바뀐다. 새 source가 이전 source에 absolutely continuous라는 조건은 a.s. version의 재사용을 보장하지만 conditional의 물리적 transportability까지 보장하지는 않는다.

### 4.2 Tree와 junction-tree join

Tree의 edge laws \(J_{ij}\)가 같은 vertex marginals \(p_i\)를 공유하면 root \(r\)와 parent-first ordering에서

\[
p_T(x_V)=p_r(x_r)\prod_{i\to j}K_{j|i}(x_i,x_j).\tag{9}
\]

각 새 kernel의 합이 1이므로 전체 mass가 1이고, 부모 marginal이 \(p_i\)일 때 새 edge marginal은 \(p_iK_{j|i}=J_{ij}\)다. 이후 descendant를 합하면 normalized kernel들이 제거되어 이 edge law가 유지된다. 각 nonroot 변수의 **이전 모든 변수에 조건화한 law**가 부모 kernel이라는 local Markov class에서는 chain rule이 (9)를 강제한다. Sibling independence만으로는 chain의 유일성을 주지 못한다.

Clique tree의 경우에는 running-intersection property와 separator marginal equality가 필요하다. Child clique의 새 변수 \(C_b\setminus S_{ab}\)를 separator \(S_{ab}\)에 조건화하여 붙인다. Running intersection 때문에 이미 존재하는 모든 변수와의 overlap이 separator 안에 있고, 같은 정규화 논증을 적용할 수 있다. Supported assignments에서

\[
p_T(x)=\frac{\prod_a p_{C_a}(x_{C_a})}{\prod_{ab}p_{S_{ab}}(x_{S_{ab}})}.\tag{10}
\]

Zero-separator branch는 질량 0으로 처리하여 \(0/0\)를 계산하지 않는다. `{0,1}–{1,2}–{0,2}`는 graph상 tree여도 variable 0의 owners가 연결되지 않아 junction tree가 아니다. Triangulation만으로 필요한 higher-clique laws를 얻지는 못한다.

Finite tree product의 선행 probability/entropy 구조는 [P3]와 일치한다. 이 API는 입력 marginal의 **조건부 독립 completion 규칙**을 반환한다. 실제 물리 joint law를 선택하려면 해당 conditional-independence 모델의 근거가 필요하다.

### 4.3 버린 memory와 kernel 근사의 오차

실제 \(P_{012}\)와 adjacent laws로 만든 \(Q_{012}=P_1P_{0|1}P_{2|1}\)에 대해

\[
D(P\|Q)=I_P(X_0;X_2\mid X_1).\tag{11}
\]

Finite 경우 \(\log q=\log p_{01}+\log p_{12}-\log p_1\)를 KL 합에 넣으면 CMI entropy identity가 된다. General standard-Borel 경우 conditional KL chain rule을 쓰며 양변은 extended nonnegative real일 수 있다. Full chain에서 first-order section을 선택하면

\[
D(P\|Q)=\sum_{j=2}^n I_P(X_j;X_0,\ldots,X_{j-2}\mid X_{j-1}).\tag{12}
\]

고정된 readout/event의 probability error는 \(\min(1,\sqrt{D/2})\) 이하이고 bounded \(h\)의 expectation error는 \(\operatorname{osc}(h)\)배 이하이다. Adjacent laws만으로 (11)의 CMI를 계산할 수 없다. 예를 들어 independent fair \(X_0,X_1\)에 \(X_2=X_0\)이면 adjacent pairs는 independent이나 실제 endpoint \(G_F\) tail은 0, independent Markov section의 tail은 \(1/4\), KL와 CMI는 모두 \(\log2\)다. Prototype에서 확인했다.

같은 initial law \(\mu\)에 두 kernel chain \(K_j,L_j\)가 주어지면 ordered telescoping은

\[
\mu K_1\cdots K_nf-\mu L_1\cdots L_nf
=\sum_j\mu K_1\cdots K_{j-1}(K_j-L_j)L_{j+1}\cdots L_nf.
\tag{13}
\]

\(e_j=E_{\mu K_1\cdots K_{j-1}}\mathrm{TV}(K_j(X,\cdot),L_j(X,\cdot))\), \(\tau(L)=\sup_{x,x'}\mathrm{TV}(L(x,\cdot),L(x',\cdot))\)라 두고 \(\operatorname{osc}(Lg)\le\tau(L)\operatorname{osc}(g)\)를 각 suffix에 적용하면

\[
|E_Kf-E_Lf|\le\operatorname{osc}(f)\sum_je_j\prod_{k>j}\tau(L_k).\tag{14}
\]

Path event에는 필요한 과거를 state에 포함시켜야 한다. 과거를 보존하는 augmented kernel의 \(\tau\)는 1일 수 있다. 항상 유효한 history bound는 \(\operatorname{osc}(h)\sum_je_j\)이다. Terminal marginal의 contraction을 \(G_F\) path event에 그대로 쓰지 않는다. 다른 시작 law까지 비교하려면 initial TV term을 추가한다.

## 5. Cycle compatibility와 sharp repair

유한 joint support \(\Omega\)와 문맥 projection/response \(K_e\)에 대해 exact compatibility는

\[
p\in\mathfrak G,\qquad K_e^Tp=q_e\quad\forall e.\tag{15}
\]

이 하나의 문제로 판정한다. Pairwise separator equality는 필요조건이고 cycle에서는 충분조건이 아니다.[P4]

Binary odd cycle의 길이를 \(n\ge3\)라 하자. 어떤 binary assignment에서도 상태가 바뀌는 edge의 수는 짝수이므로

\[
W(x)=\sum_{j=0}^{n-1}1_{x_j\ne x_{j+1}}\le n-1,
\qquad x_n=x_0.\tag{16}
\]

모든 edge에 fair perfect anticorrelation \(J\)를 요구하면 \(EW=n\)이므로 공동 law가 없다. Candidate common law의 edge errors \(\epsilon_e=\mathrm{TV}(J'_e,J)\)에는

\[
\sum_e\epsilon_e\ge1,\qquad\max_e\epsilon_e\ge1/n.\tag{17}
\]

각 edge의 disagreement 확률은 \(1-\epsilon_e\) 이상이어서 (16)에 평균을 취하면 된다. Equality는 정확히 한 edge만 같은 상태인 \(2n\)개 alternating assignment에 균등 질량을 주면 달성된다. 각 pair law는 diagonal entries \(1/(2n)\), off-diagonal entries \((n-1)/(2n)\)이고 TV는 \(1/n\)이다. Prototype은 \(n=3,5,7\)에서 확인했고, even \(n=4\)에서는 두 완전 alternating assignment의 law가 모든 anticorrelation을 실현함도 확인했다. 모든 cycle을 일괄 기각하는 구현을 막는 판별 사례다. 이것을 새로운 보편 strong no-go로 채택하지 않는다.

Triangle의 exact Farkas certificate는 mass row와 세 disagreement rows에 대해 \(y=(2,-1,-1,-1)\)이다. \(A^Ty=2-W\ge0\), \(b^Ty=-1\). Exact vertex enumeration도 feasible vertex가 없음을 확인했다.

오차가 공급된 경우에는 TV slack으로

\[
K_e^Tp-\widehat q_e\le t_e,\quad
\widehat q_e-K_e^Tp\le t_e,\quad t_e\ge0,\quad
\mathbf1^Tt_e\le2\eta_e
\tag{18}
\]

를 사용한다. 최소 상대 repair는 \(\inf_{p\in\mathfrak G}\max_e\mathrm{TV}(K_e^Tp,\widehat q_e)/\eta_e\)이며 epigraph LP로 계산할 수 있다. \(\eta_e=0\)은 해당 equality를 exact하게 요구하는 모드로 처리하여 0으로 나누지 않는다. Numerical infeasibility, 검증된 finite incompatibility, source/selection 불일치의 물리 원인은 각각 분리한다.

## 6. Paired-depth law가 실제로 추가하는 정보

같은 `DepthContract`와 \(\delta=1/8\)에서 \(F_0,F_1\in\{1/4,3/4\}\), uniform marginals, coupling

\[
J_t=\begin{pmatrix}t&1/2-t\\1/2-t&t\end{pmatrix},\quad0\le t\le1/2
\]

를 쓰면

\[
P(G_F>1)=1/2-t,\quad E\log G_F=0,\quad
\operatorname{Var}(\log G_F)=(1-2t)(\log3)^2,
\quad \operatorname{Cov}(F_0,F_1)=t/4-1/16.\tag{19}
\]

따라서 unpaired depth marginals와 mean log contrast는 \(t\)를 식별하지 못한다. Paired observations, actual cross covariance 또는 정당한 coupling model이 interval을 줄이는 입력이다. \(K_t=2J_t\)의 contrast eigenvalue는 \(r=4t-1\)이고 Markov composition에서 곱해진다. \(n\) transitions의 endpoint tail \((1-r^n)/4\)는 그 Markov 선택 아래의 값이다.

Floor가 주어졌을 때 P1의 per-draw 함수를 호출하여 같은 joint witness에서 \(G_F\)를 계산한다. \(0<\delta\le1\)이고 \(F\in[0,1]\)이면 \(\log G_F\in[\log\delta,-\log\delta]\). 두 값 모두 floor보다 작으면 raw ratio와 달리 \(G_F=1\)이다. Floor를 바꾸거나 자료에서 고르면 readout contract가 달라진다.

## 7. Confidence region과 대표법칙 선택

Finite latent support, 고정 \(K_e\), 각 문맥 내부 \(n_e\)개의 iid outcome, outcome alphabet 크기 \(k_e\)와 \(m\)개 문맥에서 첨부의

\[
\eta_e=\min\left(1,\sqrt{[k_e\log2+\log(m/\alpha)]/(2n_e)}\right)
\tag{20}
\]

를 그대로 사용할 수 있다. \(\Gamma_\alpha\)를 (18)의 intersection으로 만들면 실제 \(p_*\in\mathfrak G\)에 대해 \(\Pr(p_*\in\Gamma_\alpha)\ge1-\alpha\)다. 각 subset indicator에 one-sided Hoeffding bound, subset들에 union bound, 문맥들에 union bound를 적용한다. 문맥 간 독립성은 이 증명에 필요하지 않다. Cross-context overlap으로 각 문맥 내부 iid 가정이 깨진다면 적용 조건이 사라진다.

원전 [P5]는 \(2^{k_e}-2\) prefactor를 허용한다. (20)의 안전한 기존 값을 기본으로 유지하고, 필요하면 명시적 `radius_method`로 개선형을 고를 수 있다. \(k=1\)은 empirical law가 항상 정확하므로 radius 0이고, \(k\ge2\)에서 overflow 없는 계산식은 \(\log(2^k-2)=k\log2+\log(1-2^{1-k})\)다. 이 선택은 source-matched sampling statement를 대신하지 않는다.

같은 inclusion event에서 모든 bounded linear readout과 event bounds가 동시에 참값을 포함한다. Event를 사후에 표시할 수 있다는 사실은 선택된 null p-value의 calibration과 별개다. Fitted anchor/null/mask, weighted posterior draws, MCMC에 (20)을 자동 적용하지 않는다. 특히 보존된 2048 working-source draws의 의미를 iid physical observations로 바꾸지 않는다.

대표법칙이 필요하고 \(r_\omega>0\), nonempty closed convex \(\Gamma\)가 주어지면 \(\arg\min_{p\in\Gamma}D(p\|r)\)는 finite simplex에서 유일하다. Affine constraints의 적절한 face에서는

\[
D(p\|r)=D(p\|p^*)+D(p^*\|r).
\]

Stationarity가 \(\log(p^*/r)\)를 constraint rows의 선형결합으로 만들기 때문이다. 동일 reference의 nested affine 업데이트는 이전 projection에서의 KL projection과 일치한다. General inequality, nonnested region, changed reference, fixed-nuisance union에 이 등식을 확대하지 않는다. Default output은 전체 feasible region의 bounds이며 reference-dependent representative는 별도 선택 결과다.

## 8. Gaussian likelihood와 strict-event 오차

### 8.1 관측 공간으로의 전달

Source/frame에 결합된 관측 response \(K\), covariance \(C>0\), 공동 spectral-error set \(\mathcal E\)가 있을 때

\[
\epsilon=\sup_{\delta s\in\mathcal E}\|C^{-1/2}K\delta s\|_2.
\tag{21}
\]

다른 source에서 가져온 covariance를 식에 넣는 것으로 물리적 certificate가 생기지 않는다. Componentwise box는 원래 correlated set의 outer approximation일 때 그 범위의 bound만 준다. \(K\delta s\)는 data와 같은 단위, \(C\)는 data-unit products를 가지며 \(\epsilon\)은 무차원이다.

두 declared Gaussian laws \(P=N(\mu,C)\), \(\widetilde P=N(\mu+\Delta\mu,\widetilde C)\)를 비교한다. Numerical form에서는 \(C=LL^T\), \(A=L^{-1}\widetilde C L^{-T}\), \(v=L^{-1}\Delta\mu\), \(r=L^{-1}(d-\mu)\)로 놓는다. 이 whitening은 principal-square-root whitening과 orthogonal 변환으로 연결되어 아래 norm/eigenvalue 결과가 같다. Explicit matrix inverse 대신 triangular solves와 SPD factorization을 사용한다.

\[
D(P\|\widetilde P)=\tfrac12[\operatorname{tr}A^{-1}-m+\log\det A+v^TA^{-1}v],
\tag{22}
\]
\[
\Delta\ell=-\tfrac12\log\det A-\tfrac12(r-v)^TA^{-1}(r-v)+\tfrac12r^Tr.
\tag{23}
\]

두 정상화된 Gaussian density의 log-ratio를 원래 \(P\)에 대해 평균내면 (22)가 나오며, 같은 \(d\)에서 빼면 (23)이다. Forward와 reverse KL을 바꾸지 않는다. Prototype의 \(A=\operatorname{diag}(5/4,4/5),v=(1/5,-1/10)\)에서 forward KL은 \(189/4000\), reverse KL은 \(1/20\)이다.

### 8.2 더 정확한 covariance norm envelope

\(\|A-I\|_{\rm op}\le\rho<1\), \(\|v\|\le\epsilon\)에서 \(f(\lambda)=(1+\lambda)^{-1}-1+\log(1+\lambda)\)라 하자. \(f'(\lambda)=\lambda/(1+\lambda)^2\)이며

\[
\frac{d}{d\rho}[f(-\rho)-f(\rho)]=\frac{4\rho^2}{(1-\rho^2)^2}\ge0.
\]

따라서 모든 허용 eigenvalue에서 \(f(\lambda)\le f(-\rho)\)이고

\[
\boxed{D(P\|\widetilde P)\le
\frac m2\left[\frac1{1-\rho}-1+\log(1-\rho)\right]
+\frac{\epsilon^2}{2(1-\rho)}.}\tag{24}
\]

\(A=(1-\rho)I\), \(\|v\|=\epsilon\)가 equality를 준므로 주어진 norm 정보만으로는 sharp하다. 첨부 C9는 \(f(-\rho)\le\rho^2/[2(1-\rho)^2]\)를 적용한 valid conservative bound다. 두 식을 함께 보존할 수 있다. \(m=2,\rho=1/4,\epsilon^2=1/20\)에서는 (24)가 \(11/30+\log(3/4)\), C9가 \(4/45\)다. Equality case는 exact prototype에서 확인했다.

\(\rho\to0\)에서 covariance 항은 \(m\rho^2/4+O(\rho^3)\)이고 \(\rho=0\)이면 \(D=\|v\|^2/2\). 작은 eigenvalue perturbation에서 \(f(\lambda)=\lambda^2/2-2\lambda^3/3+3\lambda^4/4-\cdots\)를 쓰면 cancellation을 줄일 수 있다. \(\rho\ge1\)이어도 실제 \(A\)가 SPD면 (22)는 계산 가능하나 (24)와 C9의 norm envelope는 해당 조건 밖이다. \(\rho\)를 임의로 1 미만으로 clip하지 않는다.

고정 readout의 TV는 \(\min(1,\sqrt{D/2})\) 이하이다. Same covariance이면 추가로 exact Gaussian TV는 \(2\Phi(\|v\|/2)-1\)이다. Whitened likelihood-ratio test가 mean-shift 방향의 한 halfspace이므로 한 차원 normal CDF 차로 환원된다. Attachment의 \(\epsilon/2\) bound는 이 경우에도 안전한 단순 upper bound다.

### 8.3 같은 자료의 posterior와 view 변경

\(\|r\|\le R\)이면 기존 C12를 그대로 사용한다.

\[
|\Delta\ell|\le-\frac m2\log(1-\rho)
+\frac{\rho R^2+2R\epsilon+\epsilon^2}{2(1-\rho)}.
\tag{25}
\]

같은 proper prior와 support에서 \(a\le\Delta\ell(\theta)\le b\)가 uniform하고 양 evidence가 finite/positive이면

\[
a\le\log(\widetilde Z/Z)\le b,\qquad
\mathrm{TV}(\widetilde P(\cdot|d),P(\cdot|d))\le\tanh((b-a)/4).
\tag{26}
\]

증명은 \(W=e^{\Delta\ell-a}\in[1,K]\), \(K=e^{b-a}\)에서 posterior density ratio가 \(W/EW\)인 사실을 쓴다. Convex function \((W-EW)_+\)를 endpoints의 chord로 제한하면 TV는 \((K-EW)(EW-1)/[(K-1)EW]\) 이하이고, \(EW=\sqrt K\)에서 \((\sqrt K-1)/(\sqrt K+1)\)을 얻는다. Two-atom law \((3/4,1/4)\)와 likelihood-ratio weights \((1,9)\)는 TV \(1/2\)로 equality를 준다. Pointwise parameter check 또는 finite parameter grid의 최대값을 global uniform bound라고 부르지 않는다.

View도 변할 때는 같은 space에서 \(\mathrm{TV}(P,\widetilde P)\le\eta\), \(|\phi-\widetilde\phi|\le\tau\)를 가정한다. Strict-event symmetric difference는

\[
\{\phi>t\}\triangle\{\widetilde\phi>t\}
\subseteq\{t-\tau<\widetilde\phi\le t+\tau\}.
\]

첫 방향에서는 \(\widetilde\phi\le t<\phi\le\widetilde\phi+\tau\), 반대 방향에서는 \(\phi\le t<\widetilde\phi\le\phi+\tau\)이므로 포함관계가 성립한다. 따라서 C14의 closed band를 다음 half-open band로 좁힐 수 있다.

\[
\boxed{|P(\phi>t)-\widetilde P(\widetilde\phi>t)|
\le\min\{1,\eta+\widetilde P(t-\tau<\widetilde\phi\le t+\tau)\}.}\tag{27}
\]

\(\tau=0\)이면 band가 공집합이므로 threshold atom 때문에 불필요한 오차를 더하지 않는다. Upper endpoint는 포함하고 lower endpoint는 제외하는 부호가 strict convention에 의해 정해진다. 기존 closed-band C14도 유효하며, (27)은 추가 정보 없이 이를 좁힌 결과다.

Fixed \(\delta>0\)에서
\(\left|\Delta\log G_F\right|\le(|\Delta F_c|+|\Delta F_r|)/\delta\).
Positive anchors \(U,\widetilde U\ge u_*>0\)에서
\(\left|x/U-\widetilde x/\widetilde U\right|\le|x-\widetilde x|/u_*+|\widetilde x||U-\widetilde U|/u_*^2\).
Signed numerator는 허용된다. Denominator가 0이면 해당 ratio가 정의되지 않는다.

## 9. 좁고 완결된 production API 제안

현재 consumer와 분리한 세 파일이면 충분하다. 새 category engine이나 프로젝트 전체의 scalar 재정의가 필요하지 않다. 아래 경로는 **C-stage 구현 대상**이며 이 R-stage에서 존재한다고 주장하지 않는다.

| 제안 파일/API | 수학적 입력과 출력 | 필수 상태·검사 |
|---|---|---|
| `htt/obsstat/law_completion.py`: `FiniteLawRegion`, `linear_bounds` | Candidate ID, cell mass, \(A,b,B,d\), linear event/observable vector → lower/upper, attaining laws, duals, gaps | Exact finite/outer/inner status, original weights, law/source identity, finite numbers, infeasibility와 solver failure 분리 |
| 같은 파일: `FixedNuisanceFamily` | Finite nuisance key별 region → branch union과 directional bounds | Fixed mode에서는 joint convexification 금지; random mode는 별도로 명시 |
| 같은 파일: `EventFamily`, `joint_query` | Same-witness values, event namespace, thresholds, strict rule → \(H\) 및 하나의 \(H\Gamma\) query | Union/intersection을 candidate별 평가; unknown/domain mass와 tie mass 유지 |
| 같은 파일: `context_region`, `compatibility_radius` | Fixed row-stochastic \(K_e\), empirical counts 또는 supplied TV radii → (18)의 region/repair | iid-per-context confidence와 deterministic compatibility를 별도 mode로 반환; zero-radius exact rows |
| `htt/obsstat/law_diagram.py`: `FiniteLaw`, `ConditionalKernel`, `disintegrate`, `push`, `compose` | State schema, mass, joint laws → supported conditional and pushforward | Sum-one 검사 후 입력을 임의 renormalize하지 않음; source-null rows와 joint marginal equality |
| 같은 파일: `join_tree`, `join_junction_tree` | Declared tree/cliques와 actual laws → local-Markov common law | Acyclic/connected graph, running intersection, zero separator, explicit CI rule, size bound |
| 같은 파일: `path_information`, `connection_error` | Actual full path and retained section, ordered kernels → CMI/KL 및 terminal/history error | Actual full path가 없으면 CMI 미측정; history와 terminal contraction 구분 |
| 같은 파일: `paired_depth_readout` | Paired F law와 현재 `DepthContract`/floor → G_F law와 strict tails | P1 depth 함수를 호출; shared covariance/selection/congruence 계약과 F namespace 유지 |
| `htt/obsstat/likelihood_error.py`: `gaussian_discrepancy` | Supplied means/covariances/data → (22)–(24), actual \(\epsilon,\rho,R\) | SPD와 source binding, forward-KL 방향, no covariance eigenvalue clipping |
| 같은 파일: `likelihood_envelope`, `posterior_tv_envelope`, `strict_event_band_bound` | Declared norm/uniform ranges와 actual law mass → (25)–(27) | Pointwise/global scope, law-kind, same readout/selection identity, strict endpoint rules |

`LawContext`에는 최소한 carrier schema ID, source/law ID와 kind, frame/congruence/units, selection/calibration, admitted-domain identity, finite-support status를 둔다. `PartialMeasure` adapter는 sample IDs와 원래 weights 및 두 missing reasons를 읽고 diagnostic claim tier를 유지한다. Generic finite-law arithmetic의 성공으로 anchor/domain/source qualification flag를 바꾸지 않는다.

`linear_bounds`가 많은 event를 한 번에 받더라도 각각의 extrema와 실제 attaining law를 반환해야 한다. 전체 region의 full vertex enumeration은 선택된 작은 문제에만 사용한다. 일반 floating implementation은 LP와 sparse projections로 계산하고, state-space explosion은 explicit resource limit로 반환한다. Tree graph의 크기가 작다고 전체 product alphabet이 작다고 가정하지 않는다. Optimizer의 exact version, solver status, residuals와 objective gaps는 C-stage에서 실제 환경에 맞춰 기록한다.

## 10. 판별 fixtures와 실제 연구 효용

| Fixture | 요구 결과 | 잡는 오류 |
|---|---|---|
| Known tie1/4, unknown3/4, 두 opposite F profiles | Uncalibrated tails [0,3/4], sum3/4, intersection0; calibrated each3/8 | 개별 upper bound를 같은 law에서 동시에 달성했다고 해석 |
| Exact 및 perturbed dual | Exact3/8; raw147/400를 residual correction으로3/8 | Tolerance가 포함된 dual을 무보정 certificate로 출력 |
| 두 global nuisance branches | Fixed union은 두 점; mixture midpoint와 independent-cell corner 구분 | Fixed nuisance를 sampling law로 바꾸는 오류 |
| Zero separator | Normalized join과 exact edge marginals, no0/0 | Unsupported row를 임의 추정하거나 source support 변경을 묵인 |
| 잘못된 clique tree | Running-intersection 위반 반환 | Graph tree만 검사하고 중복 변수 제약을 덮어씀 |
| Triangle anticorrelations | Infeasible with y=(2,-1,-1,-1), repair1/3 | Pairwise marginal agreement를 global compatibility로 사용 |
| Odd5/7 및 even4 cycles | Repairs1/5,1/7; even4 feasible | 모든 cycle을 일괄 기각 |
| Same marginals \(J_t\) | (19)의 tail, variance와 ties | Coupling 없이 G_F law 단일화 |
| \(X_2=X_0\), adjacent-independent | True tail0 vs Markov1/4, CMIlog2 | Terminal/one-step 정보로 path law 대체 |
| Strict band \(\tau=0\), threshold atom | Band0; positive \(\tau\)의 lower-open/upper-closed | Strict ties를 numerical tolerance로 이동 |
| Correlated covariance 및 unequal covariance | Δell181/500, KL9/500; forward189/4000 vs reverse1/20 | Whitening/covariance orientation 오류 |
| \(A=(1-\rho)I\) | (24)의 equality | KL envelope의 잘못된 constant/sign |
| Two-atom posterior reweight | TV1/2, evidence ratio3 | Observation-law error와 posterior uniform error 혼합 |
| 실제 working source와 input gaps | Original unknown/domain mass, input law kind 유지 | Synthetic fixture를 physical posterior로 승격 |

실제 소비 연결은 다음과 같다. S02의 partial source에 common-law region과 missing mass를 붙이고, S03에는 같은 law에서 anchor/floor/selection sensitivity를 전달한다. S04에는 공동 compatible bounds를 전달한다. Paired-depth coupling과 cross-covariance 입력은 K05/SQ-CROSS-COV 및 G_F path의 분석 인수인계와 연결한다. PHY-06의 moment completion에서 얻는 공동 observable-error set은 (21)의 upstream input이다. 이 매핑은 부모가 보존하는 original6/7PHY/60-node acceptance를 대체하지 않는다.

물리 입력이 없는 상태에서 지금 얻는 과학적으로 유용한 결과는 **어떤 marginal/summary가 target을 정하지 못하는지, 어떤 추가 공동 정보가 interval을 줄이는지, 근사로 인해 같은 HTT event가 얼마나 이동할 수 있는지**다. 실제 dataset에서 supplied response/covariance/anchor/null을 읽은 뒤에야 observation-calibrated 숫자로 이어진다. Native signed carrier를 clip하거나 서로 다른 source를 섞는 방식으로 이 gap을 채우지 않는다.

## 11. 실제 검증과 재개 계약

실행 명령:

```sh
python /workspace/scratch/02aa08850d00/r152_law_math/law_math_exact.py
```

Exit code 0, `record_count=26`, `all_passed=true`. 결과 파일은 `EXACT_RESULTS.json`이며 SHA256은 `c3bd40bde0854c23b2daf7e256e7ee738686e91919cc85a2d68df4d9312a3f7d`다. Arithmetic은 exact rational과 symbolic natural logarithm이다. General 결과는 위 유도와 첨부의 재사용 증명이 근거이며 26개 유한 assertion의 수로 보편성을 주장하지 않는다. 별도 child review를 생성하지 않았고 독립 fresh-context review budget은 부모가 관리한다.

근거 상태: (2)–(27)의 stated-scope 논증은 `derived`; 인용한 기존 구조는 `literature-supported`; prototype 사례는 `implementation-verified` in exact finite scope. 실제 physical posterior/null, source-matched covariance/anchor, native admission은 해당 입력을 받기 전까지 `unresolved/input-dependent`다. Production 구현은 이 패킷에서 `not_run`이다.

다음 최소 작업은 부모가 R10을 통합·보존한 뒤 위 세 모듈을 실제 current checkout 구조에 맞춰 C-stage에서 구현하는 것이다. Fixed-global nuisance와 source support의 의미를 API에 먼저 고정한 뒤 paired/history fixture, LP certificates, covariance and strict-tail fixtures를 한 production pass에서 검사한다. 이론을 다시 순환 감사하거나 과거 native campaign을 반복할 필요는 없다.

`skill_context_used`: PhysMath Research Loop **1.3.0**, cloud package `c43/physmath-research-loop`; 실제로 읽은 `SKILL.md`, `references/THEORY_LOOP.md`, `references/POLICY_INTEGRATION.md`, `references/SUBAGENT_MODE.md`. R2–R5 selected-stage boundary, 원자료 보존, 최소 constructive correction, typed identity와 finite review 규칙을 적용했다.

## 원전

[P1] D. Bertsimas and I. Popescu, *Optimal Inequalities in Probability Theory: A Convex Optimization Approach*, SIAM J. Optim. **15** (2005), 780–804, DOI:10.1137/S1052623401399903. [저자 원문 PDF](https://www.mit.edu/~dbertsim/papers/MomentProblems/Optimal-inequalities-in-probability-theory-A-convex-optimization-approach-SIAM15.pdf). §2 열람. Web ref `turn715897779view0`.

[P2] K. Cho and B. Jacobs, *Disintegration and Bayesian Inversion via String Diagrams*, arXiv:1709.00322v3 (2019); Mathematical Structures in Computer Science **29**(7) (2019). [원문 v3](https://arxiv.org/pdf/1709.00322v3). Parallel extract `extract_2e2099e60620859594db82cd71ffcbd8`로 Thm3.11과 null-set 조건을 읽었다. Search-service PDF 재열람은 DisabledError였으나 해당 원문 extract는 성공했다. 이론의 적용 조건은 성공한 열람에 근거한다.

[P3] C. K. Chow and C. N. Liu, *Approximating Discrete Probability Distributions with Dependence Trees*, IEEE Trans. Inf. Theory **14**(3) (1968), 462–467, DOI:10.1109/TIT.1968.1054142. [원문 PDF](https://cs.nyu.edu/home/people/in_memoriam/roweis/csc2515-2006/readings/chowliu.pdf). §§II–III 열람. Web ref `turn545566003view1`.

[P4] N. N. Vorob'ev, *Consistent Families of Measures and Their Extensions*, Theory Probab. Appl. **7**(2) (1962), 147–163, DOI:10.1137/1107014. [Steklov primary record](https://www.mathnet.ru/php/archive.phtml?jrnid=tvp&option_lang=eng&paperid=4710&wshow=paper). Record의 abstract와 extension theorem을 읽었으며 full Russian paper를 읽었다고 주장하지 않는다. Web ref `turn715897779view2`.

[P5] T. Weissman, E. Ordentlich, G. Seroussi, S. Verdú and M. J. Weinberger, *Inequalities for the L1 Deviation of the Empirical Distribution*, HP Laboratories, HPL-2003-97(R.1), June 2003. [원 report의 PDF mirror](https://shiftleft.com/mirrors/www.hpl.hp.com/techreports/2003/HPL-2003-97R1.pdf). Thm2.1과 proof (14)–(16) 열람. Web ref `turn545566003view2`. SciSpace discovery record: [paper entry](https://scispace.com/papers/inequalities-for-the-l1-deviation-of-the-empirical-4avo7btq02).

[P6] T. Fritz, *A synthetic approach to Markov kernels, conditional independence and theorems on sufficient statistics*, Advances in Mathematics **370** (2020), 107239, arXiv:1908.07021v8. [원문](https://arxiv.org/html/1908.07021v8). Markov/conditional framework 비교 범위로 사용. Web ref `turn715897779view1`.

조회일은 모두 2026-11-30이다. 부모가 final response에서 web-source citation을 사용할 때 해당 primary URL을 다시 open하여 자기 citation authority를 확인한다.
