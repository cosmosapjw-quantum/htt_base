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
