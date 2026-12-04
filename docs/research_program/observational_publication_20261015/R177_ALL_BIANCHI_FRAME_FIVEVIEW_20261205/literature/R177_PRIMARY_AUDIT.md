# R177 문헌 대조와 최소 공개 입력

2026-12-04를 기준으로 한 주된 판정은 **알려진 정방향 방정식에서 꺼낸 조건부 역문제의 구성적 따름정리**다. 일반 Bianchi 광자 수송, 물질 tilt, 공간 곡률, 제약식, 스핀 수송 및 복사 모멘트 실현 가능성에는 직접적인 선행 연구가 있다. R177의 범위는 고정한 시각·기준틀에서 어떤 물리량을 공급할 때 어느 trace 가지가 남는지, 그리고 이를 실제로 구별할 수 있는 자료가 무엇인지를 명시하는 데 있다. 이 검토는 논문 전체에 걸친 세계 최초성이나 통계적 검출을 확정하지 않는다. 인용키와 정확한 URL, 접근 수준, 입력 형식과 바이트 검증법은 같은 디렉터리의 SOURCE_URLS.json에 있다.

## 구조상수, 물질 및 광자 수송

* [JU99] Table I, (2.1)–(2.5)에서 오른손 기저에 대해 C^k_ij=a_i δ^k_j−a_j δ^k_i+ε_ijl n^lk, n 대칭, na=0이다. class A는 a=0, B는 a≠0. 논문은 a∥e₃, n=diag(n₁,n₂,n₃)을 택한다. invariant frame에서 구조상수의 표준형과 시간의존 orthonormal frame의 n 수치는 구별해야 한다. 아래 부호는 permutation과 규약에 따른 parity 선택까지의 대표이다.
* Class A의 I는 (0,0,0), II는 (+,0,0), VI₀는 (+,−,0), VII₀는 (+,+,0), VIII는 (+,+,−), IX는 (+,+,+)이다. Class B의 V는 (0,0,0), IV는 (+,0,0), VI_h는 (+,−,0), VII_h는 (+,+,0)이다. rank-two class B에서 h=a²/(n₁n₂)이며 III=VI₋₁이다. h=−1/9는 VI_h 내부의 예외적 제약 가지다. 단순추이적 3차원 군 작용과 그 초곡면 법선을 지정하는 분류이다.
* [SU08] (1), (3), (6e–f), (7), (9)–(13). 저자 단위 c=8πG=1, dτ=Hdt, N=n/H, A=a/H, Σ=σ/H, Q=q/(3H²). 3Q_i=3Σ_ij A_j+ε_i^{dk}N_djΣ_jk. type I에서는 모든 성분의 합 Q=0. 정상계에서 완전유체 α의 에너지밀도·압력이 e,p라면 속도 v에 대한 물리 에너지 플럭스는 F_i=(e+p)γ²v_i, T^{0i}=F_i/c (정규직교 x⁰=ct). e+p≠0인 단일 완전유체에는 v=0. 양의 enthalpy의 복수 유체는 각자의 flux가 상쇄될 수 있다. 진공에너지에서는 유체 속도 자체가 정해지지 않는다. 물질 고유 속도는 초기 제약과 진화에 들어간다. 같은 스트레스 텐서를 다른 관측자가 분해해 얻는 플럭스는 그와 다른 물리적 조작이다. 일반 class A에도 항상 자유로운 3방향 tilt가 가능한 것은 아니다.
* [H07] (2.18)–(2.21), §2.3. 고정된 A,N,λ에 대해 (Σ₁₂,Σ₁₃)에서 횡 flux로 가는 2×2 행렬식은 부호/정규화까지 3A²−(1−λ²)N²=−(1+9h)(1−λ²)N². 비퇴화 VI 내부에서 h=−1/9이면 횡상 rank 1, 전체 독립 tilt 방향 2. 남은 shear 자유도를 tilt로 오인하면 안 된다. 단일 양의 밀도 유체의 tilt 해석이며 다유체에는 총 flux 제약이 걸린다.
* [NUW] (13)–(16g), (17)–(21)은 일반 균질 기하의 에너지·방향과 곡률·제약을 함께 준다. dτ=Hdt와 회전 R_α를 쓰며 Fermi 적응에서는 R=0이다. (24e–g)의 대각 class A 예시에서도 순환차 N₂−N₃ 등이 **정확히** 나타난다. 일부 비틸트 예제를 사용했으나 기하학적 광자식에 물질의 비틸트 가정이 필요한 것은 아니다. [PC07] §3 (22)–(23)은 적색편이와 group-invariant 기저 광선식의 정확식이고, (24)–(25)는 metric anisotropy β의 0차 angular flow로 n의 차만 포함한다. (29)는 스크린에 투영된 편광의 정확식이다. 0차 (32)에서 2ψ′=−n₁−(n₃−n₂)cos2φ라서 동일한 trace shift가 편광 기준축 회전에 나타난다. (38)–(39)의 온도와 스핀 수송은 near-FLRW Boltzmann 문맥에 한정된다. 독립적으로 그림을 설명한 [SC11]도 대상 CMB 예제의 FRW 극한 범위를 명시한다.
* [PP19] Tables II–IV, §5는 isotropic limit을 갖는 I,V,VII₀,VII_h,IX의 homogeneous/super-curvature mode 대응을 구성한다. [VPP26] §§III–IV, (15),(17)–(20),(32)–(34),(37)은 이를 AniLoS/AniCLASS의 deterministic T,E,B multipoles에 연결한다. 해당 구현은 regular 초기모드로 제한되며 type I는 구현에서 제외한다. [Saadeh16code, Saadeh16fit, P15B]는 이미 template, 전역 방향, 확률적 하늘, 편광/마스크/잡음 공분산과 likelihood를 다루었다. [Scholtens26]의 Bianchi V 예제는 섭동을 다룬다. Tyle의 2026-07-18 저장소 초록 [Tyle26]은 일반 기하, 기울어진 유체, 제약 전파 및 광자 주파수·방향을 주장한다. Zenodo는 record public/files restricted이고 파일 API가 403이므로 식이나 증명의 효력을 확인하지 않았다.

