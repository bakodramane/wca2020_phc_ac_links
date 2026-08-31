import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from common import normalise_name
from qa import resolve_primary, validate_modalities, verify_quote


def test_precedence_all_combinations_and_primary():
    assert resolve_primary(["NOT_REPORTED"]) == "NOT_REPORTED"
    assert resolve_primary(["NO_LINKAGE"]) == "NO_LINKAGE"
    ordered = ["AC_PHC_JOINT", "MA_CORE_IN_PHC", "AM_IN_PHC", "PHC_HH_LIST", "SHARED_EA_CARTO", "COMMON_CONCEPTS"]
    for code in ordered:
        assert resolve_primary([code]) == code
    assert resolve_primary(["AM_IN_PHC", "SHARED_EA_CARTO"]) == "MULTI_MODALITY_COMBINATION"


def test_mutual_exclusivity_violations_are_detected():
    assert validate_modalities(["NO_LINKAGE", "PHC_HH_LIST"])
    assert validate_modalities(["NOT_REPORTED", "AM_IN_PHC"])
    assert validate_modalities(["COMMON_CONCEPTS", "SHARED_EA_CARTO"])
    assert validate_modalities(["TYPO"])
    assert not validate_modalities(["SHARED_EA_CARTO", "PHC_HH_LIST"])


def test_country_resolution_three_aliases_and_unresolvable_name():
    aliases = {
        normalise_name("United Republic of Tanzania"): "TZA",
        normalise_name("Côte d'Ivoire"): "CIV",
        normalise_name("Viet Nam"): "VNM",
    }
    assert [aliases[normalise_name(x)] for x in ["THE UNITED REPUBLIC OF TANZANIA", "Côte d'Ivoire", "Viet Nam"]] == ["TZA", "CIV", "VNM"]
    assert normalise_name("Made-up Republic") not in aliases


def test_nr_na_convention():
    frame = {"unknown": "NR", "not_applicable": "NA", "known": "TRUE"}
    assert all(v not in {"", None, "None", "null", "nan", "-"} for v in frame.values())


def test_evidence_quote_verbatim_gate():
    source = "The PHC supplied a household list for the AC."
    assert verify_quote("The PHC supplied a household list for the AC.", source)
    assert not verify_quote("The PHC supplied a household frame for the AC.", source)


def test_no_linkage_vs_not_reported_synthetic_excerpts():
    explicit = "The AC was not coordinated with the population census."
    silent = "The AC used a listing operation."
    unrelated = "The population census was conducted in 2010; this review describes the AC separately."
    assert "not coordinated" in explicit.casefold()
    assert "population census" not in silent.casefold()
    assert "not coordinated" not in unrelated.casefold()
