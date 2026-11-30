# FRG–DAD / D6
# 관측 제약의 엔트로피, 상태 복원과 변형 응답

작성일: 2026-11-30, Asia/Seoul.

## 연구 결과와 범위

이번 연구 노드는 D5의 연산자계 관측을 상대엔트로피에 의한 상태 복원으로 발전시킨다. 핵심 결과는 일반 연산자계의 중첩 제약에도 성립하는 정확한 상대엔트로피 분해, 기준상태 변경의 보정식, BKM 변형 응답식이다. 부분대수에서는 이 구조가 조건부기대와 연결되고, 기준상태의 modular compatibility가 있을 때 Petz 복원이 관측값을 보존하는 section이 된다. D2의 재생형 symbolic pressure에는 같은 변분 구조가 나타난다.

추가로 실제 HTT 및 HyperQM 문서를 읽어 적용 대상을 고정했다. HTT의 다섯 view는 공통 법칙의 관측으로 유지한다. HyperQM 초안의 제곱근 상태 정규화와 엔트로피 소산 등식은 정확한 2×2 반례로 교정하고, 정상화된 표현과 소산식으로 대체했다.

선택한 단위는 D6 하나다. 주 정리는 유한차원 행렬대수에서 다루며, 재생형 압력은 명시한 수렴 조건 아래 별도로 다룬다. 수치해석, 물리 시뮬레이션, 저장소 구현은 이번 범위에 포함하지 않는다. D7의 무한차원 연산자·분포 실현은 다음 노드다.

이론의 주요 구성요소는 기존 정보기하와 연산자대수의 정리다. 아래에는 현재 FRG 관측 구조에 필요한 증명을 직접 적었다. 새 정리의 우선권이나 신규 strong no-go를 주장하지 않는다. 문헌 확인 범위, 직접 유도, 정확한 유한 검산, 프로젝트 적용 제안은 §13에서 구분한다.

## 1. 기준 입력과 표기

직접 다시 읽은 이전 노드의 입력은 다음과 같다.

| 입력 | 식별자 | SHA-256 |
|---|---|---|
| D5 비가환 관측 기하 보고서 | libfile_4d47e58d19c08191851a155ee54d6a13 | 558e8e0fced799d0a1786222e38a2dc3ce6b3f5577846c6d5296aee2e2335828 |
| D2 witness dynamics 보고서 | libfile_6fe404d8ae148191abac226dfd68d583 | ce9f4512c1acab501ba8e730e5589b4af39ce4b9d6ea3b22b4deeaaaa711d6f3 |

D5에서 관측공간은 곱으로 생성한 대수와 구분되는 unital operator system이다. D2에서는 실제 symbolic language와 유한 창이 허용하는 추가 경로를 구분했고, 그 차이를 재생형 pressure로 계량했다. D3의 formal deformation은 여기에서 실수 매개변수의 양성 상태족과 연결할 때만 엔트로피 미분으로 해석한다.

이하
\[
\mathcal A=M_d(\mathbb C),\qquad
\mathcal D_d=\{\rho\ge0:\operatorname{Tr}\rho=1\}
\]
로 둔다. Tr는 정규화하지 않은 보통 행렬 trace다. 모든 로그는 자연로그다.
\[
h(\rho)=-\operatorname{Tr}\rho\log\rho,\qquad
S_{\rm phys}(\rho)=k_Bh(\rho),
\]
\[
D(\rho\Vert\sigma)
=\operatorname{Tr}\rho(\log\rho-\log\sigma)
\]
이며, support inclusion이 없으면 D=+\(\infty\)다. 주요 기준상태 \(\sigma\)는 faithful, 즉 \(\sigma>0\)로 고정한다. \(\rho\) 자체는 singular여도 된다. 수학적 엔트로피는 nats, 물리적 엔트로피는 \(k_B\)의 단위를 가진다.

관측량 \(A_1,\ldots,A_r\)는 Hermitian이며
\[
\mathcal S_{\rm sa}=\operatorname{span}_{\mathbb R}\{I,A_1,\ldots,A_r\}.
\]
\(\mathcal S\)는 그 복소 선형 확장이다. 관측 사상과 feasible fiber를
\[
q_{\mathcal S}(\rho)
=(\operatorname{Tr}\rho A_i)_i,\quad
K_{\mathcal S}=q_{\mathcal S}(\mathcal D_d),\quad
\mathcal F_m=q_{\mathcal S}^{-1}(m)
\]
으로 쓴다. 관측의 diagram은 \(q_{\mathcal S}\)와 중첩 관측 사이의 restriction으로 주어진다. 아래의 variational section은 이 diagram 위에서 하나의 상태를 선택한다. 그것만으로 미분기하학의 affine/Ehresmann connection이나 물리적 채널을 정의한 것은 아니며, 각각에 필요한 추가 구조를 따로 명시한다.

## 2. D6-A: 모든 feasible fiber의 상대엔트로피 section

다음을 정의한다.
\[
\Psi_{\sigma,\mathcal S}(m)
=\arg\min_{\eta\in\mathcal F_m}D(\eta\Vert\sigma),
\qquad
P_{\sigma,\mathcal S}
=\Psi_{\sigma,\mathcal S}\circ q_{\mathcal S}.
\tag{2.1}
\]
Uniform prior \(\sigma=I/d\)이면 이 최소화는 최대 von Neumann entropy 추론과 같다.

### 2.1 존재, 유일성과 maximal support

모든 \(m\in K_{\mathcal S}\)에서 \(\mathcal F_m\)은 비어 있지 않은 compact convex set이다. Faithful \(\sigma\)에 대해 \(D(\cdot\Vert\sigma)\)는 \(\mathcal D_d\)에서 연속이며 strictly convex하므로 (2.1)은 유일한 해 \(\rho_m\)를 갖는다.

\(p_m\)을 fiber에 속하는 모든 상태의 support가 생성하는 부분공간의 projection으로 놓자. 유한차원이므로 유한 개 feasible state의 convex combination으로 support가 \(p_m\)인 상태 \(\zeta\)를 만들 수 있다. 최소점이 \(p_m\) 전체를 지지하지 않는다면
\[
\rho_\epsilon=(1-\epsilon)\rho_m+\epsilon\zeta
\]
는 여전히 feasible하고, 새로 열리는 고유값이 \(\epsilon\) 차수다. 이 고유값들은
\[
\operatorname{Tr}\rho_\epsilon\log\rho_\epsilon
-\operatorname{Tr}\rho_m\log\rho_m
=c\epsilon\log\epsilon+O(\epsilon),\qquad c>0
\]
를 주며, prior 항의 변화는 \(O(\epsilon)\)다. 작은 양의 \(\epsilon\)에서 목적함수가 감소하므로 모순이다. 따라서
\[
\operatorname{supp}\rho_m=p_m.
\tag{2.2}
\]

압축 대수 \(p_m\mathcal A p_m\)에서 \(\rho_m\)은 faithful하다. Trace와 관측값을 보존하는 Hermitian tangent의 양방향 미분이 가능하므로
\[
\log_{p_m}\rho_m-p_m(\log\sigma)p_m
\in
\operatorname{span}_{\mathbb R}
\{p_m,p_mA_1p_m,\ldots,p_mA_rp_m\}.
\tag{2.3}
\]
여기서 \(p_m(\log\sigma)p_m\)는 일반적으로
\(\log(p_m\sigma p_m)\)와 다르다. 경계에서 prior를 압축할 때도 원래 상대엔트로피의 선형항을 유지해야 한다.

### 2.2 경계까지 유효한 Pythagoras

같은 fiber의 모든 \(\eta\)는 \(\operatorname{supp}\eta\le p_m\)이고
\[
\begin{aligned}
&D(\eta\Vert\sigma)-D(\eta\Vert\rho_m)-D(\rho_m\Vert\sigma)\\
&\quad=\operatorname{Tr}(\eta-\rho_m)
 [\log_{p_m}\rho_m-p_m(\log\sigma)p_m]=0
\end{aligned}
\]
이다. 마지막 등호는 (2.3)과 동일 관측값에서 따른다. 따라서
\[
\boxed{
D(\eta\Vert\sigma)
=D(\eta\Vert\rho_m)+D(\rho_m\Vert\sigma).
}
\tag{2.4}
\]
모든 항은 유한하다. Uniform prior이면
\[
\boxed{D(\eta\Vert\rho_m)=h(\rho_m)-h(\eta).}
\tag{2.5}
\]

이것은 기존 quantum information projection 정리의 현재 관측공간에 대한 직접 유도다. Weis의 complete Pythagorean theorem 및 compressed support 결과와 대조했다.[1] 지지공간의 층을 고려하지 않고 내부 지수족 공식만 경계에 대입하는 방식은 사용하지 않는다.

## 3. D6-B: 중첩 관측의 일관된 복원과 정보 손실