## 어떤 부분까지 추가 기여인가

| 대상 | 직접 대조와 판정 |
|---|---|
| 순간 scalar streaming과 trace shift | [NUW] (16d),(24e–g)로부터 k×(sI)k=0가 바로 따른다. 기본 불변성이나 일반 정방향 수송은 기존 결과. 고정 Fermi 기저에서 모든 방향의 vector field와 적색편이율을 안다는 강한 전제하에 역상의 정확한 분류를 제시하는 것은 별도 결과다. 한 시각의 CMB 지도나 ℓ=2,3만으로 이 operator field를 읽을 수 있다는 결론은 없다. |
| class B와 class A의 차이 | S=n−sI, s=tr(n)/3이면 class B에서 Sa=−sa, 따라서 s=−a·Sa/|a|²와 잔여 직교 성분 관측 일치가 필요하다. class A에서 [SU08] (7)의 ³R=(3/2)s²−tr S²으로 s의 크기만 고정되고, Codazzi contraction에서 sI의 기여는 0이다. 음의 radicand는 불가능, 0은 단일근. 이 결합·역해석은 알려진 식의 직접 유도다. |
| VIII–IX 반례 | 길이 역수 단위로 S=diag(−3,1,2), s=±2.5이면 ³R=−37/8. 양의 가지 고윳값 (−0.5,3.5,4.5)는 VIII, 음의 가지 (−5.5,−1.5,−0.5)는 IX. ³Ric_STF=2(S²)_STF+sS이므로 가지 차는 5S다. 같은 H,σ에서 순 scalar 수송과 총 constraint flux는 같다. anisotropic stress를 고정한 경우 shear의 시간미분부터 일반적으로 달라진다. [PC11] §6.1의 IX와 near-VII₀ spiral overlap은 가까운 물리적 사례지만 이 VIII–IX fibre와 다르다. 기존 [NUW] 한 절에 ingredients가 모여 있어 새 중력역학보다 재현 가능한 역문제·실패반례로 평가한다. |
| 일반 각도 모멘트 원뿔 | [FN10] 정리 4.7(a)는 임의 n에 대해 compact S(q)에서 E(q)에 지지된 degree-2 moments를 정확히 판별한다. q(k)=1−|k|²를 넣으면 M=[[ε,jᵀ],[j,P]]⪰0, trP=ε가 필요충분하며 rank(M)개의 원자로 구현된다. [M2] §3.1 명제 1 (16)은 복사의 양의 밀도 내부와 측도 폐포의 구분을 명시한다. ε>0, P=εI/3+π, j=F/c이면 3λmax(jjᵀ/ε²−π/ε)≤1은 Schur complement 재표기다. ε=0에서는 j=P=0만 가능하다. |
| 모멘트 존재와 특정 재구성의 차이 | 반대방향 ±z 두 빔은 j=0, P=εzzᵀ, 그러나 같은 ℓ≤2 절단 polynomial ε[1+5P₂(cosθ)]/(4π)는 적도에서 음수다. 두 빔 가중치 t와 등방 성분 1−t를 섞으면 2/5<t<1에서 cone 내부이며 여전히 그 polynomial은 음수다. 따라서 알려진 cone을 shear 진화가 요구하는 π(s)와 결합하여 두 가지를 선택/배제하는 조건부 판정은 가능하다. 두 시트 모두 동일한 P,ε,j를 주거나 둘 다 허용되는 경우에는 고유 결정이 불가능하다. 단일 총 stress가 물질·복사 혼합이면 복사 성분을 분해하기 전에는 이 cone을 총 stress에 적용할 수 없다. |
| Quadrupole/octupole 공통 회전과 부스트 | [LM05] (10)–(17)은 multipole별 모양·공간방향을 분해하고 discrete frame ambiguity를 서술한다. [HJ25]는 H₁⊕H₁⊕H₂⊕H₃의 전체 SO(3) orbit를 분리하므로 두 H₁ 성분을 0으로 제한하면 H₂⊕H₃도 분리된다. 이는 순수 회전 분류의 선행 결과다. 물리 속도에 따른 곡선에서의 simultaneous membership, 특정 signed scalar polynomial, 경곗값 검출법은 개별 명제로 비교해야 한다. [DC14]의 관측자 Lorentz boost는 이웃 ℓ를 혼합한다. 추출된 저차 block에 독립 회전·독립 속도를 부여하는 것은 공통 observer가 아니다. |
| 실제 저다중극 추론 | [NQ15] (2.1)–(2.7)의 kinetic quadrupole는 주파수와 map weights에 의존한다. [Copi15]의 alignment와 [Herold26] §3.3, Tables 1–2의 S_QO는 특정 statistic의 분석이다. 후자는 full/약 1% mask와 약 26% common mask 간 PTE가 달라지고, 연구에서 다루는 통계가 사후 선택되었음을 밝힌다. 해당 PTE를 다른 fibre statistic에 이식할 수 없다. H₂⊕H₃ 불변량의 존재도 기울어진 Bianchi 물질의 관측 증거는 아니다. |

