# R152 — 실제 소비 코드에 연결한 물리적 식별가능성과 fiber 계산

작성일: 2026-11-30 UTC. 담당 범위: 부모의 단일 THEORY R2–R5 입력·유도 패킷.
기준 HEAD: `88dfd9ef47841a07b2e8b74e1353cb140c7a9d0d`.
기준 branch: `research/r69-observable-physics-bridges-20261118`.
읽은 canonical checkout: `/home/cosmosapjw/Dropbox/bianchi/htt_base`.
AGENTS SHA256: `a5867e1266166e5d7d2c9d19a0a1e01b09855a5beb1b30defa2a91a5290e7fea`.

## 1. 결과와 근거 상태

첨부 이론의 nuisance quotient와 BLUE를 재사용하면서, 실제 계산에 필요한 Cholesky/SVD 형식, 영분산 제약을 보존하는 특이 공분산 확장, rank-deficient anchor fiber와 비양립 입력 처리를 구성했다. 실제 적용은 R151에 이미 저장된 세 개의 43주파수 intensity-monopole 곡선을 읽어, 기존 FIRAS nuisance 열과 대각 가중치를 그대로 사용하는 고정 템플릿 진단이다. 새로운 native 실행은 하지 않았다.

| 주장 | 상태 | 근거와 적용 범위 |
|---|---|---|
| 양의 정부호 공분산에서 nuisance quotient, 추정가능성, BLUE | derived; 첨부 결과 reused | 첨부 I1–I12와 아래 재현 가능한 SVD 유도 |
| PSD 공분산의 정확한 제약을 보존한 축약과 BLUE | derived | 아래 §4; 단순한 `C+` 대체와 구별 |
| compact convex anchor의 sharp support dual, exact ellipsoid fiber | derived | 아래 §5; 입력 body와 같은 state chart에 조건부 |
| signed `Q_sigma`의 같은-fiber ratio | derived; source-verified | `publication_functionals.py`의 실제 식과 양의 anchor 조건 |
| 9개 추가 유한 판별 사례 | implementation-verified in exact examples | `theory_probe.py`, `THEORY_PROBE_RESULTS.json`; 일반 정리 증명은 본문 |
| 실제 R151 세 곡선의 nuisance-profiled template geometry | numerically checked | 원본 FIRAS `.npz`/`.json` identity와 공식 43행 표, 아래 §7 |
| 관측 공분산·cosmological response·physical parameter uncertainty | unresolved / missing physical input | 실제 공통 관측법칙, 기기 응답 및 model-error qualification이 별도로 필요 |
| production module 구현·native solver 실행·과학 DAG acceptance 갱신 | not_run by this subtask | 부모가 canonical writer; 과거 근거와 원래 acceptance는 유지 |

첨부 `math_identifiability/identifiability_exact.py`의 27개 exact 검산 기록은 input SHA와 함께 재사용한다. 그 기존 기록을 새 production test PASS로 바꾸지 않는다. 이번 추가 계산은 특이 공분산·경계·비양립 사례와 실제 저장 템플릿의 대응에 집중한다. 새 보편 no-go나 문헌 신규성을 주장하지 않는다.

## 2. R2: 입력, source identity와 현재 consumer

모든 원본 경로·Git blob·SHA256·byte count는 `SOURCE_PROVENANCE.json` 및 `CONSUMER_MAP.json`에 있다. 아래 경로는 위 canonical checkout 기준이다.

| 현재 consumer | 직접 확인한 의미 | 연결 |
|---|---|---|
| `htt/src/common/tensor_functionals.py` | `fixed_contraction_support`: 실제 supplied 3×7 STF 수축, 단위 7차원 ball, full row rank의 수치 SVD; uncertain q와 수치 경계는 별도 상태 | §5의 exact ellipsoid formula의 특수 경우; 일반 nuisance/covariance API가 아님 |
| `htt/obsstat/publication_functionals.py` | same-congruence `x_C`, signed `Q_sigma`, typed sector ceiling의 F, 같은 source/depth contract의 G_F, 원질량을 유지하는 partial strict tails | 식별된 target 또는 같은 physical fiber의 상·하한을 전달; signed Q를 body gauge로 치환하지 않음 |
| `htt/htt/htt/departure/posterior_pushforward.py` | 이미 매핑된 HTT sample values와 source/covariance/null status, prerequisite status를 소비하고 strict exceedance를 계산 | identifiability 결과가 physical prerequisites를 자동 충족시키지 않음; 같은 draw의 dependent readout 유지 |
| `scripts/r151/firas.py` | 실제 43행 공식 표, 2.725 K release reference, 명시적 native reference, optional 온도·gray·Galaxy nuisance 열 | §7의 실제 working application |
| `htt/obsstat/spectral_moments.py` | signed M0…M6, ray별 intensity center, finite-order Planck spectrum; reconstruction은 remainder certificate와 구별 | A 열의 정확한 source 의미와 order/center 보존 |
| `scripts/r149/analyze_gaia_agn.py` | 기존 R108 whitened field와 shared-patch normal equations를 재사용; full/delete-one refit와 conditional relabelling diagnostic | 실제 A/B/C를 새로 추정하지 않음. 소스가 physical Pi/GF/calibrated p를 `None`으로 유지함을 확인 |

