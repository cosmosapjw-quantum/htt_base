# Wolfram exact expression evidence

The two JSON files preserve the actual connected Wolfram responses from this
theory loop. The first evaluation checked the positive/negative moment witness,
completion masses, a Gaussian likelihood difference and the sharp posterior-TV
expression. It produced a warning for a degree-zero monomial written as `0^0`.
The corrected evaluation explicitly uses the constant polynomial monomial `1`
at degree zero; its supplied input is `wolfram_corrected_input.wl`.

The corrected values are moment differences zero for degrees 0 through 6,
positive coefficient mass 9792, exponential-moment differences 7/816 at base 2,
and zero at bases 8 and 16. The warning and correction are retained separately.
This is independent exact-expression evidence for these finite identities. It
is not a formal proof of the universal theorems and is not a native htt_base
solver run. The Python reproduction entrypoint uses SymPy and does not require
a Wolfram connection.
