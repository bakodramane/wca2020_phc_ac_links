from __future__ import annotations

from schema import MODALITY_CODES, PRECEDENCE, PRIMARY_COMBINATION_CODE


def resolve_primary(codes: list[str]) -> str:
    if not codes:
        raise ValueError("at least one modality is required")
    return PRIMARY_COMBINATION_CODE if len(codes) >= 2 else min(codes, key=PRECEDENCE.index)


def validate_modalities(codes: list[str]) -> list[str]:
    problems = [f"out_of_vocabulary:{x}" for x in codes if x not in MODALITY_CODES]
    if ("NOT_REPORTED" in codes or "NO_LINKAGE" in codes) and len(codes) != 1:
        problems.append("NOT_REPORTED/NO_LINKAGE must appear alone")
    operational = {"AM_IN_PHC", "MA_CORE_IN_PHC", "AC_PHC_JOINT", "SHARED_EA_CARTO", "LINKED_MICRODATA", "PHC_HH_LIST"}
    if "COMMON_CONCEPTS" in codes and operational.intersection(codes):
        problems.append("COMMON_CONCEPTS cannot co-occur with operational modalities")
    return problems


def verify_quote(quote: str, source_text: str) -> bool:
    return bool(quote and quote != "NR" and quote in source_text)