현재 R149 Gaia 파일만으로는 cosmic vorticity의 calibrated response와 전체 frame covariance를 얻지 못한다. 이 파일은 `scripts.r108.gaia_estimator.load_context`가 공급하는 X/L/y를 소비하며, finite-sample delete covariance와 조건부 permutation law를 쓴다. 이를 본 과제의 물리적 A/B/C로 승격하지 않았다. 부모의 R149 공동법칙 적용 경로는 `R149_SCIENCE_COMPLETION_BRIDGE_20261130/RESULTS/p1_ordering/P1_ORDERING.json`이다.

첨부 FRG D10의 공동 witness 관점과 연결되는 대상은 하나의 동일한 physical state와 nuisance가 동시에 실현하는 데이터 fiber다. 이 문서의 순간적 선형 quotient를 D10의 모든 미래 관측에 관한 behavioral quotient와 동일시하지 않는다. 미래 관측까지 필요하면 실제 전이와 모든 해당 관측 response를 공통 nuisance identity와 함께 적층해야 한다.

## 3. R3–R5: 양의 정부호 공분산의 quotient와 BLUE

### 3.1 정의와 단위

유한차원 실수 좌표에서

\[
y=Az+B\eta+\epsilon,\qquad E\epsilon=0,\quad\operatorname{Cov}\epsilon=C>0
\tag{152.1}
\]

를 가정한다. `z`는 선언한 physical chart의 좌표, `eta`는 unrestricted nuisance, `y`는 같은 frame/selection/source의 관측 vector다. `A`와 `B`의 열은 입력 좌표를 y의 단위로 보내며, `C_ij`의 단위는 `y_i y_j`다. Cholesky/SVD를 수행하기 전에 혼합 단위에는 고정한 scale 변환을 명시한다. Gaussian 가정은 BLUE에 필요하지 않다.

여기서 metric signature는 `(-,+,+,+)`이고, 물리식에는 SI의 `c`, `h=2*pi*hbar`, `k_B`를 유지한다. 이 유한 선형대수 자체는 시공간 metric을 바꾸지 않는다. 물리적 initial/boundary conditions는 supplied forward model의 일부다. 이번 source application은 이미 계산된 고정 template을 사용한다.

### 3.2 계산식

`C=L_c L_c^T`로 Cholesky 분해하고 `W=L_c^{-1}`을 삼각 solve로 적용한다. `B_w=WB`의 SVD에서 column image를 `U_B`로, 그 직교여공간 기저를 `Q_B`로 둔다. 그러면

\[
M=Q_B^TWA,\qquad b=Q_B^TWy,
\qquad\operatorname{Cov}(Q_B^TW\epsilon)=I.
\tag{152.2}
\]

`Q_B`는 m×(m−rank B)이다. B에 열이 없으면 Q_B=I, B가 관측공간 전체를 덮으면 Q_B는 열이 없는 행렬이다. 공분산 역행렬이나 정상행렬을 먼저 형성할 필요가 없다.

\[
N=\ker M=\{v:Av\in\operatorname{im}B\}.
\tag{152.3}
\]

증명: `Mv=0`은 `WAv`가 `im(WB)`에 속한다는 뜻이며 W가 가역이므로 정확히 (152.3)이다. 따라서 C>0에서 정확한 nuisance equivalence는 A/B가 정하고, C는 precision을 정한다.

선형 target Lz가 unrestricted model에서 추정 가능할 필요충분조건은

\[
N\subseteq\ker L.
\tag{152.4}
\]

`z`와 `z+n`은 nuisance를 바꾸어 동일한 noiseless mean을 내므로 필요하다. 이 조건이 성립하면 `L[z]=Lz`가 quotient에 잘 정의되므로 충분하다. 물리적 K를 전제로 제한할 때의 정확한 더 약한 조건은 `(K-K)∩N ⊂ ker L`이다. K를 전제로 한 식별성을 unrestricted 식별성과 구분한다.

