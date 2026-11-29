# R150 — 현재 관측자와 편광·스펙트럼 응용 연구

2026-11-30 KST. BASS의 constrained native transport, 기하에 맞춘 REC 입력, REI electron-history intervention을 htt_base 관측량에 적용했다. 이 디렉터리는 이론 R1–R10과 코딩 C1–C10의 결과를 모은다. Producer 저장소의 원래 연구 노드나 코드는 수정하지 않았다.

**실제 결과:** 본 계획 37회와 초기 pilot 2회의 native 계산, 통합 테스트 68개·subtest 58개, HFI 4개 채널의 native-moment 적용 30개·positive-mixture 적용 5개. 기존 60-node / 129-edge DAG와 원래 state·objective·acceptance는 모두 유지했다. 실행 완료를 60개 과학 노드의 완료로 승격하지 않았다.

## 바로 사용할 파일

| 목적 | 파일 |
|---|---|
| 전체 수치표와 matched comparisons | [C8_COMPARISONS/SUMMARY.csv](C8_COMPARISONS/SUMMARY.csv), [AGGREGATE.json](C8_COMPARISONS/AGGREGATE.json) |
| REC/REI 응답 자체의 해상도 비교 | [C8_PAIRED/PAIRED_RESPONSE_CONVERGENCE.json](C8_PAIRED/PAIRED_RESPONSE_CONVERGENCE.json), 대응 NPZ |
| HFI 실제 응답 적용 | [C8_BANDPASSES/BANDPASS_APPLICATION.json](C8_BANDPASSES/BANDPASS_APPLICATION.json), [BANDPASS_FIELDS.npz](C8_BANDPASSES/BANDPASS_FIELDS.npz) |
| 각 실행의 원본·분석 배열 | RESULTS/<job_id>/attempt_0000의 RUN.json, NATIVE.npz, OBSERVER.json, FIELDS.npz, 해당 MIXTURE.json |
| 로컬 분석 및 데이터 취득 인수인계 | [PROGRAM_HANDOFF.md](PROGRAM_HANDOFF.md), [PROGRAM_MAPPING.json](PROGRAM_MAPPING.json), [ADDITIONAL_INPUTS.json](ADDITIONAL_INPUTS.json) |
| 독립 검토와 한계 | [INDEPENDENT_REVIEW/CAMPAIGN_ADDENDUM.md](INDEPENDENT_REVIEW/CAMPAIGN_ADDENDUM.md) |
| 물리·수학 유도 | [R5.md](R5.md), [R6.md](R6.md), [R9.md](R9.md) |
| 문헌과 적용 범위 | [PRIMARY_SOURCES.json](PRIMARY_SOURCES.json), [R2.md](R2.md) |
| 테스트·출처·보존 | [C9_TEST.txt](C9_TEST.txt), [C9_LATEST_PRODUCERS.json](C9_LATEST_PRODUCERS.json), [C10_PRESERVATION.json](C10_PRESERVATION.json) |
| 단계별 push 및 종료 절차 | [C10_STAGE_INDEX.json](C10_STAGE_INDEX.json), C10_BACKUP.json, C10_CLEANUP.json, C10_FINAL_CHECK.json |

## 1. 실제 적용한 물리와 정의

시작 적색편이는1600, 비교 observer는 z=4와 z=0이다. eta=ln(a/a_emit)이므로 현재 observer는 eta=ln1601=7.3783837129967145다. Native recoil/SDIRK2/congruence evolution을 사용하고, 독립 cold-Thomson spectral replay는 geometry에 추가 feedback을 주지 않는다.

REC baseline은 VIh와 VIIh의 실제 source identity에 맞춰 선택했다. REI arm은 같은 eta grid에서 matched REC + (REI_full - raw)로 정의했다. 이는 명시한 전자 이력 intervention이며 새 jointly coupled chemistry 해라는 주장은 아니다. 기존 source의 z=4 경계 뒤에는 hold/he25/he30/he35로 이름 붙인 조건부 H/He 이력을 연장했다. 이전 source 구간의 float64 값은 그대로 보존했다.

Native screen은 trace I를 갖는 transverse3x3 coherency이며, unpolarized unit screen은 P/2다. Outward sky n=-e와 meridian dyad에서 I,Q,U를 읽고, normalized2x2 brightness의 고유값 I±sqrt(Q²+U²)에 matrix fourth root를 적용했다. T,Q,U 모두 같은 temperature monopole로 재정규화했다. 기존 scalar fourth-root T와 linear Q/U 배열도 별도로 보존했다.

Centered log temperature u=ln(T/T_emit)+eta에 대해 B3,B4,M0,M1,M2를 독립 처리했다. Native y_m은 y_log=(1/4)ln(B4/M0)-(1/3)ln(B3/M0)다. y_energy=expm1(4y_log)/4와 Var(u)/2를 정확히 같은 양으로 취급하지 않았다. 모든 signed variance·moment-Gram 진단을 남겼다.

