"""P1/S01. Partial HTT statistical functionals, not a physical inference API.

Keep signed x_C, Q, certified sector F and depth G_F separate. Partial
pushforwards preserve the original joint posterior mass and draw IDs.
No MIO certificates or reports may be passed to this independent HTT layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
import math
import re
from typing import Literal, Mapping, Sequence


SOURCE = Literal["Q", "F", "G_F"]
MISSING = frozenset({"unmeasured_defined", "domain_uncertified"})
_H64 = re.compile(r"[0-9a-f]{64}\Z")


def _finite(value: float, label: str) -> float:
    if isinstance(value, bool):
        raise TypeError(f"{label} must be numeric, not boolean")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number


def _nonempty(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be nonempty")
    return value.strip()


@dataclass(frozen=True)
class GaussProjection:
    """One same-congruence dimensionless projection (not an observed x_C)."""
    H_s_inv: float
    shear_contract_s_inv2: float
    vorticity_contract_s_inv2: float
    omega_tilt: float
    delta_omega_k: float
    congruence_id: str
    epoch_id: str

    def x_c(self) -> float:
        _nonempty(self.congruence_id, "congruence_id")
        _nonempty(self.epoch_id, "epoch_id")
        H = _finite(self.H_s_inv, "H_s_inv")
        sig = _finite(self.shear_contract_s_inv2, "shear_contract_s_inv2")
        vort = _finite(self.vorticity_contract_s_inv2, "vorticity_contract_s_inv2")
        if sig < 0 or vort < 0:
            raise ValueError("spatial tensor contractions must be nonnegative")
        if H == 0 or not math.isfinite(6 * H * H) or 6 * H * H == 0:
            raise ValueError("H^2 normalization is undefined/unstable")
        return _finite((sig-vort)/(6*H*H) +
                       _finite(self.omega_tilt, "omega_tilt") +
                       _finite(self.delta_omega_k, "delta_omega_k"), "x_C")


def shear_anchored_q(x_c: float | None, B_sigma: float | None) -> float | None:
    """Signed x_C/U_sigma where U_sigma=3*B_sigma**2/2, not a total ceiling."""
    if x_c is None or B_sigma is None:
        return None
    x = _finite(x_c, "x_C")
    b = _finite(B_sigma, "B_sigma")
    if b < 0:
        raise ValueError("MES shear bound magnitude must be nonnegative")
    if b == 0:
        return None
    u = 1.5 * b * b
    if not math.isfinite(u) or u == 0:
        raise ValueError("MES U_sigma is numerically invalid")
    return _finite(x/u, "Q")



@dataclass(frozen=True)
class SectorCeilingReceipt:
    """Typed prior admissibility claim; does NOT independently prove its physics."""
    sector_id: str
    comparator_id: str
    frame_id: str
    ceiling_id: str
    ceiling_value: float
    source_sha256: str
    owner: str = "HTT"
    ceiling_status: str = "admissible_sign_clean_sector_ceiling"

    def __post_init__(self) -> None:
        for key in ("sector_id", "comparator_id", "frame_id", "ceiling_id"):
            _nonempty(getattr(self, key), key)
        if not isinstance(self.source_sha256,str) or not _H64.fullmatch(self.source_sha256):
            raise ValueError("source_sha256 must be a 64-character exact lowercase SHA256")
        if self.owner != "HTT" or self.ceiling_status != "admissible_sign_clean_sector_ceiling":
            raise ValueError("only an HTT-owned sign-clean sector ceiling receipt is accepted")
        value = _finite(self.ceiling_value, "ceiling_value")
        if value <= 0:
            raise ValueError("ceiling_value must be positive")

def certified_sector_f(
    sector_amplitude: float | None,
    ceiling: float | None,
    *,
    certified: bool,
    ceiling_receipt: SectorCeilingReceipt | None = None,
) -> float | None:
    """Admissible sign-clean sector with typed ceiling source and owner only."""
    if not isinstance(certified, bool):
        raise TypeError("certified must be a Boolean admission receipt")
    if not certified:
        return None
    if ceiling_receipt is None or not isinstance(ceiling_receipt, SectorCeilingReceipt):
        raise ValueError("certified F requires a typed HTT ceiling receipt")
    if sector_amplitude is None or ceiling is None:
        return None
    a = _finite(sector_amplitude, "sector_amplitude")
    u = _finite(ceiling, "ceiling")
    if u != ceiling_receipt.ceiling_value:
        raise ValueError("ceiling_value conflicts with typed source receipt")
    if u <= 0 or a < 0 or a > u:
        raise ValueError("sector ceiling/sign domain violated; clipping forbidden")
    return _finite(a/u, "F")


@dataclass(frozen=True)
class DepthContract:
    depth_bin_id: str
    congruence_id: str
    normalization_id: str
    sky_support_id: str
    selection_id: str
    covariance_id: str

    def __post_init__(self) -> None:
        for k in ("depth_bin_id", "congruence_id", "normalization_id",
                  "sky_support_id", "selection_id", "covariance_id"):
            _nonempty(getattr(self, k), k)


def depth_contrast_g_f(
    f_reference: float | None,
    f_comparison: float | None,
    reference: DepthContract,
    comparison: DepthContract,
    *,
    floor: float,
    floor_predeclared: bool,
) -> tuple[float, float] | None:
    """Return (log G_F, G_F), with a strictly registered shared-source contract."""
    if not isinstance(reference, DepthContract) or not isinstance(comparison, DepthContract):
        raise TypeError("both bin contracts are required")
    if reference.depth_bin_id == comparison.depth_bin_id:
        raise ValueError("reference and comparison depth must be distinct")
    for key in ("congruence_id", "normalization_id", "sky_support_id",
                "selection_id", "covariance_id"):
        if getattr(reference, key) != getattr(comparison, key):
            raise ValueError(f"G_F cannot mix {key}")
    if floor_predeclared is not True:
        raise ValueError("floor must be preregistered")
    delta = _finite(floor, "floor")
    if delta <= 0 or delta > 1:
        raise ValueError("floor must be in (0,1]")
    if f_reference is None or f_comparison is None:
        return None
    ref = _finite(f_reference, "F_reference")
    cmp = _finite(f_comparison, "F_comparison")
    if not 0 <= ref <= 1 or not 0 <= cmp <= 1:
        raise ValueError("F values must be in [0,1]")
    loggf = math.log(max(cmp, delta)) - math.log(max(ref, delta))
    try:
        gf = math.exp(loggf)
    except OverflowError as exc:
        raise ValueError("G_F overflow; retain log contrast and revise numeric policy") from exc
    if not math.isfinite(gf) or gf <= 0:
        raise ValueError("G_F numerical overflow/underflow")
    return (loggf, gf)


