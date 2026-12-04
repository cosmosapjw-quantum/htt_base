# R175 문헌조사: Q/O 공통 fibre, 여러 CMB 지도, 공동법칙의 실제 차별점

조사일: 2026-12-04. 담당 범위: R2 원전 대조와 후속 연구의 차별점 평가. Exa, SciSpace, Parallel 및 일반 웹 검색을 병행했다. 관측자료·지도·시뮬레이션은 다운로드하지 않았다. 원 프로젝트의 `origin_audit/methods/METHOD_GENEALOGY_KO.md`와 R32 `main.tex` 및 `references.bib`를 직접 읽었다. 이 파일은 문헌 검토이며 R175 계산 결과의 검증서가 아니다.

## 1. 판단

**R32의 정확한 contraction geometry를 여러 tensor의 공통 fibre로 확장하고, 실제 지도 간 차이가 그 fibre의 어느 부분에 존재하는지 측정하는 질문은 원 계보에 충실한 계산 가능한 후속 연구다.** 그러나 PSD/Schur complement/Gram rank 정리, 여러 CMB 지도의 morphology 비교, posterior sample에 대한 alignment 전파는 모두 선행 연구가 있다. 이 셋을 조합했다는 이유만으로 결정적 novelty를 선언할 수 없다.

R32 특유의 `C_Q C_Q*=||Q||² I/3+2Q²/5`, norm-constrained image와 sharp constant를 정당하게 재사용하고, **기존 scalar contraction 및 alignment readout이 놓치는 map-to-map octupole 차이를 정확히 분해하여, 그 차이가 해석상 중요한지를 실제로 보이는 것**이 가장 좁고 방어 가능한 후보다. 완전한 O들이 이미 입력이면 Gram 조건의 성공은 대수적으로 예정돼 있다. 성공 자체는 관측 발견이 아니다. 반면 contractions와 일부 inner products만 주어질 때의 exact feasibility 및 attainable bounds는 실제 information-completion 질문이다.

## 2. 원전과 정확한 대응

