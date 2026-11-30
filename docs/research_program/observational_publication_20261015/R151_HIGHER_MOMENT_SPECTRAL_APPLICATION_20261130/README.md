# R151 — BASS·REC·REI를 적용한 직접 고차 모멘트 분광 연구

기존 R150의 source·기하·관측자 계약을 유지하면서 **B3/B4와 M0…M6를 직접 수송하는 htt_base consumer**를 구현했다. 이론 R1–R10 뒤 코딩 C1–C10을 진행했으며, 33개 native 실행과 주파수·HFI·FIRAS 분석을 완료했다. 각 단계는 별도 커밋으로 게시한다. 이 문서는 C10 산출물이다.

60개 과학 노드와 129개 연결의 원래 state·acceptance는 보존했다. 이번 구현·실행의 완료와 전체 연구 프로그램의 과학적 완료는 별도로 기록한다.

## 핵심 산출물

- [전체 실제 결과와 수렴 비교](C8_AGGREGATE/REPORT.md)
- [paired source 응답 자체의 차수 민감도](C8_PAIRED_ORDER/REPORT.md)
- [정확한 유한 모멘트 실현가능성 witness](C8_REALIZABILITY/REALIZABILITY_WITNESSES.md)
- [60-node 로컬 분석 인수인계](LOCAL_ANALYSIS_HANDOFF.md) · [남은 입력과 취득 준비](INPUT_GAPS.json)
- [독립 검토](C9_REVIEW.md) · [관측 자료](OBSERVATIONAL_INPUTS/FIRAS_RECEIPT.json)

## 세 코드의 현재 상태와 응용

| 코드 | 확인한 GitHub commit | 실행된 production tree | 최신 tree와 동일 |
|---|---|---|---|
| bass | `9705a7dd4b65236af3c9e080f360b88c6b433834` | `ff9d52b6bd872780506cc3271b415e563e8bfa62` | True |
| rec | `c8d2804437ae3a5304e63984f6a737e1fda1560a` | `877e918c0b92a9be456c26544bf75682be4879c0` | True |
| rei | `5a2c36b742bf02951186d48b971f32828cb80aca` | `66383db1ceee9667bea24f2a57a24609c31442e2` | True |

확인 시각 UTC: 2026-11-30T04:35:28.758716+00:00. 전체 mutable-head 변경 목록은 [LATEST_PRODUCERS.json](LATEST_PRODUCERS.json)에 있다. 
BASS의 고정 기하·충돌 경로에 geometry-matched REC history와 명시한 REI source increment를 적용했다. 새 Rust delta는 htt_base의 consumer patch이며 producer working files를 수정하지 않았다. REC+(REI_full−raw)는 지정된 개입이며 새 공동 chemistry solution으로 표시하지 않는다.

## 이론과 계산 계약

\(u=\ln(T/T_\mathrm{ref})\), \(M_k=\int u^kQ(du)\), \(B_p=\int e^{pu}Q(du)\)로 둔다. \(Q\)는 transverse coherency measure이고 trace는 intensity다. Metric은 \((-+++ )\), \(T_\mathrm{ref}=2.72548\,\mathrm K\), \(T_\mathrm{emit}=4363.49348\,\mathrm K\), \(\eta_\mathrm{end}=\ln1601\)이며 SI의 \(c,h,k_B\)를 유지한다.

유한 frame/temperature shift는 \(M_k^\prime=J[\sum_{j=0}^k {k\choose j}s^{k-j}M_j]J^\mathsf T\), \(B_p^\prime=e^{ps}JB_pJ^\mathsf T\)다. Cold Thomson rest-frame 연산자는 같은 \(6\times6\) LHS와9 RHS를 사용하고 streaming은 \(\dot M_k=A_0M_k+k\widetilde R M_{k-1}\)인 삼각계다. 이 물리 모형에서 유한 moment subsystem은 정확히 닫히며 수치 time/angular 절단과 주파수 Taylor 절단은 남는다.

평균 로그온도 \(a=M_{1I}/M_{0I}\) 주위의 복원은 \(N_K(x)=\sum_{k=0}^K D^kn_P(xe^{-a})C_k(a)/k!\), \(D=-x\partial_x\)다. \(C_{1I}=0\)이어도 \(C_{1Q},C_{1U}\)는 유지한다. Gray M0와 모든 signed moment도 보존한다.

