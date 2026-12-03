# R165 수정 원장과 최종 중단선

사용자는 루프 후 최대5회수정을허용했다. 이번에는 두 번의 substantive scientific revision을 수행하고 종료했다. 구현중수정과 input-provenance gate교정은 별도로기록하며 과학적수정round를부풀리지않는다.

## 루프 중 구현·근거 교정

| 발견 | 실제 교정 | 상태 |
|---|---|---|
| R161 envelope가새정리일가능성 | Hanebeck–Horn2003식과표기대응·168수치사례대조 | known theorem/application으로신규성수정 |
| Pantheon zero-v expression cancellation | `(1+z)/(1+beta)-1`을`(z-beta)/(1+beta)`로바꿈 | tolerance완화없이실제test통과 |
| quotederrorcolumn을순수PV로해석 | subtraction이름·물리적한계수정,PSD실패보존 | covariance분해미해결 |
| 기본venv의CAMB미설치 | 이미설치된`/usr/bin/python3`사용 | 새설치없음;기존optionalABIwarning로그보존 |
| 요청kmin이CAMBsupport밖 | 실제support하한에서적분,cutoff·support기록 | 독립kernel검산통과 |
| SDSS mockparent공유를큰penalty로추정 | 64matchedthree-waycontrols실행 | 이추정량의universallargepenalty지지되지않음 |
| firstcountresult의deterministicovershoot | 결과삭제없이아래수정1로검사 | 반례최종보존 |

## 수정1: 동일parent에서확률적counttransport

반론: fluxangularterm을deterministic하게제거하여100mJy countmark가줄었다는사실만으로보편적보정이라고할수없고,200mJy에서overshoot한다.

실제작업: 같은50–1000mJy compactisolatedparent,5/10arcsec,100/200mJy를고정했다. Outer6,angular14,brightnessinteraction17의세모형을고정하고125blockleave-one-out으로trainresidualempiricalCDF를예측에사용했다. 전체250fold와모든모형·score·countbias를보존했다.

결과: 작은source-weightedBrier/logscore이득은남지만100mJyequal-blockscore는악화.200mJy에서두weighting개선. Brightnessinteraction추가이득없음. Totalcountcalibration잔여오차와기존deterministicovershoot는해결됐다고하지않음.

독립확인: 실제block40을별도least-squares와직접`>=`counting으로재계산,미세수치차이수준일치.250fold집계와fixed-predictionblockinfluence확인. Fold들이독립이라고하는유의성검정은하지않음.

근거: `RADIO_COUNT_SCATTER.json`, `RADIO_SCATTER_REVISION.md`, `RADIO_COUNT_BLOCK_INFLUENCE.json`.

## 수정2: targettruncation을명시적으로정규화

반론: pooledresiduallaw는targetflux로선택된표본의50–1000mJytruncation을완전히모델링하지않는다.

실제작업: source별경계를갖는constant-sigmaGaussianlikelihood와정규화survival을유도·구현. Outer6/angular14두모형,같은두radius/threshold/125block을고정. Train-onlystandardization·OLSstart,L-BFGS-B고정설정,480sbudget,projectedgradient≤5e-5acceptance. 실패fold가있으면primarycomparison을출력하지않는규칙을사용했다.

실행:500/500fitacceptance,0boundhit,0failure.최대19iterations22evaluations,약45초계산.독립CDFquadrature·gradient·survival검사통과.설정변경·retry·family추가없음.

결과:100mJycountoverprediction감소하지만200mJy증가.두Gaussianmodel모두모든radius/threshold에서이전empiricalCDF보다absoluteBrier/logscore악화.100mJymacrofailure지속. Mathematicalnormalization과residuallawadequacy를구분하는실제음성결과다. Normalization뿐아니라family·fittedcoefficients도바뀌므로100mJy개선을normalization단독효과로분해하지않음.

근거: `RADIO_COUNT_TRUNCATED.json`, `RADIO_TRUNCATED_REVISION.md`, `INDEPENDENT_FINAL_REVIEW.md`, `ADVERSARIAL_NOVELTY_REVIEW.md`§10.

## 마지막 integration 검토에서의좁은교정

- Runner가모든원결과를재생성한뒤integration을실제로실행하도록11jobs에포함했다.
- Pre-existingdirtyhash가하나라도달라지면status/exit를실패로처리한다.
- CAMBbinaryNPZ를sourceJSON의SHA와대조하고integrationinputhash에포함했다.
- SDSS실제datafile의SHA도pin했다.
- CAMBmoduleimport가호출자의thread환경을바꾸지않도록CLI실행시에만2threads를설정했다.

실제receipt는각단계별로보존하고최종코드에대해전체11jobs와34scopedtests를다시실행했다. 이것은새scientificmodelsearch가아닌구체적provenance/runnerfinding의해결이다.

## 종료

추가threshold,angularbasis,residualdistribution,covariancecap,prior선택을탐색하지않는다. 남은physicalcovariance·absoluteanchor·reconstructionlineage가local자료에없으면unresolved로남긴다. Negative scientific conclusion과implementationcompletion은양립한다. 결정적cosmologicalnovelty를얻지못했다는사실을숨기거나5회상한을채우기위해반복하지않는다.