| 원전 | 직접 확인한 위치·내용 | R175에 대한 의미 |
|---|---|---|
| Desmorat et al., *Minimal functional bases for elasticity tensor symmetry classes*, arXiv:2105.14930v2 (2022 revision), DOI 10.1007/s10659-021-09872-2 | Eq. (1.2)의 generalized tensor cross product; Sec.4, Remark4.1의 `J2³−6J3²=12||a×a²||²`; functional/separating basis의 symmetry-stratum 의존성 | R32의 discriminant와 Q×Q² covariant는 이미 알려진 수학. R32의 contraction-image 및 norm-constrained optimization과 분리해 인용해야 한다. |
| Pisanty et al., *Chiral moments make chiral measures*, arXiv:2603.26793, 2026-03-25 | Sec.II Eq.(5) symmetric tensor triple product, Eq.(6) chiral moments, Sec.III.3의 rank2/3/4 example; AppendixA의 contraction 구성 | tensor pseudoscalar 또는 chirality 자체를 처음 제안한다고 주장하면 안 된다. 이 논문이 R32의 고정-norm contraction image와 `4√2/135` bound를 제시한다는 근거는 발견하지 못했다. |
| Laurent & Varvitsiotis, *A new graph parameter related to bounded rank positive semidefinite matrix completions*, arXiv:1204.0734; Math. Programming (2014), DOI 10.1007/s10107-013-0648-x | Sec.1의 Gram dimension·PSD completion 정의; Sec.3.2 Eq.(5)–(6)의 primal/dual SDP | residual Gram의 PSD와 rank≤4를 “새 일반 Gram 정리”로 부르지 않는다. 특수 tensor operator 및 application이 기여 후보. 부분 Gram constraints에서는 PSD와 낮은 rank가 별도 의무다. |
| Slosar & Seljak, *Assessing the effects of foregrounds and sky removal in WMAP*, PRD70,083002 (2004), arXiv:astro-ph/0404567 | 논문 자체와 초록: 허용된 quadrupole/octupole realizations의 다변량 확률분포를 foreground와 sky removal을 포함해 추론 | Q/O uncertainty를 joint law로 전파하는 접근은 오래된 선례가 있다. 불확실성 전파 자체는 새로움이 아니다. |
| de Oliveira-Costa & Tegmark, *CMB multipole measurements in the presence of foregrounds*, PRD74,023005 (2006), arXiv:astro-ph/0603369 | anisotropic noise·mask·foreground를 포함한 최소분산 a_lm estimation와 lossless compression; Q/O 사례 | 기존 문헌을 powers-only로 묘사하면 straw man이다. 완전한 harmonic coefficient와 covariance 비교를 기준으로 삼아야 한다. |
| Copi et al., *Large-scale alignments from WMAP and Planck*, MNRAS449,3458 (2015), DOI10.1093/mnras/stv501 | WMAP7/9, Planck NILC/SEVEM/SMICA의 multipole/area-vector 분석; releases 및 component methods 간 차이 | 여러 지도에 Q/O geometry를 비교하는 것 자체는 새롭지 않다. 새 readout이 기존 방향·plane·amplitude 비교를 넘어 실제 무슨 정보를 주는지 보여야 한다. |
| Colombo et al., *BeyondPlanck XI*, A&A675,A11 (2023), arXiv:2208.14276, DOI10.1051/0004-6361/202244619 | Sec.6.2와 Fig.26의 joint posterior Q/O alignment 분포; Eq.(38) planar-octupole statistic | gain·foreground·CMB coupling을 포함한 end-to-end posterior 분석이 이미 존재한다. 단일 map estimate보다 posterior가 넓다는 결과도 기존 결과다. |
| Watts et al., *Cosmoglobe DR1 results I*, A&A679,A143 (2023), DOI10.1051/0004-6361/202346414 | 공동 WMAP/Planck LFI 처리, gain/noise/foreground sampling; mapmaking Eqs.(35)–(49) 및 lowell 비교 | missions를 독립 sky로 결합하지 않는 실제 경쟁 pipeline. 모든 cross-data uncertainty를 “새 접근”으로 주장할 수 없다. |
| Patel, Aluri & Ralston, *CMB low multipole alignments across WMAP and Planck data releases*, MNRAS539,542–556 (2025), arXiv:2405.03024v2 | power tensor, alignment tensor, entropy, Sec.4.2 Eq.(10)의 simulation-calibrated aggregate statistic; Sec.4.6 pairwise scans; eight releases | release-consistency, collective/pairwise alignment, many-summary integration도 이미 연구됐다. 이 논문은 frequency-dependent kinematic quadrupole correction을 적용하지 않았음을 명시한다. |
| Akash Gandhi, *Probing multipole alignment in the BeyondPlanck ensemble using the power tensor formalism*, MPLA41(21),2650107 (2026), DOI10.1142/S0217732326501075 | publisher abstract and metadata 직접 확인: 2026-04-16 published; BeyondPlanck posterior, E-mode power tensor, Cosmoglobe/NPIPE comparison, gain-correlated modes | 매우 직접적인 최신 경쟁자. “shared posterior + tensor morphology + 여러 release”를 표제 contribution으로 삼으면 약하다. 전문은 접근되지 않았으므로 구체 정리/수치에 대한 대조는 미완료. |
| Herold et al., *Nearly Full-sky Low-multipole … III. CMB Anomalies*, ApJ1005,146 (2026), arXiv:2509.03720v2, DOI10.3847/1538-4357/ae6860 | Sec.III.3 Eqs.(9)–(11)의 multipole/area vectors와 S_QO; eight maps와 full-sky/1%/common masks 비교 | 2026의 실제 최신 경쟁 분석. common-mask cut-sky a_lm 해석 한계와 Commander/SEVEM outliers를 구별한다. 새 fibre 분석이 단순히 이 map scatter를 재표현하는지 엄격히 확인해야 한다. |
| Nofi et al., *Nearly Full-sky … I. Foreground Cleaned Maps*, ApJ1005,144 (2026), DOI10.3847/1538-4357/ae685f; II arXiv:2509.03719 | 여러 experiment의 foreground templates로 네 WMAP/Planck maps를 청소; companion II는 6 cross-frequency spectra를 사용 | 새 자료 취득 없이 이번 연구를 수행한다면 사용하지 않는다. 다만 현재 literature의 성능 비교 기준과 future external check로 기록한다. |
| Hailperin (1965), *Best Possible Inequalities for the Probability of a Logical Function of Events*, AMM72(4),343–359, DOI10.1080/00029890.1965.11970533; Prékopa (1990), *Sharp Bounds on Probabilities Using Linear Programming*, OR38(2),227–239, DOI10.1287/opre.38.2.227 | Boolean atoms 위 LP, 지정된 intersections 및 at-least/exactly-r 사건의 sharp bounds. 추가 검증: Prékopa–Gao (2005), DAM145,444–454 | R152 common-law completion의 LP·event bounds 자체는 established. 신규성은 물리적 support, 특정 target, 더 적은 joint information의 충분조건/비용과 empirical consequence에 있어야 한다. |

