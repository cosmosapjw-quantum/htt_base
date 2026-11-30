# R152 최종 연구 결과 — 공통법칙과 관측 계산으로 연결한 FRG

작성 시각: 2026-11-30T17:57:31.830140+09:00. 이론 R1–R10과 후속 코딩 C1–C10의 산출물을 통합했다. 첨부 ZIP의 FRG는 **Filtered Relational Geometry**이며, 실제 htt_base 소비 경로에 적용했다. BASS/REC/REI의 실행 결과33개와 기존 P1/관측 입력을 사용했고 새 native 캠페인은 시작하지 않았다. 단계별 publication은 현재 연구 branch에서 이루어졌으며, 최종 C10 push 이후 local/remote HEAD 및20단계 ancestry를 별도 receipt로 확인한다.

## 확보한 계산 결과와 의미

### 1. 공동 이력의 정보는 개별 임계값 진단보다 풍부하다

P1의 원래2,048 draw ID·weight와10개 strict threshold를 보존했다. 개별 이진 threshold 이력의 최대1차 Markov KL은0.00079662125916328 nat다. 동일한 threshold 전체를 한 번에 표현한 joint-bin law는 실제135개 상태/Cartesian560개 상태이며, 1차 Markov section에 대해 **KL=0.049130224638559 nat, path TV=0.076818020439339**다. 2차 section에서도 KL=0.025784452756918, TV=0.047052474928553가 남고, 네 window의 전체 이력을 보존하는3차 section은 원래 finite law를 재구성한다.

이는 개별 사건에서 작은 오차를 관찰했다는 이유만으로 더 풍부한 joint readout의 Markov 근사를 승인할 수 없음을 보여 주는 실제 HTT 결과다. Deterministic quadrature를 iid sample로 바꾸지 않았으며, 물리적 memory의 관측 유의도를 주장하지 않는다. **Physical unknown mass=1, physical Π=null**을 유지했다.

Common-law LP는 동일한 joint witness 위에서 사건을 평가한다. t=.03에서 네 깊이 모두 초과할 실제 질량은0.27783203125, 1차 section 값은0.2804222106933594다. 그러나 adjacent pair만 주면 허용 범위는[0.06201171875,0.49169921875]다. t=.04의 at-least-two 사건은 pair-only 범위[0.73095703125,0.83642578125]가 adjacent triple을 추가하면 실제값0.7548828125로 고정된다. 추가 정보의 효과는 사건마다 다르다. Primal law, dual, residual correction과 gap을 모두 보존했다.

### 2. 식별가능성을 계산하고 실제 FIRAS 상관 입력을 회수했다