고정된 상태 \(\rho\), 고정된 faithful prior \(\sigma\), 중첩된 관측공간
\[
\mathbb CI\subset\mathcal S_0\subset\mathcal S_1\subset\cdots
\]
에 대해
\[
\rho_n=P_{\sigma,\mathcal S_n}(\rho),\qquad
\Delta_n(\rho;\sigma)=D(\rho\Vert\rho_n)
\tag{3.1}
\]
을 정의한다. (2.4)로
\[
\Delta_n=D(\rho\Vert\sigma)-D(\rho_n\Vert\sigma).
\tag{3.2}
\]
또한 \(\rho_{n+1}\)은 \(n\)번째 fiber에 속하므로
\[
\boxed{
\Delta_n-\Delta_{n+1}
=D(\rho_{n+1}\Vert\rho_n)\ge0.
}
\tag{3.3}
\]
따라서
\[
\boxed{
\Delta_0
=\sum_{n=0}^{N-1}D(\rho_{n+1}\Vert\rho_n)+\Delta_N.
}
\tag{3.4}
\]
이는 일반 연산자계에서 성립한다. \(\mathcal S_n\)이 부분대수일 필요가 없다. Maximal supports는 \(p_{n+1}\le p_n\)을 만족하므로 support 때문에 무한대 항을 빼는 문제도 없다.

### 3.1 Nonlinear retraction의 tower 법칙

\(P_n=P_{\sigma,\mathcal S_n}\)라 쓰면 \(n\le m\)에서
\[
\boxed{P_nP_m=P_mP_n=P_n.}
\tag{3.5}
\]
\(P_nP_m=P_n\)은 \(P_m\)이 모든 \(\mathcal S_n\)-관측을 보존하기 때문이다. \(P_mP_n=P_n\)은 \(P_n\rho\)가 거친 fiber 전체에서 이미 최소점이고, 자신의 세밀한 관측값을 고정한 fiber는 그 부분집합이기 때문이다. 이 구조가 현재 diagram을 분할하는 일관된 variational section을 준다. 이 사상들은 일반적으로 nonlinear이다.

중첩 Gibbs family의 divergence decomposition은 이미 알려져 있다. Weis–Knauf–Ay–Zhao의 식 (10)–(12)에 직접 인접한 결과가 있으며, 그 논문의 log base 2는 여기에서 자연로그로 통일했다.[2] 이번의 역할은 D5의 관측공간에 정확한 의미를 부여하는 것이다.

### 3.2 상태별 정체와 관측공간의 안정화는 다르다

\(\Delta_n=\Delta_{n+1}\)은 \(\rho_n=\rho_{n+1}\)과 동치다. 이것만으로 뒤의 모든 단계가 같아지지는 않는다. 예를 들어
\[
\mathcal S_0=\operatorname{span}\{I\},\quad
\mathcal S_1=\operatorname{span}\{I,Z\},\quad
\mathcal S_2=\operatorname{span}\{I,Z,X\},
\]
\[
\rho=(I+rX)/2,\qquad0<r<1
\]
이면 uniform prior에서
\[
\rho_0=\rho_1=I/2,\qquad \rho_2=\rho.
\]
그러므로 \(\Delta_0=\Delta_1>0,\Delta_2=0\)이다. D5의 관측공간 생성 규칙에서 발생하는 공간 자체의 안정화와 상태별 엔트로피 정체를 구분한다.

### 3.3 D5의 관측 오차와 연결

\(\rho,\rho_n\)은 \(\mathcal S_n\)에서 일치한다. 모든 유계 Hermitian \(A\)에 대해
\[
|\operatorname{Tr}(\rho-\rho_n)A|
\le2\,\operatorname{dist}(A,\mathcal S_{n,\rm sa}).
\]
또한 자연로그 convention의 quantum Pinsker 부등식
\[
\|\rho-\rho_n\|_1\le\sqrt{2\Delta_n}
\]
과 scalar centering을 쓰면
\[
\boxed{
|\operatorname{Tr}(\rho-\rho_n)A|
\le\min\left\{
2\,\operatorname{dist}(A,\mathcal S_{n,\rm sa}),
\operatorname{osc}(A)\sqrt{\Delta_n/2}
\right\}.
}
\tag{3.6}
\]
\(\operatorname{osc}(A)=\lambda_{\max}(A)-\lambda_{\min}(A)\)다. 첫 항은 관측공간 자체의 기하, 둘째 항은 상태에 따른 정보 손실을 사용한다. \(\Delta_n\)을 관측 자료만으로 계산할 수 있다는 주장은 아니다. 참 상태 또는 그 엔트로피에 대한 추가 인증이 있어야 둘째 항을 수치적 인증량으로 사용할 수 있다.

## 4. D6-C: prior의 관측 동치와 변형 보정

### 4.1 어느 prior 변화가 복원에 보이지 않는가

동일한 \(\mathcal S\)와 faithful \(\sigma,\tau\)에 대해
\[
\boxed{
\Psi_{\sigma,\mathcal S}=\Psi_{\tau,\mathcal S}
\ \text{on }K_{\mathcal S}
\iff
\log\tau-\log\sigma\in\mathcal S_{\rm sa}.
}
\tag{4.1}
\]

충분성: 두 목적함수의 차이는
\[
D(\eta\Vert\tau)-D(\eta\Vert\sigma)
=-\operatorname{Tr}\eta(\log\tau-\log\sigma)
\]
이므로 각 fiber에서 상수다.

필요성: \(m=q_{\mathcal S}(\sigma)\)를 택하면
\(\Psi_{\sigma,\mathcal S}(m)=\sigma\). 두 selector가 같다면 \(\sigma\)는 prior \(\tau\)에 대한 동일 fiber의 최소점이기도 하다. \(\sigma>0\)이므로 압축 없는 stationarity (2.3)에서 \(\log\sigma-\log\tau\in\mathcal S_{\rm sa}\)를 얻는다.

따라서 기준상태의 관련 정보는 관측공간으로 나눈 log-prior의 동치류로 표현된다. 이 주장은 두 prior가 서로 commute한다는 가정을 요구하지 않는다.

### 4.2 단계별 prior를 바꾸면 생기는 정확한 항

이제 \(\sigma_n>0\)가 바뀌고
\(\rho_n=P_{\sigma_n,\mathcal S_n}(\rho)\)라 하자. 같은 \(\Delta_n=D(\rho\Vert\rho_n)\)에 대해
\[
\boxed{
\begin{aligned}
\Delta_n-\Delta_{n+1}
={}&D(\rho_{n+1}\Vert\rho_n)\\
&+\operatorname{Tr}[(\rho-\rho_{n+1})
(\log\sigma_{n+1}-\log\sigma_n)].
\end{aligned}}
\tag{4.2}
\]
증명은
\[
D(\rho_{n+1}\Vert\sigma_n)
=D(\rho_{n+1}\Vert\rho_n)+D(\rho_n\Vert\sigma_n)
\]
을 두 prior의 (3.2)에 대입하는 직접 전개다. Prior가 faithful하면 fiber의 maximal support는 prior와 무관하므로 경계에서도 유효하다.

\(\log\sigma_{n+1}-\log\sigma_n\in\mathcal S_{n+1,\rm sa}\)이면 보정항은 0이다. 이는 특정 \(\rho\)에 대한 필요조건은 아니다. Trace pairing이 우연히 소멸할 수도 있다. 일반적인 prior 변화에서는 \(\Delta_n\)의 단조성도 보장되지 않는다.

### 4.3 Gibbs prior에 대한 구체적 귀결

고정된 energy-valued \(H\)에 대해
\[
\sigma_\beta=e^{-\beta H}/Z_\beta,\qquad
\beta=(k_BT)^{-1}
\]
이면
\[
\log\sigma_{\beta_2}-\log\sigma_{\beta_1}
=-(\beta_2-\beta_1)H
-(\log Z_{\beta_2}-\log Z_{\beta_1})I.
\]
따라서 \(H\in\mathcal S_{\rm sa}\)이면 모든 온도의 prior가 동일한 constrained selector를 준다. 그 selector는 uniform-prior maxent selector와도 같다. 고정된 에너지 관측값에서는 prior의 Gibbs energy 항이 목적함수에 상수만 더하기 때문이다. \(\beta_1\ne\beta_2\)이고 전체 selector가 같다는 역방향 주장도 (4.1)에 의해 \(H\in\mathcal S_{\rm sa}\)와 동치다.

이것은 온도에 물리적 효과가 없다는 뜻이 아니다. 같은 기대에너지를 이미 제약한 inference 문제에서의 prior 동치다. 관측되지 않은 에너지 성분이나 온도에 따라 바뀌는 제약에는 (4.2)의 보정이 남는다.

## 5. D6-D: 부분대수의 조건부기대와 Petz 복원

### 5.1 Tracial 조건부기대

\(\mathcal B\subset M_d\)가 unital \(*\)-subalgebra이면 유일한 Tr-preserving conditional expectation \(E_{\mathcal B}\)가 있다. Hilbert–Schmidt pairing에서 자기수반이므로 이 경우에만 같은 행렬 공식이 Heisenberg UCP map과 Schrödinger CPTP map을 동시에 나타낸다.

