"""R151 R4 finite two-temperature spectral example; independent of native transport."""
import json
from pathlib import Path
import mpmath as mp

def compute():
    mp.mp.dps = 70
    a = mp.mpf("0.01")
    rows = []
    for x in map(mp.mpf, ["0.5", "1", "2", "4", "6", "10"]):
        def spectrum(u):
            return 1 / mp.expm1(x * mp.exp(-u))
        exact = (spectrum(a) + spectrum(-a)) / 2
        order2 = spectrum(0) + a*a*mp.diff(spectrum, 0, 2)/2
        order4 = order2 + a**4*mp.diff(spectrum, 0, 4)/24
        rows.append(dict(x_hnu_over_kT=float(x), exact_occupation=float(exact),
                         order2_abs_error=float(abs(order2-exact)),
                         order4_abs_error=float(abs(order4-exact))))
    return dict(
        schema="htt.r151.literature.representative_two_temperature.1",
        executed_with="mpmath70digits", a=float(a), u_support=[-float(a), float(a)],
        moments_scalar=dict(M0=1.0, M1=0.0, M2=float(a*a), M3=0.0, M4=float(a**4)),
        rows=rows,
        y_log=float(mp.log(mp.cosh(4*a))/4-mp.log(mp.cosh(3*a))/3),
        variance_over_two=float(a*a/2),
        series4=float(a*a/2-mp.mpf(37)/12*a**4),
        claim="finite arithmetic check of one positive two-temperature spectrum, not native transport or universal error certificate",
    )

if __name__ == "__main__":
    output = Path(__file__).with_name("R4_REPRESENTATIVE_CHECK.json")
    output.write_text(json.dumps(compute(), indent=2) + "\n")
    print(output)

