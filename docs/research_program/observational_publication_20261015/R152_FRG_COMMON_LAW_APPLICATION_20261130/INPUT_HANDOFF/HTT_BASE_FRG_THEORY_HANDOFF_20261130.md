# HTT_BASE — FRG–DAD 이론 연구 및 프로젝트 전달 문서

## 확률법칙 diagramm, stochastic connection, 물리적 식별성과 양의 모멘트 실현

날짜: **2026-11-30, Asia/Seoul**  
범위: **htt_base 전용 단일 THEORY loop R1–R10**  
근거 상태: **derived / literature-supported / exact finite checked**  
프로젝트 적용: **proposed**; 실제 관측 추론과 repository 구현은 별도 입력·실행이 필요하다.

## 0. 이번 연구에서 완결한 것

이번 루프는 FRG–DAD의 fiber, common witness, positive realization, memory, entropy와 connection을 현재 htt_base의 물리적·통계적 의미에 맞게 연결했다. 진행 중 추가 요청도 같은 루프에 포함하여, **분포 자체와 허용 분포의 집합을 diagramm의 객체로 삼고 coupling·조건부 법칙·Markov kernel을 connection으로 사용하는 통계방법론**을 중심에 놓았다.

결과는 다섯 종류의 출력에 다섯 likelihood를 부여하는 방식이 아니다. 실제 tensor/path carrier의 공동법칙 또는 그 admissible region을 먼저 만들고, 그 위에서 x의 signed 구조, Q의 anchor, F의 측도·sector 의미, G_F의 depth coupling 및 Π의 law-dependent exceedance를 계산한다. 특히 Π는 원칙적으로 법칙의 functional이며 자동으로 다섯 번째 per-draw random coordinate가 되지 않는다.

이 관점에서 다음 결과를 완결했다.

- **분포의 접합과 memory:** tree/junction-tree에서 실제 joint law를 구성하고, cyclic marginal incompatibility의 정확한 반례와 최소 TV 수정량을 계산했다. Markov completion에서 잃는 정보는 conditional mutual information으로 주어지고, 이를 HTT tail/path 오차에 전달한다.
- **공동 통계분석:** 같은 law-region에서 여러 tensor/event/path의 simultaneous bounds를 계산하는 finite confidence/compatibility 방법을 유도했다. 부분적으로 알려진 질량은 conditional completion kernel과 primal/dual certificate로 유지한다.
- **물리적 식별성:** 관측·nuisance quotient, 추정 가능한 물리 target의 BLUE, 실제 anchor가 제한하는 sharp feasible-fiber bounds를 구성했다. 현재 signed Q_sigma와 convex-body gauge를 분리했다.
- **현재 R151 radiative carrier의 실현:** M0…M6의 양의 구간 실현을 M7 extension과 Schur range 조건으로 완전히 판정하고 유한 atomic witness를 구성했다. B3/B4까지 같은 witness에서 만족해야 함을 명시했고, 전체 finite carrier가 같지만 정확한 spectrum은 다른 양의 두 측도를 제시했다.
- **관측 추론으로의 연결:** spectrum/response 오차를 관측 공간의 ε, covariance의 ρ로 옮겨 Gaussian KL, likelihood, posterior TV 및 threshold-band 오차를 제한했다.

**114개 named exact finite assertion**, Wolfram의 별도 기호식 확인, 저자 스크립트와 별도로 작성한 **3개 독립 finite 계산**을 수행했다. 한 차례의 별도 논증 검토에서 tree gluing의 유일성 가정을 강화했고 관련 의미론을 수정했다. 일반 정리는 본문의 증명으로, 계산 예제는 기록한 유한 검산으로 뒷받침한다. 형식 증명 assistant 검증이나 실제 프로젝트 전체의 PASS를 뜻하지 않는다.

## 1. 실제 기준 문서와 이번 확장의 위치

관찰한 활성 연구 브랜치는 `research/r69-observable-physics-bridges-20261118`, 고정한 commit은

`88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`

이며 commit 시각은 **2026-11-30 13:49:29 KST**, 제목은 `R151 C10: deliver 60-node analysis handoff and verified archive cleanup`이다. 이는 해당 브랜치에서 관찰한 기준이며 모든 원격 브랜치의 전수 비교를 뜻하지 않는다. 과거 R118-C2K와 main 검색 index는 현재 연구 상태를 대신하지 않는다.

현재 읽은 핵심 파일은 다음과 같다. Source URLs와 Git blob identity는 동봉한 `source_work/source-provenance.json`에 있다.

| 기준 파일 | 이번 연구에서 보존한 의미 |
|---|---|
| `htt/obsstat/publication_functionals.py` | signed x_C/Q_sigma, sign-clean sector F, 사전 floor를 갖는 G_F, strict >, 모든 draw의 질량과 typed missingness |
| `htt/src/common/depth_path.py` | 기존 anchored depth representation, 전체 cross covariance, fixed/fitted transport 구분 |
| `htt/obsstat/spectral_moments.py` | 직접 photon moments, exact polynomial shifts, finite Taylor spectrum |
| R151의 `R5_DERIVATION.md` | 실제 coherency 측도, M0…M6와 독립 B3/B4, source-conditional spectral bounds |
| R151의 `LOCAL_ANALYSIS_HANDOFF.md` | 현재 native output의 signed 결함 및 분석 인수인계 |
| R78 canonical science DAG | 60 nodes/129 edges 및 실제 입력·과학적 acceptance 구분 |

원래 HTT의 목적—MES와 실제 optical/kinematical quantities, signed sky morphology를 연결하는 것—을 유지한다. 단순한 scalar shape, 관측 operator를 통과한 morphology, 물리적 호환성, 특정 Bianchi family의 식별은 각각 다른 결과다. 이번 문서는 이를 혼합하여 검출 주장을 만들지 않는다.

### 1.1 필수 표기 구분

| 기호/객체 | 의미 |
|---|---|
| P | physical posterior, matched null 또는 working-source law 중 명시한 하나 |
| Γ | 그 source/관측 조건을 만족하는 공통 확률법칙들의 집합 |
| 𝕄(du) | 광선의 PSD coherency-valued log-temperature 측도; trace mass를 1로 만들지 않음 |
| x | sample×functional tensor/path carrier; 방향·부호·parity·frame·units 유지 |
| Q_sigma | 현재 P1 signed ratio x_C/U_sigma |
| Q_K | 실제 body K가 정의된 경우의 별도 Minkowski gauge |
| F | F_cert/F_sup/F_nu와 현재 sign-clean sector utilization의 구체적 namespace를 유지 |
| Π | law·event·threshold·tie rule이 지정된 exceedance functional |
| G_F | 같은 물리 system의 정당한 depth/transport 비교; 단순 tensor 차이 G_x와 구분 |

Metric signature는 (-,+,+,+). c, ħ, k_B를 유지하며 h=2πħ. u=log(T/T_ref), occupation moments, 정규화된 P1 quantities는 무차원이다. 실제 H, shear/vorticity tensor는 inverse-time 단위이며 source의 congruence와 epoch를 유지한다.

## 2. 분포 diagramm과 connection의 통계적 정식화

문맥 c마다 carrier Z_c와 law P_c 또는 law-region Γ_c를 둔다. Stochastic connection K_cd는
\[
P_d=P_cK_{cd},\qquad K_{cd}^*f(z)=\int f(z')K_{cd}(z,dz')
\]
를 만족하는 Markov kernel이다. Coupling J_cd를 알고 있으면 standard Borel 조건에서 disintegration으로 K_cd를 얻는다. 주변법칙 P_c,P_d만으로 coupling이 정해지는 것은 아니다. Bayes reverse kernel에는 prior/joint law가 추가로 필요하다.[L1,L2]

관측 쪽에서 K*는 positive **linear** unital map이며 bounded monotone limits를 보존한다. 확률값을 포함한 observable algebra에서 일하기 때문에 point-free 관점과 연결되지만, stochastic pullback은 일반적으로 곱을 보존하지 않는다. 예컨대 fair binary 사건에서 T(1_A²)=1/2인 반면 (T1_A)²=1/4이다. Locale의 열린집합 구조만으로 이 조건부 의존성과 질량을 대신할 수 없다.

```mermaid
flowchart TD
    G["공동 law region Γ"] --> P0["문맥 c0의 법칙"]
    G --> P1["문맥 c1의 법칙"]
    G --> P2["문맥 c2의 법칙"]
    P0 -->|"K01"| P1
    P1 -->|"K12"| P2
    P0 -->|"직접 K02"| P2
    G --> V["공동 tensor·path readout"]
    V --> R["Q·F·G_F 범위와 Π"]
```

도식의 사각형·삼각형이 commute하는지는 실제 요구 또는 검증 대상이다. 한 초기 law에서 평균이 같다는 사실과 모든 상태에서 kernel이 같다는 사실도 구분한다. FRG의 decreasing region은 Γ_(n+1)⊂Γ_n이라는 추가 source/관측 제약 아래의 법칙 영역으로 구현할 수 있다. 어느 대표 law를 선택하기 전에도 event·tensor·spectrum의 가능한 범위를 계산할 수 있다.

### 2.1 주변분포가 같은데 G_F가 다른 정확한 예

두 깊이에서 F의 값이 {1/4,3/4}이고 각각 uniform marginal이라고 하자. 허용 coupling을
\[
J_t=\begin{pmatrix}t&1/2-t\\1/2-t&t\end{pmatrix},
\qquad0\le t\le1/2
\]
로 두고, 현재 P1 정의의 floor를 δ=1/8로 고정한다. 그러면 G_F=F_1/F_0는 1,3,1/3을 취하며
\[
\boxed{P(G_F>1)=1/2-t,\quad E\log G_F=0,\quad
\operatorname{Var}(\log G_F)=(1-2t)(\log3)^2.}
\]
또한 Cov(F_0,F_1)=t/4−1/16이다. 이 결과는 **같은 주변분포와 같은 평균 log contrast로도 다른 tail/path statistics가 나온다**는 것을 직접 보인다. Connection의 행렬은 K_t=2J_t이고 비상수 mode 고유값 r=4t−1은 Markov 합성에서 곱해진다. r의 합성은 실제 Markov conditional-independence 모형을 채택했을 때의 결과다.

### 2.2 Tree 접합, cycle 불일치, memory 비용

Tree의 edge joint laws가 실제 separator marginals를 공유하면 root law와 edge conditionals의 곱으로 joint law를 구성할 수 있다. 유일성은 **각 변수를 이전 모든 변수에 조건화한 법칙이 부모 kernel과 같은 local Markov class** 안에서 성립한다. 이것을 물리적 독립성의 증거로 대신하지 않는다.[L2,L3]