유도한 support bound와 finite-mixture Taylor remainder는 전제인 positive measure와 support가 주어진 경우의 수학적 결과다. 유한 개 moment만으로 임의 주파수의 spectrum이 유일하게 정해진다는 주장은 하지 않았다. 광자 방향·solid angle뿐 아니라 다섯 전체 coherency 행렬의 finite Lorentz 변환도 실제 paired rays에서 검산했다.

## 2. 중요한 수치 결과

아래는 실제8192-step, lmax16, he30의 유한 해상도 값이다. 출력 관측 multipole은 ell≤8이다.

| 진단량 | VIh | VIIh |
|---|---:|---:|
| 평균 y_log | 1.480749266e-5 | 7.022571960e-10 |
| Matrix 정의의 E 상대 RMS 변화 | 14.3999266% | 0.0159826546% |
| Matrix 정의의 B 상대 RMS 변화 | 8.92604104% | 0.0142665798% |
| 최대 Gauss residual | 1.201956613e-5 | 1.230250841e-5 |
| 4096→8192 E field 상대 차이 | 2.21427e-5 | 1.00798e-5 |
| 4096→8192 B field 상대 차이 | 2.73369e-5 | 9.36371e-6 |

Gauss residual은 시간 간격을 절반으로 줄일 때 약4배 감소했다. 관측 차수는 약1.999다. 이는 측정된 수렴 경향이며 모든 관측량의 엄밀한 연속극한 오차 상계는 아니다. L12→L16 비교는 hierarchy와 collision/spectral quadrature를 함께 바꾸므로 이를 하나의 묶인 변화로 명시했다.

REC/REI의 작은 응답은 각 해상도에서 intervention-minus-baseline을 먼저 만든 뒤 비교했다. Joint response의 상대 변화는 VIh REC4.80e-5, REI4.18e-5, VIIh REC3.05e-5, REI6.22e-5다. 전체장의 더 큰 수치 차이를 작은 paired response의 오차로 그대로 대입하지 않았다. 반면 VIIh의 mean-y source 차이는1e-16 규모에서 부호가 바뀌므로 **unresolved**다.

VIh에서 he30을 he25/he35로 바꾼2048-step 비교는 E 약0.50%/0.45%, B 약0.48%/0.48%의 차이를 보인다. 이 tail의 T 변화는 coarse temporal difference와 비슷한 크기이며 별도의 paired-tail 고해상도 검증은 없다. 채널별 증거 범위를 유지한다.

FLRW의 z0 E/B/T는 약1e-15 이하, y_log는 약1e-16 수준이다. 이를 분모로 한 상대비를 물리적 신호로 해석하지 않는다.

## 3. 주파수·실제 bandpass 결과의 범위

공식 NASA/IPAC IRSA Planck PR3 HFI RIMO1,005,120 bytes를 확보하고 FITS 구조와 SHA256을 검증했다.100/143/217/353GHz의 모든 response row와 FLAG를 보존했다. F100의 중복 table은 array와 data byte가 같음을 확인했으며, F143의 음수 transmission20개를 임의로 clip하지 않았다.

K_CMB 적분에는 R(nu)nu³ 가중을 사용했다. Wavenumber(cm⁻¹)는 nu=100c·wavenumber로 Hz로 바꾸며, SI 상수와 K/μK를 유지했다. 공통2h/c² 인자는 numerator와 calibration denominator에서 상쇄된다. 동일한 channel-average response를 I/Q/U에 적용한다는 가정이 명시돼 있다.

두 종류의 결과를 함께 제공한다.

- Native M0/M1/M2로 만든 **2차 log-temperature 추정장**:30개 z0 실행에4개 채널을 적용했고 K 단위 signed all-m을 저장했다. 유한 moment만으로 고차 remainder를 정할 수 없어 3차 잔차는 미정으로 남긴다.
- 실제 positive-temperature nodes를 적분한 **finite-mixture ray prediction**:5개 실행에4개 채널을 적용했고 μK 단위32-ray 출력을 저장했다. Coarse ray를 all-m으로 재해석하지 않았다.

Mixture128 bins에서도 M0 reference gap은 약5e-5, variance gap은 약8e-6다. 64→128의 monochromatic intensity RMS 차이는 약1.5–43μK다. B3/B4의1e-13 수준 일치나 finite-mixture Taylor bound로 이 numerical spread가 제거되지는 않는다. 이를 빼서 물리적 distortion을 만들지 않았다.

실제 detector별 polarization leakage·component-separation response·beam/mask·joint physical null/covariance와 고차 spectral remainder가 남는다. 이 결과는 관측 검출 유의도나 제출 준비 완료 판정이 아니다.

## 4. Scientific novelty와 significance

