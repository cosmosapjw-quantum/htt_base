# Native producer readouts recovered from the prior R161 workspace

The prior session left an unpublished three-producer calculation after HTT R161 C8.
The C8 tree at `295a057a54634022c6b92f96c0182e9eb11c9ff3` and the C10 tree at
`506529bbb1a16db683daf72b5833268189534bed` contain the earlier stochastic-sky,
hydrogen and unscattered-screen readouts. Neither tree contains this second set.
All ten native exports were reread at the producer commits below. Their SHA-256
digests match the previous scratch result. BASS used the GitHub contents API at
the pinned commit. REC and REI used local Git blobs. Four focused regression
tests passed, including a rotated analytic quadrupole, a constant sky, malformed
sky grids and a reversed recombination clock.

| Producer | Data commit | Export |
|---|---|---|
| BASS | `0fbe87f4c1f1cc795989dce1d1935d22253bf903` | R161 mean temperature sky inherited by the R162 development DAG |
| REC | `72ff20db50548eb7b2717eecc57ab0bd220b98fc` | 561-node finite 20-shell hydrogen trajectory |
| REI | `50fa4aeeb506692ce072573abf54fd3b28141fc1` | AX11 finite-shear polarized screen, five prescribed shear amplitudes |

The pinned references are the most recent by committer date in the earlier
2026-12-02 06:15 UTC census. A fresh `git ls-remote --heads` on the workstation
reproduced the entire SHA/ref lists of all three repositories. Counts are
443 BASS, 229 REC and 438 REI. Sorting the `SHA<TAB>ref<LF>` records gives
SHA-256 digests 79b1f136069f6a74ba1a9db16d4a84c849e413f4dd79bda2c18766b10e518e1d,
f7b516b1bf8bcf4e9a2c68ebba227b4c2e93b4add78bf90feb460954c2632fae and
3f16834b2876b06386e29996326c3b331dad7fd36b56e6486c0643e22f3d3c38.
Branch timestamps do not order physical fidelity.

## BASS temperature operator

In the normal observer's orthonormal spatial tetrad (metric signature
$(-,+,+,+)$), fit $T(\boldsymbol n)=T_0+n^iS_{ij}n^j$ with
$S_{ij}=S_{ji}$ and $S^i{}_i=0$. The pixel-area weights are exactly proportional
to the cosine of the central latitude for a full uniform longitude-latitude
mesh. $S$ has units of microkelvin. Orthogonal basis changes leave
$\beta=\sqrt{6}\,\mathrm{tr}(S^3)/\mathrm{tr}(S^2)^{3/2}$ invariant.
The bounds $|\beta|\le1$ follow by extremizing the cubic over three real
eigenvalues at fixed trace zero and sum of squares. A nonzero extremum has
two equal eigenvalues. The zero tensor has undefined normalized shape.

| Native example | Weighted RMS (μK) | β | Fraction of angular variance outside fitted monopole and quadrupole |
|---|---:|---:|---:|
| FLRW | 0 | undefined | undefined |
| I | 0.0109867 | −1 (to roundoff) | 6.55e−13 |
| II | 665.057 | +1 (to roundoff) | 1.00e−7 |
| VIIh | 0.0213466 | 0.0162192 | 0.00224213 |

The deterministic producer examples have separately prescribed initial data.
Neither absolute amplitudes nor shape fractions identify an observed geometry.
The earlier C8 stochastic quadrupole covariance has a separate normalization.

## REC finite hydrogen column

On a homogeneous normal flow with proper time $t$, volume scale factor $a$,
$H=\nabla_a u^a/3=d\ln a/dt$ (four-velocity norm $-c^2$), and $u=\ln a$,
the hydrogen contribution obeys
$d\tau_H=c\sigma_T n_{H0}x_H e^{-3u}du/H(u)$.
The dimensionless factor multiplying $x_Hdu$ becomes proportional to
$e^{-3u/2}$ under the matter-era approximation $H\propto a^{-3/2}$.
The reported quantity is the ratio of this weighted integral of $x_H$ to the
same integral with $x_H=1$. Its dimensionless value is 0.18740453 from 1,151
knots on $u\in[-7.04701579,-7.01297337]$. A two-endpoint trapezoid gives
0.19061815 (+1.715%). This comparison measures the effect of compressing the
history at fixed support. An integrated physical optical depth would additionally
need the absolute background scaling, the full electron inventory, and a
specified support. The previous REC interval differs.

## REI finite polarized screen

For normal-frame, cold, comoving electrons with physical density $n_e$,
the positive optical increment is $d\tau=c\sigma_T n_e\,dt$.
The native LRS calculation starts at $a=1/21$ with unit unpolarized intensity
and ends at $a=0.2$. Its prescribed opacity gives
$\tau=0.0321804885010$ at every tested shear amplitude $f$.
The native first variation has
$\dot v=c\sigma_Tn_e A v+(-8\dot b,0)^T$,
$v=(i,u_Q)^T$ with $I=1+iP_2$, $Q=u_Q(1-\mu^2)$,
and the rows of $A$ are $(-9/10,-2/5)$ and $(-3/20,-2/5)$.
Here $b$ is the producer's dimensionless integrated LRS shear and a dot is a
proper-time derivative. The polarization convention is
$Q=(B_\theta-B_\phi)/2$ and $Q_{\rm spin2}=\sqrt{3/8}(8/15)u_Q$ at first order.
In vacuum the tangent yields $i=-8\Delta b$ and $u_Q=0$.
The comparison uses the full producer endpoints at finite $f$.

With $O=[y(+1)-y(-1)]/2$ and $E=[y(+1)+y(-1)]/2-y(0)$:

| Dimensionless field | O | E |
|---|---:|---:|
| I2 | −0.04597571 | 0.000192979 |
| I4 | −0.00000445163 | 0.000831572 |
| Qspin2 | 0.0000632676 | −0.000000177542 |

At a common scalar depth these screens produce distinct quadrupole and
polarization outputs. This supplies an explicit counterexample to sufficiency
of the scalar depth for those source-conditional targets. The even I4 component
is a finite-amplitude prediction in this restricted chart. The three producers
do not supply one shared photon/geometry/electron trajectory or an all-sky
observational likelihood. No R78 acceptance changes.

## Reproduction

Run `python -m scripts.r162.pinned_receivers --bass <BASS_REPO> --rec <REC_REPO> --rei <REI_REPO>`.
Run `python -m pytest -q tests/r162/test_pinned_receivers.py`.
The result records ten input hashes. The archived unpublished receiver JSON
SHA-256 is `87aa3f55bf86a1ccd08f2e4e997117984dc40b459f6ff837b8766db57df1f753`.
The earlier remote-branch inventory SHA-256 is
`dad3db6a1e65cbb75f475fc77953cd9d8c4747b166304666104be784489c7744`.
