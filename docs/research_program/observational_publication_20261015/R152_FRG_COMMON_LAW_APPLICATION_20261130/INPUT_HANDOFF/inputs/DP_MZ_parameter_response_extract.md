# Extracted source snapshot

Source: DP_MZ_Parameter_Response_Research_20261123.md
Library ID: libfile_045964710ba48191ae04dbd779ef433a
File ID: file_00000000a05881fa93e858f5b3586816
Read range: 486–580; version: not supplied.
This is a text extraction, not original-byte materialization.

## 8. 기존 5변수와 6대주제·7교차 축에 통합

5변수는 richer carrier와 law의 다섯 view로 유지한다.

| view | 매개변수 응답 |
|---|---|
| \(x_s\) | signed tensor/multipole/field의 tangent, DP 관측값 또는 scale response |
| \(Q_s\) | \(Q'=Dq[x]x'+\partial_s q\); body 변경과 eigenvalue/최적화 퇴화점 구분 |
| \(\Pi_s\) | matched law 및 strict tail event의 공동 변화 |
| \(F_s\) | event boundary 이동과 measure 변화의 합 |
| \(G_F\) | 기존 physical transport 의미를 보존하면서 \(\mathcal R_sF=dF/ds\) 또는 명시한 \(G_F[\gamma]\) 추가 |

정칙한 연속 event surface에서 \(F_s=P_s(f_s>0)\)이면

\[
F_s'
=E_s[\delta(f_s)\partial_s f_s]
+\operatorname{Cov}_s(1_{\{f_s>0\}},\mathcal S_s).
\tag{23}
\]