기본 원리는 [Stebbins2007](https://arxiv.org/abs/astro-ph/0703541)과 [Pitrou–Stebbins2014](https://arxiv.org/abs/1402.0968v2) 등 기존 이론에 근거한다. [PRIMARY_SOURCES.json](PRIMARY_SOURCES.json)은 최신 인접 연구와 실제 검색 근거를 포함한다. 이번의 기여는 고유한 Bianchi/source 경로에 대한 구현·정량 비교와 근거이며, 모멘트 hierarchy 자체의 최초성을 주장하지 않는다.

## 실제 source 응답

다음은8192 steps, background/spectral l16, centered order6, HFI217의 ell2–8 signed-coefficient contrast RMS다. 온도 단위는 µK이며 한 셀의 순서는 T/E/B다. 상대 변화는 paired8192 response−paired4096 response의 norm을 8192 response norm으로 나눈 값이다. 두 RMS 크기를 직접 차감하지 않는다.

| 기하 | 개입 | RMS T/E/B [µK] | 시간 세분화 상대 변화 T/E/B |
|---|---|---:|---:|
| VIh | REC_source | 0.00100601 / 0.000161976 / 0.000108999 | 8.51539e-05 / 9.33048e-06 / 8.52126e-06 |
| VIh | REI_source | 0.00250141 / 0.000566898 / 0.000193912 | 1.04004e-05 / 8.55315e-06 / 1.81105e-05 |
| VIh | late_tail_he25 | 10.5393 / 2.55525 / 0.560737 | 2.33166e-05 / 2.04284e-05 / 3.45077e-05 |
| VIh | late_tail_he35 | 9.62862 / 2.31224 / 0.550548 | 2.12013e-05 / 1.81544e-05 / 3.18344e-05 |
| VIIh | REC_source | 0.000207481 / 2.32897e-05 / 2.15757e-05 | 1.8181e-05 / 1.43548e-05 / 1.11311e-05 |
| VIIh | REI_source | 2.18028e-05 / 4.99246e-06 / 2.54639e-06 | 1.41662e-05 / 1.4096e-05 / 2.38976e-05 |
| VIIh | late_tail_he25 | 0.0313927 / 0.0073769 / 0.00135507 | 1.39729e-05 / 1.22562e-05 / 3.87177e-05 |
| VIIh | late_tail_he35 | 0.0325245 / 0.0076815 / 0.00174064 | 1.30125e-05 / 1.13284e-05 / 3.54738e-05 |

REC는 actual−raw, REI는 actual_rei−actual이다. he25/he35는 z≤4 source completion의 helium-transition midpoint 2.5/3.5를 기준3.0과 비교하며 width0.3과 원래 source rows를 유지한다. 이는 명시한 conditional histories의 차이이며 fitted posterior uncertainty나 검출 유의도는 아니다. 시간 세분화 안정성과 독립 spectral-angle 변화, 그리고 paired-response 차수 민감도는 각각 별도 결과로 보존했다.

## 고차 모멘트의 실현가능성

33개 결과를 원래 native float에서 정확한 유리수로 평가했고, 선택한 후보 중 29개 job에서 음의 exact polynomial witness를 얻었다. 
양의 matrix measure이면 모든 degree≤3 vector polynomial에 대해 \(\sum_{ij}c_i^\mathsf TM_{i+j}c_j=\int v^\mathsf TQv\ge0\)이어야 한다. 정확한 음수는 저장된 finite-float tuple의 불일치 증거이며 물리 연속체 해의 부재나 오차 크기 인증은 아니다. 후보가 음수가 아니어도 양의 측도 존재가 증명되지는 않는다. 특히 scalar C4/C6가 비음수여도 full polarized block-Hankel 위반은 남을 수 있다.

유도한 support-free order2 remainder bound는 양의 측도 전제가 필요하므로 native 결과에는 적용하지 않았다. 음의 moments/eigenvalues를 자르거나, 작은6−4 차이를 전체 오차 상계로 대체하지 않았다. 현재 raw/centered2·4·6 차이는 재구성 민감도이고 B3/B4는 별도로 수송한 비교 기준이다.

## 검증·최적화·인수인계

- 실제 Python 통합31 tests와45 subtests, Rust9 tests가 통과했다. 비교 가능한 21개 실행의 2149개 column 비교가 모두 C1 기준을 만족했고 exact equality도 True다.
- 첫 Rust inverse-boost 고차 검사 실패는 보존했다. 독립 atomic comparator와 연산 규모의 roundoff 계약으로 검사를 수정했으며 production executable SHA는 수정 전후 동일하다.
- 실제 VIh moment array에서 차수 prefix 공유 kernel은 반복 계산 대비2.208배였다. 출력 배열은 bitwise equal이며 native solver 전체의 속도비로 확대하지 않는다.
- Native build 없이 저장된 VIh moments에서 HFI·FIRAS를 재분석했고 모든 파생 배열이 원래 결과와 정확히 같았다. [실행 receipt](C9_REANALYSIS.json)
- FIRAS 공식43주파수 residual/diagonal sigma/Galactic template를 실제 취득했다. 2.725K release reference 변환은 분리했다. 현재 진단은 nominal-frequency intensity이며 full response/covariance likelihood가 아니다.
- 전체60-node overlay는9 direct,17 prerequisite,34 reused 관계를 제공한다. 원래 acceptance 변경은0이다.

남은 물리·자료는 Te(z)와 electron distribution, thermal Compton/microscopic recoil 연산자, detector/component/beam/mask 응답과 covariance, late-He history의 관측 forward model 등이다. 기존 Pantheon+/SDSS/Planck/Gaia 입력과 준비된 선택 다운로드는 [인수인계](LOCAL_ANALYSIS_HANDOFF.md)에 연결했다.

## 단계별 게시와 작업 정리

[R1](R1.md)부터[R10](R10.md), [C1](C1.md)부터[C10](C10.md)까지 실제 계산·구현·결과를 기록한다. C10 이전19개의 확인된 push는 [stage receipts](STAGE_PUSHES_BEFORE_C10.json)에 있고 C10 자체는 이 report를 포함한 commit이다. 백업 member readback과 소유한 실행 폴더 정리의 실제 결과는 [backup](C10_BACKUP.json), [cleanup](C10_CLEANUP.json), [final check](C10_FINAL_CHECK.json)에 있다. 기존 사용자 작업과 고유 historical backups는 보존하며 새 worktree는 만들지 않았다.
