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
