"""Local deterministic simulation of metacognitive confidence/evidence routing.

This module implements a purely synthetic threshold-gating simulation using
only the Python standard library. It makes no calls to models, GPUs, or APIs
and makes no claims about real-world model calibration or accuracy.
"""

from __future__ import annotations

import math
from typing import Iterable

DEFAULT_MIN_CONFIDENCE: float = 0.8
DEFAULT_MIN_EVIDENCE: int = 2

THRESHOLD_CONFIGS: dict[str, tuple[float, int]] = {
    "permissive": (0.6, 1),
    "default": (DEFAULT_MIN_CONFIDENCE, DEFAULT_MIN_EVIDENCE),
    "strict": (0.9, 3),
}

FIXTURE_CASES: tuple[tuple[str, float, int], ...] = (
    ("C1", 0.95, 3),
    ("C2", 0.85, 2),
    ("C3", 0.80, 2),
    ("C4", 0.79, 2),
    ("C5", 0.90, 1),
    ("C6", 0.65, 1),
)


def _validate_confidence(value: float, name: str) -> float:
    """Validate that a confidence scalar is a finite non-bool number in [0.0, 1.0]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a real number in [0.0, 1.0], got {type(value).__name__}")
    numeric = float(value)
    if math.isnan(numeric) or not (0.0 <= numeric <= 1.0):
        raise ValueError(f"{name} must be finite and within [0.0, 1.0], got {value!r}")
    return numeric


def _validate_evidence_count(value: int, name: str) -> int:
    """Validate that an evidence count is a non-negative non-bool integer."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be a non-negative int, got {type(value).__name__}")
    if value < 0:
        raise ValueError(f"{name} must be >= 0, got {value!r}")
    return value


def route_result(
    confidence: float,
    evidence_count: int,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    min_evidence: int = DEFAULT_MIN_EVIDENCE,
) -> str:
    """Route a simulated agent outcome to 'answer' or 'review' based on thresholds.

    Args:
        confidence: Simulated confidence score in [0.0, 1.0].
        evidence_count: Non-negative integer count of supporting evidence items.
        min_confidence: Minimum confidence threshold in [0.0, 1.0].
        min_evidence: Minimum required evidence count (>= 0).

    Returns:
        "answer" if confidence >= min_confidence and evidence_count >= min_evidence,
        otherwise "review".

    Raises:
        ValueError: If any argument fails type, finiteness, or range validation.
    """
    validated_confidence = _validate_confidence(confidence, "confidence")
    validated_evidence = _validate_evidence_count(evidence_count, "evidence_count")
    validated_min_confidence = _validate_confidence(min_confidence, "min_confidence")
    validated_min_evidence = _validate_evidence_count(min_evidence, "min_evidence")

    if validated_confidence >= validated_min_confidence and validated_evidence >= validated_min_evidence:
        return "answer"
    return "review"


def compare_configurations(
    cases: Iterable[tuple[str, float, int]] = FIXTURE_CASES,
) -> dict[str, dict[str, object]]:
    """Evaluate permissive, default, and strict threshold configs over synthetic cases.

    Args:
        cases: Iterable of (case_id, confidence, evidence_count) tuples.

    Returns:
        Mapping from configuration name to summary metrics and per-case routes.

    Raises:
        ValueError: If cases is empty or any case fails route_result validation.
    """
    case_list = list(cases)
    if not case_list:
        raise ValueError("cases must contain at least one synthetic case")

    total = len(case_list)
    summary: dict[str, dict[str, object]] = {}

    for config_name, (min_conf, min_evid) in THRESHOLD_CONFIGS.items():
        per_case: dict[str, str] = {}
        answer_count = 0
        for case_id, confidence, evidence_count in case_list:
            decision = route_result(
                confidence=confidence,
                evidence_count=evidence_count,
                min_confidence=min_conf,
                min_evidence=min_evid,
            )
            per_case[case_id] = decision
            if decision == "answer":
                answer_count += 1

        review_count = total - answer_count
        summary[config_name] = {
            "min_confidence": min_conf,
            "min_evidence": min_evid,
            "total_cases": total,
            "answer_count": answer_count,
            "review_count": review_count,
            "answer_rate": answer_count / total,
            "review_rate": review_count / total,
            "decisions": per_case,
        }

    return summary


def main() -> None:
    """Print simulated routing results and 3-configuration trade-off summary."""
    print("SIMULATION NOTICE: Deterministic local mock over synthetic scalar fixtures.")
    print()
    print("Default Threshold Routing Cases (min_confidence=0.8, min_evidence=2):")
    for case_id, confidence, evidence_count in FIXTURE_CASES:
        decision = route_result(confidence, evidence_count)
        print(
            f"  {case_id}: confidence={confidence:.2f}, "
            f"evidence_count={evidence_count} -> {decision}"
        )

    print()
    print("3-Configuration Comparison Summary:")
    comparison = compare_configurations(FIXTURE_CASES)
    for name, stats in comparison.items():
        min_conf = stats["min_confidence"]
        min_evid = stats["min_evidence"]
        total = stats["total_cases"]
        ans_cnt = stats["answer_count"]
        rev_cnt = stats["review_count"]
        ans_pct = float(stats["answer_rate"]) * 100.0
        rev_pct = float(stats["review_rate"]) * 100.0
        print(
            f"  {name:<10} (min_conf={min_conf:.1f}, min_evid={min_evid}): "
            f"answer={ans_cnt}/{total} ({ans_pct:.1f}%), "
            f"review={rev_cnt}/{total} ({rev_pct:.1f}%)"
        )


if __name__ == "__main__":
    main()
