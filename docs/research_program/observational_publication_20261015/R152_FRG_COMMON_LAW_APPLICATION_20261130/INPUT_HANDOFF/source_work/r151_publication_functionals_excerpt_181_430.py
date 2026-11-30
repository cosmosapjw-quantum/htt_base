@dataclass(frozen=True)
class PartialDraw:
    sample_id: str
    weight: float
    congruence_id: str
    input_sha256: str
    q: float | None = None
    f: float | None = None
    g_f: float | None = None
    missing_reasons: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _nonempty(self.sample_id, "sample_id")
        _nonempty(self.congruence_id, "congruence_id")
        if not isinstance(self.input_sha256, str) or not _H64.fullmatch(self.input_sha256):
            raise ValueError("input_sha256 must be 64 lowercase hex digits")
        w = _finite(self.weight, "weight")
        if w < 0:
            raise ValueError("weights must be nonnegative")
        if not isinstance(self.missing_reasons, Mapping):
            raise TypeError("missing_reasons must be a mapping")
        if set(self.missing_reasons) - {"Q", "F", "G_F"}:
            raise ValueError("unknown missing reason key")
        for key, val in (("Q", self.q), ("F", self.f), ("G_F", self.g_f)):
            if val is None:
                if self.missing_reasons.get(key) not in MISSING:
                    raise ValueError(f"missing {key} needs typed reason")
            else:
                _finite(val, key)
                if key == "F" and not 0 <= val <= 1:
                    raise ValueError("F must be [0,1] on its admitted domain")
                if key == "G_F" and val <= 0:
                    raise ValueError("G_F must be strictly positive")
                if key in self.missing_reasons:
                    raise ValueError("cannot give both a value and missing reason")
        # Defensive copy avoids external mutation of the input mapping.
        object.__setattr__(self, "missing_reasons", MappingProxyType(dict(sorted(self.missing_reasons.items()))))

    def missing_reason(self, source: SOURCE) -> str | None:
        return self.missing_reasons.get(source)


@dataclass(frozen=True)
class PartialMeasure:
    draws: tuple[PartialDraw, ...]
    source_kind: str = "HTT_DERIVED_FUNCTIONALS_DIAGNOSTIC_ONLY"

    def __post_init__(self) -> None:
        if self.source_kind != "HTT_DERIVED_FUNCTIONALS_DIAGNOSTIC_ONLY":
            raise ValueError("MIO certificate or physical likelihood input is forbidden")
        draws = tuple(self.draws)
        if not draws or any(not isinstance(d, PartialDraw) for d in draws):
            raise TypeError("draws require at least one typed HTT PartialDraw")
        if len({d.sample_id for d in draws}) != len(draws):
            raise ValueError("draw IDs must be unique and preserved")
        if len({d.input_sha256 for d in draws}) != 1 or len({d.congruence_id for d in draws}) != 1:
            raise ValueError("mixed frame/source provenance; separate ensembles required")
        if not math.isclose(math.fsum(d.weight for d in draws), 1.0,
                            abs_tol=1e-12, rel_tol=0.0):
            raise ValueError("weights must sum to 1 over all draws; do not renormalize defined subset")
        object.__setattr__(self, "draws", draws)

    def exceedance(self, source: SOURCE, thresholds: Sequence[float]) -> dict[str, object]:
        if source not in ("Q", "F", "G_F"):
            raise ValueError("source must be registered as Q, F, or G_F")
        if isinstance(thresholds, (str, bytes)):
            raise TypeError("thresholds must be a finite numeric sequence")
        ts = tuple(_finite(x, "threshold") for x in thresholds)
        if not ts or any(b <= a for a,b in zip(ts, ts[1:])):
            raise ValueError("thresholds must be nonempty, unique, strictly increasing and preregistered")
        known = tuple(d for d in self.draws if getattr(d, source.lower()) is not None)
        unknown = tuple(d for d in self.draws if getattr(d, source.lower()) is None)
        unmeasured = math.fsum(d.weight for d in unknown
                              if d.missing_reason(source) == "unmeasured_defined")
        uncertified = math.fsum(d.weight for d in unknown
                               if d.missing_reason(source) == "domain_uncertified")
        mass = math.fsum(d.weight for d in unknown)
        lower = tuple(math.fsum(d.weight for d in known if getattr(d, source.lower()) > t)
                      for t in ts)
        upper = tuple(min(1.0, a+mass) for a in lower)
        return {"source": source, "thresholds": list(ts),
                "lower": list(lower), "upper": list(upper),
                "known_mass": math.fsum(d.weight for d in known),
                "unknown_mass": mass, "unmeasured_defined_mass": unmeasured,
                "domain_uncertified_mass": uncertified,
                "pointwise_bounds": "sharp_for_unrestricted_mathematical_completions_only",
                "physical_completion_admitted": False,
                "joint_curve": "same_draws_monotone_coupling_required",
                "threshold_rule": "strict_greater_than",
                "mio_input_status": "not_consumed",
                "claim_tier": "diagnostic_only"}