임의 고정 프레임의 scalar angular drift는 방향 기저가 시간에 따라 회전하는 항을 포함할 수 있다. 같은 게이지를 맞추는 조건 또는 이 항을 독립적으로 제거하는 절차가 있어야 한다. 단일 각도 대비값 대신 k 전역의 함수가 전제다. 대표적 선행 결과 [NUW]에는 상이한 기하가 형성하는 동역학 자체가 이미 별도 방정식으로 제시된다. 그러므로 광자 이력·산란·편광까지 동등하다는 “no-go”나 우주 공간곡률 부호의 관측 판독을 도출할 수 없다.

## 공개 입력의 최소 물리적 역할

1. **Planck PR3 R3.01 이론 스펙트럼**은 IRSA가 독립 파일로 배포한다. 무인증 HEAD 200, 205647 bytes, byte ranges 지원. 표제는 L TT TE EE BB PP, TT의 D₂=1016.73, D₃=963.727 µK²이다. 온도 fiducial isotropic full-sky sky block에서는 Cℓ=2πDℓ/[ℓ(ℓ+1)]. 관측 aℓm의 측정오차, 잔류 전경, 마스크, Bianchi likelihood 또는 관측 sky posterior를 제공하지 않는다. 서버 ETag는 checksum 인증서가 아니며 색인에서 공급자 checksum은 찾지 못했다.
2. **McEwen BIANCHI v1.1의 공개 VII_h 온도 fixture**는 고정 커밋 1c90b9867b96eedf93983e33de72b3394f39d58e, 204480 bytes, Git blob SHA1 9c99cd6c0a44a45987bf09e2d75fedf60dd7ba59. 무인증 raw HEAD 200. 저자 문서가 테스트 명령, ℓmax=NSIDE=64와 mK compile mode를 명시한다(수치는 고정된 param.par). Ω₀=x=.5, zE=1000, s12/H=s13/H=10⁻¹⁰, right-handed, Euler (0,−90°,0), beam off. 암흑에너지 없는 단일 온도 패턴에서 외부 템플릿 처리·단위·모드 일관성을 확인한다. 다른 family의 tilt calibration이나 Planck best-fit template와 같다는 증거는 없다.
3. **잡음·후방분포는 공개 제품의 종류와 크기를 확인했다.** IRSA PR3의 NSIDE16 LFI frequency noise covariance는 각 주파수당 2.5 GB tar 형태다. BeyondPlanck v2 색인은 main chain 1.6 TB/개, T resample 15 GB/개, low-res P resample 2.2–2.8 GB/개를 올려 놓았다. 저해상도 QU posterior mean은 28 KB, IQU analysis mask는 25 KB, likelihood bundle은 18 MB여서 작은 제품도 실제 존재한다. 다만 본 조사에서 확인한 색인에는 대상 관측 온도 map의 동일 하늘 a₂m,a₃m의 공동 posterior를 공급하는 지정된 소형 파일이 없다. HDF5 HTTP range 또는 18MB 패키지 내부에서 조건에 맞는 subset을 재구성할 가능성은 조사하지 않았다. 이로부터 자료의 일반적 비공개를 추론하지 않는다.

이 역할에서는 관측 FITS·관측 chain·관측 지도·covariance를 다운로드하지 않았다. 이론 원문, 저자 설명, 카탈로그, 비관측 스펙트럼의 header/초기 두 행, 모델 파일의 HEAD와 파라미터만 대조했다. 검색용 도구가 산출한 독창성 단정과 두 통계 간 동등성 주장은 증거에서 제외했다.