모든 \(\rho\)에 대해
\[
\boxed{
C_{\mathcal B}(\rho)
:=
D(\rho\Vert E_{\mathcal B}\rho)
=h(E_{\mathcal B}\rho)-h(\rho).
}
\tag{5.1}
\]
Support 증명: \(p=I-\operatorname{supp}(E_{\mathcal B}\rho)\in\mathcal B\)이면
\(\operatorname{Tr}\rho p=\operatorname{Tr}(E_{\mathcal B}\rho)p=0\). Positivity에 의해 \(\rho p=0\)이므로 support inclusion이 성립한다. Logarithm이 support 위에서 \(\mathcal B\)-값이라는 사실과 trace duality가 (5.1)을 준다.

또한 \(\tau\)가 \(\mathcal B\)-값 상태이면
\[
D(\rho\Vert\tau)
=D(\rho\Vert E_{\mathcal B}\rho)
+D(E_{\mathcal B}\rho\Vert\tau).
\tag{5.2}
\]
Support 불일치에서는 양변이 \(+\infty\)인 extended equality다. 따라서 \(E_{\mathcal B}\rho\)는 \(\mathcal B\)-관측 fiber의 최대엔트로피 상태이자, \(\mathcal B\)-값 상태 \(\tau\) 중 \(D(\rho\Vert\tau)\)의 최소점이다.

Bell state, scalar algebra, computational diagonal algebra, full \(M_4\)의 사슬에서는 잔여 정보 손실이 \(\log4,\log2,0\)이고 두 단계별 감소량은 각각 \(\log2\)다.

### 5.2 임의 기준상태에 대한 DPI 손실

다른 양
\[
\mathcal L_{\mathcal B}(\rho,\sigma)
=D(\rho\Vert\sigma)
-D(E_{\mathcal B}\rho\Vert E_{\mathcal B}\sigma)
\tag{5.3}
\]
은 DPI에 의해 비음수다. 직접 전개하면
\[
\boxed{
\mathcal L_{\mathcal B}
=C_{\mathcal B}
+\operatorname{Tr}\rho
[\log(E_{\mathcal B}\sigma)-\log\sigma].
}
\tag{5.4}
\]
\(\sigma\in\mathcal B\)일 때에는 두 양이 같다. 일반적인 \(\sigma\)에서는 다르다.

예를 들어 \(Z\)-dephasing에 대해
\[
\rho=I/2,\qquad \sigma=(I+3X/5)/2
\]
이면
\[
C_{\mathcal B}(\rho)=0,\qquad
\mathcal L_{\mathcal B}(\rho,\sigma)=\log(5/4)>0.
\tag{5.5}
\]
반대로 \(\rho=\sigma\notin\mathcal B\)이면 \(\mathcal L_{\mathcal B}=0<C_{\mathcal B}\)다.

### 5.3 Petz의 등호 조건과 section 조건

\(\sigma_{\mathcal B}=E_{\mathcal B}\sigma>0\)라 하자. Restriction을 \(E_{\mathcal B}:\mathcal A\to\mathcal B\)로 보고 inherited trace를 쓰면 Petz recovery는
\[
\mathcal R_{\sigma,\mathcal B}(\tau)
=\sigma^{1/2}\sigma_{\mathcal B}^{-1/2}
\tau\sigma_{\mathcal B}^{-1/2}\sigma^{1/2},
\qquad \tau\in\mathcal B.
\tag{5.6}
\]
이는 CP이며 trace preserving이다. 후자는
\[
\operatorname{Tr}\mathcal R(\tau)
=\operatorname{Tr}\tau\,
E_{\mathcal B}(
\sigma_{\mathcal B}^{-1/2}\sigma\sigma_{\mathcal B}^{-1/2})
=\operatorname{Tr}\tau
\]
에서 확인된다. 또한 \(\mathcal R(\sigma_{\mathcal B})=\sigma\).

Petz의 기존 등호 정리를 적용하면
\[
\boxed{
\mathcal L_{\mathcal B}(\rho,\sigma)=0
\iff \mathcal R_{\sigma,\mathcal B}(E_{\mathcal B}\rho)=\rho.
}
\tag{5.7}
\]
복원에서 등호로 가는 방향은 DPI를 양방향으로 적용하면 된다. 역방향은 substantive external theorem으로 채택했다.[4,5] Faithful \(\sigma\)를 유지하므로 inverse-support ambiguity가 없다.

단, (5.7)은 모든 관측값에 대한 section을 뜻하지 않는다. (5.5)의 qubit에서 \(\tau_z=(I+zZ)/2\)에 대해
\[
\sigma^{1/2}=(3I+X)/(2\sqrt5),\qquad
\mathcal R(\tau_z)
=\tfrac12(I+\tfrac35X+\tfrac45zZ).
\tag{5.8}
\]
그러므로 \(E_{\mathcal B}\mathcal R(\tau_z)=\tau_{4z/5}\).

유한차원의 정확한 section 조건은
\[
\boxed{
E_{\mathcal B}\mathcal R_{\sigma,\mathcal B}
=\mathrm{id}_{\mathcal B}
\iff
\sigma^{it}\mathcal B\sigma^{-it}=\mathcal B
\quad(t\in\mathbb R).
}
\tag{5.9}
\]
이는 \(\sigma\)-preserving conditional expectation의 존재와도 동치다. Carlen–Vershynina Theorems 4.1/4.3의 유한차원 Takesaki 조건과 대조했다.[5]

### 5.4 유한차원에서의 직접 구조 증명

\[
\mathcal H=\bigoplus_j\mathcal H_j^L\otimes\mathcal H_j^R,\qquad
\mathcal B=\bigoplus_jM_{a_j}\otimes I_{b_j}
\]
로 쓰자. (5.9)의 조건은
\[
\sigma=\bigoplus_jp_j\sigma_j^L\otimes\sigma_j^R
\tag{5.10}
\]
라는 faithful product-block 형식과 동치다.

Petz의 adjoint
\[
\mathcal A_\sigma(X)=
\sigma_{\mathcal B}^{-1/2}
E_{\mathcal B}(\sigma^{1/2}X\sigma^{1/2})
\sigma_{\mathcal B}^{-1/2}
\]
는 UCP다. Section 조건은 \(\mathcal A_\sigma\)가 \(\mathcal B\)를 점별 고정한다는 것과 같다. 이때 \(\mathcal B\)는 multiplicative domain에 들어가므로 \(\mathcal A_\sigma\)는 \(\mathcal B\)-bimodule conditional expectation이다. 또한 \(\operatorname{Tr}\sigma\mathcal A_\sigma(X)=\operatorname{Tr}\sigma X\).

모든 \(\mathcal B\)-bimodule expectation은 중심의 off-diagonal block을 없애고, 각 block에서
\[
F(X)_j=(\mathrm{id}\otimes\varphi_j)(P_jXP_j)\otimes I_{b_j}
\]
꼴이다. \(\sigma\)-preservation은 중심 사이의 coherence를 없애고 각 diagonal density를 left marginal과 \(\varphi_j\)의 density의 tensor product로 강제한다. 이것이 (5.10)이다. 반대로 product-block 상태를 (5.6)에 넣으면 section임이 직접 확인된다.

Product blocks는 modular invariance를 준다. 역으로 modular flow는 유한 중심 projection들을 연속적으로 permute할 수 없으므로 각 block을 보존한다. 한 block에서 \([\log\sigma_j,\cdot]\)가 \(M_{a_j}\otimes I\)를 보존하면 해당 matrix-algebra derivation은 inner이므로
\[
\log\sigma_j=K_j\otimes I+I\otimes L_j.
\]
Exponentiation이 product form을 준다.

이 호환 조건 아래
\[
\widehat\rho=F_\sigma^\dagger(\rho)
=\bigoplus_jq_j\otimes\sigma_j^R,\qquad
q_j=\operatorname{Tr}_R(P_j\rho P_j)
\tag{5.11}
\]
는 \(\rho\)와 동일한 \(\mathcal B\)-관측을 갖고, 그 fiber에서 \(D(\cdot\Vert\sigma)\)를 최소화한다. 이유는 support 위에서 \(\log\widehat\rho-\log\sigma\in\mathcal B\)이기 때문이다. 따라서
\[
\mathcal L_{\mathcal B}(\rho,\sigma)
=D(\rho\Vert\widehat\rho),\qquad
\widehat\rho=\mathcal R_{\sigma,\mathcal B}(E_{\mathcal B}\rho).
\tag{5.12}
\]
이 경우 상대엔트로피 section이 linear CP 구현을 갖는다.

### 5.5 Trace multiplicity

같은 block 표기에서
\[
E_{\mathcal B}\rho=\bigoplus_jq_j\otimes I_{b_j}/b_j.
\]
추상적 restriction density \(q_j\)와 ambient density \(q_j\otimes I/b_j\)를 구별해야 한다.
\[
D(E_{\mathcal B}\rho\Vert E_{\mathcal B}\sigma)
=\sum_j\operatorname{Tr}q_j(\log q_j-\log r_j)
\]
에서는 \(b_j\)가 상쇄되지만,
\[
h(E_{\mathcal B}\rho)
=-\sum_j\operatorname{Tr}q_j\log q_j
+\sum_j(\operatorname{Tr}q_j)\log b_j
\tag{5.13}
\]
에서는 남는다. 따라서 absolute entropy의 표현을 Morita-invariant 값처럼 취급하지 않는다.

