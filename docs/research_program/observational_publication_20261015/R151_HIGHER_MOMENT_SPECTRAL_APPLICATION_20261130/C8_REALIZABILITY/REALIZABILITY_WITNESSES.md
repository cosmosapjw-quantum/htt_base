# R151 — 저장된 고차 모멘트의 정확한 부호 증거

실제 검증된 완료 attempt **33/33개**에서 선택한 유한 후보를 계산했다. 그중 **29개**에서 음의 exact witness가 확인됐다.

M_k=∫u^k Q(du), Q≥0가 성립하면 degree≤3의 모든 실수3-vector polynomial v에 대해 ∑ c_i^T M_(i+j)c_j=∫v^T Qv≥0이어야 한다. 따라서 정확한 음수는 저장된 유한 float tuple과 일치하는 positive PSD measure의 부재를 증명한다. 물리적 연속체 해의 부재나 연속체 수치오차 상한은 이 결론에 포함되지 않는다.

각 raw native float를 Fraction.from_float로 정확히 해석했다. Eigensolver는 후보 polynomial의 계수를 선택할 뿐이며 그 부호는 원래 full3D screen tensors의 rational quadratic form으로 다시 판정했다. Meridian/azimuth와 eigenvector의 float 값도 정확한 계수로 사용하므로 basis의 완전한 orthonormality를 가정할 필요가 없다.

C4/C6의 가장 작은 intensity 위치에서는 세 Cartesian coordinate quadratic form을 모두 정확히 계산해 가장 작은 축을 선택한다. 별도로 centered-scaled 및 centered-unscaled Hankel의 최솟값 위치에서 degree3 vector polynomial을 선택한다. 약간 음의 eigenvalue가 exact polynomial에서 음수가 아니면 해당 후보의 음수는 인증되지 않았다고 기록한다.

| Job | Exact negative kinds | Unscaled eigenvalue | Exact unscaled polynomial |
|---|---|---:|---:|
| VIh_actual_he30_s2048_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -5.306182e-08 | -5.3061823112706487671386431168392454346352473827755E-8 |
| VIh_raw_he30_s2048_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -5.306183e-08 | -5.3061825063568098750114829918355283279815679812472E-8 |
| VIh_actual_rei_he30_s2048_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -5.306184e-08 | -5.3061836262711232763414210251173790686894253372920E-8 |
| VIIh_actual_he30_s2048_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -4.871546e-18 | -4.8715810630743872548612994901786845002103931963201E-18 |
| VIIh_raw_he30_s2048_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -4.871630e-18 | -4.8716199508843285921918382977166690157299087297869E-18 |
| VIIh_actual_rei_he30_s2048_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -4.871681e-18 | -4.8715868289865133588154770486248598276935809460067E-18 |
| FLRW_actual_he30_s2048_l12_spec12_harmonic | selected witness 없음 | -1.665731e-16 | 8.1189654917918953100154819492196401918669777069582E-32 |
| VIh_actual_he30_s4096_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -5.302728e-08 | -5.3027284252890367821775643928385852038178177505778E-8 |
| VIh_actual_he30_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.726043e-10 | -3.7260431935348083918181684657831379402412051001014E-10 |
| VIh_actual_he30_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.725326e-10 | -3.7253264287111294253568389194147635143991190979247E-10 |
| VIh_raw_he30_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.726044e-10 | -3.7260435100696505692556318189486956114885382324513E-10 |
| VIh_actual_rei_he30_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.726044e-10 | -3.7260437467703740437053026682403647111700425831578E-10 |
| VIh_actual_he25_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.727327e-10 | -3.7273265637617491846979006969071891888174519136856E-10 |
| VIh_actual_he35_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.724830e-10 | -3.7248301352853238560056208401862950747030116659865E-10 |
| VIh_raw_he30_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.725327e-10 | -3.7253267451993431912776256184117460234009980548610E-10 |
| VIh_actual_rei_he30_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.725327e-10 | -3.7253269818541203165575843001809937747035175338943E-10 |
| VIh_actual_he25_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.726610e-10 | -3.7266095873340604771319703112145027129527864815626E-10 |
| VIh_actual_he35_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -3.724114e-10 | -3.7241135725759672132131334513448812675243737845357E-10 |
| VIh_actual_he30_s4096_l16_spec20_harmonic | centered_scaled_hankel, centered_unscaled_hankel | -1.587235e-12 | -1.5872352287855128365160852965336954712595289121486E-12 |
| VIh_actual_he30_s2048_l12_spec12_rays | selected witness 없음 | 1.108857e-11 | 1.1088565851575875270611204620663469330043632194737E-11 |
| VIIh_actual_he30_s4096_l12_spec12_harmonic | central_even_C4, central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -4.876785e-18 | -4.8769305828866155673420224424321260228679367957166E-18 |
| VIIh_actual_he30_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.545685e-25 | -1.5456859198194665301547724565967124750907296709698E-25 |
| VIIh_actual_he30_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.545859e-25 | -1.5458584895150458091351854139994320186186405705580E-25 |
| VIIh_raw_he30_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.545701e-25 | -1.5457007357480554587037560673459776904033328815832E-25 |
| VIIh_actual_rei_he30_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.545688e-25 | -1.5456880443171921420279463515485852050123428814527E-25 |
| VIIh_actual_he25_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.548425e-25 | -1.5484254264988099932246726001793023105058271258590E-25 |
| VIIh_actual_he35_s4096_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.542837e-25 | -1.5428368249068877525828860733549404991393476562945E-25 |
| VIIh_raw_he30_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -2.287854e-27 | -2.3114615363227278309412760052411521203496851348081E-27 |
| VIIh_actual_rei_he30_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.545861e-25 | -1.5458606138190127956649113715623670754598157881750E-25 |
| VIIh_actual_he25_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.548598e-25 | -1.5485976901746803788782563907794785506478710078132E-25 |
| VIIh_actual_he35_s8192_l16_spec16_harmonic | central_even_C6, centered_scaled_hankel, centered_unscaled_hankel | -1.543010e-25 | -1.5430097070402664511140853259549077522793930607079E-25 |
| VIIh_actual_he30_s4096_l16_spec20_harmonic | selected witness 없음 | -1.196930e-25 | 3.2610683531110746110708287514899414474574772249760E-25 |
| VIIh_actual_he30_s2048_l12_spec12_rays | selected witness 없음 | 1.263627e-26 | 1.2636266845546115784200865793073271740586916040993E-26 |

세부 JSON에는 원래 input SHA256·ray index·center/width/basis/eigenvector의 hexfloat, rawu polynomial의 rational 계수, 정확한 numerator/denominator와 부호가 있다. 이것으로 eigensolver roundoff와 입력의 signed inconsistency를 구분할 수 있다. 남은 native time/angular/source error의 물리적 크기는 원래 refinement 결과로 따로 판단한다.

음의 후보가 발견되지 않아도 양의 측도 존재가 증명되는 것은 아니다. 모든 경우 conditional spectral remainder bound는 `not_applied`로 유지한다.