`M=U_r diag(s_1,...,s_r) V_r^T`, `V_0`는 kernel 기저라 쓰면 exact condition은 `L V_0=0`이다. 성립할 때

\[
\widehat{Lz}=LV_r\operatorname{diag}(s_i^{-1})U_r^Tb,
\quad
\operatorname{Cov}(\widehat{Lz})=
LV_r\operatorname{diag}(s_i^{-2})V_r^TL^T.
\tag{152.5}
\]

`I=M^TM`을 기호로만 쓰면 (152.5)는 `LI^+A^TRy` 및 `LI^+L^T`와 같고,

\[
R=W^T(I-U_BU_B^T)W
=C^{-1}-C^{-1}B(B^TC^{-1}B)^+B^TC^{-1}.
\tag{152.6}
\]

Cholesky W는 일반적으로 대칭이 아니므로 첫 식은 반드시 `W^T P W`다.

BLUE 증명은 reduced observation에서 직접 된다. 어떤 선형 unbiased estimator D에 대해서도 `DM=L`이어야 한다. `D=LM^++H`, `HM=0`으로 쓰면 교차항이 소거되어

\[
DD^T=L(M^TM)^+L^T+HH^T\succeq L(M^TM)^+L^T.
\tag{152.7}
\]

원 모델의 unbiased coefficient는 nuisance B를 소거하므로 이 축약은 허용된 estimator를 빠뜨리지 않는다. rank=0이면 영 target만 식별되며, 영 target의 추정값·공분산은 정확히 0이다. 비식별 target에 pseudoinverse 대표값을 반환하여 측정값처럼 사용하지 않는다.

### 3.3 실제 숫자에서 rank와 좌표

SVD rank는 단위와 threshold를 기록한 수치 판정이다. `rank_exact`, `rank_at_tolerance`, `singular_values`, `scales`, `target_kernel_residual`은 서로 다른 필드로 유지한다. retained/discarded singular values 사이의 gap과 operator error bound가 확보되지 않으면 mathematical exact-rank certificate가 아니다. Near-null 열을 unit-normalize한 뒤 rank를 판정하면 크기 정보를 잃으므로 원 열의 norm과 변환을 함께 보존한다.

`z'=Tz`이면 `A'=AT^{-1}`, `L'=LT^{-1}`, `K'=TK`, `N'=TN`으로 함께 변환한다. 식별된 target estimate/covariance는 불변이지만 최소 Euclidean norm의 state representative 자체는 일반 비직교 좌표변환에 따라 바뀔 수 있다. 임의 Euclidean ball을 물리 MES body로 정하지 않는다.

## 4. 특이 공분산: 영분산 정보를 먼저 보존한다

### 4.1 정확한/noisy 분해

이 절은 supplied C가 실제로 알려진 positive semidefinite covariance이고 그 nullspace가 정확한 zero-noise 관계일 때 적용한다. 유한 ensemble에서 추정한 singular sample covariance만으로 이 전제가 성립하지 않는다. 알려지지 않은 covariance block을 0으로 채워 이 모드를 활성화하지 않는다.

\[
C=Q_+\Lambda_+Q_+^T,\quad Q_0^TC=0,
\qquad W_+=\Lambda_+^{-1/2}Q_+^T.
\tag{152.8}
\]

`Var(Q0^T epsilon)=0`과 zero mean 때문에 `Q0^T epsilon=0` almost surely다. 따라서

\[
y_0=A_0z+B_0\eta\quad\text{정확히},\qquad
y_+=A_+z+B_+\eta+\epsilon_+,\quad\operatorname{Cov}\epsilon_+=I,
\tag{152.9}
\]

여기서 0은 `Q0^T`, +는 `W+`를 곱한 양이다. Gaussianity가 필요하지 않다.

### 4.2 nuisance를 두 단계로 소거

`Z_0`를 `ker B0`의 orthonormal basis, `E_0`를 `im B0`의 직교여공간 기저로 둔다. 정확한 식은

\[
Fz=g,\quad F=E_0^TA_0,\quad g=E_0^Ty_0,
\qquad
\eta=B_0^+(y_0-A_0z)+Z_0\xi.
\tag{152.10}
\]

이를 noisy 식에 대입한다. `Q_N`을 `im(B_+ Z_0)`의 직교여공간 기저로 두면

\[
M=Q_N^T(A_+-B_+B_0^+A_0),\qquad
b=Q_N^T(y_+-B_+B_0^+y_0),
\tag{152.11}
\]