원 논문 [Fixsen et al.1996](https://arxiv.org/pdf/astro-ph/9605054)의43 lag coefficient를 회수하고, Table4의172개 수치가 기존 배포 데이터와 일치함을 확인했다. Cij=σiσjQ|i−j|를 원래43개 bin 순서로 구성했다. 네 자리 nominal spacing과 두 자리 printed frequency의 rounding 차이 때문에 주파수 차이로 Q를 임의 보간하면 안 된다. 이것은 출판된 추정 상관 근사이며 전체 calibration/foreground/model uncertainty를 모두 제공하지는 않는다.

33개 실제 fixed template에 diagonal 및 published correlated metric을 각각 적용하여66개 quotient 결과를 얻었다. **64개는 declared rank에서 estimable,2개는 numerically_unresolved_target**이며 후자에는 amplitude/covariance를 반환하지 않는다. Exact covariance nullspace를 모델의 noise-free equation으로 해석하려면 별도 authority가 필요하고, 표본 공분산의 rank deficit을 그 authority로 쓰지 않는다.

대표 VIh template의 amplitude는 diagonal0.00248139394889에서 correlated0.00232463768537로 바뀌고, VIIh는1482.89312176에서1391.95439977로 바뀐다. 이 값은 정해진 template의 working amplitude이며 물리적 family parameter 또는 calibrated uncertainty가 아니다. 같은 평균에서 두 Gaussian covariance 법칙을 비교한 KL은 정방향14.093728732542782, 역방향4.059171920195736 nat다. Pinsker 상한은 둘 다1이어서 작은 TV를 보장하지 않는다. Pointwise covariance 비교33개와 mean-shift 비교66개에서 nuisance는 명시적으로0에 고정되어 있으며 profiled fit과 구분한다.

### 3. 저장 모멘트의 정확한 대수적 결과와 연속체 물리를 분리했다

현재33개 FIELDS의 identity를 확인했다. 이전29개 job의 음의 polynomial witness를 Fraction으로 재계산했고, 추가4개 job도 selected full3D negative witness를 갖는다. 추가14개 selected ray의 exact rational screen contraction에서는 **14개 모두 rank8의 positive polynomial operator realization**을 구성했다.

Full3D tuple과 EᵀM E reduced tuple은 다른 입력이다. 결과는 모든 ray의 분류, native continuum의 positivity 위반 또는 solver 오차 원인 판정이 아니다. B3/B4까지 동일한 atom/weight로 실현하는 조건, 물리 support, time/angular/roundoff forward-error budget은 여전히 별도 의무다. 원래 signed moment를 clipping·symmetrization·재정규화하지 않았다.

## 구현·검증·최적화

새 production 모듈은 `law_completion`, `law_diagram`, `physical_identifiability`, `moment_realization`, `frg_observations`다. Common-law 사건·nuisance union, sparse marginal/context 제약, history KL/CMI, singular covariance quotient, exact matrix moment/interval extension, common-carrier verifier, conditional spectral/likelihood bounds를 제공한다. Sparse response는14,641개 finite candidates와 triple projection 판별 예제를 통과했다.

최종 canonical 검산은 **156개 top-level tests와45개 subtests 통과**다. 네 실제 application을 반복 실행하여 시간·별도 검증한 provenance field 외의 scientific JSON이 일치했고,73개 FIRAS matrix array는 원소 byte까지 같다. 한 번의 독립 검토가 찾은 두 generic API 결함을 수정했다. Hybrid suffix support가 누락되면 수치 bound를 반환하지 않고, compatibility LP는 원래 auxiliary cap을 보존한다. Terminal observable의 공통 carrier 검사도 추가했다. 수정 후 P1 전체 결과는 C7와 byte-identical이다.

동일한66개 target workload에서 whitening 준비66회를2회로 줄여 median **2.277배** 빨라졌다. P1의16-state mass reduction kernel은 같은2048행 결과를 유지하면서 **133.045배** 빨라졌다. Native integration 또는 전체 pipeline 속도로 확대하지 않는다. Rank tolerance16/64/256×43ε 범위에서는66개 target의 status·estimate·covariance가 바뀌지 않았다.

## 6개 주제·7개 교차 경로·60개 노드

원래60개 node object/state/acceptance,129개 ordered edge와 R149 analysis jobs를 보존했다. 이번 기여는 **direct9 / prerequisite23 / inherited28**이다. 직접 기여는 해당 노드의 명시된 부분 계산을 수행했다는 뜻이며,60개 과학 목표 전체가 완료되었다는 뜻이 아니다. 새 원래 science acceptance는0개다.

| 주제 | 바로 이어갈 실제 로컬 분석 | 추가로 필요한 근거 |
|---|---|---|
| P1 | 같은 draw의 completion 폭, history order, anchor/selection sensitivity | physical anchor와 같은 selected source의 calibration law |
| P2 | Commander/SMICA/split의 signed residual과 nuisance quotient | same-release foreground/noise/selection joint null |
| P3 | CF4의 method·group·PV·depth/patch 비교 | 공유 calibration/PV covariance와 verified velocity conventions |
| P4 | 같은 관측공간의 endpoint boost/global-history response 비교 | 실제 response columns, radio reselection, cross covariance |
| P5 | source/resolution/spectral-order 및 두 FIRAS metric 비교 | family/IC·Planck operator·injection·forward-error qualification |
| P6 | 복구 Gaia3142개 source의 frame/AGN/scan split과 CF4 조합 | optical response, source-motion null, same-congruence covariance |

전체 노드별 결과·남은 입력·다음 실행은 [PROGRAM_MAPPING.json](PROGRAM_MAPPING.json), [INPUT_GAPS.json](INPUT_GAPS.json), [LOCAL_ANALYSIS_HANDOFF.md](LOCAL_ANALYSIS_HANDOFF.md)에 있다. C4는7개 prepared products 중5개 기존 product의 checksum을 확인했다. SDSS catalog/mocks는 일치한 version/byte budget이 아직 없으므로 exact acquisition 명령을 준비해 두었다. Gaia3142행의 현재 FITS는 별도로 검증되어 재사용한다. 이미 존재하는 큰 파일을 다시 받지 않았다.

## 최신 producer와 보존 상태

마지막 producer 확인 시각은 2026-11-30T17:48:15.817358+09:00이다. 새 GitHub head들을 확인했으며, 이번 실제 소비에 사용한 production subtree는 셋 모두 동일하다. Repository 전체의 byte identity를 주장하는 것은 아니다.

| Repo | 확인한 GitHub HEAD | 소비 production tree | 동일성 |
|---|---|---|---|
| bass | `3382562b76e9dc0c205290085da5cab07d3aa5de` | `ff9d52b6bd872780506cc3271b415e563e8bfa62` | True |
| rec | `237721a7053534cc0d6517ad7fb9632dea2d607c` | `877e918c0b92a9be456c26544bf75682be4879c0` | True |
| rei | `974d430623cfdac14b7b536af5ee3ce10db3999b` | `66383db1ceee9667bea24f2a57a24609c31442e2` | True |

원래 사용자 변경1,144개 status row와 그 SHA256, AGENTS.md, R78 science DAG 및 첨부 ZIP identity가 유지된다. 새 worktree는 만들지 않았다. 이번 소유 임시폴더의 **64개 파일/1,638,792 bytes**를 지우기 전에, **361개 archived payload 전체를 새 디렉터리에 실제 복원하여 크기·SHA256을 검증**했다.

백업: `/home/cosmosapjw/research_cycle_backups/htt_r152_frg_f209a9f3a3_20261130.tar.gz`  
크기: 3,097,167 bytes  
SHA256: `fff3d66a0228a05c041dc1438980a88bbe737b7b309a317df422189f3caedf95`

기존 고유 backup과 R148 경로는 보존했다. Cleanup의 범위는 이번에 만든 R152 임시 run뿐이다. 복원용 임시 디렉터리도 제거했고, 추가/삭제된 기존 worktree는0개다. [C10_BACKUP.json](C10_BACKUP.json)과 [C10_CLEANUP.json](C10_CLEANUP.json)이 정확한 범위를 기록한다.

## 단계별 기록

| 단계 | 산출물 | 확인된 commit |
|---|---|---|
| [R1](R1.md) | R152 R1 — FRG 공동 법칙을 실제 HTT 분석에 연결 | `83d3b0992b22` |
| [R2](R2.md) | R2 — reusable evidence and three concrete HTT applications | `08263f8ffc3a` |
| [R3](R3.md) | R3 — definitions, assumptions, and claims to carry into computation | `ccfa52d524bd` |
| [R4](R4.md) | R4 — competing constructions and representative HTT calculation | `b399b494e84e` |
| [R5](R5.md) | R5 — constructive derivations completed | `0680a7a22240` |
| [R6](R6.md) | R6 — mathematical checks and independence of evidence | `71232a3c8824` |
| [R7](R7.md) | R7 — executed finite theory and actual-input discriminators | `78097e4c96be` |
| [R8](R8.md) | R8 — decisions after constructive and finite evidence | `e6f8487bdf1d` |
| [R9](R9.md) | R9 — theory to production computation contract | `a2b0346b146f` |
| [R10](R10.md) | R10 — completed theory unit and executable coding handoff | `df800eddd7aa` |
| [C1](C1.md) | C1 — implementation baseline and acceptance | `9ec7a044f742` |
| [C2](C2.md) | C2 — formula, source and code mapping; recovered FIRAS correlation input | `da137348ebb9` |
| [C3](C3.md) | C3 — numerical design and error classification | `bf333a3a4e85` |
| [C4](C4.md) | C4 — execution DAG, bounded resources and prepared inputs | `1c09270b8d0e` |
| [C5](C5.md) | C5 — implemented theory-to-observation path | `1ba0f383de23` |
| [C6](C6.md) | C6 — actual integrated verification | `293e9cbb2646` |
| [C7](C7.md) | C7 — actual source-bound scientific applications | `ed8734ccbba1` |
| [C8](C8.md) | C8 — replay, rank sensitivity, measured optimization and analysis handoff | `f393fc2eb489` |
| [C9](C9.md) | C9 — one independent review, bounded corrections and verified outcome | `f209a9f3a3a5` |
| [C10](C10.md) | 결과 통합·복구 검증·소유 임시폴더 정리·최종 공개 | 이 보고서를 포함하는 커밋 |

마지막 commit SHA를 자기 자신의 파일에 넣는 순환은 만들지 않았다. C10 commit은 이 파일을 포함하는 Git commit이며, final local/remote SHA·20단계 ancestry·정리 상태는 `/home/cosmosapjw/htt_r152_final_verification.json`과 최종 전달 응답에서 확인한다.

## Scientific novelty/significance의 현재 수준

확립된 확률·Gauss–Markov·행렬 moment 이론을 재사용하고, 프로젝트의 typed common-law/관측-quotient/모멘트 소비 경로를 구성적으로 연결했다. 새로 확보한 것은 실제 HTT 입력에서의 readout-dependent history discrepancy, joint-event identified ranges, source-matched covariance sensitivity, exact selected moment witnesses와 실행 가능한 방법론이다. 국제적 정리 우선권, calibrated physical detection 또는 continuum no-go는 주장하지 않는다. 다음 물리적 진전은 이미 준비된 코드에 실제 anchor·selection/covariance·response·error-budget 입력을 연결하여 original node acceptance를 충족하는 데 달려 있다.

![Actual P1 and FIRAS results](FIGURES/COMMON_LAW_AND_FIRAS.png)

그림의 선과 음영은 평가한10개 threshold를 연결한 표시다. 새 중간 threshold 계산이나 confidence interval을 뜻하지 않는다. [Vector PDF](FIGURES/COMMON_LAW_AND_FIRAS.pdf)와 source provenance도 보존했다.