공식·저자 원문 링크는 아래 source index를 따른다. 검색서비스의 재수집 연도를 출판연도로 쓰지 않았다. 예컨대 SciSpace에서 Slosar–Seljak와 Copi의 오래된 원고가 2022 repository entry로 보이지만 각각 2004와 2015 논문이다. Desmorat의 최초 preprint는 2021이고 현재 직접 읽은 버전은 2022 revision이다. Gandhi는 DOI aggregation의 2026-03-25보다 publisher의 실제 published date 2026-04-16을 채택했다.

## 3. 공통 fibre 후보의 기여를 어떻게 좁혀야 하나

정규화된 Euclidean STF3 공간 H3에서, Q≠0를 고정하고 C=C_Q, M=CC*라 하자. A=C*M^{-1}, P=AC이면 P는 im(C*)로의 직교사영이다. 각 O_a는

\[
O_a=A v_a+k_a,\qquad k_a\in\ker C,
\]

로 유일하게 분해된다. 따라서 원래 Gram S와 관측 contraction Gram B의 차이는

\[
R_{ab}=S_{ab}-v_a^TM^{-1}v_b=\langle k_a,k_b\rangle.
\]

`R⪰0, rank R≤4`는 generic Gram representation을 4D kernel에 적용한 필요충분조건이다. 새 수학으로 제출할 때는 **일반 원리는 기존**, **C_Q의 구체적 구조와 그 결과는 프로젝트의 특정 계산**, **실제 pipeline discrepancy에서 의미 있는 현상은 신규 관측 계산 후보**라고 명확히 쓴다.

현재 가장 좋은 calculable question은 다음과 같다.

> 같은 sky의 서로 다른 map reconstructions가 보이는 lowell 차이 중, fixed-Q contraction 및 그로 만든 parity coordinate가 보존하는 성분은 얼마이고, 사라지는 공통 4D fibre 성분은 얼마인가? 두 지도씩의 일치가 여러 지도 전체의 일치에 어느 정도의 정보를 주는가?

실측할 양은 각 pair d_ab=O_a−O_b에 대한

\[
D_{ab}^{\parallel}=\|P d_{ab}\|^2,\quad
D_{ab}^{\perp}=\|(I-P)d_{ab}\|^2,\quad
f_{ab}^{\perp}=D_{ab}^{\perp}/\|d_{ab}\|^2
\]

와 전체 map set의 residual Gram spectrum이다. 분모가 0인 동일-map pair는 fraction을 정의하지 않는다. normalized shape 비교와 physical amplitude 비교는 구분해야 한다. 이 양을 계산하는 것은 추가 정보를 창조하지 않지만 **선택한 과학적 요약이 실제로 버리는 차이의 크기를 드러내는 측정**이 될 수 있다.

