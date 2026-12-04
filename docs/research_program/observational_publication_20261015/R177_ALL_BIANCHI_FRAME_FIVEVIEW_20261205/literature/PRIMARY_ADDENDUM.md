# R177 추가 판정 — 두 가지에서 가능한 전단 시간미분의 교집합

기준일 2026-12-05 KST. **고정된 에너지밀도·플럭스에서 같은 전단 시간미분을 허용하는 두 class A 가지의 존재 조건**을 얻었다. 그 수학적 핵심은 알려진 양의 준정부호 행렬 원뿔의 base norm이다. 기여 후보는 이 항등식을 Bianchi scalar streaming의 trace 두 가지가 요구하는 물리적 복사 응력 차이에 대입하여, 가지별 허용 전단 시간미분 집합 전체의 분리를 판별하는 응용이다. 검토한 원전에서는 이 특수화의 동일한 정식화를 확인하지 못했다. 이것으로 출판 우선성이나 CMB 자료로의 역산 가능성은 확정되지 않는다.

**행렬 기하.** [Reeb–Kastoryano–Wolf, 식 (16)–(18)]은 cone base norm을 양의 두 원소 차이의 최소 trace 합으로 정의하고, Hermitian PSD cone에서 이를 trace norm과 동일시한다. [Mejía–Zapata–Botero, 식 (44), Fig. 1]은 두 density matrix의 차를 분석하며 simplex의 Minkowski difference를 명시한다. 실대칭 matrices에 대한 결과는 실수 직교 고유분해로 동일하다. 따라서 trace가 0인 Δ에 대해 trace d인 PSD 두 행렬의 차로 표현될 조건은 ||Δ||_*≤2d이다. quantum 측정의 최적화나 양자 해석을 가정할 필요가 없다.

**복사 적용.** ε>0, 같은 j=F/c 및 trP=ε를 고정하면 G=P−jjᵀ/ε의 trace d=ε−|j|²/ε이다. [Fialkow–Nie, 정리 4.7(a)]에 따라 G⪰0가 비음 질량 없는 각도 측도 존재와 동치다. 지수 붙은 ±는 두 기하 가지이고, 아래 Δ의 양·음 부분은 각각 (Δ)₊,(Δ)₋이다. N=N₀±tI일 때 동일한 전단 시간미분을 요구하는 두 anisotropic pressure의 차가 Δ=(2t/κ)N₀이면 tr(Δ)₊=|t| ||N₀||_*/κ이다. d≥0에서 허용 시간미분 집합은 이 값이 d 이하일 때에만 만난다. 한쪽이 실제 Y에서 실현될지 여부는 여전히 그 Y에서 계산한 G로 따로 판정한다. 부등식은 미지의 Y에 대한 존재양화다. 양의 부분 지지 projector E에 대해 tr(EΔ)≤tr G₊=d라는 상계와 G₊=(Δ)₊+C, G₋=(Δ)₋+C, C⪰0, tr C=d−tr(Δ)₊라는 구성으로 충분하다. 임의 feasible pair가 이 공통 C 표현으로 모두 주어진다는 분류는 필요하지 않으며 일반적으로 성립하지 않는다.

d>0이고 등호이면 tr(EG₋)=0과 tr[(1−E)G₊]=0이 강제되어 유일한 접촉 쌍은 ((Δ)₊,(Δ)₋)이다. 비영 Δ이면 두 행렬 모두 singular이고, 각도 측도는 가능하지만 각 가지에서 유한한 비영 L¹ 표면밀도는 불가능하다. 양쪽 모두 양의 밀도를 요구하면 strict inequality가 필요충분하다. d=0은 완전히 collimated beam이므로 Δ=0일 때 G₊=G₋=0이다. ε=0이면 j=P=0인 진공만 가능하며 비 정규화 block으로 다룬다. 정규화 비 Qgap는 d>0에서만 정의된다.