이고 `b=Mz+e`, `Cov e=I`다. `y0`는 noise-free이므로 그 대입이 추가 확률오차를 만들지 않는다.

이제

\[
N=\ker F\cap\ker M=\{v:Av\in\operatorname{im}B\}.
\tag{152.12}
\]

증명: `Fv=0`이면 `A0v`가 `im B0`에 있고, 이에 대응하는 nuisance 변화는 `-B0^+A0v+Z0 xi`다. 남은 noisy mean을 소거할 수 있는 조건이 정확히 `Mv=0`이다. 역방향도 동일한 대입으로 성립한다. 정확한 식별 equivalence는 covariance rank와 무관하게 평균모형 A/B에 의해 정해지지만, precision과 exact information은 C에 의존한다.

`g`가 `im F` 밖이면 observation이 선언한 zero-noise model과 양립하지 않는다. 이 경우 정규화나 regularization으로 조용히 해를 만들지 않고 `incompatible_exact_constraint`와 residual witness를 반환한다.

### 4.3 추정가능 target의 BLUE

양립하면 `z0=F^+g`, `Z`를 `ker F` 기저로 두어 `z=z0+Z beta`로 쓴다. 정의

\[
G=MZ,\quad d=b-Mz_0,\quad H=LZ.
\tag{152.13}
\]

조건은 `ker G ⊂ ker H`이고, 결과는

\[
\widehat{Lz}=Lz_0+HG^+d,
\quad\operatorname{Cov}(\widehat{Lz})=H(G^TG)^+H^T.
\tag{152.14}
\]

이 식은 §3의 covariance-minimality 증명을 exact affine chart에 적용한 것이다. Lz0는 noise-free이며 그 covariance는 0이다. C>0이면 F는 행이 없어 §3으로 돌아간다. C=0이면 noisy 식은 없고 정확한 방정식만 남는다.

**판별 예.** `y1=z+eta+e`, `y2=eta+e`, `Var e=1`이면
`C=[[1,1],[1,1]]`이고 `z=y1-y2`의 variance는 정확히 0이다. `C^{-1}`을 `C^+`로 바꾼 profiled precision은 0이 되어 이 target을 잃는다. 원인은 covariance의 nullspace에 있던 정확한 차분식을 버렸기 때문이다. `THEORY_PROBE_RESULTS.json`은 이를 exact rational matrices로 확인한다.

**비양립 예.** `A=(1,0)^T`, nuisance 없음, `C=diag(1,0)`, `y=(2,1)^T`이면 두 번째 식은 `0=1`이다. 공분산 pseudoinverse로 만든 잔차는 두 번째 성분을 무시하지만 정확한 model-compatible fiber는 공집합이다.

## 5. physical anchor와 sharp compatible support

### 5.1 하나의 공통 fiber

K는 같은 z chart에서 외부 근거가 공급한 compact convex set, rho는 선언한 whitened residual budget이다. PSD와 SPD를 함께 쓰면

\[
S_\rho=\{z\in K:Fz=g,\ \|Mz-b\|_2\le\rho\}.
\tag{152.15}
\]

SPD에서는 F/g가 없다. 이 집합의 의미는 deterministic compatibility이며, 그 자체로 posterior나 confidence law를 정의하지 않는다. K가 원 비볼록 물리집합의 convex outer approximation이면 결과는 그 원집합에 대한 outer bound다.

`S_rho`가 nonempty일 때 support는

\[
h_{S_\rho}(\ell)=\inf_{u,v}\left[
h_K(\ell-F^Tu-M^Tv)+u^Tg+v^Tb+\rho\|v\|_2\right].
\tag{152.16}
\]

약한 duality는 feasible z에 대해 `ell^Tz`를 `(ell-F^Tu-M^Tv)^Tz+u^Tg+v^T(Mz-b)+v^Tb`로 분해하면 된다. 강한 value equality는 compact convex image

\[
\{(Fz,Mz+e,\ell^Tz):z\in K,\ \|e\|\le\rho\}
\]

의 closed upper support function에 separation/biconjugacy를 적용하여 얻는다. Compactness 때문에 극한 witness가 남는다. 다만 boundary fiber에서 finite dual minimizer는 없을 수 있으므로 `infimum`을 `minimum`으로 바꾸지 않는다. 예를 들어 단위 disk에서 `z1=1`, target z2의 support는 0이고 dual sequence `sqrt(1+v²)-v`는 v→∞에서 0으로 가지만 유한 v에서는 양수다.