Cold spectral moments, polarized bolometric matrix 정의, Bianchi near-FLRW transport에는 명확한 선행연구가 있다. [R2.md](R2.md)는 Pontzen–Challinor, Stebbins, Fidler 등과2025년 LRS Bianchi I 계산을 실제 읽은 범위에 맞춰 비교한다. 일반 VIh를 near-FLRW correspondence나 exceptional VI−1/9의 검증으로 대체하지 않았다.

이번에 확보한 구체적 기여 후보는 **고정된 finite-tilt VIh/VIIh native 해에 실제 REC/REI source를 적용하여 현재 observer까지 전달하고, source·frame·비선형 편광 정의·spectral 표현·실제 응답 함수를 추적 가능한 계산으로 연결한 것**이다. 실제 계산은 큰 표현 보정, 작은데도 안정적인 paired harmonic response, 저적색편이 source의 민감도, spectral-grid spread를 서로 구별한다. 우선권이나 새로운 천체물리 신호의 존재는 확정하지 않는다. 후속 관측 연산자와 withheld prediction이 필요하다.

## 5. 코딩·성능·검증

Production kernel은 htt/obsstat/spectral_observables.py이고, 재현·분석 entry point는 scripts/r150에 있다. 원래 BASS/REC/REI production tree는 바꾸지 않았다. 입력·binary·실행 argv·코드·출력 hash를 각 RUN.json에 기록하고 실패 또는 재시도 attempt를 덮어쓰지 않도록 했다.

통합68 tests 및58 subtests가 실제 통과했다. 독립 리뷰1회와 그 finite campaign addendum에서 blocking defect는 발견되지 않았고, 문서 포인터2개를 바로잡았다. Native 전체 계산을 검토용으로 반복하지 않았다.

450 directions와8개 실제 field의 harmonic projection은 repeated setup103.16ms에서 cached batch2.014ms로 줄었다. 반복 kernel 기준51.23배, initial setup을 포함한 첫 batch는 약7.0배다. 비교 배열의 최대 차이는0이었다. Native solver나 전체 연구의51배 가속을 주장하지 않는다.

기존 VIh 결과의32개 파생 배열을 portable NATIVE.npz에서 정확히 재생성했다. 로컬 분석에는 native solver나 외부 network가 필요하지 않다.

## 6. 6개 대주제·7개 경로·60개 노드와 인수인계

원래 DAG는42개 science node,11개 source qualifier,7개 PHY route로 구성된다. 여섯 논문 주제 P1–P6, R67의 일곱 연구 축, 일곱 PHY 경로는 서로 다른 분류다. 임의의6×7 격자로 다시 정의하지 않았다.

전체60개 exact ID·129개 edge를 [PROGRAM_MAPPING.json](PROGRAM_MAPPING.json)에 연결했다. 직접 지원9개, 선행 입력 지원17개, 기존 근거 재사용34개다. 직접 지원은 X01,X02,V03,B02,SQ-FRAME,SQ-PHOTON-FLUX,SQ-NATIVE,PHY-02,PHY-06이며 **새 acceptance는0개**다.

로컬에서는 [PROGRAM_HANDOFF.md](PROGRAM_HANDOFF.md)의 aggregate, reanalyse, convergence 명령부터 사용한다. HFI common response는 실제로 확보했다. 기존 R149의 catalog/map checksum5개와 준비된 download manifest는 재사용했다. CF3/CF4 overlap의 source-version 문제,2M++ velocity grid/convention, 실제 covariance·selection law 및 optical/position-drift response는 각각 별도 의무로 남는다. 이미 복구한 Gaia3,142-row counterpart를 다시 missing으로 분류하지 않았다.

## 7. 출처·보존과 종료

C9에서 확인한 GitHub producer head는 BASS b8efbc183121f87ec68231d529a81ab59ed8cc09, REC3e13f7730f1e58f3bf017930a20cec6f0e68acac, REIb5100a4a328d8b355680d5285bb1c1024be18ede다. 각각 R118-C4AJ C10이며, 사용한 production crate, BASS 추가 tree, REI12개 include bytes가 실행 pin과 같다. 시점과 전체 SHA는 C9_LATEST_PRODUCERS.json을 따른다.

기존1144개 unrelated porcelain 항목과 원래 DAG byte identity를 검증했다. 기존 worktree1개를 사용했고 임시 worktree는 만들지 않았다. 모든 R150 raw attempt와 binary는 member별 hash readback을 거친 archive로 보존한 뒤 이번 실행 디렉터리만 정리한다. 결과는 C10_BACKUP.json/C10_CLEANUP.json을 따른다. 이전 자동 승인 검토에서 삭제가 보류됐던 R148 scratch와 기존 고유 backup은 유지했다.

각 단계는 active research branch에 일반 push로 게시한다. C10의 자기 commit SHA는 commit 자체 안에 재귀 기록하지 않으며, 최종 delivery와 별도의 publication receipt에서 remote HEAD와 일치 여부를 확인한다. Main merge나 force push는 하지 않았다.