첫 항은 coarea boundary integral의 약기다. 이산 threshold jump나 support 변화는 exact difference/transition law로 처리한다. \(\Pi_s=P_s(T_s>t_s)\)에서도 \(\partial_s f_s=\partial_sT_s-t_s'\)를 사용한다. canonical strict-tail 의미를 유지한다.

### 8.1 여섯 대주제

| 기존 대주제 | 가장 직접적인 확장 | 완료에 도움을 주는 방식 |
|---|---|---|
| P1, tensorized 5변수 추론 | score·event·gauge response | law 변화와 functional 변화 분리, 동일 draw ID의 pushforward 유지 |
| P2, low-\(\ell\) morphology·복사 관측량 | beam/scale semigroup, mask-induced memory | 실제 혼합 연산자에서 필요한 보완 mode만 선택 |
| P3, 방향·깊이별 Hubble 관측량 | redshift/window/공분산 parameter 응답 | 관측 깊이 변화와 source/selection 변화를 분해 |
| P4, radio dipole·observer boost/tilt | nested-cut DP, 조건부 mark likelihood | 동일 catalogue 중복계수 방지, signed vector의 cut 응답 분석 |
| P5, 비등방·Bianchi 분류 | 한 class 내부의 물리 모수 tangent | 연속 모수의 식별 가능한 조합 탐색; class 간 비교는 이산적으로 유지 |
| P6, beyond-FLRW 운동학 | 광선·source·observer parameter 미분 | fixed-redshift endpoint와 frame response를 포함한 multi-probe 비교 |

### 8.2 일곱 PHY 교차 조합

정본 R78의 조합 자체를 유지했다.

| 교차 ID | 기존 구성 | 이번 보조 연구의 적용 |
|---|---|---|
| PHY-01 | P3/P6/P5 | 깊이·곡률·운동학 tangent와 optical endpoint 응답 |
| PHY-02 | P2/P6/P5 | 복사 morphology의 scale response와 물리 source response 분리 |
| PHY-03 | P2/P4 | 동일 boost 후보의 CMB·radio 응답 및 각 선택 연산자 연결 |
| PHY-04 | P6/P4/P5 | boost/tilt와 flux-selection nuisance 방향의 분리 |
| PHY-05 | P5/P6 | class 내부 tangent와 관측 frame/물리 등가성의 비교 |
| PHY-06 | P1/P2/P5/P6 | 하나의 선언된 joint law에서 5변수 response 적용 |
| PHY-07 | P1/P3/RADIO_DIPOLE | nested source/window law와 공동 uncertainty propagation |

이 표는 실행 연결이며 노드 완료 판정이 아니다. R78의 60개 노드·129개 간선을 변경하지 않았다.

## 9. 해소된 부분과 남은 입력

**이번 연구에서 확보한 것**

- 물리적 시간에 한정하지 않는 실제 생성자·흐름·기억항.
- 같은 sample을 공유하는 cut/exposure/scale coupling.
- 정규화된 법칙의 response와 충분상태 closure.
- baseline 조건부 likelihood로 전체 population amplitude nuisance를 제거하는 경로.
- 실제 R100 radio·CF4 자료에서 새로운 parameter response.
- optical fixed-redshift sensitivity를 구현할 정확한 미분식.

**외부 입력이나 후속 구현이 필요한 것**

CF4의 보정 전 원표·rejected population·부호 계보, LoTSS 내부 RMS/완전도, Gaia calibration, CMB matched split/noise law, 외부 native transfer atlas 등은 기존 상태를 유지한다. 한편 공동 per-cell cut likelihood, nuisance-profiled CF4 tangent, optical tangent/event 구현은 현재 코드로 이어갈 수 있다.

우선순위는 (1) 기존 per-cell maps의 conditional nested likelihood, (2) 실제 Schur/profile inference의 covariance response, (3) 22-state optical tangent와 endpoint correction, (4) 실제 mask operator의 scale closure 순이다. 각 단계는 새로운 데이터를 기다려야 하는 부분과 지금 가능한 조건부 계산을 분리한다.

## 10. 실행·검토·파일

세 연구 경로의 코드는 기존 checkout의 Python 3.12.3, NumPy 2.5.4, SciPy 1.18.1, SymPy 1.14.0에서 단일 BLAS/OpenMP/MKL/NumExpr thread로 실행했다. 독립적인 유한 합, count-space matrix, sparse matrix exponential, ODE, convolution quadrature 및 symbolic identity를 사용했다.

Wolfram 연결 요청은 실패했으므로 Wolfram 검산을 주장하지 않는다. 해당 대수식은 SymPy 및 별도 수치 표현으로 확인했다. DP 경로 첫 실행의 NumPy boolean JSON 직렬화 오류는 Python bool 변환으로 수정했으며 계산 모형은 바꾸지 않았다.

독립 검토는 한 번 수행했다. forward probability generator와 backward observable generator의 기호 구분, mark law가 baseline count/latent intensity에 의존하지 않는 전제의 명시를 문서에 반영했다. 이 수정은 수치 코드나 결과를 바꾸지 않았다. 독립 checker는 저자 코드를 import하거나 재실행하지 않고, 28개 finite count state의 backward drift를 유리수로 확인했다. 별도 clock의 kernel 잔차는 1.11×10⁻¹⁶, optical event chain-rule 잔차는 4.44×10⁻¹⁶였고, CF4를 Cholesky whitening/eigenmode로 재계산한 값은 저자 결과와 1.98×10⁻¹³ 이내로 일치했다. 같은 기계·수치 라이브러리를 사용한 별도 구현이라는 독립성 범위를 유지한다.

원본 연구·코드·결과 위치:

`/home/cosmosapjw/Dropbox/bianchi/htt_base/docs/research_program/observational_publication_20261015/AUX_DP_MZ_PARAMETER_FLOW_20261123/`

- `DP_PARAMETER_THEORY.md`, `dp_parameter_checks.py`, `DP_PARAMETER_RESULTS.json`, `DP_PARAMETER_SOURCES.json`
- `MZ_PARAMETER_THEORY.md`, `mz_parameter_checks.py`, `MZ_PARAMETER_RESULTS.json`, `MZ_PARAMETER_SOURCES.json`
- `STATISTICAL_PARAMETER_THEORY.md`, `statistical_parameter_checks.py`, `STATISTICAL_PARAMETER_RESULTS.json`, `STATISTICAL_PARAMETER_SOURCES.json`
- `REVIEW.md`, `REVIEW_RESULTS.json`, `HANDOFF_LOCAL_AGENT.md`, `CONTEXT.json`, `README.md`, `END_STATE.json`

주요 입력 SHA256:

| 입력 | SHA256 |
|---|---|
| R100 radio 결과 | `4c2be49a7c3b391fc2151b1ffc84a199c3b0a4951308dbb2dea5e91785e235e9` |
| R100 CF4 covariance NPZ | `7d5ecd55b776b8b9b97ae32385fd4573db8916846bb4c0a6dc5eca85eab18093` |
| R78 canonical DAG | `90aba8c1ca9c8e3a7744be0f071dcfe09b81e5353892aca13878191e20f58c11` |
| R100 optical source | `5abc53f7f611c9d47fefdbfdb443aba6daa842d7ab2442ce427ddfa870876e6a` |

종료 확인에서 HEAD는 기준 SHA와 같고 tracked working-tree 변경은 없었다. 보호한 AGENTS, canonical DAG, R69 이론 문서, R100 보고서 및 앞선 AUX 증거의 SHA가 모두 유지되었다. 이번 새 보조 연구 파일은 지정한 새 디렉터리에만 추가했고, stage·commit·push는 하지 않았다.