target interval은 `[-h_S(-ell),h_S(ell)]`이다. 공집합 여부를 먼저 검사하고, 공집합에 유한 interval이나 representative state를 반환하지 않는다. Anchor support oracle·feasibility solver의 numerical residual도 결과와 함께 기록한다.

### 5.2 anchor가 없는 경우

§4.3의 chart에서 `d0=(I-GG^+)d`, `beta_hat=G^+d`라 두면

\[
\|G\beta-d\|^2=\|G(\beta-\widehat\beta)\|^2+\|d_0\|^2.
\tag{152.17}
\]

`rho<||d0||`이면 fiber가 비어 있다. 식별 target h의 sharp endpoints는

\[
Lz_0+h\widehat\beta\ \pm
\sqrt{\rho^2-\|d_0\|^2}\,
\sqrt{h(G^TG)^+h^T}.
\tag{152.18}
\]

여기서 단일 target row에 대해 `h=LZ`다. 비식별 target이면 nonempty fiber에서 양방향으로 unbounded다. rank=0, zero target, rho가 minimum residual과 같은 boundary도 식 그대로 다룰 수 있다. 부동소수점에서 음의 작은 radicand를 임의로 0으로 clip하여 exact compatibility라고 하지 않는다.

Gaussian model과 fixed known response/covariance를 별도로 선언한 경우, profile likelihood 증가분의 자유도는 `rank G`이고 원 whitened residual의 자유도와 구별된다. 실제 R151 working application에서는 해당 Gaussian calibration을 선언하지 않는다.

### 5.3 existing fixed-contraction consumer와 exact ellipsoid formula

`K={c+S u:||u||≤1}`라고 실제 공급되었다 하자. S는 rectangular/singular여도 된다. exact fiber `Fz=g`, `Mz=b`에서

\[
D=\begin{bmatrix}FS\\MS\end{bmatrix},\quad
t=\begin{bmatrix}g-Fc\\b-Mc\end{bmatrix},\quad
u_0=D^+t.
\tag{152.19}
\]

`DD^+t=t`와 `||u0||≤1`이 nonempty의 필요충분조건이다. 첫 조건이 성립하면 모든 해는 `u0+ker D`이고 `u0`는 kernel과 직교한다. 그러므로

\[
h_S(\ell)=\ell^T(c+S u_0)+
\sqrt{1-\|u_0\|^2}\,
\|P_{\ker D}S^T\ell\|.
\tag{152.20}
\]

최적 witness는 kernel objective 방향으로 나머지 norm budget을 쓰면 된다. 그 방향이 0이면 objective가 fiber 위에서 상수다. `tensor_functionals.fixed_contraction_support`는 `c=0,S=I_7`, supplied full-row-rank 3×7 수축이라는 특수 경우다. 원 코드는 near-rank-loss와 near-boundary를 `NUMERICALLY_UNRESOLVED`로 반환한다. 새로운 일반 모듈은 이 historical evidence/판정을 수정하지 않고 별도 rank-aware 입력을 소비한다.

단위 disk의 `z1=3/5`에서는 hidden `z2`의 interval이 `[-4/5,4/5]`이며 최소 gauge는 3/5다. `z1=1`이면 hidden interval은 singleton 0, `z1>1`이면 empty다. rank-deficient D에서 t가 image 밖에 있으면 norm 조건에 도달하기 전에 empty다. 이 수학적 disk를 실제 MES anchor라고 쓰지 않는다.

### 5.4 body gauge와 signed Q

0이 interior에 있는 compact convex body K의 Minkowski gauge에 대해서는

\[
p_{\pi K}(\pi z)=\min_{n\in N}p_K(z+n),\qquad\pi:V\to V/N.
\tag{152.21}
\]

이는 그 observation과 양립하는 최소 anchor cost다. 데이터가 원 상태의 실제 gauge를 전부 식별했다는 뜻은 아니다. `Q_K`를 쓸 때에는 실제 body authority가 필요하다.

현재 source의 P1 식은 별도의 signed ratio다:

\[
x_C=\frac{\sigma:\sigma-\omega:\omega}{6H^2}
 +\Omega_{\rm tilt}+\Delta\Omega_k,
\quad U_\sigma=\tfrac32B_\sigma^2>0,
\quad Q_\sigma=x_C/U_\sigma.
\tag{152.22}
\]

H와 kinematic tensors의 단위는 s^-1이고 x_C, U_sigma, B_sigma, Q_sigma는 dimensionless다. Spatial contractions는 선언한 congruence의 positive spatial metric을 사용한다. `H=0`, `B_sigma=0`에서는 이 normalization의 domain이 달라진다. 실제 코드도 해당 상태를 검사하며 B_sigma=0에서 Q=None이다.

