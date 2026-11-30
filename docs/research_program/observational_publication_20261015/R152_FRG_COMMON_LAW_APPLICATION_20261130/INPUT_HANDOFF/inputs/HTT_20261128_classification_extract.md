# Extracted source snapshot

Source: Pasted text(20261128-045117).txt
Library ID: libfile_6087371f606481919cf88208ab1dfe8d
File ID: file_00000000c06881fa8562df6dbc0fecd6
Read range: 1–240; version: not supplied.
This is a text extraction, not original-byte materialization.

# `htt_base`**&#x20;anisotropy type classification 개발 완성도 평가**

**현재 BASS/REC/REI는&#x20;**`htt_base`**의 물리적 anisotropy classification에 시험적으로 연결할 수 있는 수준까지 도달했다.** 모든 microphysics 개발을 마칠 때까지 기다릴 필요는 없다. 다만 관측된 비등방성의 형태를 분류하는 것과 실제 우주가 어떤 Bianchi type에 속하는지 식별하는 것은 다른 문제이며, 후자를 위해서는 아직 중요한 개발 단계가 남아 있다.

2026년 11월 28일 기준 실제 원격 저장소를 확인했다.

| 저장소                                                                                                                               | 현재 확인된 연구 브랜치 HEAD   |
| --------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| [htt_base](https://github.com/cosmosapjw-quantum/htt_base/commit/e30e25b46a25d89774db63b2ac6a27b71c00bf84?utm_source=chatgpt.com) | R118-C2K `e30e25b46` |
| [BASS](https://github.com/cosmosapjw-quantum/bass/commit/3828f8a88cf15718d2d1abcaa9a03b390b6c6de8?utm_source=chatgpt.com)         | R118-C4E `3828f8a8`  |
| [REC](https://github.com/cosmosapjw-quantum/rec_bianchi/commit/384d77c8d26c6ae294e3d747876f1b2fb5567763?utm_source=chatgpt.com)   | R118-C4E `384d77c8`  |
| [REI](https://github.com/cosmosapjw-quantum/rei_bianchi/commit/738ebb0bd9992bbfe227370acd938acd5af51995?utm_source=chatgpt.com)   | R118-C4E `738ebb0b`  |

여기서 중요한 점은 `htt_base`의 통합 기록이 현재 세 원본 solver의 C4E 연구 결과보다 뒤에 있다는 것이다. 원본 저장소에서의 연구 진전이 아직 `htt_base`의 production classification 경로에 자동으로 반영된 것은 아니다.

## **1. 현재 코드 완성도**

| 개발 영역                                  | 현재 수준                | Classification 활용 가능성 |
| -------------------------------------- | -------------------- | --------------------- |
| Bianchi Lie algebra 및 구조상수             | 상당히 완성               | 바로 활용                 |
| Gauss·Codazzi·Jacobi 제약                | 구현 및 검산              | 바로 활용                 |
| 비선형 배경 진화                              | 12개 계열·특수 stratum 검증 | 범위 한정 활용              |
| Finite tilt 및 observer boost           | 구현·부분 검증             | 범위 한정 활용              |
| Photon characteristic transport        | 구현·수렴 검증             | 활용 가능                 |
| Harmonic/PSTF Boltzmann hierarchy      | 구현·독립 ray 비교         | 활용 가능                 |
| Polarized Thomson collision            | 구현·검증                | 활용 가능                 |
| 모든 \\(m\\)의 T/E/B 및 상관량                | 구현                   | 활용 가능                 |
| REC 비등방 재결합                            | 부분 결합·검증             | 조건부 활용                |
| REI 비등방 재이온화                           | 실제 history 확보, 수렴 미완 | 조건부 활용                |
| 전체 물질·복사 Einstein feedback             | 부분 구현                | 추가 개발 필요              |
| HTT 관측 tensor classification           | 구현·실데이터 적용           | 바로 활용                 |
| Native solver → HTT production adapter | 미완성                  | **직접적인 blocker**      |
| 관측 기반 Bianchi family identification    | 미완성                  | 추가 개발 필요              |

특히 R109, R114, R116의 검증 결과를 보면 BASS는 더 이상 단순한 prototype Boltzmann solver가 아니다. 12개 계열에서 harmonic과 ray transport를 비교할 수 있고, 실제 전단과 tilt를 포함한 편광 하늘을 생성하는 공통 Lie-algebra 경로가 존재한다.

반면 C4E의 정밀한 \\(B_3^{[2]}\\) cancellation, REC retarded response, REI signed tangent 연구는 주로 개별 물리 성분의 정밀도 향상이다. 이것들은 전체 classification 파이프라인의 완성과 동일하지 않다.

## **2. Classification의 세 가지 수준**

Level 1. 관측 형태 분류

실행 가능

STF tensor, 공통 고유틀, 축대칭, 공통 형태, 깊이 의존성

Level 2. 물리적 호환성 분류

부분 가능

Bianchi family, 전단·곡률·tilt에 따른 forward prediction과 관측 비교

Level 3. 물리적 type identification

미완성

관측 likelihood, 모형 비교, 식별가능성, degeneracy 및 실제 posterior

현재 R62에서는 실제 CF4 35,970개 그룹을 이용해 42개 tensor carrier에 대해 210개 class 판정을 수행했다. R90에서는 12개 canonical/singular Lie 대표와 7개 nuisance 처리에 대한 84개 compatibility witness를 확보했다.

하지만 84개 모두 호환 가능한 해가 존재했다. 즉, **분류 코드가 작동하는 것과 현재 관측량이 Bianchi type을 구별할 수 있다는 것은 별개의 문제다.**

## **3. 앞으로 남은 핵심 개발 8단계**

### **단계 1. Native solver 통합 adapter 완성**

가장 먼저 처리해야 한다.

실제 `htt/src/common/bianchi_transfer_adapter.py`를 확인한 결과, native atlas 평가 함수 `evaluate_lowell_transfer()`는 여전히 `NotImplementedError`를 발생시키도록 되어 있다. 또한 코드가 요구하는 `ATLAS_MANIFEST.json`도 지정 경로에 존재하지 않는다.

반면 BASS 원본에는 이미 다음 production 후보 함수들이 존재한다.

```
solve_general()
solve_with_species()
solve_general_species_thermal()
solve_general_species_sdirk()
```

따라서 새로운 Boltzmann solver를 작성할 필요는 없다. 기존 solver의 입출력을 연결해야 한다.

필요한 작업은 공통 parameter schema, native Rust 호출 인터페이스, 버전 고정, 결과 직렬화, atlas manifest 및 실제 provenance 검증이다. 기존 adapter의 gate도 단순 파일 존재 여부 대신 실제 검증 결과를 읽도록 바꿔야 한다.

**현재 가장 명확한 소프트웨어 병목이다.**

### **단계 2. 공통 물리 parameter space 확정**

현재의 family별 대표 trajectory를 연속적인 parameter space로 확장해야 한다.

\\[ C^k{}\_{ij} =\epsilon\_{ij\ell}n^{\ell k} +a_i\delta^k_j-a_j\delta^k_i, \qquad n^{ij}a_j=0. \\]

여기에 다음 물리량을 연결한다.

\\[ \theta= \left( n^{ij},a_i,\Sigma\_{ab}, \\{\rho_s,p_s,v_s^a,\pi_s^{ab}\\}, \beta\_{\rm MO},\ldots \right). \\]

특히 중요한 것은 Bianchi type을 단순한 discrete label로만 취급하지 않는 것이다. VI와 VII의 연속 \\(h\\), exceptional VI의 특이 stratum, FLRW 극한, automorphism 및 tetrad redundancy를 처리해야 한다.

공간초면 법선 congruence, 물질 congruence 및 관측자 congruence 역시 분리되어야 한다. 예를 들어 정상 congruence의 vorticity와 tilted fluid의 vorticity를 같은 물리변수로 취급하면 안 된다.

이론적 기반은 상당 부분 있으므로, 남은 작업은 admissible parameter generator 및 sampler용 좌표화에 가깝다.

### **단계 3. 물리적으로 검증된 Bianchi morphology atlas**

현재의 atlas는 대표 모형의 수치 검증에는 충분하지만, classification을 위한 parameter-space atlas로는 부족하다.

각 family에서 전단, 곡률, \\(h\\), 물질별 tilt, 초기 radiation multipole, REC/REI prescription을 변화시키고 다음 결과를 저장해야 한다.

\\[ \theta\longmapsto \left\\{ a\_{\ell m}^{T}, a\_{\ell m}^{E}, a\_{\ell m}^{B}, H(z,\hat n),d_L(z,\hat n),\ldots \right\\}. \\]

여기서 \\(C\_\ell^{XY}\\)만으로는 부족하다. 회전 평균된 power spectrum은 위상, 방향성 및 여러 family의 구별에 필요한 정보를 제거하기 때문이다.

모든 signed \\(a\_{\ell m}\\)과 필요한 경우

\\[ C^{XY}\_{\ell m,\ell'm'} =\left\langle \delta a^X\_{\ell m} \delta a^{Y\*}\_{\ell'm'} \right\rangle \\]

까지 제공해야 한다.

결정론적 Bianchi template에서 생성한 harmonic product와 stochastic perturbation covariance도 구별해야 한다. 전자가 구현됐다고 후자까지 완성된 것은 아니다.

### **단계 4. REC/REI와 결합된 물리 정확도 확립**

여기서부터는 현재 진행 중인 BASS/REC/REI 연구의 주요 내용과 직접 연결된다.

| 모듈   | Classification에 필요한 추가 개발                                                                            |
| ---- | ---------------------------------------------------------------------------------------------------- |
| REC  | 일반 tilted Bianchi의 방향·주파수 의존 recombination, nonmonotone frequency transport, H/He 및 thermal feedback |
| REI  | HeII threshold 수렴, 전체 재이온화 history, anisotropic optical depth, z=4 이후 물리 prescription                |
| BASS | 전체 microphysical four-force 및 Einstein feedback, 시간·각도·주파수 동시 수렴                                     |

현재 `htt_base` R118-C2K 기록에서도 REI의 q32→q64 HeIII 차이가 약 0.00331이고, BASS의 rate control은 국소 정확도만 검증된 상태다. REC의 full Liouville/exterior/thermal coupling 역시 미완성이다.

다만 **이 단계 전체가 끝나기 전에도 공통 FLRW opacity를 사용한 조건부 Bianchi atlas를 먼저 구축할 수 있다.**

Microphysics의 오차가 실제 classification에 미치는 영향을

\\[ \epsilon\_{\rm obs}^2 = \delta\mu^{\mathsf T}C^{-1}\delta\mu \\]

로 평가하면 된다. 관측 공간에서 충분히 작다면 일부 microscopic coefficient의 극한 수렴을 classification의 선행조건으로 둘 필요가 없다.

현재의 \\(10^{-17}\\) 수준 B-mode cancellation 연구가 과학적으로 흥미로운 것과, 그 정확도가 분류에 당장 필요한 것은 구별하는 편이 좋다.

### **단계 5. Tensorized 5변수 및 multi-probe 연결**

현재 HTT의 핵심인

\\[ \mathcal T=(x,Q,\Pi,F,G_F) \\]

를 native solver prediction과 실제 관측에 연결한다.

단순히 Bianchi type마다 다섯 개 숫자를 생성하는 방식이 아니라, 동일한 물리적 latent state와 likelihood에서 정의되는 다섯 종류의 view로 구성해야 한다.

**Physical state&#x20;**\\(\theta\\)**, Bianchi family&#x20;**\\(\mathcal B\\)

REC

BASS

REI

**Physical observable forward map**

CMB · distance · velocity · number counts · astrometry

Survey response + covariance + joint likelihood

x

Q

Π

F

G_F

**Anisotropy classification**

Family compatibility · equivalence classes · posterior

여기서는 기존 R49의 `r49_general_bianchi_likelihood.py` 및 R62의 `r62_tensor_classes.py`를 재사용할 수 있다.

다섯 view가 별개의 독립 likelihood처럼 중복 사용되지 않도록 하고, 정당한 null 또는 transport가 확보되지 않은 \\(\Pi,G_F\\)는 미정으로 남겨야 한다.

### **단계 6. 실제 관측 response 및 null calibration**

C4E에서 확보한 Commander MC 190쌍과 2,048방향 Haar marginalization은 좋은 출발점이다.

하지만 현재는 \\(\ell=3,5,7\\)의 제한된 33차원 B-mode 공간에 대한 분석이다. Classification을 위해서는 실제 family별 T/E/B 전체 response로 확대해야 한다.

특히 R114에서는 \\(\ell>4\\)에서 저차 영역으로 유입되는 mask leakage가 일부 VI·III 계열의 E-mode에서 약 13.5%에 달했다. 따라서 저차 multipole만 생성하고 마스크를 적용하는 방법은 위험하다.

필요한 것은 동일 release의 관측·MC·mask·beam·pixel window·estimator 정합, 충분한 multipole padding, CF4와 Gaia 등의 source covariance 및 선택효과 처리다.

### **단계 7. Family identifiability 및 model confusion**

이 단계가 물리적인 anisotropy classification의 핵심이다.

각 Bianchi type에서 생성한 하늘을 관측 연산자에 통과시킨 후 다른 family로 얼마나 잘못 분류되는지 시험한다.

#### **필요한 family recovery 실험 구조**

아래는 개발해야 할 실험 설계이며 실제 confusion matrix 결과가 아니다.

여기서 중요한 결과는 반드시 높은 classification accuracy일 필요가 없다.

두 family가 주어진 관측 공간에서 사실상 구분되지 않는다면, 그 equivalence class 자체가 과학적 결과다. 예를 들어 I과 VII₀, V와 VIIₕ의 일부 제한된 action이 동치인 영역은 강제로 구분해서는 안 된다.

이를 위해 physical injection/recovery, orientation·tilt marginalization, Bayesian evidence 및 실제 혼동 영역의 기하학적 해석이 필요하다.

### **단계 8. Cobaya production inference**

마지막으로 기존 Cobaya adapter에 native forward model을 연결한다.

\\[ p(\mathcal B,\theta,\psi\mid D) \propto p(D\mid\mathcal B,\theta,\psi) p(\theta,\psi\mid\mathcal B)p(\mathcal B). \\]

각 likelihood evaluation에서 전체 고정밀 solver를 실행하는 방식은 비효율적이다. 현재의 BASS 성능 기록을 고려하면, 적응형 atlas 또는 검증된 reduced-order/emulator가 필요할 가능성이 높다.

다만 surrogate는 원본 solver와 관측 likelihood 수준에서 독립적으로 검증해야 한다. 원본의 물리적 degeneracy를 인공적으로 제거해서는 안 된다.

## **4. 기존 HTT 연구 DAG와의 대응**

현재 R78 정본에서는 다음과 같이 기록되어 있다.

| 기존 노드     | 상태                 | 남은 핵심 개발                                |
| --------- | ------------------ | --------------------------------------- |
| B01       | `completed_scoped` | 계열 inventory 확보                         |
| SQ-NATIVE | `blocked_external` | 실제 원본 solver의 검증된 intake                |
| B02       | `pending`          | Physical morphology atlas               |
| B03       | `pending`          | Planck response 및 matched likelihood    |
| B04       | `pending`          | Family confusion, equivalence, evidence |
| B05       | `pending`          | 논문화 및 실제 식별 판단                          |

현재 원본 BASS의 개발 수준을 고려하면, `SQ-NATIVE`가 처음 설정되었을 당시의 **solver 자체가 존재하지 않는다는 병목은 상당 부분 해소됐다.** 이제는 이미 존재하는 solver의 정당한 intake와 qualification 문제다.

다만 R78의 공식 상태는 아직 변경되지 않았다.

## **5. 개발 순서에 대한 권장안**

현재라면 BASS/REC/REI의 개별 연구만 계속 진행하지 않고, **별도의 HTT 통합 개발 레인을 지금 시작하겠다.**