## 6. D6-E: section의 양성성, CP와 연속성

### 6.1 D5의 qubit section은 positive지만 CP가 아니다

\(\mathcal S=\operatorname{span}\{I,X,Z\}\), uniform prior에서
\[
P(\rho)
=\frac{I+xX+zZ}{2}
=\frac{\rho+\rho^{\mathsf T}}2
\]
이다. Qubit entropy는 Bloch radius의 감소함수이므로 관측되지 않은 \(y\)를 0으로 만드는 것이 유일한 maxent 선택이다.

이 선형 map의 normalized Choi matrix는
\[
J_P=
\begin{pmatrix}
1/2&0&0&1/4\\
0&0&1/4&0\\
0&1/4&0&0\\
1/4&0&0&1/2
\end{pmatrix},
\]
\[
\boxed{\operatorname{spec}(J_P)=\{3/4,1/4,1/4,-1/4\}.}
\tag{6.1}
\]
따라서 이 section은 positive, trace preserving이며 smooth하지만 물리적 quantum channel은 아니다. 일반 section은 선형성조차 갖지 않는다. 예컨대 \(M_3\)에서 \(\operatorname{diag}(0,1,2)\)의 평균만 관측하면 평균 0과 2는 각각 pure endpoint state를 선택하고, 평균 1은 \(I_3/3\)을 선택한다.

### 6.2 Qutrit 경계의 정확한 불연속

\[
A=X\oplus0,\qquad B=Z\oplus1=\operatorname{diag}(1,-1,1)
\tag{6.2}
\]
를 관측하자. Moment set은 unit disk다. Qubit block의 disk와 scalar block의 점 \((0,1)\)의 convex hull이 같은 disk이기 때문이다.

\(m_\phi=(\sin\phi,\cos\phi)\), \(\phi\ne0\pmod{2\pi}\)에서 supporting observable
\[
H_\phi=\sin\phi A+\cos\phi B
\]
의 spectrum은 \(\{1,-1,\cos\phi\}\)다. 최대고유값이 simple이므로 유일한 compatible state는
\[
P_\phi=
\frac{I_2+\sin\phi X+\cos\phi Z}{2}\oplus0.
\tag{6.3}
\]
그런데 \(m_0=(0,1)\)의 fiber는 \(\operatorname{span}\{e_1,e_3\}\) 위의 모든 density matrices이고 maxent state는
\[
\rho_*=\operatorname{diag}(1/2,0,1/2).
\]
\[
P_\phi\longrightarrow\operatorname{diag}(1,0,0),\qquad
\left\|\lim_{\phi\to0}P_\phi-\rho_*\right\|_1=1.
\tag{6.4}
\]
Optimized entropy도 \(0\)에서 \(\log2\)로 뛴다. Entropy가 상태공간에서 연속이라는 사실과 모순되지 않는다. 여기에서 불연속인 것은 제약에 의존하는 maximizing state다.

이 예는 Weis의 Staffelberg 계열 예를 unitary 회전한 것이다.[3] Full \(M_3\)에서는 \(e_1/e_3\) coherence도 fiber에 포함되며, reduced algebra에서의 단순 선분 그림과 구별했다. 두 내부 Gibbs 경로 \(K=tB\)와 \(K=t^2A+t^3B\)도 같은 경계 moment에 접근하면서 각각 \(\rho_*\), \(|e_1\rangle\langle e_1|\)로 간다. 후자는
\[
t^2\sqrt{1+t^2}-t^3
=\frac{t}{\sqrt{1+t^{-2}}+1}\to\infty
\]
라서 scalar Gibbs weight가 사라지는 것으로 확인된다.

따라서 변형 응답은 faithful interior 또는 별도로 제어한 support stratum에서 다룬다. 단순히 fiber가 비어 있지 않고 유일한 selector가 있다는 사실로 전체 연속성을 결론내릴 수 없다.

## 7. D6-F: BKM Hessian과 움직이는 제약의 정확한 응답

\(m\in\operatorname{ri}K_{\mathcal S}\)에서 affine dependencies를 제거하면
\[
\rho_\theta=\exp(K_\theta-\psi(\theta)I),\quad
K_\theta=\log\sigma+\sum_i\theta_iA_i,
\]
\[
\psi(\theta)=\log\operatorname{Tr}e^{K_\theta},\qquad
m_i=\partial_i\psi.
\tag{7.1}
\]
존재와 full support, (2.3)이 이 표현의 전사성을 주고 아래 positive Hessian이 국소 가역성을 준다. Strict convexity가 injectivity를 주어 \(\theta\mapsto m\)는 relative interior로의 real-analytic chart다.[1]

Duhamel 식
\[
\frac d{ds}e^{K_s}
=\int_0^1e^{(1-u)K_s}\dot K_se^{uK_s}\,du
\]
에서
\[
\Omega_\rho(B)=\int_0^1\rho^{1-u}B\rho^u\,du,\qquad
\widetilde B=B-\langle B\rangle_\rho I
\]
를 정의하면
\[
\dot\rho=\Omega_\rho(\widetilde{\dot K}).
\tag{7.2}
\]
따라서 susceptibility는
\[
\boxed{
G_{ij}=\partial_i\partial_j\psi
=g_\rho(A_i,A_j),\quad
g_\rho(A,B)
=\int_0^1\operatorname{Tr}
(\rho^{1-u}\widetilde A\rho^u\widetilde B)\,du.
}
\tag{7.3}
\]
Hermitian 입력에서 실수 대칭이며, \(I,A_i\)가 실수 선형 독립이면 \(G>0\)다. \(\rho=\operatorname{diag}(p_a)\)인 기저에서 kernel은
\[
L(p_a,p_b)=
\begin{cases}
(p_a-p_b)/(\log p_a-\log p_b),&p_a\ne p_b,\\
p_a,&p_a=p_b
\end{cases}
\]
라는 logarithmic mean이다. 이는 observable/logarithmic tangent 표현의 BKM pairing이다. Density tangent metric에는 \(\Omega_\rho^{-1}\)가 들어간다.[6]

이제 prior, 관측량, 목표 관측값을 동시에 \(s\)로 변형하자.
\[
B_s=\partial_s\log\sigma_s+\sum_j\theta_j\partial_s A_j,\qquad
b_i=\langle\partial_s A_i\rangle_{\rho_s}+g_{\rho_s}(A_i,B_s).
\]
그러면 정확히
\[
\boxed{G\dot\theta=\dot m-b,}
\tag{7.4}
\]
\[
\boxed{
\dot\rho=
\Omega_\rho\!\left(
B_s+\sum_j\dot\theta_jA_j
-\left\langle B_s+\sum_j\dot\theta_jA_j\right\rangle_\rho I
\right).
}
\tag{7.5}
\]
여기서 \(\partial_s\log\sigma_s\)는 Fréchet derivative다. 일반적으로 \(\sigma_s^{-1}\dot\sigma_s\)가 아니다. Faithfulness, independent observable rank, 미분가능성이 유지되는 구간의 식이다.

고정 prior와 관측량에서 최소 상대엔트로피 \(I(m)=D(\rho_m\Vert\sigma)\)는
\[
\nabla_mI=\theta,\qquad \nabla_m^2I=G^{-1}.
\tag{7.6}
\]
따라서 physical maxent entropy의 moment Hessian은 uniform prior에서 \(-k_BG^{-1}\)다. Moving-data envelope는
\[
\dot I=
\sum_i\theta_i(\dot m_i-\langle\dot A_i\rangle)
-\langle\partial_s\log\sigma_s\rangle.
\tag{7.7}
\]

단위: \(K,\psi\)는 무차원이고 \(\theta_i\)는 \(A_i\) 단위의 역수다. \(G_{ij}\)는 \(A_iA_j\)의 단위를 가진다. \(s\)는 physical time일 필요가 없으며, 온도·scale·cut·coupling 등 선언한 매개변수다.

### 7.1 일반 covariance와의 구별

\[
\rho_b=e^{bZ}/(2\cosh b),\qquad
\psi(a,b)=\log[2\cosh\sqrt{a^2+b^2}]
\]
에 대해 \(a=0\)에서
\[
\boxed{
G=
\begin{pmatrix}
\tanh b/b&0\\
0&\operatorname{sech}^2b
\end{pmatrix}.
}
\tag{7.8}
\]
반면 ordinary symmetric covariance에서 \(\operatorname{Var}(X)=1\)이다. \(b\to0\)에서는 둘이 일치한다. \([A_i,\rho]=0\)이면 (7.3)이 ordinary covariance로 환원되지만, 비가환 경우에는 BKM response와 HTT의 표본 covariance를 동일시하지 않는다.