같은 S에서 numerator와 anchor를 함께 평가해야 한다. `U>=u0>0`, continuous x/U, compact S이면

\[
\sup_S Q=\inf\{q:\sup_S[x-qU]\le0\},\qquad
\inf_S Q=\sup\{q:\inf_S[x-qU]\ge0\}.
\tag{152.23}
\]

예컨대 rectangular outer ranges `x∈[-4,-1]`, `U∈[2,5]`는 ratio outer interval `[-2,-1/5]`를 준다. 두 변수의 joint corner attainability가 확인되지 않으면 이 interval을 sharp라고 하지 않는다. Q는 음수일 수 있고 shear anchor가 total x_C의 ceiling을 뜻하지 않는다.

선형 target 조건을 적용하려면 정당한 differential 또는 lifted chart가 필요하다. Tensor 좌표에서 x_C는 quadratic이다. `omega=0`에서 omega 방향의 1차 미분이 사라져도 hidden delta omega는 정확히

\[
\Delta Q_\sigma=-\frac{\delta\omega:\delta\omega}{6H^2U_\sigma}
\tag{152.24}
\]

를 만든다. Tangent 식별성만으로 finite-neighborhood physical identification을 결론내리지 않는다.

## 6. 공통 nuisance·오차·근사 범위

여러 probe에서 하나의 eta를 공유하면 `A_j v+B_j e=0`을 모든 j에 대해 같은 e로 만족해야 한다. independently free eta_j를 쓰면 각 probe의 fiber intersection이 되며 quotient가 더 커질 수 있다. 공통 nuisance 여부는 field 이름의 동일함이 아니라 source/physical calibration identity로 정한다.

예 `y1=z+eta+e1`, `y2=eta+e2`, `C=[[4,1],[1,1]]`는 zhat=y1−y2, variance=3을 준다. cross entry를 0으로 바꾸면 5가 되어 실제 precision과 다르다. 한 eta를 두 개의 free offsets로 바꾸면 target 자체가 사라진다. Missing common covariance는 수학식에 필요한 미확보 입력으로 남긴다.

Nonlinear forward model의 선언한 domain에서 whitened remainder가 uniformly delta 이하이면 triangle inequality로 `S_lin(rho−delta)⊂S_true(rho)⊂S_lin(rho+delta)`를 얻는다. PSD 모델에서는 noise-free F 식의 remainder도 별도로 제어해야 하며, nonzero exact-channel remainder를 noisy radius에만 흡수하면 안 된다. 이번 실제 FIRAS template에는 물리적 full response의 uniform bound가 공급되지 않았다.

## 7. R5 실제 응용: R151 FIRAS 고정 템플릿의 nuisance quotient

### 7.1 source와 정확한 A/B/C/target 계약

NASA LAMBDA의 공식 표는 43행·5열이며 frequency [cm^-1], monopole [MJy/sr], release residual [kJy/sr], 1-sigma [kJy/sr], modeled Galaxy [kJy/sr]를 담는다. Release residual은 2.725 K blackbody에 상대적이다. 표의 SHA256은 `df793c3dca09ebfa7dbc5aa0ec1951daa8884431bc30eff28a710d7516cf50fa`, 2388 bytes다. 공식 설명과 raw header를 2026-11-30 직접 확인했다.[NASA1,NASA2]

주파수 변환은 `nu=100 c wavenumber_cm^-1`, `1 kJy/sr=10^-23 W m^-2 Hz^-1 sr^-1`다. 모델 reference는 원본 세 `.json` 모두 `T*=2.72548 K`, order=6, center=intensity다. Planck occupation `n_P(x)=1/(exp x−1)`, `D=−x d/dx`, `p_nu=2h nu^3/(c² 10^-23)`, `x=h nu/(k_B T*)`를 쓴다.

원본 `FIRAS.npz`의 `model_native_reference_residual_kJy_sr`를 case j의 한 열 `a_j`로 두고

\[
y_i=r_i-[B_{\nu_i}(T_*)-B_{\nu_i}(2.725\,{\rm K})],
\quad A_j=a_j,
\quad L=(1)
\tag{152.25}
\]

로 정의한다. z=alpha_j는 이 저장된 template의 dimensionless amplitude다. 이는 physical cosmological parameter에 대한 derivative라는 전제를 추가하지 않은 고정-template working coordinate다. 각 case는 별도 적합한다.