**추가 시간 정보.** [Nilsson–Uggla–Wainwright, 식 (16b)] 또는 [Sandin–Uggla, (6c)]의 Jacobi 진화식을 물리 n과 Fermi 시간으로 환산하면 ṅ=−Hn+{σ,n}, ṅ₀=−Hn₀+{σ,n₀}_STF+2τ σ, τ=tr(n)/3이다. σ≠0이면 나머지 tensor를 σ와 수축하여 τ를 복원한다. σ=0일 때 이 식의 1차 시간미분만으로는 trace 정보가 없다. 유체 closure에 독립인 식이나, 같은 수송 연산자의 시간별 캘리브레이션, 게이지와 기준틀, derivative가 제공되어야 한다. 오늘의 저다중극 온도 지도에서 이런 도함수를 측정했다는 주장은 아니다.

**DEC와 운동론을 분리하는 반례.** [Maeda–Martínez, 명제 5]에 따라 j=0인 Hawking–Ellis type I stress는 각 주응력 p+λᵢ(π)에 대해 |p+λᵢ|≤ε이면 DEC를 만족한다. 자유로운 p가 존재할 필요충분조건은 λmax−λmin≤2ε다. 이는 Lorentzian stress의 대수적 종류를 뜻하며 Bianchi type I와 무관하다. κℓ²를 곱한 예의 π₋ 고윳값은 (15,−5,−10), 폭은 25이다. u ≡ κℓ²ε=11/16이면 2u=11/8이어서 p의 선택과 무관하게 실패한다. u=14, pκℓ²=−5/2이면 주응력은 (25/2,−15/2,−25/2)여서 DEC를 충족한다. 동시에 순수 massless radiation은 trace가 고정되어 κℓ²P=14I/3+κℓ²π₋이고 최솟값은 −16/3, Qmom=15/7이다. 대안 stress의 압력 trace는 다르며 같은 전단 시간미분 Y만 비교한 것이다. Gauss 식도 3·87/16−37/16=14와 일치한다. 이 수치는 분수 산술로 별도 검산했다. 동일 복합물질의 응력에서 정해진 복사 성분만 선별하려면 성분별 ε,j,π가 추가로 필요하다.

**가장 가까운 Bianchi 연구.** [Calogero–Heinzle, §§2–3,12]는 LRS class A 기하와 anisotropic matter, DEC, massless Vlasov를 포함한 정방향 역학을 다룬다. [Heißel]은 LRS VIII로 확장한다. 둘은 개별 물질 모델의 배경해에 대한 더 강한 정방향 결과를 제공하지만 조사한 증거에서는 동일한 instantaneous scalar characteristic·shear jet에 대한 VIII/IX 두-sheet difference-body 검정을 다루지 않는다. 실제 광자 운동론의 시간진화·산란·시공간별 양의 매끄러운 해까지 성립하려면 별도의 구성과 초기조건이 필요하다. [NUW (16d–g),(17–19)]에 정방향 식과 두 가지의 대부분 재료가 이미 인접해 있다는 평가를 유지한다.

## 직접 확인한 원전

- Reeb, Kastoryano & Wolf, *Hilbert’s projective metric in quantum information theory*, §III, (16)–(18) 및 바로 다음의 trace norm 설명. https://arxiv.org/pdf/1102.5170
- Mejía, Zapata & Botero, *The difference between two random mixed quantum states*, (44), Fig. 1, simplex difference 및 overlap. https://arxiv.org/pdf/1511.07278
- Fialkow & Nie, *Positivity of Riesz Functionals and Solutions of Quadratic and Quartic Moment Problems*, 정리 4.7(a). https://arxiv.org/pdf/0908.3230
- Maeda & Martínez, *Energy conditions in arbitrary dimensions*, §3.1, 명제 5. https://arxiv.org/pdf/1810.02487
- Nilsson, Uggla & Wainwright, *A dynamical systems approach to geodesics in Bianchi cosmologies*, (16b,d–g),(17)–(21). https://arxiv.org/pdf/gr-qc/9908062
- Sandin & Uggla, *Bianchi type I models with two tilted fluids*, (3)–(7). https://arxiv.org/pdf/0806.0759
- Calogero & Heinzle, *Bianchi Cosmologies with Anisotropic Matter: Locally Rotationally Symmetric Models*, §§2–3,12. https://arxiv.org/pdf/0911.0667
- Heißel, *Dynamics of locally rotationally symmetric Bianchi type VIII cosmologies with anisotropic matter*, §2 및 Vlasov 부록. https://arxiv.org/pdf/1203.2852