D3의 formal algebra deformation을 이 식에 넣으려면 실제 \(*\)-구조, 양의 상태, 로그의 정의역을 가진 analytic family를 먼저 주어야 한다. \(k[[\epsilon]]\)의 formal coefficient만으로 양성성, faithful density, 물리적 entropy가 정해지지는 않는다. 현재의 구체적인 연결은 \(A_i(s),\sigma_s,m(s)\)가 선언된 실제 행렬족일 때 (7.4)–(7.7)을 사용하는 것이다.

## 8. D6-G: D2 symbolic pressure의 변분·응답 구조

양의 정수 재생길이 \(\ell\in\mathcal L\), 실수 reward vector \(c_\ell\), 매개변수 \(\theta\)에 대해
\[
\sum_{\ell\in\mathcal L}
\exp[\theta\cdot c_\ell-\mathcal P(\theta)\ell]=1
\tag{8.1}
\]
인 유한 pressure branch를 택한다. 유한 \(\mathcal L\)에서는 자동이고, 무한 집합에서는 이 branch의 근방에서 두 번 미분한 합이 절대·국소균등 수렴한다고 가정한다. 특히 \(\ell,c_\ell\)의 필요한 exponential moments와 유한한 평균길이를 요구한다.
\[
p_\theta(\ell)=e^{\theta\cdot c_\ell-\mathcal P(\theta)\ell},
\qquad \mu_\ell=E_\theta[\ell]>0.
\]

정규화를 미분하면
\[
\boxed{\partial_i\mathcal P=\frac{E_\theta[c_i]}{\mu_\ell}.}
\tag{8.2}
\]
\(v_i=\partial_i\mathcal P\)라 놓고 다시 미분하면
\[
\boxed{
\partial_i\partial_j\mathcal P
=\frac{
E_\theta[(c_i-\ell v_i)(c_j-\ell v_j)]
}{\mu_\ell}\succeq0.
}
\tag{8.3}
\]
증명: \(E(c_i-\ell v_i)=0\)를 미분하면
\[
0=E[(c_i-\ell v_i)(c_j-\ell v_j)]
-\mu_\ell\,\partial_jv_i.
\]
Hessian의 null direction \(a\)는 \(a\cdot c_\ell=(a\cdot v)\ell\)가 \(p_\theta\)-a.s. 성립하는 방향이다. 즉 reward가 길이에 비례하는 변형에서는 조성 정보가 추가되지 않는다.

동일 support의 두 매개변수에 대해
\[
\boxed{
\frac{D(p_\theta\Vert p_\phi)}{E_\theta\ell}
=\mathcal P(\phi)-\mathcal P(\theta)
-\nabla\mathcal P(\theta)\cdot(\phi-\theta).
}
\tag{8.4}
\]
이는 log likelihood ratio를 평균내는 직접 계산이다. 우변은 pressure의 Bregman divergence다. 여기서 좌변은 재생 블록당 KL을 평균 symbol 길이로 나눈 정확한 양이다. 일반 무한 재생과정의 finite-window KL rate와의 극한 교환은 별도의 boundary integrability 조건을 요구하며, 이번 결과에 자동으로 포함하지 않는다.

### 8.1 선언한 재생 통계모형의 정확한 변분식

유한한 평균길이·entropy·reward를 가지며 \(q\ll p_\theta\)인 블록 법칙 \(q\)에 대해
\[
\frac{D(q\Vert p_\theta)}{E_q\ell}
=\mathcal P(\theta)
-\frac{H(q)+\theta\cdot E_qc}{E_q\ell}\ge0.
\]
따라서 \(p_\theta\) 자체가 이 유한성 조건을 만족하면
\[
\boxed{
\mathcal P(\theta)
=\sup_q\frac{H(q)+\theta\cdot E_qc}{E_q\ell}.
}
\tag{8.5}
\]
Entropy 단위는 nats/symbol이다. 이것으로 symbolic pressure를 단순 비유 없이 변분 문제에 연결한다.