\[
B_i=\left(\frac{p_i D n_P(x_i)}{T_*},\quad
p_i n_P(x_i),\quad g_i\right),
\quad C_{\rm work}=\operatorname{diag}(\sigma_i^2).
\tag{152.26}
\]

nuisance 좌표 단위는 `(K, dimensionless, dimensionless template amplitude)`다. 이 B는 `scripts/r151/firas.py`의 optional nuisance fit 열과 같다. `C_work`는 그 함수가 이미 선언한 descriptive diagonal metric이다. 공개 43×5 표가 전체 주파수 공분산을 제공한 것으로 해석하지 않는다. 따라서 반환하는 `(M^TM)^+`는 해당 working metric 아래의 curvature/variance scale이며 calibrated physical uncertainty가 아니다.

실제 `a_j`는 source의 ray별 center `a_r`와 central moments `C_kr`에 의해

\[
a_{j,i}=p_i\sum_r\bar w_r\left[
n_P(x_i e^{-a_r})-n_P(x_i)
+n_P(x_i e^{-a_r})(C_{0r,I}-1)
+\sum_{k=1}^{6}\frac{D^kn_P(x_i e^{-a_r})}{k!}C_{kr,I}
\right]
\tag{152.27}
\]

의 저장된 finite-order 결과다. `bar w=w/sum w`는 양의 native angular weights다. Raw source moments의 sign, center, order를 바꾸지 않았다. 식 (152.27)은 기기의 완전한 channel response나 remainder bound를 대신하지 않는다.

### 7.2 실제 계산 결과

Whitened nuisance 열은 단위 차이를 제거하기 위해 norm으로 scale한 후 SVD했다. Scaled singular values는
`[1.45511548838735, 0.924694278299662, 0.166070488453287]`이고 numerical rank는 3이다. Response A 자체의 norm은 보존했다. 아래 source cases는 모두 `*_actual_he30_s2048_l12_spec12_harmonic/attempt_0000`다.

| case | ||W a|| | ||Q_B^T W a|| | retained fraction | working alpha | working variance scale |
|---|---:|---:|---:|---:|---:|
| FLRW | 1.6133104103e-9 | 7.4053990719e-25 | 4.5901886114e-16 | 반환하지 않음 | 반환하지 않음 |
| VIh | 530.6844744 | 162.8257895 | 0.3068222217 | 0.002481393949 | 3.771843066e-5 |
| VIIh | 2.017721612 | 2.731206870e-4 | 1.353609365e-4 | 1482.893122 | 1.340574048e7 |

FLRW template은 nuisance 공간과 numerical precision에서 겹친다. 이를 unit-normalize하여 alpha를 계산하면 약 10^24 규모의 무의미한 coefficient가 나오므로 반환하지 않는다. 원 column을 0으로 덮어쓰지도 않는다. VIIh에서는 template norm의 약 0.0135%만 nuisance 이후 남으므로 amplitude의 working variance scale이 매우 크다. 이 두 사례는 rank와 numerical conditioning, nuisance degeneracy를 구분해야 함을 보여준다.

세 열을 진단용으로 나란히 둔 profiled matrix의 singular values는
`[162.8257894741, 3.8631173553e-6, 7.0762781704e-25]`다. 이것은 고정곡선 공간의 기하 비교다. 두 family template의 선형결합을 허용한 cosmology, family selection 또는 공통 likelihood로 쓰지 않는다.

Prototype의 roundoff guard는 실행 전에 정한 `64*max(matrix_shape)*eps` relative scale이다. 이것은 numerical alias를 숨기지 않기 위한 명시적 heuristic이며 interval-arithmetic rank certificate나 physical signal threshold가 아니다. 원래 R151 acceptance와 native tolerance는 변경하지 않았다. `fixed alpha=1`의 descriptive residual norm이 원 optional nuisance least-squares 식과 일치하는지도 직접 확인했다.

원 `.npz`의 frequency, residual, sigma, Galaxy 배열이 공식 source와 byte-level float values로 일치함을 체크했다. 결과·행렬·source hashes는 `THEORY_PROBE_RESULTS.json`, `FIRAS_WORKING_MATRICES.npz`, `SOURCE_PROVENANCE.json`에 있다. 새 p-value, physical Pi, Q_sigma, F 또는 G_F를 이 alpha로 만들지 않는다.

### 7.3 실제 관측 추론으로 확장할 때 준비할 입력

현재 bounded diagnostic에는 새 자료 다운로드가 필요하지 않았다. 관측법칙으로의 승격에는 다음 source preparation이 필요하다.