### 성공의 구체 조건

1. 적어도 하나의 현상이 단순히 임의의 rank3 projection에서 기대되는 4/7 평균 손실과 구별돼야 한다. 데이터와 무관한 rotation/random-projector control 또는 명시적 isotropic carrier law를 써야 한다. 단, 일반 rank3 projector를 허용하는 Haar distribution과 Q-derived projector의 family는 같지 않다.
2. Q anchor를 SMICA 하나로 고정했을 때만 보이는 결과인지 확인한다. fixed Q를 바꾸는 민감도는 가능하지만 각 지도마다 Q_a를 따로 써서 하나의 common R로 합치면 kernel 자체가 달라져 해석이 바뀐다.
3. 실제 full a_lm/Gram distance 및 기존 power-tensor/multipole-vector readout과 비교한다. “powers-only보다 낫다”만으로는 현재 문헌의 strongest baseline을 이긴 것이 아니다.
4. 동일 simulation IDs의 여러 pipeline outputs가 존재하면 그 pairing을 그대로 유지한다. 독립적으로 섞거나 map마다 별도 random draws를 결합하면 common-sky uncertainty가 사라진다.
5. cross-WMAP/Planck covariance가 없으면 full-mission joint significance를 선언하지 않는다. 관측된 deterministic map discrepancy 또는 특정 paired Planck simulation conditional result는 그 범위에서 여전히 유효하다.

### 즉시 reject해야 할 해석

- 실측 O를 넣어 얻은 PSD/rank 성공을 물리적 공동성 검출로 해석.
- 실제 tensor data가 아닌 임의의 독립 Gram entries를 projection해서 feasibility를 회복한 뒤 원자료가 일치한다고 해석.
- Q-derived chirality와 primordial parity violation 또는 gravitational-wave helicity를 동일시.
- 여러 map/component pipelines를 독립 cosmological realizations로 세어 p-value를 곱함.
- noisy summaries에 exact Gram identity가 조금 어긋났다는 이유만으로 새로운 물리를 주장. 같은 upstream tensor에서 계산된 quantities라면 우선 구현/precision/unit mismatch를 의심해야 한다.
- R32의 complete contraction fibres를 전체 global SO(3) orbit classification으로 소개.

## 4. 대안: target-specific common-law bounds

이 경로는 R152의 기존 구현과 직접 연결된다. 하지만 일반 finite event LP와 pair/triple constraints가 bounds를 줄인다는 사실은 선행 결과다. 새 연구가 되려면 구체적 물리 event를 먼저 정하고, **그 event를 식별하는 최소 추가 joint information**에 대해 새로운 sufficient/necessary condition 또는 실제 관측적 비용 절감을 제시해야 한다.

`min/max cᵀp` subject to `Ap=b,p≥0`에서 c가 모든 feasible differences에 직교하면 event probability가 point-identified된다. 모든 feasible p가 strictly positive인 경우 `c∈row(A)`가 그 조건이며, boundary support가 강제되면 relative feasible face로 제한한 조건을 써야 한다. 이 역시 기본 convex/linear algebra다. 따라서 새로운 theorem title보다 특정 과학적 event의 의미와 최소 필요한 joint experiment가 중심이어야 한다. 기존 P1 working law의 숫자를 재계산하여 physical cosmic memory로 승격하는 경로는 지지하지 않는다.

## 5. 과학적 novelty/significance 판정

현재 문헌 대조만으로 다음처럼 판정한다.