D2의 ghost reward \(g_\ell\in\{0,1\}\)를 쓰면 \(c=g,\theta=\tau\)이고
\[
\mathcal P_n'=\frac{Eg}{E\ell},\quad
\mathcal P_n''=\frac{E(g-\ell\mathcal P_n')^2}{E\ell},
\]
\[
h(\Sigma_n)-h(\Sigma)
=\int_{-\infty}^{0}\mathcal P_n'(\tau)\,d\tau.
\tag{8.6}
\]
이는 D2의 기존 결과를 재사용한 것이다.

### 8.2 실제 에너지를 선언했을 때

블록 에너지 \(E_\ell\)와 고정 \(T>0\)를 추가하여 weight를 \(e^{-\beta E_\ell-\mathcal P\ell}\)로 정하면
\[
\mathfrak F_T(q)
=\frac{E_qE_\ell-k_BT\,H(q)}{E_q\ell}
\]
는 energy/symbol이고 (8.5)에서
\[
\inf_q\mathfrak F_T(q)=-k_BT\,\mathcal P.
\tag{8.7}
\]
특히 ghost penalty \(E_\ell=e\,g_\ell\), \(e\ge0\), \(\tau=-e/(k_BT)\)를 선언하면
\[
\mathfrak U=e\,\mathcal P'(\tau),\quad
\mathfrak S=k_B[\mathcal P(\tau)-\tau\mathcal P'(\tau)],\quad
\mathfrak F=-k_BT\,\mathcal P(\tau),
\]
\[
\frac{\partial\mathfrak F}{\partial e}=\mathcal P'(\tau),\qquad
\frac{\partial^2\mathfrak F}{\partial e^2}
=-\beta\mathcal P''(\tau)\le0.
\tag{8.8}
\]
이것은 이번에 명시적으로 추가한 재생 통계모형이다. 기존 실제 물리계의 Hamiltonian을 확인했다는 주장은 아니다. D2의 entropy gap, D5의 contextual fraction, D6의 \(\Delta_n\), 동역학적 entropy production은 정의역과 역할을 유지한다.

## 9. D6-H: 통계물리의 자유에너지와 stationary QMS

Energy-valued \(H=H^\dagger\), 고정 \(T>0\),
\[
\gamma_\beta=e^{-\beta H}/Z,\qquad
\beta=(k_BT)^{-1},\qquad
\mathcal F_T(\rho)=\operatorname{Tr}\rho H-k_BT\,h(\rho)
\]
를 선언하면
\[
\boxed{
\mathcal F_T(\rho)-\mathcal F_T(\gamma_\beta)
=k_BT\,D(\rho\Vert\gamma_\beta).
}
\tag{9.1}
\]
Gibbs prior에 대한 (2.4)는 동일 관측 fiber에서
\[
\boxed{
\mathcal F_T(\rho)-\mathcal F_T(\rho_n)
=k_BT\,D(\rho\Vert\rho_n).
}
\tag{9.2}
\]
를 준다. 따라서 \(\rho_n\)는 constrained free-energy minimizer다. Uniform prior를 쓰면서도 이 해석을 원하면 에너지 관측 \(H\in\mathcal S_n\) 등의 조건이 필요하다.

이제 실제 CPTP semigroup \(\Lambda_t\)와
\(\Lambda_t(\gamma_\beta)=\gamma_\beta\)를 추가하자. Semigroup property와 DPI로
\[
D(\Lambda_{t+s}\rho\Vert\gamma_\beta)
\le D(\Lambda_t\rho\Vert\gamma_\beta).
\]
Faithful \(\rho_t\)에서
\[
\boxed{
\dot\Sigma_{\rm rel}
:=-k_B\frac d{dt}D(\rho_t\Vert\gamma_\beta)
=-k_B\operatorname{Tr}
\mathcal L_*(\rho_t)(\log\rho_t-\log\gamma_\beta)
\ge0.
}
\tag{9.3}
\]
이는 finite-dimensional DPI로 직접 얻는 Spohn형 소산식이다.[7] 이 단조성 자체에는 detailed balance가 필요하지 않다.

고정 \(H,T\)에서 \(\dot Q=\operatorname{Tr}H\dot\rho\)라는 heat bookkeeping이 적절한 물리모형이면
\[
\dot\Sigma_{\rm rel}=\dot S_{\rm phys}-\dot Q/T,\qquad
-\dot{\mathcal F}_T=T\dot\Sigma_{\rm rel}.
\tag{9.4}
\]
Hamiltonian contribution \(-i[H,\rho]/\hbar\)는 \([H,\gamma_\beta]=0\) 아래에서 (9.3)에 기여하지 않는다. 시간 의존 \(H,T\)에는 work와 reference derivative 항을 포함해야 한다.

관측 filtration의 \(n\), 변형 매개변수 \(s\), QMS의 physical time \(t\)는 서로 다른 변수다. \(\beta\)는 energy\(^{-1}\), 통상적인 Gibbs imaginary-time 길이는 \(\hbar\beta\)다. KMS Hilbert 공간에서 QMS의 positive generator \(-\mathcal L\)는 time\(^{-1}\) 단위를 가진다. 이를 energy operator로 쓰려면 \(\hbar\)를 곱하는 단위 선택을 명시해야 하며, 그 operator를 원래 system Hamiltonian과 동일시하는 별도 dilation 주장은 이번에 도출하지 않았다.

## 10. D6-I: 실제 HyperQM 초안의 국소 교정과 구성적 대체

원문은 advanced_1.txt, libfile_f008c00490408191b07c492356b84f0c, backing file_00000000d19471f8b3f0c4402c50f950, 240291 bytes다. 저장일은 2026-06-07이며 별도의 저자 version 번호는 반환되지 않았다. §5–6의 관련 내용을 읽었다. 별도 초안 “(new) Extension of Wick Rotation to Quantum Thermodynamics - Towards a Framework for Hyper-Quantum Mechanics.txt”의 §5도 agent가 대조했다. 이 절의 교정은 원문 파일을 편집한 것이 아니라 D6에서 재사용할 수학적 계약을 수정한 것이다.

### 10.1 KMS 내적에서의 상태벡터

원문 §6.2는
\[
\langle X,Y\rangle_{\sigma,\mathrm{KMS}}
=\operatorname{Tr}(\sigma^{1/2}X^\dagger\sigma^{1/2}Y),
\qquad
\rho=\sigma^{1/2}f\sigma^{1/2}
\]
에서 \(\xi_\rho=\sqrt f\)의 norm이 1이라고 한다. 그러나
\[
\sigma=\operatorname{diag}(3/4,1/4),\qquad
f=I+\tfrac35X,\qquad
\sqrt f=(3I+X)/\sqrt{10}
\]
이면
\[
\boxed{
\operatorname{Tr}\sigma f=1,\qquad
\|\sqrt f\|_{\sigma,\mathrm{KMS}}^2
=\frac{18+\sqrt3}{20}<1.
}
\tag{10.1}
\]
Trace cyclicity가 비가환 인자의 교환을 허용하지 않는 것이 구체적인 원인이다.

정확한 대체는 다음이다.
\[
U_\sigma(X)=\sigma^{1/4}X\sigma^{1/4}.
\]
이는 KMS Hilbert 공간에서 Hilbert–Schmidt 공간으로 가는 unitary이다. 실제로
\[
\operatorname{Tr}[U_\sigma(X)^\dagger U_\sigma(Y)]
=\langle X,Y\rangle_{\sigma,\mathrm{KMS}}.
\]
따라서
\[
\boxed{
\xi_\rho=\sigma^{-1/4}\rho^{1/2}\sigma^{-1/4},\quad
\pi_\sigma(a)X=\sigma^{-1/4}a\sigma^{1/4}X
}
\tag{10.2}
\]
로 두면
\[
\|\xi_\rho\|_{\sigma,\mathrm{KMS}}=1,\qquad
\langle\xi_\rho,\pi_\sigma(a)\xi_\rho\rangle_{\sigma,\mathrm{KMS}}
=\operatorname{Tr}\rho a,\qquad \xi_\sigma=I.
\tag{10.3}
\]
이는 Hilbert–Schmidt standard form의 left multiplication을 unitary transport한 정확한 \(*\)-representation이다. 제곱근 상태벡터의 시간발전은 일반적으로 nonlinear이므로 QMS의 선형 Hilbert implementation과 별도로 다룬다.

### 10.2 Square-root Dirichlet equality의 반례

원문 §6.3의 “Entropy production as Dirichlet form”은 일반 KMS-symmetric QMS에
\[
-\frac d{dt}D(\rho_t\Vert\sigma)
=4\mathcal E_\sigma(\sqrt{f_t})
\tag{10.4}
\]
를 주장한다. 다음 primitive tracial qubit에서 이미 거짓이다.
\[
\sigma=I/2,\quad
\rho=\operatorname{diag}(3/4,1/4),\quad
\mathcal L_*(\rho)
=2\gamma(\operatorname{Tr}\rho\,I/2-\rho),\quad \gamma>0.
\]
\(\gamma\)는 time\(^{-1}\)이고
\[
f=\operatorname{diag}(3/2,1/2),\qquad
\mathcal E_\sigma(g)=-\operatorname{Tr}\sigma g\mathcal L(g).
\]
직접 계산은
\[
\boxed{
-\dot D=\frac{\gamma}{2}\log3,\qquad
4\mathcal E_\sigma(\sqrt f)=\gamma(4-2\sqrt3).
}
\tag{10.5}
\]
를 준다. 두 값은 같지 않으며 첫째가 더 크다.

고전 reversible jump process의 정확한 식은
\[
-\dot D=\mathcal E(f,\log f)\ge4\mathcal E(\sqrt f).
\tag{10.6}
\]
부등식의 점별 근거는
\[
(a-b)(\log a-\log b)\ge4(\sqrt a-\sqrt b)^2.
\]
\(t=\sqrt{a/b}>1\)에서
\[
\frac d{dt}\left[\log t-\frac{2(t-1)}{t+1}\right]
=\frac{(t-1)^2}{t(t+1)^2}>0
\]
이고 \(t=1\)의 값이 0이므로 strictness도 확인된다. 일반 양자모형에는 (9.3)을 정확한 소산식으로 사용한다. Diffusion의 chain rule에서 가능한 등식을 일반 jump/quantum generator로 옮기지 않는다.

### 10.3 Gradient-flow 가정의 정확한 선택

KMS, GNS, BKM pairings를 구분한다.
\[
\langle A,B\rangle_{\sigma,\rm GNS}
=\operatorname{Tr}\sigma A^\dagger B,
\]
\[
\langle A,B\rangle_{\sigma,\rm KMS}
=\operatorname{Tr}\sigma^{1/2}A^\dagger\sigma^{1/2}B,
\]
\[
\langle A,B\rangle_{\sigma,\rm BKM}
=\int_0^1\operatorname{Tr}\sigma^{1-u}A^\dagger\sigma^uB\,du.
\]
Carlen–Maas의 gradient-flow theorem은 선언한 detailed-balance 조건과 생성자 의존 metric을 쓴다. 그 Appendix B에는 KMS-symmetric이지만 GNS-symmetric이 아닌 semigroup의 구성이 있다.[8]

더 정확한 채택 조건은 Brooks–Maas 2024 Theorem 1.2다.[9] 유한차원 ergodic QMS, faithful stationary \(\sigma\) 아래
\[
\boxed{
\mathcal L\text{의 }\sigma\text{-BKM selfadjointness}
\iff
\dot\rho=\mathcal L^\dagger\rho\text{가 }D(\rho\Vert\sigma)
\text{의 어떤 smooth Riemannian gradient flow}.
}
\tag{10.7}
\]
이는 외부 정리를 조건 그대로 채택한 것이다. 존재하는 동역학적 metric을 (7.3)의 정적 susceptibility나 raw KMS 내적과 동일시하지 않는다. Entropy에 기여하지 않는 Hamiltonian skew part가 있더라도 전체 벡터장이 gradient flow라는 결론은 따로 필요하다.

원문 §5의 두 국소 증명 문제도 수정한다. 첫째, primitive 수렴에서 lower semicontinuity만으로 \(D\to0\)를 결론내리던 부분은 finite-dimensional faithful-reference continuity로 바꾼다. 둘째, 로그 미분식에는 평가 시점의 \(\rho_t>0\) 또는 별도의 support/right-derivative 분석을 명시한다. 보존되는 결과는 stationary QMS의 DPI 단조성, 고정 Gibbs reference의 free-energy identity, 올바르게 정의한 KMS Hilbert realization이다.

## 11. D6-J: HTT의 다섯 view와 정보 손실

### 11.1 실제 문서로 확인한 의미

2026-10-26의 HTT_INTEGRATED_V15.pdf p.10과 2026-11-23의 DP_MZ_Parameter_Response_Research §8을 직접 읽었다.[U1,U2] 현재 repository HEAD를 확인한 것은 아니며, 아래는 날짜가 있는 문서의 정의다.

| View | 유지하는 의미 | D6 연결 |
|---|---|---|
| \(x\) | sample-by-functional tensor/field carrier, frame·units 유지 | 기대관측량의 score/BKM response와 실제 관측사상 norm |
| \(Q\) | 선언한 body의 gauge/margin | 기존 \(q[x]\)의 tangent와 Lipschitz/퇴화 조건 |
| \(\Pi_\phi(c\mid\eta,L)\) | matched law의 strict exceedance surface | 법칙 변화와 threshold 변화의 분해 |
| \(F_{\rm cert}\) | \(x_C/U\), certified normalized diagnostic | 기존 인증·정규화 의미 유지 |
| \(F_{\rm sup}\) | directional support utilization | 실제 support/body 변형을 포함한 미분 |
| \(F_\nu\) | 별도 선언한 \(\nu\), support 아래의 occupancy | measure response와 event-boundary 항 |
| \(G_F\) | cross-depth dependence를 보존하는 structured path/transport | 같은 joint law의 depth 간 covariance와 정보 손실 |

다섯 view는 richer carrier와 한 법칙에서 나오는 관측이다. 이름이 다섯 개라는 이유로 다섯 independent likelihood로 곱하지 않는다. 특히 \(G_F\)를 BKM metric의 새로운 이름으로 바꾸지 않는다.

### 11.2 기존 score 응답의 비가환 확장

공통 dominating measure 아래 \(p_s\), score \(u_s=\partial_s\log p_s\), 적절한 dominated differentiation을 가정하면
\[
\frac d{ds}E_s[A_s]
=E_s[\partial_sA_s]+\operatorname{Cov}_s(A_s,u_s).
\tag{11.1}
\]
이는 실제 DP_MZ 보고서의 식과 같다.[U2] Noncommutative family에서는 (7.2)에 의해
\[
\boxed{
\frac d{ds}\langle A_s\rangle
=\langle\partial_sA_s\rangle
+g_{\rho_s}(A_s,\partial_sK_s).
}
\tag{11.2}
\]
가 정확한 대응식이다. 가환 경우에 (11.1)로 환원된다.

### 11.3 관측으로 버리는 Fisher 정보

고정된 statistic \(T:\Omega\to Y\), 정칙한 dominated model \(p_\theta>0\), square-integrable score vector \(u_\theta=\nabla_\theta\log p_\theta\)를 가정한다. Pushforward law의 score는
\[
u_\theta^T(y)=E_\theta[u_\theta\mid T=y].
\]
미분과 적분을 교환한 test-function identity가 이를 준다. Total covariance로
\[
\boxed{
\mathcal J_\theta-\mathcal J_\theta^T
=E_\theta[\operatorname{Cov}(u_\theta\mid T)]\succeq0.
}
\tag{11.3}
\]
국소 KL Taylor 전개가 정당한 모델에서는 관측 전후의 KL 손실이
\[
\tfrac12\,\delta\theta^\mathsf T
(\mathcal J_\theta-\mathcal J_\theta^T)\delta\theta
+o(\|\delta\theta\|^2)
\]
로 시작한다. 이는 local information loss다. Fisher 손실이 0이라는 사실만으로 전역 statistical sufficiency를 결론내리지는 않는다. Pollard는 바로 이 차이를 다루며 conditional-score 표현을 증명한다.[10]

HTT에는 \(T=(x,Q,\Pi,F,G_F)\)의 실제 jointly defined map을 사용하는 것이 적절하다. 개별 view의 정보를 더하기 전에 중복된 score 성분과 cross-depth dependence를 유지한다. \(T_\theta\) 자체가 변하면 (11.3)의 fixed-statistic 계약을 그대로 적용하지 않고, (11.1)의 직접 미분과 아래 경계항을 추가한다.

### 11.4 정보 손실과 사건 경계의 오차를 분리

동일한 latent measurable space의 두 법칙 \(P,Q\)에 대해 \(D_{\rm KL}(P\Vert Q)\le\epsilon\)이면
\[
\operatorname{TV}(P,Q)\le\sqrt{\epsilon/2}.
\]
같은 event이면 이 값이 확률 오차를 제한한다. Event functions도 바뀌고 \(\|f-\widehat f\|_\infty\le\delta\)이면 symmetric difference가 boundary band 안에 있으므로
\[
\boxed{
|P(f>0)-Q(\widehat f>0)|
\le\sqrt{\epsilon/2}+Q(|\widehat f|\le\delta).
}
\tag{11.4}
\]
이 식은 법칙 손실과 event 이동을 분리한다. 기존 HTT Auxiliary 보고서의 threshold-band 계약과 호환된다.[U3]

정칙한 연속 event surface에서는
\[
\frac d{ds}P_s(f_s>0)
=E_s[\delta(f_s)\partial_sf_s]
+\operatorname{Cov}_s(1_{\{f_s>0\}},u_s).
\tag{11.5}
\]
첫 항은 coarea boundary integral의 약기다. \(\Pi_s=P_s(T_s>t_s)\)에는 \(f_s=T_s-t_s\)를 넣고 strict-tail convention을 유지한다. Atom, threshold jump, support 변화에서는 이 매끈한 미분식을 쓰지 않고 exact difference를 사용한다.

유계 tensor component의 기대오차는 (3.6)으로 제한한 뒤 실제 \(Q,F,G_F\) map의 Lipschitz 상수나 분모 하한으로 전달할 수 있다. 유한 KL만으로 임의의 무계 moment나 tail statistic이 제어되는 것은 아니므로 D7에서는 uniform integrability와 observable-domain 조건을 다룬다.

## 12. 계산·반례·검토의 실제 범위

Python 3.12.14, SymPy 1.14.0에서 FRG_DAD_D6_exact_checks.py를 실행하여 exit code 0을 받았다. 20개 정확 검사 모두 pass_scoped다. 부동소수점 시뮬레이션이나 수치 적분은 사용하지 않았다.

| 검사 묶음 | 정확히 확인한 내용 |
|---|---|
| Qubit maxent | normalized Choi spectrum, Pauli action |
| Petz | prior square root, symbolic \(z\)의 전체 복원식, \(\log(5/4)\) 손실 |
| Nested entropy | Bell state의 \(\log4\to\log2\to0\) 분해 |
| Moving prior | 유리수 3상태 모델의 (4.2) 보정 부호와 잔차 0 |
| BKM | \(X,Z\) Hessian, zero-field 극한 |
| Qutrit boundary | projector, maximal-eigenvector identity, moments, trace-norm jump 1 |
| KMS 표현 | 잘못된 norm, 수정한 표현의 norm과 \(I,X,Y,Z\) pairing |
| Entropy dissipation | 두 소산식의 정확한 값, strict inequality의 scalar derivative |
| Renewal pressure | \(\ell=1,2\)의 정규화, 1차·2차 미분 |
| Fisher | full information \(1/4\), observed \(1/12\), lost \(1/6\) |

별도 Wolfram Language kernel에도 같은 qubit Choi/Petz 및 HyperQM 두 반례를 넣었다. 반환값은 Choi \(\{3/4,-1/4,1/4,1/4\}\), 잘못된 KMS norm \((18+\sqrt3)/20\), entropy rate \(\log3/2\), four-Dirichlet \(4-2\sqrt3\), 두 값의 strict inequality True, observed Petz \(Z\) 값 \(4z/5\)였다. Wolfram Context의 일반 검색은 관련 정리를 제공하지 않아 이론의 근거로 사용하지 않았다.

세 native subagent가 서로 다른 과제를 실제로 수행했다: entropy_recovery, maxent_deformation, htt_statphys_sources. 부모가 원문, 유도, 행렬 반례를 대조하고 통합했다. Prior 동치와 moving-prior 보정식은 부모 유도 후 maxent agent가 부호·support를 별도 확인했다. 동일한 현재 작업의 한 번의 construction/verification pass이며, 독립 인간 전문가 심사나 formal proof assistant 검증을 주장하지 않는다.

SciSpace는 인접 문헌 발견, Exa와 Parallel은 원전 및 인접 정리 검색에 사용했다. 검색의 제목·초록만으로 theorem claim을 채택하지 않았으며, 주요 정리의 실제 PDF/본문 구간은 아래에 기록한다. AIP의 Spohn full text와 일부 publisher 원문 접근 실패는 full-paper audit로 바꾸어 기록하지 않았다. 필수 유한차원 소산 결과는 DPI에서 직접 유도했다.

## 13. 근거 상태와 연구 판단

| 주장 | 근거 상태 | 현재 판단 |
|---|---|---|
| 모든 fiber의 maxent/relative-entropy section, support와 Pythagoras | established + derived | 채택; Weis 원전과 직접 증명 |
| 중첩 정보 손실과 retraction 법칙 | established + derived | 채택; 기존 hierarchical Gibbs 분해와 대응 |
| Log-prior 관측 동치, moving-prior 보정 | derived | 정확한 유한차원 명제로 채택; 신규성 주장 없음 |
| Petz 등호 및 modular section 조건 | established / literature-supported + derived finite block argument | Faithful reference에서 채택 |
| Non-CP qubit selector, qutrit discontinuity | derived + exact finite checked | 일반 channel/전역 연속성 주장의 구체적 한계 |
| BKM response 및 moving constraints | established + derived | Faithful fixed-rank 구간에서 채택 |
| Renewal pressure Hessian·KL·변분식 | derived, D2 결과 재사용 | 명시한 합 수렴과 유한성 아래 채택 |
| 자유에너지 및 QMS 소산 | established + derived | 고정 reference·실제 semigroup 계약 아래 채택 |
| HyperQM 두 등식의 반례와 표상 수리 | derived + exact finite checked | 원문 §6의 해당 주장 교정; 전체 연구 폐기 아님 |
| BKM gradient-flow criterion | externally established, exact theorem inspected | Brooks–Maas 가정 그대로 채택 |
| HTT 공동법칙·view 정의 | source-verified dated snapshots | 기존 의미 유지 |
| 실제 HTT likelihood/HyperQM generator에 대한 적용 | proposed | 구체적 law, generator, observable map 지정 필요 |
| 무한차원 entropy projection 및 unbounded observables | unresolved here | D7로 인계 |

이번 노드의 기여는 기존 정리의 재명명보다, FRG 관측–복원 관계를 정확한 사상과 등식으로 연결하고 기존 연구의 두 잘못된 전이를 수리한 데 있다. 광범위한 priority search, 새 universal no-go, 수치 성능 주장은 없다.

## 14. R1–R10 체크포인트와 다음 노드

| 단계 | 완료·재사용 근거 |
|---|---|
| R1 | D5가 지정한 D6의 entropy/operator/deformation/HTT 범위를 §1에서 고정 |
| R2 | D5·D2 원문과 실제 HTT·HyperQM 문서, 주요 1차 논문 읽음 |
| R3 | §13의 claim 상태와 §15의 theorem/원문 위치 연결 |
| R4 | General operator system projection을 주 경로, modular algebra recovery를 특수 경로로 선택 |
| R5 | §2–11의 증명·반례·변분·응답식 |
| R6 | 세 native 분담 결과의 원문 대조, 부모 통합, support·부호 교정 |
| R7 | Python/SymPy 20 exact checks 및 별도 Wolfram 정확 계산 |
| R8 | 채택·조건부 적용·D7 미해결 사항을 §13에서 판정 |
| R9 | 이 완결 보고서와 재실행 가능한 exact-check script/JSON |
| R10 | 현재 D6 완료, 다음 D7의 입력과 질문을 아래에 보존 |

다음 D7의 구체적인 첫 질문:

1. Locally convex observable algebra와 함수/분포의 연속 선형 관측 tower에서, 각 유한 단계의 positive compatible state가 언제 하나의 continuous 또는 normal state로 실현되는가?
2. Finite-dimensional \(\Delta_n\), entropy projection과 variational section을 극한으로 보낼 때 필요한 tightness, common seminorm bound, uniform integrability, relative-entropy lower semicontinuity 조건은 무엇인가?
3. D0의 “하나의 연속 seminorm에 대한 공통 bound”와 D4의 coherent lift, 이번의 positivity/support 조건을 어떤 정확한 정리로 결합할 수 있는가?
4. 무계 observable의 오차를 제어하는 energy/moment 조건을 먼저 증명한 뒤 VigilODE의 operator/distribution realization에 전달한다.

D8 VigilODE 수치이론 및 D9 Kernweave hardware 결합은 앞선 순수수학 입력이 갖춰진 뒤 진행한다. 이번 노드에서는 이들의 repository를 수정하지 않았다.

## 15. 원전과 사용자 문서

### 외부 1차 문헌

[1] Stephan Weis, Information Topologies on Non-Commutative State Spaces, arXiv:1003.5671v4, Journal of Convex Analysis 21 (2014). Theorem 6.12, Corollaries 3.7–3.8, Theorem 6.5/Corollary 6.6의 해당 PDF 구간 확인.
[원문](https://arxiv.org/pdf/1003.5671)

[2] Stephan Weis, Andreas Knauf, Nihat Ay, Ming-Jing Zhao, Maximizing the divergence from a hierarchical model of quantum states, MPI MiS Preprint 58/2014. 식 (10)–(12), 중첩 Gibbs families와 divergence decomposition. 원문은 log base 2, 이 보고서는 자연로그.
[원문](https://webdoc.sub.gwdg.de/ebook/serien/e/MPI_Math_Nat/preprint2014_58.pdf)

[3] Stephan Weis, Discontinuities in the Maximum-Entropy Inference, AIP Conference Proceedings 1553 (2013) 192–199, DOI 10.1063/1.4820000. 식 (1), pp.4–6의 qutrit example과 continuity/open-map 구별 확인.
[원문](https://arxiv.org/pdf/1308.6126)

[4] Dénes Petz, Sufficient Subalgebras and the Relative Entropy of States of a von Neumann Algebra, Communications in Mathematical Physics 105 (1986) 123–131, DOI 10.1007/BF01212345. Author PDF의 Theorem 4 확인.
[원문](https://math.bme.hu/~petz/pdf/29suff.pdf)

[5] Eric A. Carlen, Anna Vershynina, Recovery map stability for the Data Processing Inequality, Journal of Physics A 53 (2020) 035204, DOI 10.1088/1751-8121/ab5ab7. arXiv:1710.02409v3, §1의 inherited trace 및 Petz map, Theorems 4.1/4.3의 modular condition 확인.
[원문](https://arxiv.org/pdf/1710.02409)

[6] M. R. Grasselli, R. F. Streater, On the Uniqueness of the Chentsov Metric in Quantum Information Geometry, arXiv:math-ph/0006030v2. 식 (9)의 observable/density 두 BKM 표현 및 Hessian 유도 확인. 이 논문의 metric uniqueness 정리를 임의 부분다양체에 확대하지 않음.
[원문](https://arxiv.org/pdf/math-ph/0006030)

[7] Herbert Spohn, Entropy production for quantum dynamical semigroups, Journal of Mathematical Physics 19 (1978) 1227–1230, DOI 10.1063/1.523789. 저자 소속기관의 초록을 확인했으며 full text 접근은 확보하지 못함. 기관 metadata의 1977과 출판 연도 1978 차이를 구별함.
[원문](https://doi.org/10.1063/1.523789)
[원문](https://portal.fis.tum.de/en/publications/entropy-production-for-quantum-dynamical-semigroups/)

[8] Eric A. Carlen, Jan Maas, Gradient flow and entropy inequalities for quantum Markov semigroups with detailed balance, Journal of Functional Analysis 273 (2017) 1810–1869, DOI 10.1016/j.jfa.2017.05.003. Author PDF §2, Theorem 7.6, Appendix B 확인.
[원문](https://www.janmaas.org/wp-content/uploads/2016/09/2016-Carlen-Maas.pdf)

[9] Morris Brooks, Jan Maas, Characterisation of gradient flows for a given functional, Calculus of Variations and Partial Differential Equations 63, 153 (2024), DOI 10.1007/s00526-024-02755-z. Theorem 1.2의 유한차원 ergodic QMS + faithful state, BKM detailed balance와 Riemannian gradient flow의 동치 확인.
[원문](https://link.springer.com/article/10.1007/s00526-024-02755-z)

[10] David Pollard, A note on insufficiency and the preservation of Fisher information, arXiv:1107.3797v2. Conditional score와 Fisher preservation의 전역 sufficiency와의 차이를 다룸. 저자 NESS 발표의 검색된 조건부 score 식과 arXiv PDF 본문을 확인. NESS PDF 직접 열기는 502로 실패하여 arXiv 원문으로 보완함.
[원문](https://arxiv.org/abs/1107.3797)
[원문](https://www.stat.yale.edu/~pollard/Manuscripts%2BNotes/NESS_talk.pdf)

인접 문헌: Bardet–Capel–Rouzé, Approximate tensorization of the relative entropy for noncommuting conditional expectations, arXiv:2001.07981v3, Annales Henri Poincaré (2021), DOI 10.1007/s00023-021-01088-3. 이번 nested-chain proof에 noncommuting intersection theorem을 가져오지는 않았다.
[원문](https://arxiv.org/pdf/2001.07981)

### 사용자 문서의 실제 identity와 읽기 위치

[U1] HTT_INTEGRATED_V15.pdf, 2026-10-26, p.10, parsed lines545–555. Library libfile_b63fbeed9f3c8191bb91e5300fa4220e; file_000000007400820cbbb697a942ece54b, 741803 bytes.
[문서](https://chatgpt.com/library?file_id=libfile_b63fbeed9f3c8191bb91e5300fa4220e&account_id=personal)

[U2] DP_MZ_Parameter_Response_Research_20261123.md, §§2,8, 특히 식 (1),(23). Library libfile_045964710ba48191ae04dbd779ef433a; file_00000000a05881fa93e858f5b3586816, 32224 bytes.
[문서](https://chatgpt.com/library?file_id=libfile_045964710ba48191ae04dbd779ef433a&account_id=personal)

[U3] DP_MZ_Auxiliary_Research_20261123.md, §§6.1–6.5. Library libfile_73ed6a9af8748191a14363f854c35a5e; file_00000000a4c881fa923f8cc6b04aef08, 36039 bytes. 해당 부분은 source agent가 실제 읽고 부모가 유도와 source note를 대조.
[문서](https://chatgpt.com/library?file_id=libfile_73ed6a9af8748191a14363f854c35a5e&account_id=personal)

[U4] advanced_1.txt, §5–6, 특히 §6.2 Normalization and pairing, §6.3 Entropy production as Dirichlet form. Library libfile_f008c00490408191b07c492356b84f0c; file_00000000d19471f8b3f0c4402c50f950. Root가 parsed2170–2459를 포함한 해당 원문을 직접 읽음.
[문서](https://chatgpt.com/library?file_id=libfile_f008c00490408191b07c492356b84f0c&account_id=personal)

[U5] (new) Extension of Wick Rotation to Quantum Thermodynamics - Towards a Framework for Hyper-Quantum Mechanics.txt, §5. Library libfile_7e571482cd20819185ee9220e33b8f60; file_000000007be871f89d7c99c7c00414ff, 262597 bytes. Source agent가 해당 §5를 읽어 중복된 thermodynamic conventions를 대조.
[문서](https://chatgpt.com/library?file_id=libfile_7e571482cd20819185ee9220e33b8f60&account_id=personal)
