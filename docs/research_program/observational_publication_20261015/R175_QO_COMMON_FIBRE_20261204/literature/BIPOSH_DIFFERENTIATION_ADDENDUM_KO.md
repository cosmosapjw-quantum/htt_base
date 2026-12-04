# R175 문헌 대조 보완: BipoSH 채널과 고정-Q 공통 fibre

2026-12-04. 초기 `R175_LITERATURE_AND_DIFFERENTIATION_KO.md`는 보존한다. 이 보완은 초기 조사에서 누락한 **BipoSH/Clebsch–Gordan의 직접적인 비교 기준**을 추가하며, `theory/BIPOSH_AND_OPERATOR_ADDENDUM.md`와 `review/C9_INDEPENDENT_REVIEW.md`를 읽고 작성했다. 생산 코드·관측자료에는 변경이 없다.

## 1. 원전에서 확인한 것

Planck Collaboration, *Planck 2013 results. XXIII. Isotropy and statistics of the CMB*, A&A571,A23 (2014), [DOI10.1051/0004-6361/201321534](https://doi.org/10.1051/0004-6361/201321534), [공식 전문](https://www.aanda.org/articles/aa/full_html/2014/11/aa21534-13/aa21534-13.html), Sec.5.7 Eq.(34)는

\[
A^{LM}_{\ell_1\ell_2}
=\sum_{m_1m_2}\langle a_{\ell_1m_1}a_{\ell_2m_2}\rangle
\langle\ell_1m_1,\ell_2m_2\mid LM\rangle
\]

으로 harmonic covariance의 완전한 BipoSH 표현을 정의한다. 이어 Eq.(35)–(36)는 약한 modulation model을, Eq.(37)는 여러 multipole pairs를 가중 결합한 modulation estimator를 정의한다. 따라서 **이미 알려진 off-diagonal harmonic information을 새로운 tensor contraction이 처음 보존했다는 주장은 틀리다.** 이 원전은 BipoSH의 최초 논문을 뜻하는 것이 아니라, 이번 비교의 충분하고 직접적인 기존 CMB 분석 기준이다.

일반 웹 open은 원문을 반환하지 못했지만 Exa fetch가 위 공식 publisher 전문을 반환했고, Sec.5.7과 Eq.(34)–(38)을 직접 확인했다. 이 접근 실패를 출처 부재로 처리하지 않았다.

## 2. C_Q와 기존 채널의 관계

실수 STF 표현은 `V2⊗V3=V1⊕V2⊕V3⊕V4⊕V5`로 분해된다. L=1의 중복도가 하나이고 `C_QO=O:Q`가 회전 공변인 bilinear vector이므로, 이 contraction은 표준 `(ell1,ell2;L)=(2,3;1)` CG 채널과 상수배 관계다. 단일 실현의 quadratic product, 그것의 ensemble expectation, modulation estimator는 서로 다른 통계적 대상이다. 식별에는 phase와 STF↔harmonic normalization을 고정해야 한다.

현 연구의 `f2(n)=Q:nn`, `f3(n)=O:nnn` convention에서는 직접 유도·검산된 관계가

\[
\mathcal P_1[f_2f_3](n)=\frac6{35}(O:Q)\cdot n
\]

이다. 이 계수와 아래 injectivity는 현재 내부 이론·독립 검토의 유도 결과이며 Planck Eq.(34)에 적힌 새 정리라고 인용하지 않는다. 표준 Condon–Shortley 복소 harmonics에서는 단일 실현 결합계수 `Â23_1M`와 pointwise product 사이에 `[T2T3]_1M=√(3/(4π))Â23_1M`가 성립한다는 내부 normalization 검산도 기록돼 있다.

**Pointwise sky product는 bilocal BipoSH 전체와 다르다.** 전자는 parity에 의해 L=1,3,5만 남고, 후자는 L=2,4도 포함한다. fixed Q의 세 숫자 `O:Q`만 남기는 것은 의도적인 정보 압축이다. full tensor나 full coupled channels보다 많은 관측정보를 얻는 것은 아니다.

## 3. 반드시 포함할 강한 기존 표현 기준

Q의 principal frame에서 `o(x,y,z)=xyz`를 택하면 `C_QO=0`이며, tracelessness 때문에 `Δ[(Q:xx)xyz]=0`이다. 이 octupole은 pointwise L=1과 L=3 모두에 보이지 않고 L=5에만 나타난다. 반대로 fixed nonzero Q에서 pointwise **L=5 채널만으로도 O에 대한 선형 사상은 injective**다. 최고차 harmonic 성분이 0이면 `r²`이 harmonic polynomial들의 곱을 나누어야 하지만, 다항식 고유분해와 Fischer decomposition은 nonzero harmonic factor에 이를 허용하지 않는다.

이것은 conventional Cartan/CG channel을 이용한 강한 정보보존 기준이다. 내부에서 그 구체 사실을 유도한 것은 의미 있지만, Cartan product 자체의 외부 최초성이나 noisy inverse의 최적성은 성립하지 않는다. Algebraic injectivity는 좋은 conditioning·최적 noise 성능을 보장하지 않는다. R175가 비교해야 할 것은 powers-only 또는 single-axis 지표뿐 아니라 **full harmonic coefficients와 full/최고차 coupled channel**이다.

## 4. 수정된 기여 범위

| 객체 | 확정 가능한 경계 |
|---|---|
| Contraction 및 CG/BipoSH coupling | 기존 표현의 특정 채널; 신규 일반 coupling이 아님 |
| 공통 residual Gram의 PSD·rank 조건 | 기존 Gram 원리의 fixed-Q, 4D-kernel 특수화 |
| Norm/contraction만 주어진 scatter의 sharp interval | 기존 polygon resultant mechanism의 목표별 적용; generic mechanism 자체의 novelty 없음 |
| Q-reference 변화에 대한 projector distance·scatter bounds | 기존 projection/operator 원리를 구체 tensor 채널에 적용한 안정성 결과 |
| 실제 지도 비교 | 동일 sky의 여러 처리 결과에 대한 조건부 분석; 독립된 다섯 sky나 새 cosmological 정보가 아님 |

따라서 남는 후보는 **R32의 exact operator를 사용하는 fixed-Q 공통 fibre, 여러 요약의 joint Gram compatibility, summary-only 정보에서 attainable scatter의 sharp bounds, 그리고 Q-reference와 observation operator 변화가 그 결과에 주는 영향을 한 문제로 연결한 방법론 확장**이다. 고정된 축의 일치가 어떤 tensor 차이를 남기는지, 개별 contraction·norm만으로는 joint scatter가 얼마나 넓게 허용되는지, 추가 Gram information이 정확히 무엇을 닫는지를 계산하는 질문이다.

여기서 실측 모든 O로부터 만든 Gram이 PSD/rank≤4를 만족하는 것은 구성상 예정돼 있다. 그 성공을 발견으로 세지 않는다. 의미 있는 경험적 결과는 동일 채널의 정보 손실과 estimator/reference 변화의 영향을 분리하여 정량화한 데 있어야 한다. 독립 검토에서 보고한 crossed-reference 및 matched-footprint controls는 이 구분을 가능하게 하는 근거이며, foreground·noise·cosmology의 인과 분리로 확대하지 않는다.

**현재 판정:** 이 방법론 묶음의 외부 최초성은 `unresolved`, 결정적인 standalone novelty/significance는 `not_established`다. 다만 기존 R32를 보완하는 구체적 방법 연구의 가치까지 부정하는 판정은 아니다. 초기 조사에 BipoSH가 빠졌다는 문제는 이 보완으로 문헌경계에 반영했으며, 원 초기 검토 기록은 그대로 유지한다.