| 주장 | 근거 상태 |
|---|---|
| tensor covariant, discriminant, pseudoscalar 존재 | literature-supported / established |
| finite Gram/Schur completion, exact finite event LP | established |
| posterior CMB morphology 및 여러 maps/release 비교 | 이미 수행된 literature-supported approach |
| R32 exact contraction image·sharp constant | 내부 derived; 이번 targeted search에서 동일 정리 발견 못함, priority unresolved |
| 공통 Q의 4D invisible fibre decomposition | 직접 유도 가능; 일반 수학의 특수 적용. 단독으로 결정적 novelty 부족 |
| 이 분해가 실제 map differences의 새로운 구조를 드러냄 | numerical result 및 competing-summary comparison 후 판단 |
| 우주론적 anisotropy·causal contamination·primordial parity discovery | 현재 문헌 조사로 성립하지 않음 |

**권고:** R175를 “새 일반 통계학”이나 “새 CMB anomaly”로 시작하지 말고 **exact common-fibre geometry와 common-sky comparison의 방법 논문 후보**로 수행한다. 강한 실측 결과가 없으면 R32의 후속 section/companion methodological study로 두는 것이 맞다. 데이터가 부족하다는 이유만으로 순수한 tensor theorem의 가치를 없애지도 말아야 하지만, 작은 선형대수 corollary를 큰 이론적 breakthrough로 포장해서도 안 된다.

## 6. 검토 범위와 검색 오류 보존

- 실제 사용: Exa 다중 검색/원문 읽기, SciSpace 2개 목적별 검색, Parallel 2개 독립 질문, 공식 publisher/arXiv 검색 교차검증.
- `SEARCH_EVIDENCE.json`, `SEARCH_EVIDENCE_ADDITIONAL.json`에 검색 반환을 보존했다. 이 raw evidence에는 비관련 검색 결과도 있으므로 이 보고서의 source list가 실제 인용 범위다.
- SciSpace의 자동 TL;DR가 Hailperin 논문과 무관한 책을 설명하는 오류를 발견했다. 해당 TL;DR는 증거로 사용하지 않았다.
- 중간에 `1101.4623`을 Gram 논문 식별자로 잘못 요청했으며, 반환된 complex-analysis 문헌은 전부 제외했다. 올바른 Laurent–Varvitsiotis ID는 `1204.0734`다.
- 일부 일반 웹 open은 DOI/arXiv HTML에서 Internal Error를 냈다. 동일 원문을 Exa fetch로 확인했고, primary source 식별자·절을 보고서에 남겼다. 서버 오류를 문헌 부재로 해석하지 않았다.
- Gandhi 2026은 publisher abstract만 직접 읽었으므로 full-text methods comparison은 unresolved다. 그 초록만으로도 generic posterior power-tensor comparison의 priority 경쟁은 명확하다.

## 7. Source links

- Desmorat et al.: https://arxiv.org/abs/2105.14930v2
- Pisanty et al.: https://arxiv.org/abs/2603.26793
- Laurent–Varvitsiotis: https://arxiv.org/abs/1204.0734
- Slosar–Seljak: https://arxiv.org/abs/astro-ph/0404567
- de Oliveira-Costa–Tegmark: https://arxiv.org/abs/astro-ph/0603369
- Copi et al.: https://academic.oup.com/mnras/article/449/4/3458/1176123
- BeyondPlanck XI: https://www.aanda.org/articles/aa/full_html/2023/07/aa44619-22/aa44619-22.html
- Cosmoglobe DR1 I: https://www.aanda.org/articles/aa/full_html/2023/11/aa46414-23/aa46414-23.html
- Patel et al.: https://arxiv.org/abs/2405.03024v2
- Gandhi: https://www.worldscientific.com/doi/10.1142/S0217732326501075
- Herold et al.: https://arxiv.org/abs/2509.03720v2
- Nofi et al. I: https://doi.org/10.3847/1538-4357/ae685f
- Nofi et al. II: https://arxiv.org/abs/2509.03719
- Hailperin: https://doi.org/10.1080/00029890.1965.11970533
- Prékopa: https://doi.org/10.1287/opre.38.2.227
- Prékopa–Gao: https://www.sciencedirect.com/science/article/pii/S0166218X04001386
