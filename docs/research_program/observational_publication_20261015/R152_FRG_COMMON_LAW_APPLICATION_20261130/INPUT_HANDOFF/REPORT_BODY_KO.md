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