1. 같은 release/calibration/foreground 처리와 정렬된 전체 frequency covariance 또는 source-authorized common data law. 파일에 없는 off-diagonal entries는 unknown으로 남긴다.
2. 실제 FIRAS spectral response/channel window 및 단위·reference-temperature calibration. 현재 43개 nominal frequencies를 complete response로 취급하지 않는다.
3. 고정 template amplitude를 cosmological parameter로 해석하려면 실제 parameter-to-moments response, admissible parameter domain, 같은 frame/selection의 nuisance response, 필요한 native/moment remainder bound.
4. physical Q/F까지 갈 때에는 별도로 HTT-owned anchor/domain authority와 공통 state의 numerator/anchor dependence. Posterior/null Pi에는 별도의 calibrated law와 selection 규칙.

이 입력 공백은 mathematical identifiability theorem의 실패나 모든 관측에 대한 불가능성 주장이 아니다. 이번 계산은 어떤 nuisance가 실제 supplied template의 어느 성분을 제거하는지를 구체적으로 산출했다.

## 8. C 단계에 전달할 최소 구현 계약

새 모듈 후보는 첨부 계약과 같은 `htt/obsstat/physical_identifiability.py`다. 구현은 부모가 THEORY R10을 정리한 뒤 시작한다.

입력은 `A,B,y,C,L`, matrix/coordinate units, common source/frame/congruence/selection identity, nuisance-sharing identity, covariance semantics, numerical rank policy다. optional 입력은 supplied compact K 또는 ellipsoid `(c,S)`, residual radius, exact covariance-nullspace authority, forward remainder bounds다.

출력은 exact-model assumptions와 `basis=derived`를 명시한 `N`, numerical singular spectrum/rank, `target_descends`, target-kernel residual, estimable target estimate와 covariance semantics, exact constraint residual, minimum attainable residual, compatible target support/witness/dual residual, missing-input list다. 비식별 target estimate는 `None`이다. PSD covariance에서 exact-nullspace authority가 없으면 정확한 제약 모드의 물리 적용은 unresolved로 남긴다.

필수 판별 사례는 shared-nuisance variance 3, crosscov-missing rejection, singular common-mode zero-variance contrast, incompatible zero-noise row, rank-zero A/B, full nuisance span, exact boundary fiber, off-range anchor, signed negative ratio, nonorthogonal unit transformation이다. 실제 source fixture는 위 세 R151 curves와 source optional nuisance projection 동등성이다. Historical rows/gates와 unrelated canonical files는 mutation 대상이 아니다.

원래 6 paper themes에는 다음처럼 결과가 들어간다. P1은 동일 physical fiber에서 S04 target bounds, P2는 실제 mask/beam/source를 유지한 morphology-response quotient, P3는 calibrated directional response와 source covariance, P4는 V04 shared-nuisance rank, P5는 supplied family/mode response의 관측 동치, P6는 K05 및 SQ-CROSS-COV의 same-congruence physical target으로 연결된다. 이번 FIRAS source 계산은 이들 전체의 acceptance를 충족했다는 뜻이 아니라 radiative route, 특히 PHY-06의 actual working input을 추가한 것이다. 6 themes, 7 R67 axes, 7 PHY routes, 60 nodes는 별도 분류로 유지한다.

## References and provenance

- [ATT-I] 첨부 `math_identifiability/identifiability_theory.md`, SHA256 `3a6ea22d6c72f6f759e8b27a33e614ce23d0b5198d6b0a9eab13123fe01ae639`; I1–I21 및 signed-Q 보강.
- [ATT-C] 첨부 `HTT_BASE_THEORY_CONTRACTS.json`, SHA256 `2c54817e5437287c198f8e7c92888555044008d4908791040872da0831872abc`; PhysicalIdentifiability interface.
- [ATT-D10] `inputs/FRG_DAD_D10_integrated_formulation_20261130.md`, SHA256 `a5147fc7108b54140fabef61d8d0a3cc8d0e9f1187422395acbdc5610fc3653a`; §2–3 공동 witness 및 현재/미래 관측 구별.
- [NASA1] [NASA LAMBDA COBE/FIRAS CMB Monopole Spectrum description](https://lambda.gsfc.nasa.gov/product/cobe/firas_monopole_spect.html), retrieved 2026-11-30; source meaning only.
- [NASA2] [Official FIRAS monopole table v1](https://lambda.gsfc.nasa.gov/data/cobe/firas/monopole_spec/firas_monopole_spec_v1.txt), retrieved 2026-11-30; pinned bytes and original header.
- Repository consumer and stored result identities: `SOURCE_PROVENANCE.json` (current original HEAD, no remote mutation by this subtask).