세 binary 변수의 각 pair를 완전 anticorrelation로 두면 모든 한 변수 marginal은 같지만 joint law는 없다. 모든 binary triple에서 서로 다른 edge의 수는 최대2인데 세 pair는 기대값3을 요구하기 때문이다. 공통 law로 수정할 때
\[
\sum_e\operatorname{TV}(J'_e,J_e)\ge1,
\qquad\max_e\operatorname{TV}(J'_e,J_e)\ge1/3
\]
이고 여섯 nonconstant triples의 uniform law가 두 하한을 달성한다. 이는 유한 classical compatibility 계산이다.

실제 세 깊이의 law P와 adjacent pairs로 만든 Markov section Q에는
\[
\boxed{D(P_{012}\|Q_{012})=I_P(X_0;X_2\mid X_1)}
\]
가 성립한다. 따라서 고정된 HTT event의 확률 차이는 sqrt(I/2) 이하이다. 일반 chain에서는 버린 더 먼 과거에 대한 conditional mutual information의 합이 KL 비용이다. 이 정보는 adjacent marginals만으로 추정할 수 없고 실제 joint evidence가 필요하다.

예를 들어 X0,X1은 independent fair bits이지만 X2=X0이면 adjacent pairs는 independent이다. 원래 endpoint G_F는 항상1인데 independent Markov section은 P(G_F>1)=1/4를 준다. 이때 잃는 정보는 정확히 log2이다. 깊이 하나만 유지하는 상태와 history carrier를 유지하는 상태가 구별되는 이유다.

## 3. 5변수 분석을 위한 공통 law-region 방법

### 3.1 Partial mass를 보존한 simultaneous completion

부분 자료 cell마다 유지할 질량 w_i와 허용된 전체 tensor/depth witness들을 둔다. Conditional completion kernel이 배정하는 질량 p_iα≥0에 대해
\[
\Lambda=\{p\ge0:Ap=b\}
\]
를 만든다. A에는 원래 cell 질량, 실제 calibration, 같은 nuisance와 source의 제약을 포함한다. 각 후보에서 사건값을 평가한 행렬 H를 사용하면 가능한 사건확률 벡터는 p_known+HΛ다. 임의 방향 c의 sharp support는
\[
\max_{p\ge0,Ap=b}(H^Tc)^Tp
=\min_{A^Ty\ge H^Tc}b^Ty
\]
라는 finite primal/dual certificate로 계산된다.[L7]

질량분할을 허용하는 law completion에 관한 정리다. 저장 draw 하나에 하나의 불가분 deterministic completion만 허용하면 별도의 이산 제약이 필요하며, LP는 일반적으로 그 relaxation이다. 전역 nuisance를 모든 draw가 공유해야 하면 전체 assignment를 한 후보로 만들거나 그 공통성을 정확히 표현한다.

부분 F 예제에서는 개별 tail의 상한이 각각3/4여도 두 사건이 상호배타적이면 합은3/4다. 추가로 공급된 한 moment constraint는 두 tail과 G_F-tail을 모두 정확히3/8로 정한다. 이것이 기존 코드의 점별 unknown-mass bound를 공동 view의 가능한 영역으로 확장하는 방식이다.

### 3.2 Sampling law가 있을 때의 simultaneous confidence

유한 latent Ω, m개의 문맥, 알려진 normalized measurement kernel K_e, outcome 크기 k_e를 고정한다. 각 문맥 내부에서 n_e개 iid 표본으로 empirical law qhat_e를 얻는다고 가정한다. 문맥 사이의 표본은 의존하거나 겹쳐도 된다. 정의
\[
\eta_e=\min\left\{1,\sqrt{\frac{\log(2^{k_e}m/\alpha)}{2n_e}}\right\},
\]
\[
\Gamma_\alpha(D)=\{p\in\mathfrak G:
\operatorname{TV}(K_e^Tp,\widehat q_e)\le\eta_e\ \forall e\}
\]
에서 실제 공통 law p*가 지정한 admissible set 𝔊에 있으면
\[
\Pr\{p_*\in\Gamma_\alpha(D)\}\ge1-\alpha.
\]
bounded-variable exponential inequality와 두 union bounds를 직접 증명했다.[L8] Γ가 비어 있을 때만 common-law hypothesis를 기각하면 type-I error가 α 이하이다. 같은 Γ에서 Q/F threshold, tensor contraction, G_F path 사건의 infimum/supremum을 계산하면 같은 coverage event에서 **동시에** 참값을 포함한다.

이 정리는 지금의2048 working source-summary draws를 iid physical posterior라고 가정하지 않는다. Weighted draws, MCMC, fitted masks/anchors와 selection에는 맞는 sampling statement 또는 별도 uncertainty contract를 공급해야 한다. Current physical unknown/domain mass가1인 곳에서는 그 상태를 유지한다.

### 3.3 대표 law, entropy와 선택 문제

참조 law r>0와 닫힌 convex Γ가 정해져 있으면 argmin_(p∈Γ)D(p||r)는 유일하다. 이는 **지정한 참조와 completion 규칙의 유일성**이다. 같은 Γ의 전체 observable 범위도 함께 보존한다. Nested affine constraints에서는 KL Pythagorean identity가 순차 projection과 원래 참조에서의 일괄 projection을 일치시킨다. 일반 inequality/nonnested update로 이 등식을 확대하지 않는다.

표시할 event를 나중에 고르더라도 전체 Γ에서의 simultaneous inclusion은 유지된다. 선택된 statistic의 null p-value를 원하면 selection 절차까지 null law에 포함해야 한다. 또한 weak convergence만으로 strict Π의 연속성을 보장하지 않는다: δ_(1/n)⇒δ_0이지만 P(X>0)는1에서0으로 뛴다. 해당 boundary mass 또는 threshold-band를 함께 관리한다.

## 4. 관측으로 식별되는 물리적 tensor와 anchor

고정한 local model
\[
y=Az+B\eta+\epsilon,\quad E\epsilon=0,\quad\operatorname{Cov}\epsilon=C>0
\]
에서 실제 nuisance가 감추는 방향은
\[
N=\{v:Av\in\operatorname{im}B\}.
\]
선형 물리 target Lz가 식별될 필요충분조건은 N⊂kerL이다. C는 정확한 kernel을 바꾸지 않고 precision을 바꾼다. 단위를 바꾸면 A,L 및 physical body K도 함께 변환해야 한다.

R=C^−1−C^−1B(B^TC^−1B)^+B^TC^−1, I=A^TRA로 쓰면
\[
\widehat{Lz}=LI^+A^TRy,\qquad\operatorname{Cov}(\widehat{Lz})=LI^+L^T.
\]
Gaussianity는 이 BLUE와 식별성에 필요하지 않으며 χ² calibration에는 필요하다.

실제로 공급된 compact convex physical set K와 whitened residual budget ρ에서 S=K∩{z:||Mz−b||≤ρ}라 두면
\[
h_S(\ell)=\inf_v\{h_K(\ell-M^Tv)+v^Tb+\rho\|v\|\}
\]
이고 target interval은 [−h_S(−ℓ),h_S(ℓ)]이다. Boundary fiber에서는 value equality가 성립해도 finite dual minimizer는 없을 수 있다. Nonconvex physics를 convex outer set으로 감싸면 얻는 것은 outer bound다.

현재 P1의
\[
Q_\sigma=\frac{x_C}{U_\sigma},\quad
x_C=\frac{\sigma:\sigma-\omega:\omega}{6H^2}
+\Omega_{\rm tilt}+\Delta\Omega_k,\quad U_\sigma=\tfrac32B_\sigma^2
\]
는 signed ratio다. Shear anchor는 total x_C의 ceiling이 아니고 음수 Q도 정의상 가능하다. 실제 positive anchor와 같은 physical fiber에서 ratio 범위를 계산한다. ω=0에서 vorticity 방향의 1차 미분이0이어도 hidden δω는 정확히
\[
\Delta Q_\sigma=-\frac{\delta\omega:\delta\omega}{6H^2U_\sigma}
\]
를 만든다. Tangent rank가 finite physical identification을 보장하지 않는 사례다.

다중 probe에서 공통 nuisance의 identity도 중요하다. y1=z+η+ε1, y2=η+ε2는 각자 z를 식별하지 못하지만 함께는 zhat=y1−y2이고 variance=C11+C22−2C12이다. Exact 예제 C=[[4,1],[1,1]]에서는3이며 cross block을 버리면5다. 한 η를 서로 다른 두 nuisance로 바꾸면 식별성 자체가 사라진다.

Local affine velocity model의 exact rational design은 radial measurements가 H+STF shear의6방향을 식별하면서 rotation3방향에는 rank0임을 보인다. Calibrated transverse components를 추가하면 rank9이지만 동일한 response의 자유 frame-spin nuisance를 넣으면 다시 rank6이다. 이는 필요한 관측·reference-frame 조건을 보여주는 수학적 예제이며 cosmic vorticity 관측 결과가 아니다.

## 5. R151의 양의 matrix-moment 실현과 connection

한 광선의 PSD coherency 측도를 𝕄(du)라 하고
\[
M_k=\int u^k\mathsf M(du),\quad B_3=\int e^{3u}\mathsf M(du),\quad
B_4=\int e^{4u}\mathsf M(du)
\]
로 둔다. 실수2×2 screen에서 Stokes Q/U는 signed components이며 양성은 coherency matrix의 성질이다. ξ=hν/(k_BT_ref)에서 exact occupation spectrum은 ∫n_P(ξe^−u)𝕄(du)다. 기존 moment 및 polarization 맥락은 Pitrou–Stebbins와 R151에서 재사용했다.[L6]

### 5.1 선언한 구간에서의 완전한 유한 판정

유한 a<b에 대해
\[
H_3=(M_{i+j})_{i,j=0}^3,\qquad J_3=(M_{i+j+1})_{i,j=0}^3
\]
를 정의한다. 알려진 M0…M6를 실현하는 양의 matrix measure on[a,b]가 존재할 필요충분조건은
\[
\boxed{\exists M_7=M_7^*: aH_3\preceq J_3\preceq bH_3.}
\]
H3=S*S, J3=S*TS로 factor하고 TV_j=V_(j+1)를 증명하면 T의 spectral measure로 atomic witness를 구성할 수 있다. Singular H3도 포함한다. Polynomial carrier의 서로 다른 atom 위치 수는 rankH3 이하이다. 이는 알려진 matrix Hausdorff criterion의 정확한 번역과 프로젝트용 구성적 증명이다.[L5]

두 interval-localizer의 마지막 block을 분리하면 PSD와 range 조건 아래
\[
M_7\in[L,U],\quad
L=aM_6+B_-^*A_-^+B_-,\quad U=bM_6-B_+^*A_+^+B_+.
\]
Uniform[0,1]의 M_k=1/(k+1), k≤6에는 정확히
\[
M_7\in[153/1225,613/4900],\quad U-L=1/4900.
\]
반면 M0=1, M1=⋯=M5=0, M6=1은 H3≥0여도 실현 불가능하다. M2=0이 모든 질량을 u=0에 놓도록 강제하기 때문이다. 이번 정리는 기존 필요한 Gram tests에 **구간·extension·kernel compatibility**를 추가한다.

### 5.2 Completion 집합도 frame을 따라 수송된다

u'=αu+δ와 screen map A에 대한 binomial matrix B_d를 쓰면 𝒲=B_d⊗A이고
\[
H_d'=\mathcal W H_d\mathcal W^*,\qquad
J_d'=\mathcal W(\alpha J_d+\delta H_d)\mathcal W^*.
\]
구간 endpoints와 양의 localizers가 같은 connection으로 옮겨진다. 실제 R151의 shift/recentering은 α=1이다. Invertible screen map에는 양방향 equivalence, singular map에는 순방향 implication을 얻는다. Singular PSD boundary에서는 작은 norm error만으로 positivity가 보존되지 않으므로 kernel·range 조건을 유지한다.

### 5.3 B3/B4를 포함한 하나의 witness와 남는 ambiguity

Polynomial moments의 작은 atomic witness가 주어진 B3/B4까지 맞춘다는 보장은 없다. 전체 carrier에는 **같은 atoms/weights**에서 아홉 함수 1,u,…,u6,e3u,e4u를 모두 맞춰야 한다. 그 공동 completion이 존재하면 real2×2 screen에서는27개 이하 rank-one atoms의 대표가 존재한다. 이는 existence theorem이며 미구현 optimizer를 실행했다는 뜻이 아니다.

정확한 ambiguity는
\[
c(z)=(z-1)^7(z-8)(z-16)=\sum_{j=0}^9c_jz^j
\]
의 양·음 계수로 구성했다. 각각의 질량9792로 나누어 u_j=jlog2에 양의 두 측도를 놓으면 M0…M6,B3,B4가 모두 같다. 같은 positive polarized matrix R을 곱해도 이 등식이 유지되지만
\[
\Delta H(1)=\frac7{816}R,\qquad
\lim_{\xi\downarrow0}\xi[N_+(\xi)-N_-(\xi)]=\frac7{816}R\ne0.
\]
따라서 전체 finite carrier의 positive completion 존재와 exact spectrum의 유일성은 다른 문제다. 실제 spectrum의 관측 범위는 공동 completion 집합 위의 linear functional extrema 또는 matrix majorant/minorant certificates로 제한한다. Signed native moments를 clip하거나 다른 temperature-grid law로 바꾸지 않는다.

## 6. 관측과 likelihood로 보내는 정량적 계약

실제 bandpass/beam/mask/estimator K와 source-matched covariance C가 있을 때 admissible spectral error set 𝓔에서
\[
\epsilon=\sup_{\delta s\in\mathcal E}\|C^{-1/2}K\delta s\|
\]
를 정의한다. 이것이 특정 microscopic coefficient의 절대 크기 대신 관측 공간에서 평가하는 오차다. K,C 또는 underlying law가 미정이면 이 수를 관측적으로 인증했다고 하지 않는다.

Gaussian observation law를 별도로 선언하고 E=C^−1/2 Ctilde C^−1/2−I의 norm≤ρ<1, mean error≤ε이면
\[
D(P\|\widetilde P)\le
\frac{m\rho^2}{4(1-\rho)^2}+\frac{\epsilon^2}{2(1-\rho)}.
\]
고정한 공동 readout은 data-processing으로 이 KL을 늘리지 않는다. C가 같으면 D=||C^−1/2Δμ||²/2이고 fixed-event probability error는 ε/2 이하이다.

같은 자료에서 ||C^−1/2(d−μ)||≤R이면
\[
|\Delta\ell|\le-\frac m2\log(1-\rho)
+\frac{\rho R^2+2R\epsilon+\epsilon^2}{2(1-\rho)}.
\]
같은 proper prior와 support에서 Δℓ∈[a,b]가 uniform하게 성립하면 posterior TV는 tanh((b−a)/4) 이하이다. Null-law 비교와 posterior 비교는 별개의 출력이다.

View 자체도 바뀌면 event boundary term을 더한다. P와 Ptilde의 TV≤η, |φ−φtilde|≤τ이면
\[
|P(\phi>t)-\widetilde P(\widetilde\phi>t)|
\le\eta+\widetilde P(|\widetilde\phi-t|\le\tau).
\]
Fixed-floor logG_F의 변화는 (|ΔF_cmp|+|ΔF_ref|)/δ 이하이다. Unbounded x moments에는 별도의 integrability/tail 조건이 필요하다.

## 7. 실제 htt_base에 전달할 순서

이번 단계에서 생성한 것은 코드 변경 전의 이론·인터페이스·수학적 fixture다. 기존 파일을 수정하거나 canonical science DAG를 승격하지 않았다. 구체적인 인수인계는 `HTT_BASE_LOCAL_HANDOFF_20261130.md`에 있다.

| 적용 묶음 | 현재 소비 지점 | 실제 다음 작업 |
|---|---|---|
| Law diagram / 공동 completion | publication_functionals.py, depth_path.py | typed joint laws·couplings·missing-domain을 입력으로 받아 공동 feasible region과 readout을 반환 |
| Physical identifiability | tensor_functionals.py, posterior_pushforward.py | 실제 response/nuisance/covariance를 supplied contract로 받아 identifiable target·fiber bounds 산출 |
| Moment realization | spectral_moments.py | support-authorized polynomial certificate, same B3/B4 witness와 observable envelope를 별도 결과로 반환 |
| Statistical calibration | 위 common-law consumer | 실제 sampling/null law가 명시된 모드에서 confidence/compatibility 계산 |

새 모듈 이름은 제안이며 존재하는 파일로 표기하지 않는다. `tensor_departure_statistics.py`와 `conditional_exceedance.py`는 이번 고정 commit에서404였으므로 현행 삽입 지점으로 사용하지 않았다.

가장 먼저 필요한 입력은 scientific target, 같은 source/frame의 joint response와 covariance, 해당 Q/F의 실제 anchor/domain, 필요한 depth coupling이다. Radiative branch에는 support가 인증된 경우의 interval과 전체 carrier의 common witness가 추가된다. 정당한 probability law가 없을 때에도 deterministic compatible region과 observable bound는 사용할 수 있다.

## 8. R1–R10 실행 기록과 판정

| 단계 | 이번에 실제 수행한 일 | 결과 |
|---|---|---|
| R1 | htt_base 한 번의 THEORY loop와 원래 physical inference 목적 고정 | WORK_SCOPE; 진행 중 분포 diagramm 요청도 같은 루프에 통합 |
| R2 | FRG–DAD와 current R151, 실제 코드·AGENTS·원전 읽기 | 정확한 commit/blob/source mapping |
| R3 | signed ratio/gauge, law/coherency, Π law-functional, sampling/working law 구분 | 정의·전제·상태표 |
| R4 | quotient, common completion, moment realization, stochastic law diagram의 후보 구성 | 실제 사상·kernel·LMI·LP |
| R5 | 정리의 증명, exact ambiguity, confidence/connection 방법 유도 | 상세 증명 부록 |
| R6 | 별도 한 차례 논증 검토, singular/경계/상수 독립 확인 | 발견한4개 사항 수정; 미해결 material finding 없음 |
| R7 | 유리수·기호 검산과 Wolfram 별도 표현 확인 |114 exact assertions +3 reviewer calculations |
| R8 | known results/직접 유도/유한 evidence/실제 입력 의존성 판정 | 기본 정리의 문헌적 선행과 프로젝트 합성 구분 |
| R9 | 현존 파일에 연결되는 interfaces, acceptance fixtures, local-agent 문서 | 구체적인 htt_base handoff |
| R10 | 결과·코드·실패 기록·review·source identity를 패키지화 | 단일 루프 종료; 자동 다음 루프 없음 |

초기 checker 두 건의 구현 문제도 보존했다. Moment checker는 같은 다항식의 structural expression equality를 비교했고, statistical checker는 SymPy BooleanTrue를 Python int로 직접 바꾸다 실패했다. 각각 polynomial normalization과 bool 변환으로 고쳤다. Wolfram 첫 식의 degree-zero monomial에서 발생한0^0 경고는 constant monomial1을 명시하여 수정했다. 이것들은 수학적 반례나 관측 결함으로 분류하지 않는다. 반면 Gram-only nonrealizability와 cyclic law incompatibility는 실제로 구성한 수학적 반례다.

검토에서 tree uniqueness의 약한 sibling-independence 표현을 정확한 local Markov 조건으로 수정했다. Partial-cell kernel/indivisible atom 구분, positive operator의 linearity, 문서 경로도 명료화했다. 최종 검토는 이 조건부 논증에 대해 `proved as written`으로 기록되었으며 reviewed file hashes를 보존했다. 사람이 수행한 외부 심사나 기계형식증명이라고 부르지 않는다.

## 9. 무엇을 새 결과로 주장하는가

Markov kernels, disintegration, tree factorizations, moment Hausdorff criterion, BLUE, LP duality, entropy projection 및 bounded-variable concentration은 선행 이론이 있다. 이 보고서는 그것들을 새 일반 정리로 재명명하지 않는다. 이번 산출물은 **현재 HTT의 실제 signed carrier·partial source law·depth functional·R151 moment system에 맞는 조건부 정리, 동일 witness를 유지하는 조합, 정확한 판별 예제와 실행 가능한 전달 계약**이다.

현재 과학적 application의 unresolved 부분은 실제 source law, optical-to-kinematical map, 공통 covariance, anchor 및 positive native-law 자격이다. 이 입력이 없는 경우에도 위의 이론·finite exact evidence는 완결된다. 새 물리 posterior, 실제 confidence 수준, Bianchi-family detection과 production implementation은 이번 결과에 포함되지 않는다.

## 10. 상세 증명과 재현

이 파일 뒤의 부록에 통계방법론, law-diagram 정리, physical quotient, moment realization, likelihood 전달의 전체 원문을 포함했다. 압축 패킷에는 이 문서들과 exact scripts, 실제 JSON outputs, source provenance, 검토 결과, checksum manifest가 각각 있다.

`README_REPRODUCE.md`는 fresh output directory에 복사하여 실행하는 명령을 제공한다. `reproduce_exact.py`는 기존 evidence를 덮어쓰지 않고 같은 finite assertions를 재현하도록 구성했다. 원본 입력은 관측 데이터가 아니라 명시적인 rational/symbolic fixtures다.


---

# 부록 A. 확률분포 diagramm과 5변수 통계방법론

원본 파일: `STATISTICAL_METHODS.md`. 아래는 해당 완결 문서의 내용이다.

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

# 부록 B. 확률 connection의 접합·memory·cycle·path 정리

원본 파일: `math_law_diagrams/probability_diagram_connections.md`. 아래는 해당 완결 문서의 내용이다.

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

# 부록 C. 물리적 관측 quotient와 compatible-fiber 정리

원본 파일: `math_identifiability/identifiability_theory.md`. 아래는 해당 완결 문서의 내용이다.

# HTT physical-observable quotient and anchor-constrained fibers

Date: 2026-11-30. Author task: `/root/htt_identifiability`.
Selected work: R4–R7 construction within the parent's single htt_base-only THEORY loop.
Status: direct finite-dimensional derivations, with exact representative checks; project implementation and empirical inference not executed.

## 1. Contract and connection to the original HTT purpose

The physical target is an optical/kinematical state inferred through tensor-valued observables. The state is not identified with its five HTT views. A declared observation map and a declared physical anchor determine which state functions can be read from observations and which remain set-valued. This makes the FRG/DAD fiber language operational for HTT without changing the meanings of `x,Q,Pi,F,G_F`.

Three complementary constructions are used: (A) quotient by an actual observation/nuisance kernel; (B) physical-anchor restriction of the remaining fiber; (C) joint probes with a common nuisance model. A local radial/transverse tensor model discriminates them. This is an application and synthesis of standard linear estimation and convex duality, not a claim of a new general theorem in those subjects. D6's common-law/Fisher-loss results are reused as context but are not re-proved as the new contribution.

The parent supplies the current repository source map. This note makes no claim that an arbitrary Euclidean ball is the actual HTT/MES body, or that a local velocity-gradient model is already a calibrated cosmological forward model.

## 2. Units, hypotheses and the nuisance quotient

Let `z` belong to a finite-dimensional real physical state space `V`, `eta` to a nuisance space, and `y` to an observation space. At a declared state, frame, redshift and linearization point, consider

\[
y=A z+B\eta+\epsilon,\qquad E\epsilon=0,\qquad \operatorname{Cov}(\epsilon)=C>0. \tag{I1}
\]

Units are carried by the columns of `A` and `B` and by entries of `C`. Matrix norms on state coordinates require a declared unit conversion or physical metric; changing units must transform the anchor too. The following algebra can be performed after a fixed invertible unit conversion. Gaussianity is unnecessary for identifiability and the BLUE statement. It is required for the exact chi-square calibration given later. Nuisance parameters are unrestricted in this linear theorem; constrained nuisance sets require the corresponding joint feasible set instead of orthogonal elimination.

Put

\[
W=C^{-1/2},\quad P=I-WB(WB)^+,\quad M=PWA,\quad b=PWy. \tag{I2}
\]

`P` is the orthogonal projection onto the complement of `im(WB)`. One can equivalently choose an orthonormal column matrix `U` spanning `im(P)` and work with `U^T W A`, `U^T W y`; its noise covariance is the identity. Formulas below involving Euclidean balls are understood in this reduced observation space, or equivalently in `im(P)`.

Define

\[
N=\ker M=\{v\in V:Av\in\operatorname{im}B\}. \tag{I3}
\]

The equality follows because `PWA v=0` exactly when `WA v` belongs to `im(WB)`, and `W` is invertible. Thus `N` does not depend on the positive-definite noise covariance. The covariance determines metric precision, while the exact equality relation of noiseless means is determined by `A` and `B`.

The quotient `V/N` is the physically typed version of observation descent in this model. A linear target `Lz` descends to this quotient if and only if

\[
\boxed{N\subseteq\ker L.} \tag{I4}
\]

Proof: equality of nuisance-equivalence classes permits replacing `z` by `z+n` for every `n in N`. Constancy of the target is exactly `Ln=0`. Conversely this condition defines `bar L([z])=Lz` unambiguously. For a restricted physical set `K`, the exact weaker criterion is

\[
(K-K)\cap N\subseteq\ker L. \tag{I5}
\]

Indeed, any vector in that intersection is the difference of two `K` states in one observational fiber. In particular, structural physical constraints can identify a target even if unrestricted linear identifiability fails.

### 2.1 Computational form avoiding square roots

Set

\[
R=C^{-1}-C^{-1}B(B^TC^{-1}B)^+B^TC^{-1},\quad I=A^TRA. \tag{I6}
\]

Then `R=W P W`, `R C R=R`, `R B=0`, `I=M^T M` and `ker I=N`. These identities allow a rank-aware implementation using the actual joint covariance, without forming a covariance inverse square root. `I` here is an information/precision matrix, not a new definition of any HTT view.

If (I4) holds, the best linear unbiased estimator is

\[
\widehat{Lz}=L I^+A^TRy=L M^+b,
\qquad
\operatorname{Cov}(\widehat{Lz})=L I^+L^T. \tag{I7}
\]

Proof of unbiasedness: `R B=0` and `L I^+ I=L`, since the rows of `L` lie in `im I`. For the covariance use `R C R=R` and `I^+ I I^+=I^+`. In reduced whitened coordinates every unbiased linear estimator has coefficient `D` with `DM=L`. Write `D=L M^++H`, where `HM=0`. The cross terms in `DD^T` vanish because the columns of `(M^+)^T` lie in `im M`, while `H` annihilates that image. Hence

\[
DD^T=L I^+L^T+HH^T\succeq L I^+L^T.
\]

This proves the variance ordering directly. Unbiased linear estimators in the unreduced model must annihilate `B`, hence are represented on `im P`; the reduction loses no admissible linear estimator.

The representative `I^+A^TRy` is coordinate-metric dependent when `N` is nonzero. Every identifiable target in (I7) is independent of that representative. Under `z'=Tz`, transform `A'=AT^{-1}`, `L'=LT^{-1}`, `K'=TK`, and `N'=TN`; target estimates, target covariance and anchor compatibility remain unchanged. Reusing an untransformed Euclidean norm after changing units would violate this statement.

## 3. Sharp deterministic target regions

Let `K` be a supplied compact convex physical set and let `rho>=0` be a declared whitened residual budget. If the actual physical set is nonconvex, a declared compact convex outer approximation gives valid outer bounds; its support values are not asserted to be sharp for the original nonconvex set. Define

\[
S_\rho(b)=\{z\in K:\|Mz-b\|\le\rho\}. \tag{I8}
\]

This is a deterministic compatibility set. Its existence does not specify a posterior, occupancy measure, null law or independent likelihood for an HTT view.

Write `h_K(l)=sup_{z in K} l^T z`. If `S_rho(b)` is nonempty, its sharp support is

\[
\boxed{h_{S_\rho(b)}(l)=
\inf_v\{h_K(l-M^Tv)+v^Tb+\rho\|v\|\}.} \tag{I9}
\]

Thus the exact compatible interval for `l^T z` is

\[
[-h_{S_\rho(b)}(-l),\;h_{S_\rho(b)}(l)]. \tag{I10}
\]

**Proof of weak duality.** For a feasible `z`,
`l^Tz=(l-M^Tv)^Tz+v^T(Mz-b)+v^Tb`, bounded above by the braces in (I9). The sign of the last term is therefore positive.

**Proof of equality.** Consider the compact convex image

\[
\mathcal D=\{(Mz+e,l^Tz):z\in K,\|e\|\le\rho\}.
\]

The function `phi(b)=max{t:(b,t) in D}`, extended by minus infinity outside the projection of `D`, is proper upper-semicontinuous and concave. Its hypograph is closed: convergence of feasible `(z,e)` is controlled by compactness, and limits preserve the upper bound. A separating supporting hyperplane, equivalently the finite-dimensional closed concave biconjugate representation, gives
`phi(b)=inf_v [v^Tb+sup_{z,e}(l^Tz-v^T(Mz+e))]`, which is (I9). An infimum is asserted; a finite minimizing `v` need not exist at a boundary fiber. A sufficient condition for dual attainment is
`b in ri(MK+rho B)`. For `rho>0`, the familiar condition `exists z0 in ri K: ||Mz0-b||<rho` suffices. For `rho=0`, `b in ri(MK)` suffices. This separates equality of values from attainment, and covers exact noiseless fibers.

### 3.1 Explicit unconstrained ellipsoid

For `K=V`, put `hat z=M^+b`, `r0=(I-MM^+)b`, and `Rho=sqrt(rho^2-||r0||^2)` when the radicand is nonnegative. Orthogonality gives

\[
\|Mz-b\|^2=\|M(z-\hat z)\|^2+\|r_0\|^2. \tag{I11}
\]

For a descended target `l`, the sharp endpoints are

\[
l^T\hat z\ \pm\ Rho\sqrt{l^TI^+l}. \tag{I12}
\]

Use Cauchy–Schwarz on `l^T M^+ [M(z-hat z)]`; equality is attained in the direction `M I^+l`, with normalization. If `l` does not annihilate `N`, the interval is unbounded in both directions. A supplied compact `K` restores finite bounds through (I9), with whatever additional physical assumptions define that body.

For Gaussian errors and a correct fixed linear model, the profile likelihood increment is `||M(z-hat z)||^2`; at the true state it is chi-square with `rank M` degrees of freedom. A quantile of this distribution gives a confidence region on `V/N`. The full residual `||Mz-b||^2` instead uses `rank P` degrees of freedom. These are different calibrations. Physical restriction to a predeclared true-containing `K` preserves coverage; a data-chosen body or target requires a separate selection calculation.

## 4. Minimum compatible anchor gauge

Suppose now that `K` is a compact convex body with zero in its interior. Its Minkowski gauge is

\[
p_K(z)=\inf\{t\ge0:z\in tK\}.
\]

The actually supplied anchor may justify a specifically body-typed `Q_K=p_K`; the result is conditional on that physical identification. The current R151 source, fetched by the parent's source mapper, instead contains the signed scalar `Q_sigma=x_C/U_sigma`. That scalar is not replaced by `Q_K`. Let `pi:V->V/N`. Then

\[
\boxed{p_{\pi K}(\pi z)=\min_{n\in N}p_K(z+n).} \tag{I13}
\]

Proof: `pi z in t pi K` exactly means there is `k in K` with `z-tk in N`. Taking the infimum over `t` gives the formula. Coercivity of the gauge in finite dimension, `p_K(z)>=||z||/R_K` for a bounding radius `R_K`, guarantees attainment in the closed fiber. The quotient gauge measures the smallest anchor cost consistent with the observation, not the unknown state's actual anchor cost.

For exact `b in im M`,

\[
q_{\min}(b)=\min_{Mz=b}p_K(z)=p_{MK}(b)
=\sup_{v:h_K(M^Tv)\le1}v^Tb. \tag{I14}
\]

The last equality is the polar representation of a closed convex gauge on `im M`. Observation compatibility with `K` is exactly `q_min(b)<=1`. If `N!=0`, the original gauge does not descend on all `V`: `0` and any nonzero `n in N` have identical observation classes but gauges zero and positive. This is a scoped linear-fiber fact. It does not preclude identifying particular targets, restricting the physical model, adding probes, or using approximate inference.

A residual-budget version is

\[
q_{\min,\rho}(b)=\inf_{\|Mz-b\|\le\rho}p_K(z)
=\sup_{v:h_K(M^Tv)\le1}\bigl(v^Tb-\rho\|v\|\bigr), \tag{I15}
\]

when the feasible set is nonempty and the same closed convex finite-dimensional duality applies; dual attainment is not asserted at all boundary cases. One direct justification is that the sublevel sets are `t MK+rho B`, which are compact, and their closed convex epigraph has support dual (I15). The supremum includes `v=0`, so the value is nonnegative.

Example with a **declared illustrative unit disk**, `M=(1,0)`, `b=3/5`: the exact fiber is `z=(3/5,t)` and compatibility with the disk gives `|t|<=4/5`. The minimum gauge is `3/5`, the maximal compatible gauge is `1`, and `t=+4/5` and `t=-4/5` have the same observation and the same gauge. The observation does not identify the hidden sign. This disk is not asserted to be the project's MES body. For `rho=1/5`, the sharp upper hidden-coordinate endpoint becomes `sqrt(21)/5`; (I9) reaches it at `v=-2/sqrt(21)`. The minimum compatible gauge becomes `2/5`.

### 4.1 The current signed shear-anchored scalar has a different contract

The parent's read-only current-source mapping identifies the P1 quantities

\[
x_C=\frac{\sigma_{ab}\sigma^{ab}-\omega_{ab}\omega^{ab}}{6H^2}
       +\Omega_{\rm tilt}+\Delta\Omega_k,
\qquad U_\sigma=\frac32 B_\sigma^2>0,
\qquad Q_\sigma=\frac{x_C}{U_\sigma}. \tag{I16a}
\]

The source is `htt/obsstat/publication_functionals.py` at commit `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`, Git blob `ba20b4d9707de94011fc9e3f8e3d18f93905e5d7`, as fetched and preserved in the parent's `source_work` packet. This equation is a source-dependent input to the following derivation. The spatial contractions use the declared congruence and positive spatial metric. `H` and the kinematical tensors have units inverse time; the other quantities and the normalized anchor `B_sigma` are dimensionless. A shear anchor is not asserted to bound the total `x_C`, which also contains vorticity, tilt and curvature sectors. In particular `Q_sigma` may be negative or exceed one without contradicting the definition.

Given the same physical compatibility set `S`, the correct object is the image

\[
Q_\sigma(S)=\{x_C(z)/U_\sigma(z):z\in S\}. \tag{I16b}
\]

If the anchor is fixed and the exact extrema of `x_C` on `S` are `a,b`, then its sharp extreme interval is `[a/U_sigma,b/U_sigma]`. When `x_C` is an affine functional of a justified lifted physical state, (I9) supplies these extrema. The quadratic expression in (I16a) must not be silently treated as linear in the original kinematical tensors.

For varying `U_sigma`, suppose `S` is compact, `x_C,U_sigma` are continuous and `U_sigma>=u0>0` throughout. Then

\[
q_{\max}=\inf\{q:\sup_{z\in S}[x_C(z)-qU_\sigma(z)]\le0\},
\quad
q_{\min}=\sup\{q:\inf_{z\in S}[x_C(z)-qU_\sigma(z)]\ge0\}. \tag{I16c}
\]

This follows by multiplying the pointwise ratio inequality by the positive denominator. It preserves the common physical dependence of numerator and anchor. If only the rectangular outer bounds `x_C in [a,b]`, `U_sigma in [u,v]`, `0<u<=v` are supplied, a safe outer interval uses the minimum and maximum of the four ratios `a/u,a/v,b/u,b/v`. It is sharp only if the relevant corners are jointly attainable. For example an everywhere negative numerator has its greatest ratio at the larger denominator, so unsigned ratio formulas are unsafe here.

For a local tangent at `H!=0` and `B_sigma!=0`, put `S_sigma=sigma:sigma`, `S_omega=omega:omega`. Direct differentiation gives

\[
\delta x_C=\frac{\sigma:\delta\sigma-\omega:\delta\omega}{3H^2}
-\frac{S_\sigma-S_\omega}{3H^3}\delta H
+\delta\Omega_{\rm tilt}+\delta(\Delta\Omega_k),
\]
\[
\delta U_\sigma=3B_\sigma\delta B_\sigma,
\qquad \delta Q_\sigma=\frac{\delta x_C}{U_\sigma}
-\frac{x_C\delta U_\sigma}{U_\sigma^2}. \tag{I16d}
\]

The linear identifiability test (I4) applies to this explicitly declared differential. It does not establish finite-neighborhood identifiability. For example, at `omega=0`, the vorticity term in the differential vanishes, but changing only the hidden vorticity tensor gives the exact shift

\[
\Delta Q_\sigma=-\frac{\delta\omega:\delta\omega}{6H^2U_\sigma}. \tag{I16e}
\]

Radial shear identification therefore cannot by itself supply a full physical `Q_sigma`, even when its first-order vorticity derivative happens to vanish. Physical constraints or additional calibrated probes can still bound that sector. Equation (I16e) diagnoses the specific nonlinear information loss and supplies its size; it is not a blanket impossibility result.

## 5. Multiple probes: the common nuisance matters

For probes `j=1,...,J`, stack `A_j`, `B_j` and `y_j` and retain the full positive-definite block covariance. If every probe has an independently free nuisance `eta_j`,

\[
N_{\rm independent}=\bigcap_j\{v:A_jv\in\operatorname{im}B_j\}. \tag{I16}
\]

If the nuisance is one common `eta`,

\[
N_{\rm shared}={v:\exists e,\ A_jv+B_je=0\ \text{for all }j\}
\subseteq N_{\rm independent}. \tag{I17}
\]

These equalities follow by writing the stacked linear system. The inclusion can be strict. Take

\[
y_1=z+\eta+\epsilon_1,\qquad y_2=\eta+\epsilon_2.
\]

Neither individual probe identifies `z`; jointly `z=y_1-y_2` in the noiseless model. With covariance `C`,

\[
\operatorname{Var}(\hat z)=C_{11}+C_{22}-2C_{12}. \tag{I18}
\]

For `C=[[4,1],[1,1]]`, the exact variance is `3`; setting the off-diagonal entry to zero would report `5`. Replacing the one shared nuisance by two unrelated free offsets removes identifiability entirely. Thus cross-probe dependence and shared nuisance identity have separate, testable roles: covariance governs precision; physical nuisance sharing can change the quotient itself. Neither can be inferred from matching field names.

## 6. A discriminating tensor example

At one local patch and a specified reference frame, write an affine velocity field

\[
v(\mathbf r)=H\mathbf r+S\mathbf r+\boldsymbol\Omega\times\mathbf r,
\quad S=S^T,\quad\operatorname{tr}S=0. \tag{I19}
\]

Here `H`, every component of `S`, and every component of `Omega` have units time inverse. This is a declared local model, not a general redshift-distance relation. The vector `Omega` is defined by the cross product in (I19); its local velocity curl is `2 Omega`. This convention avoids silently identifying it with an unspecified relativistic vorticity convention. The metric signature of any parent relativistic embedding remains `(-,+,+,+)`; no natural-units convention is introduced.

For a unit direction `n` at known local radius `r`,

\[
v_r/r=H+n^TSn,\qquad
v_\perp/r=(I-nn^T)Sn+\boldsymbol\Omega\times n. \tag{I20}
\]

The first relation follows because `n^T(Omega cross n)=0`. Use the STF coordinates

\[
S=\begin{pmatrix}s_1&s_3&s_4\\s_3&s_2&s_5\\s_4&s_5&-s_1-s_2\end{pmatrix}.
\]

Six radial observations at

\[
e_1,e_2,e_3,(3/5,4/5,0),(3/5,0,4/5),(0,3/5,4/5)
\]

have design rank six for `(H,s1,...,s5)` and rank zero for all three rotation columns. The first three readings determine `H=(y1+y2+y3)/3`, `s1=y1-H`, `s2=y2-H`; the last three independently determine `s3,s4,s5`, with nonzero coefficient `24/25` each. Exact checks use these rational directions and full design matrices.

After subtracting the determined `S`, transverse components along `(n,t)=(e1,e2),(e1,e3),(e2,e3)` give respectively `Omega3,-Omega2,Omega1`. Adding these three rows gives total rank nine. A free reference-frame spin with the same three response columns restores the rotation degeneracy: nuisance elimination returns rank six. Consequently a successful algebraic transverse reconstruction is conditional on a calibrated reference frame and the physical validity of the local affine model; it is not evidence of observed cosmic vorticity.

At the isotropic/zero-shear point the radial design rank is unchanged because these are coordinates, not eigenvectors selected from the signal. By contrast, eigenframe orientation of a zero or repeated-eigenvalue `S` is not identifiable. Using the full tensor carrier avoids promoting an arbitrary eigenbasis into physical data. Reversing `Omega` leaves every radial observation unchanged. A rotation-invariant scalar gauge can also remain unchanged under that reversal, while a suitable calibrated transverse datum changes sign.

## 7. Approximation and implementation contract

For a nonlinear physical forward model, a proved uniform whitened remainder bound `delta` on a declared state domain gives the elementary inclusions

\[
S^{\rm lin}_{\rho-\delta}(b)\subseteq
S^{\rm true}_\rho(b)\subseteq S^{\rm lin}_{\rho+\delta}(b),\qquad\rho\ge\delta, \tag{I21}
\]

when the same physical set and nuisance treatment are used. This follows from both triangle inequalities. It supplies a safe interpretation of linearized anchor intervals; no remainder bound is supplied for actual htt_base observations in this task.

Suggested downstream inputs are the physical chart and units, `A`, `B`, joint `C`, anchor `K`, target `L`, declared residual budget, and optional forward-remainder budget. Suggested outputs are `N`, an explicit target-descent decision, identified estimate/covariance if applicable, compatible target support bounds, minimum anchor gauge, and provenance of the declared common nuisance. These are mathematical interfaces, not newly implemented repository functions.

## 8. Evidence and scope

`identifiability_exact.py` performs exact rational/SymPy checks of the radial and transverse ranks, blind rotation columns, free frame-spin degeneracy, nuisance precision identities, sharp disk dual supports, quotient gauges, coordinate covariance, and the analytic ellipsoid endpoint. The written proofs establish the general assertions; a finite script does not independently certify the universal theorems.

Skill context actually read: PhysMath1.3 main, `POLICY_INTEGRATION.md`, `SUBAGENT_MODE.md`, selected `THEORY_LOOP.md`; mathbox4.0 research-program main and program protocol; computation-audit main, checklist and manifest schema. No child reviewer or new research cycle was dispatched. One construction/verification pass is returned to the parent for integration.

Completed scope: conditional exact theory and discriminating examples. Unresolved application inputs: current physical response, actual MES anchor, joint data covariance/null calibration, reference-frame and same-system transport data. These are project-specific obligations, not mathematical impossibility claims.


---

# 부록 D. 양의 matrix-moment 실현과 수송 정리

원본 파일: `math_moments/MOMENT_REALIZATION_AND_TRANSPORT.md`. 아래는 해당 완결 문서의 내용이다.

# HTT: positive moment realization and connection transport

Date: 2026-11-30. Scope: R4–R7 mathematical contribution to one htt_base-only theory loop. Status: derived, literature-supported, and exactly checked on the listed finite examples. This note does not change the project or run a native campaign.

## 1. Source binding and the specific extension

The actual source read is the R151 research snapshot at `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`, in particular `R151_HIGHER_MOMENT_SPECTRAL_APPLICATION_20261130/R5_DERIVATION.md`, `LOCAL_ANALYSIS_HANDOFF.md`, and the fetched beginning of `htt/obsstat/spectral_moments.py`. The corresponding excerpts are in `../source_work/`.

R151 already supplies direct moments M0 through M6, independent exponential moments B3/B4, exact binomial frame/recentering maps, and conditional Taylor bounds. It explicitly retains signed native moment defects and does not infer a positive underlying distribution from a few Gram tests. Repeating those identities would not extend the work. The present extension supplies:

1. An exact finite criterion and constructive witness for the *polynomial* moment carrier on a declared compact interval, including singular cases.
2. An explicit interval of allowed seventh matrix moments, with range conditions.
3. Naturality of this certificate under the actual log-temperature shift and screen map, and a perturbation rule that treats kernels correctly.
4. A joint witness contract including B3/B4, finite atomic existence, and observation bounds over all admissible completions.
5. Two explicit positive polarized measures agreeing on the entire R151 finite carrier while having different exact spectra.

The basic matrix Hausdorff criterion is known after translation of notation. A self-contained finite-dimensional proof is given here so that its exact assumptions and the HTT application are reviewable. No priority claim is made.

## 2. Definitions, conventions, and the physical carrier

At one ray choose a real orthonormal screen dyad. Write the coherency-valued measure as `W(du)` to avoid confusion with HTT's anchor-Q. It is a finite positive-semidefinite matrix measure of size p. The present real I/Q/U screen has p=2 and

\[
W=\tfrac12\begin{pmatrix}I+Q&U\\U&I-Q\end{pmatrix}.
\]

The labels Q and U in this displayed screen matrix are Stokes components, not HTT's body gauge. Positivity is a matrix condition; the individual polarized components may have either sign. The mathematical results also allow complex Hermitian matrices, with conjugate transpose denoted by a star. No normalization `tr M0=1` is imposed.

Let

\[
u=\log(T/T_{\rm ref}),\quad
M_k=\int u^k W(du),\quad
B_p=\int e^{pu}W(du),\quad p=3,4.
\tag{M1}
\]

All these quantities are dimensionless in the R151 occupation convention. For this note the dimensionless frequency is denoted by \(\xi=h\nu/(k_B T_{\rm ref})\), with \(h=2\pi\hbar\), to avoid colliding with HTT's x view. The matrix occupation spectrum is

\[
N(\xi)=\int n_P(\xi e^{-u})W(du),\qquad n_P(z)=(e^z-1)^{-1}.
\tag{M2}
\]

Metric signature remains (-,+,+,+). None of the results below requires a new spacetime field equation or replaces R151's elastic cold-Thomson physical assumptions. The interval premise \(u\in[a,b]\), with finite \(a<b\), is an explicit mathematical/physical input. A fitted atomic measure does not establish the support of a separate native solution.

## 3. A constructive finite matrix Hausdorff criterion

For a Hermitian sequence \(M_0,\ldots,M_{2d+1}\), define

\[
H_d=(M_{i+j})_{i,j=0}^d,\qquad
J_d=(M_{i+j+1})_{i,j=0}^d.
\tag{M3}
\]

**Theorem M-A.** Such a sequence has a positive Hermitian matrix measure on [a,b] if and only if

\[
\boxed{J_d-aH_d\succeq0,\qquad bH_d-J_d\succeq0.}
\tag{M4}
\]

A realizing measure can be constructed with at most \(r=\operatorname{rank}H_d\le p(d+1)\) distinct atom locations. Atom weights need not have rank one. This bound concerns the polynomial moment problem; additional exponential constraints are treated in Section 6.

**Necessity.** For \(v(u)=\sum_{j=0}^d u^j v_j\), the two quadratic forms are

\[
\sum_{i,j}v_i^*(M_{i+j+1}-aM_{i+j})v_j
=\int (u-a)v(u)^*W(du)v(u)\ge0,
\]

and the same expression with b-u. Thus (M4) follows.

**Sufficiency, including singular H.** Adding the inequalities gives \((b-a)H_d\succeq0\). Factor \(H_d=S^*S\), where \(S\in\mathbb C^{r\times p(d+1)}\) has full row rank. The zero-rank case gives the zero measure and is immediate.

For \(v\in\ker H_d\), both positive matrices in (M4) have zero quadratic form on v; a positive matrix with zero quadratic form annihilates that vector. Hence \(J_d v=0\). With the right inverse

\[
R=S^*(SS^*)^{-1},\qquad SR=I_r,
\]

define \(T=R^*J_dR\). It is Hermitian, \(J_d=S^*TS\), and \(aI_r\preceq T\preceq bI_r\). The factorization follows because \(RS\) is the orthogonal projector onto \((\ker S)^\perp\) and J annihilates \(\ker S\). The bounds follow by evaluating (M4) on R times any vector.

Let \(E_j:\mathbb C^p\to\mathbb C^{p(d+1)}\) inject block j and \(V_j=SE_j\). For \(0\le j<d\), the Hankel form gives

\[
S^*TV_j=J_dE_j=H_dE_{j+1}=S^*V_{j+1}.
\]

Since \(S^*\) is injective, \(TV_j=V_{j+1}\), so \(V_j=T^jV_0\). Consequently

\[
M_k=V_0^*T^kV_0\quad(0\le k\le2d+1).
\tag{M5}
\]

For k at most 2d choose indices i,j at most d with i+j=k and use \(V_i^*V_j=M_k\). For k=2d+1 use \(V_d^*TV_d=M_{2d+1}\). The spectral decomposition \(T=\sum_\lambda\lambda P_\lambda\) gives

\[
\boxed{W=\sum_{\lambda\in\operatorname{spec}T}
V_0^*P_\lambda V_0\,\delta_\lambda.}
\tag{M6}
\]

Every atom lies in [a,b] and every weight is positive. This proves the theorem without assuming H or M0 invertible.

**HTT degree-six specialization.** For supplied M0 through M6, H3 is known and only the lower-right block of J3, namely M7, is unknown. Therefore

\[
\boxed{\exists W\succeq0\text{ on }[a,b]\text{ matching }M_0{:}M_6
\iff\exists M_7=M_7^*:aH_3\preceq J_3\preceq bH_3.}
\tag{M7}
\]

This full interval-extension condition is stronger than the existing necessary Gram checks. It proves existence of a compatible positive measure for the stated polynomial data; it does not certify that a given unverified native spectrum is that measure.

## 4. An explicit seventh-moment interval

Partition both matrices in (M4) into the first d block rows and the final block. Set

\[
A_-=(M_{i+j+1}-aM_{i+j})_{i,j=0}^{d-1},\quad
B_-=(M_{i+d+1}-aM_{i+d})_{i=0}^{d-1},
\]

\[
A_+=(bM_{i+j}-M_{i+j+1})_{i,j=0}^{d-1},\quad
B_+=(bM_{i+d}-M_{i+d+1})_{i=0}^{d-1}.
\tag{M8}
\]

These depend only on M0 through M2d. A Hermitian block matrix \(\left(\begin{smallmatrix}A&B\\B^*&D\end{smallmatrix}\right)\) is positive exactly when \(A\succeq0\), \(AA^\dagger B=B\), and \(D-B^*A^\dagger B\succeq0\). To see this, positivity first forces the columns of B into the range of A by testing kernel vectors and arbitrary final-block vectors. On that range, completing the square gives the Schur inequality; the resulting factorization proves the converse.

Applied to (M4), the complete feasibility test is

\[
A_\pm\succeq0,\qquad A_\pm A_\pm^\dagger B_\pm=B_\pm,
\qquad L\preceq U,
\tag{M9}
\]

where

\[
\boxed{L=aM_{2d}+B_-^*A_-^\dagger B_-,\quad
U=bM_{2d}-B_+^*A_+^\dagger B_+.}
\tag{M10}
\]

Every Hermitian M2d+1 in the Loewner interval [L,U] gives a realizing measure by Theorem M-A; no other M2d+1 does. For d=0 the empty-block convention gives simply aM0 through bM0. Pseudoinverses here are exact algebraic objects; treating a floating small eigenvalue as exactly zero needs a separate perturbation contract.

Two finite exact examples demonstrate the boundary cases:

- The three atom locations -1,0,2 with vectors \((1,0)^T,(1/2,1/2)^T,(0,1)^T\) and weights vv* have noncommuting matrix weights. Their H3 has rank3. Both range conditions hold and L=U=M7. The witness is unique at the next-moment level despite singular leading blocks.
- The scalar moments \(M_k=1/(k+1)\), k=0,…,6, on [0,1] give
  \[
  \frac{153}{1225}\le M_7\le\frac{613}{4900},\qquad U-L=\frac1{4900}.
  \tag{M11}
  \]
  The original uniform measure has M7=1/8 strictly between the endpoints. Both endpoints and every intermediate value are attainable for these six-order data.

**A Gram-only failure.** Take scalar M0=1, M1=…=M5=0, M6=1. Then H3=diag(1,0,0,1) and every lower moment Gram matrix is positive. But M2=0 would force any positive representing measure onto u=0, contradicting M6=1. The extension test detects this: e2 is in ker H3 whereas J3 e2=(0,0,0,1)^T for every M7. This is one explicit finite counterexample, not a blanket impossibility claim about moment methods.

## 5. Naturality under reference, center, and screen transport

Let \(u'=\alpha u+\delta\), \(\alpha\ne0\), and let A be a frequency-independent screen map. The physical frame/recentering cases have alpha=1. General alpha is a mathematical change of the log-temperature coordinate. Define

\[
M_k'=A\sum_{j=0}^k {k\choose j}\alpha^j\delta^{k-j}M_jA^*.
\tag{M12}
\]

Let \(B_d(\alpha,\delta)_{ij}={i\choose j}\alpha^j\delta^{i-j}\) for j≤i, zero otherwise, and \(\mathcal W=B_d\otimes A\). Direct expansion gives

\[
\boxed{H_d'=\mathcal W H_d\mathcal W^*,\qquad
J_d'=\mathcal W(\alpha J_d+\delta H_d)\mathcal W^*.}
\tag{M13}
\]

For alpha>0 the transformed interval is \([a',b']=[\alpha a+\delta,\alpha b+\delta]\), and

\[
J_d'-a'H_d'=\alpha\mathcal W(J_d-aH_d)\mathcal W^*,\quad
b'H_d'-J_d'=\alpha\mathcal W(bH_d-J_d)\mathcal W^*.
\tag{M14}
\]

For alpha<0 the endpoints reverse and the two source localizers swap, with multiplier -alpha. Thus all supplied shift/screen maps carry a valid moment witness to a valid moment witness. If A is square invertible this is an equivalence; for a rectangular or singular A only the forward implication is automatic. In the finite Hilbert construction the operator becomes alpha T+delta I and its atom weights become A W_lambda A*.

The same transformation acts on the full next-moment interval. At odd degree2d+1 it is

\[
M_{2d+1}'=\alpha^{2d+1}AM_{2d+1}A^*+C,
\]

with C fixed by the already-known lower moments. For invertible A and positive alpha, [L,U] maps to [alpha^(2d+1) ALA*+C, alpha^(2d+1) AUA*+C]; for negative alpha the endpoints swap. This makes the completion set itself a compatible object under the connection, rather than transforming only a preferred fitted atom list.

For two transformations the exact parameters compose as \((\alpha_2\alpha_1,\alpha_2\delta_1+\delta_2,A_2A_1)\). An approximate transported moment vector has a defect e. Across two stages its defect is exactly e2+C2 e1, where C2 is the second linear moment transformation. This is the concrete moment instance of D10's typed connection-defect composition.

**Perturbations and rank strata.** If an exact transported localizer has positive minimum eigenvalue gamma, any Hermitian perturbation of operator norm at most gamma preserves positivity. At a singular localizer a norm bound alone cannot do so: diag(1,0)+diag(0,-epsilon) is indefinite for every epsilon>0. A sufficient singular-case condition is that the perturbation annihilate the exact kernel and that its restriction to the range have norm at most the smallest positive eigenvalue. The two perturbations to check are \(\Delta J-a'\Delta H\) and \(b'\Delta H-\Delta J\). An observed negative eigenvalue must be retained as an admissibility defect; clipping changes the supplied moments.

Zero trace mass makes every positive matrix moment zero, so no intensity-mean center is defined or needed. A collapsed interval a=b has the separate exact criterion \(M_k=a^kM_0\), M0 positive. These cases are not handled by dividing by a mass or interval width.

## 6. B3/B4 require the same positive witness

The small witness from (M6) matches the polynomial moments; it generally has its own B3/B4. The full R151 carrier therefore uses the stricter completion set

\[
\mathfrak C_{a,b}(M,B)=\left\{W\succeq0:\operatorname{supp}W\subset[a,b],\ 
\int u^kW=M_k\ (0\le k\le6),\ 
\int e^{3u}W=B_3,\ \int e^{4u}W=B_4\right\}.
\tag{M15}
\]

A proposed atomic witness must check all nine moment functions on the same weights and locations. Checking the polynomial and exponential blocks with different witnesses is insufficient.

**Finite joint-witness existence.** If (M15) is nonempty, it has a representative with at most \(9\dim_{\mathbb R}\operatorname{Herm}_p\) rank-one positive atoms. This is36 for a complex2×2 screen and27 for a real symmetric2×2 I/Q/U screen. This bound is not the rank-Hankel bound in Section3.

Here is the finite convex proof. Put \(\phi(u)=(1,u,\ldots,u^6,e^{3u},e^{4u})\) and consider the compact atom set \(\{\phi(u)\otimes vv^*:u\in[a,b],\|v\|=1\}\) in a real vector space of dimension D=9 dim Herm_p. Every atom lies in the affine hyperplane having trace of its first block equal to1. If m0=tr M0>0, the normalized target moment vector belongs to the convex hull of this atom set. Otherwise a separating real linear functional would be bounded below on every positive rank-one atom yet smaller on the target; integration against W contradicts separation. The convex hull is compact. Carathéodory's finite-dimensional theorem in that affine hyperplane gives at most D atoms, with positive rank-one weights scaled by m0. The zero-mass case is the zero measure. This proves existence; it does not provide an unconstrained numerical solver for finding atom locations.

The set (M15), when nonempty, is weakly compact: its trace mass is fixed, its support is compact, matrix total variations are controlled by the trace measure, and all nine constraint functions are continuous. Therefore every continuous linear observation of W has attained minimum and maximum over this set. This gives a concrete admissible-witness set for the FRG–DAD observation fiber.

## 7. An exact full-carrier spectral ambiguity

Set

\[
c(z)=(z-1)^7(z-8)(z-16)=\sum_{j=0}^9 c_jz^j,
\]

\[
(c_0,\ldots,c_9)=(-128,920,-2857,4991,-5341,3563,-1435,317,-31,1).
\tag{M16}
\]

The positive coefficients sum to9792 and the negative coefficients sum to-9792. Define two probability measures at \(u_j=j\log2\) by

\[
\mu_+=\frac1{9792}\sum_{c_j>0}c_j\delta_{u_j},\quad
\mu_-=\frac1{9792}\sum_{c_j<0}(-c_j)\delta_{u_j}.
\tag{M17}
\]

The zero of c at1 has multiplicity7. Hence \(((z\partial_z)^k c)(1)=\sum c_jj^k=0\) for k≤6. Also c(8)=c(16)=0. Thus the two laws have exactly the same M0…M6, B3 and B4. This is an identity of finite sums, not a tolerance-based match.

Choose

\[
R=\begin{pmatrix}3/4&1/8\\1/8&1/4\end{pmatrix},\quad
\operatorname{tr}R=1,\quad\det R=11/64>0,
\]

and set \(W_\pm=R\mu_\pm\). These are positive polarized matrix measures with identical full R151 finite carriers. Nevertheless

\[
\Delta M_7=\frac{3675}{68}(\log2)^7R,\qquad
\Delta H(1)=\int e^u(W_+-W_-)(du)=\frac7{816}R.
\tag{M18}
\]

For a finite supported measure, \(\xi n_P(\xi e^{-u})\to e^u\) uniformly on its support as xi tends to0. Therefore

\[
\lim_{\xi\downarrow0}\xi\,[N_+(\xi)-N_-(\xi)]
=\frac7{816}R\ne0.
\tag{M19}
\]

The exact spectra differ for all sufficiently small positive frequency despite the matching polynomial and independent B3/B4 data. In the physical intensity convention \(I_\nu=(2h\nu^3/c^2)\operatorname{tr}N\), their leading Rayleigh–Jeans difference is \((2k_B T_{\rm ref}\nu^2/c^2)(7/816)\). No measured cosmological spectrum is represented by this illustrative family.

This also explains the appropriate constructive output: retain the completion set and bound the desired spectrum, instead of treating one positive completion as uniquely reconstructed physics. Adding source information or more observation functionals can shrink that set.

## 8. Observation bounds on one completion set

Let \(F(u)\) be a continuous Hermitian matrix-valued observation kernel and

\[
\mathcal O_F(W)=\int\operatorname{tr}[F(u)W(du)].
\]

For a polarized spectrum one may take \(F(u)=n_P(\xi e^{-u})S_A\), where \(S_A\) is the relevant Hermitian Stokes matrix. The scalar I/Q/U kernels share the same underlying W.

Suppose Hermitian coefficients define two finite-span functions

\[
P_\pm(u)=\sum_{k=0}^6Y_{\pm,k}u^k+Z_{\pm,3}e^{3u}+Z_{\pm,4}e^{4u}
\]

and satisfy \(P_-(u)\preceq F(u)\preceq P_+(u)\) for every u in[a,b]. Positive-measure integration gives the explicit certificates

\[
\sum_k\operatorname{tr}(Y_{-,k}M_k)+\sum_{p=3,4}\operatorname{tr}(Z_{-,p}B_p)
\le\mathcal O_F(W)\le
\sum_k\operatorname{tr}(Y_{+,k}M_k)+\sum_{p=3,4}\operatorname{tr}(Z_{+,p}B_p)
\tag{M20}
\]

for every W in the same completion set. This is a weak-duality certificate with a direct proof. No unspecified strong-duality or global optimizer claim is required. Polynomial-only bounds set Z=0. A pointwise interval or polynomial certificate must cover the complete interval, not only sampled frequencies or atoms.

A simpler matrix envelope follows if scalar functions p and nonnegative e obey |f-p|≤e. Then

\[
-E\preceq\int fW-\int pW\preceq E,\quad E=\int eW,
\]

and any Stokes matrix with operator norm at most1 obeys an absolute output bound tr E. Thus signed Q/U remain controlled without being declared positive. For a uniform scalar envelope e=epsilon, the bound is epsilon tr M0. Spectral and bandpass response operators, units, and the same-screen covariance still need to be supplied by the HTT observation map.

## 9. Proposed project contract

The immediate mathematical consumer of `htt/obsstat/spectral_moments.py` can carry the following fields; this is a proposal, not an implemented API:

| Field | Meaning |
|---|---|
| `source_id`, `frame_id`, `screen_basis`, `T_ref` | Source and convention binding, with no inferred equality between different native runs |
| `moments_0_6`, `B3`, `B4` | Original signed carrier, without clipping or gray normalization |
| `support_interval`, `support_authority` | The actual interval premise and why it applies |
| `polynomial_realization` | Interval-Hankel/Schur result: feasible, infeasible, or unresolved |
| `M7_interval`, `range_residuals` | L/U and exact or justified approximate kernel conditions |
| `joint_witness` | Optional atoms/weights verifying all nine functions on one measure |
| `native_positive_law_status` | Distinct from mathematical completion existence |
| `connection_map`, `connection_defect` | Shift, screen congruence, and signed discrepancy |
| `observable_envelope` | Kernel, common completion set, lower/upper certificate, units |

An interval certificate can strengthen the mathematical qualification of a radiative carrier x. It cannot by itself define an HTT physical anchor-Q, a source-matched null law for Pi, an occupancy measure F_nu, or a same-system depth law for G_F. Those downstream maps may be evaluated jointly on this carrier after their own domains and laws are supplied. The criterion is useful before a numerical campaign: it specifies exactly which missing object is needed and provides finite exact acceptance witnesses.

## 10. Literature, computation, and remaining status

The primary result checked is Fritzsche, Kirstein and Mädler, *The Matricial Szegő Mapping from the Perspective of Schur Analysis*, Complex Analysis and Operator Theory19,21(2025), published28December2024, DOI[10.1007/s11785-024-01629-8](https://link.springer.com/article/10.1007/s11785-024-01629-8). Actual reading covered §5, equation(5.1), the definitions preceding Theorem5.3, and Theorems5.3 and5.11. Its interval-Hankel matrices translate to J−aH and bH−J; it includes singular complex Hermitian data. This authenticates the overlap as **known after translation of notation**. Its cited2006/2007 original works were identified bibliographically but not read in full. The proof and explicit examples above were developed directly for this handoff. No novel Hausdorff moment theorem is claimed.

Exactly27 finite assertion records passed in `run_exact_repaired/MOMENT_EXACT_RESULTS.json`. They check the noncommuting three-atom construction, rank/kernel handling, Schur intervals, affine sign and screen congruences, Gram-only failure, the two full-carrier completions, zero mass, and a polynomial envelope identity. The script uses SymPy exact arithmetic with no random sampling or native imports. The first run failed on a structural rather than algebraic equality test for u−u² versus u(1−u); the comparison was repaired by polynomial normalization and the failed receipt retained. This was a checker representation defect.

Reproduction, from this note's directory:

```bash
python3 moment_exact_checks.py --output reproduced/MOMENT_EXACT_RESULTS.json
```

The authoritative bounded run used the installed mathbox `run_experiment.py` with45seconds wall time,40CPU seconds,2GiB address-space bound, one core and one thread. Its `run_exact_repaired/manifest.json` was validated with `validate_manifest.py --root` and records completed status and unchanged input hash. Finite computation supports the examples; the general theorems rest on their displayed proofs and the checked source.

Skill context actually read: PhysMath Research Loop1.3.0 main, POLICY_INTEGRATION, SUBAGENT_MODE; Mathbox4.0.0 research-program, program-protocol, computation-audit, checklist and runner. Parent delegated R4–R7 only to this contributor. No child delegation or additional review loop occurred. The contribution stops here with a usable theorem and exact witness set; native positivity/source qualification and a real observation likelihood remain project-specific inputs.


---

# 부록 E. 공동 completion과 관측 likelihood 전달

원본 파일: `COMMON_LAW_AND_LIKELIHOOD.md`. 아래는 해당 완결 문서의 내용이다.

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

# 부록 F. 실제 프로젝트 인수인계

원본 파일: `HTT_BASE_LOCAL_HANDOFF_20261130.md`. 아래는 해당 완결 문서의 내용이다.

# htt_base 로컬 프로젝트 인수인계 — FRG law diagram 연구

날짜2026-11-30. 이 문서는 **이미 완료한 단일 이론 루프의 전달안**이다. 코드·관측 campaign을 실행하거나 push할 지시는 이 대화에서 추가하지 않았다. 향후 구현을 맡은 사람이 검토 가능한 구체적 수학·입출력·fixture를 제공한다.

## 1. 기준과 목표

기준 repository는 cosmosapjw-quantum/htt_base, 읽은 연구 브랜치는 research/r69-observable-physics-bridges-20261118, commit은88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d다. 실제 구현 시 checkout HEAD와 현재 AGENTS를 먼저 읽고, 이 snapshot 이후 변경과 대응한다. 기존 working tree와 과학 DAG를 덮어쓰지 않는다.

목표는 (1) 문맥별 tensor/path law의 공동 실현과 확률 connection, (2) x/Q/F/G_F의 dependent readout 및 Π law-functional, (3) 관측되는 physical target의 정확한 quotient, (4) R151 moment carrier의 positive completion을 연결하는 것이다. 원래 MES/optical/kinematical inference 목적을 유지한다.

## 2. 실제 파일과 제안 모듈

| 현재 읽은 consumer | 제안할 추가 기능 | 새 파일 후보(아직 미구현) |
|---|---|---|
| htt/obsstat/publication_functionals.py | 원질량·domain marker를 유지하는 common-law completion 및 joint tail | htt/obsstat/law_completion.py |
| htt/src/common/depth_path.py | paired/history law, conditional kernel, tree/cycle compatibility, G_F law | htt/obsstat/law_diagram.py |
| htt/src/common/tensor_functionals.py | supplied A/B/C에서 identifiable target와 compatible-fiber support | htt/obsstat/physical_identifiability.py |
| htt/obsstat/spectral_moments.py | matrix interval-extension certificate, full B3/B4 same-witness, spectral envelope | htt/obsstat/moment_realization.py |
| htt/htt/htt/departure/posterior_pushforward.py | HTT-owned common law/region의 typed query consumer | 기존 provenance boundary를 유지하는 adapter |

테스트 디렉터리와 packaging은 당시 checkout의 실제 구조에 맞춘다. 위 신규 경로는 제안이며 저장소에 존재한다고 주장하지 않는다. 과거의 tensor_departure_statistics.py, conditional_exceedance.py는 이번 snapshot에서404였다.

## 3. 최소 입력·출력 계약

**LawContext**: carrier indices·frame·congruence·depth·units·parity·source ID, measure kind, normalization, unknown/domain-uncertified mass, fixed/fitted calibration.

**Connection**: coupling 또는 normalized conditional kernel; deterministic coordinate map/physical transport/statistical conditional/Bayesian reverse의 의미 구분. Coupling의 두 marginals, shared source/draw IDs, 사용한 prior와 conditional support를 기록한다. Null-set 밖의 conditional을 새 law에 재사용하려면 추가 입력이 필요하다.

**LawRegion**: common witness model·공동 질량 constraints·sampling 또는 compatibility 의미·finite reduction/outer-approximation 상태. 원래 질량을 defined subset으로 다시 정규화하지 않는다. Cell별 kernel과 indivisible draw의 deterministic completion을 구분한다.

**JointViewQuery**: x의 실제 signed functional, Q_sigma 또는Q_K의 명시적 타입, F namespace, G_F의 same-system depth contract와 사전 floor, Π의 law/event/strict threshold/selection rule.

**MomentCertificate**: 원래 signed M0…M6,B3,B4, support interval과 authority, frame/screen/T_ref, exact/range-certified PSD와 kernel 조건, M7 interval, polynomial witness와 full-carrier witness의 서로 다른 상태, observable kernel의 majorant/minorant.

**ObservationDiscrepancy**: 실제 K,C, spectral error set, ε/ρ/R의 계산 근거, Gaussian approximation 여부, law-kind와 global/local uniform 범위.

`HTT_BASE_THEORY_CONTRACTS.json`은 이 정의들의 수학적 계약을 기계 판독 가능한 필드로 보존한다. 아직 production JSON Schema/validated API가 아니다.

## 4. 구현 순서와 acceptance fixtures

### A. 공동 법칙과 connection

먼저 read-only finite fixture로 law object와 event readout을 구현한다. F∈{1/4,3/4}, J_t=[[t,1/2−t],[1/2−t,t]], δ=1/8에서 P(G_F>1)=1/2−t, VarlogG=(1−2t)(log3)^2를 재현한다. 같은 marginals만으로 G_F를 하나로 정하지 않는다.

Tree join은 parent-first local Markov kernel을 명시적으로 선택했을 때 수행한다. Adjacent pair-independent지만 X2=X0인 history fixture는 endpointG_F=1을 보존해야 하며, Markov approximation에는 tail1/4와 CMIlog2를 별도 표시한다.

세 pair anticorrelation cycle은 inconsistent를 반환하고, minimum max edgeTV=1/3의 witness를 보존한다. 억지로 하나의 joint posterior를 반환하지 않는다. 이 fixture는 classical marginal compatibility에 관한 것이다.

### B. Partial law와 동시 출력

Knownmass1/4, unknownmass3/4의 two-profile fixture에서 같은 law의 두 exclusive tails가 합3/4임을 확인한다. 추가 mean constraint가 있을 때 각 tail3/8과 matching dual certificate를 재현한다. Strict tie mass와 unknown/domain mass는 분리하여 그대로 반환한다.

Sampling confidence 모드는 실제 iid-per-context source가 있을 때만 별도의 입력으로 켠다. 현재 working Gaussian source-summary draws를 실제 physical posterior 또는 iid observed outcomes로 바꾸지 않는다. 선택된 event의 confidence envelope와 post-selection null p-value는 다른 결과다.

### C. Physical quotient

Supplied A,B,C를 읽어 N={v:Av∈imB}, target L의 식별 조건, covariance를 계산한다. 공통 nuisance 예 y1=z+η,y2=η와 C=[[4,1],[1,1]]에서 variance3을 재현한다. Cross-covariance unknown은0으로 대체하지 않는다.

Q_sigma는 signed x_C/U_sigma를 유지한다. Shear anchor만으로 total x_C ceiling을 선언하지 않는다. Positive denominator, 같은 fiber의 numerator/anchor dependence, ω=0에서 quadratic hidden-vorticity shift fixture를 포함한다. Body-gauge 계산은 별도 타입이다.

### D. R151 moment realization

원래 moments를 수정하지 않고 H3와 M7 extension을 계산한다. 필요한 exact range conditions를 유지한다. M0=1,M1…M5=0,M6=1의 Gram-positive fixture를 infeasible로 검출한다. Uniform[0,1] fixture의 M7 interval[153/1225,613/4900]을 재현한다.

Polynomial witness가 B3/B4까지 맞춘다고 가정하지 않는다. 전체 carrier는 같은 atoms/weights에서 아홉 constraint를 확인한다. c(z)=(z−1)^7(z−8)(z−16)의 두 양의 측도는 동일 finite carrier이면서 ΔH1=7/816을 가지므로 결과가 한 개 spectrum만 강제해서는 안 된다.

Float implementation은 exact theorem을 그대로 PASS라고 부르지 않는다. Interior margin 또는 kernel-preserving interval/error certificate가 있으면 그 범위의 결론을, 없으면 signed defect와 unresolved 상태를 반환한다. Clipping은 raw evidence를 변경하므로 certificate를 대체하지 않는다.

## 5. 실제 science node와 연결

S02에는 actual partial law와 unknown source 입력, S03에는 같은 draw의 anchor/floor/selection sensitivity, S04에는 identifiable physical functional의 outer/compatible interval을 전달한다. V04에는 nuisance-profiled response rank, K05/SQ-CROSS-COV에는 실제 common-frame covariance, PHY-06에는 signed photon carrier와 same-witness positive realization 및 spectral envelope를 전달한다.

이 대응은 기존 node를 completed로 바꾸지 않는다. 현재 SQ-P1-ANCHOR의 물리 anchor, cross-probe covariance와 optical-to-kinematical map이 필요한 곳은 그대로 남는다. 새로운 native campaign이나 다른 저장소의 solver 개발은 이 문서의 작업 범위가 아니다.

## 6. 수학·검산 근거와 구현 완료 조건

주 문서에 전체 증명과 원전을 넣었다. 패킷의 exact scripts는 총114개 named assertion을 통과했고 별도 reviewer는3개 다른 계산을 작성했다. 한 차례 논증 검토의 material finding은 수정 후 닫혔다. 이것은 현재 프로젝트 tests나 관측 결과의 통과가 아니다.

구현의 좁은 완료 조건은 실제 consumer가 위 fixture·입출력·상태 구분을 보존하고, 하나의 source-matched 적용 예에서 physical calibration이 제공된 부분과 미제공된 부분을 정확히 반환하는 것이다. 전체 우주론 pipeline의 완료를 새 모듈의 선행조건으로 두지 않는다. 수학적으로 계산 가능한 deterministic/compatibility 결과는 실제 posterior가 없더라도 별도 타입으로 제공할 수 있다.


---

# 부록 G. 문헌과 선행 연구 재사용

원본 파일: `LITERATURE_AND_REUSE.md`. 아래는 해당 완결 문서의 내용이다.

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
