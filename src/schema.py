"""Shared schema and controlled vocabulary for the AC/PHC linkage pipeline."""
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

MODALITY_CODES = (
    "AM_IN_PHC", "MA_CORE_IN_PHC", "AC_PHC_JOINT", "SHARED_EA_CARTO",
    "LINKED_MICRODATA", "PHC_HH_LIST", "COMMON_CONCEPTS", "NO_LINKAGE", "NOT_REPORTED",
    "MULTI_MODALITY_COMBINATION",
)
COMPONENT_CODES = tuple(x for x in MODALITY_CODES if x != "MULTI_MODALITY_COMBINATION")
PRIMARY_COMBINATION_CODE = "MULTI_MODALITY_COMBINATION"
MODALITY_LABELS = {
    "AM_IN_PHC": "Agricultural Module (AM) in PHC",
    "MA_CORE_IN_PHC": "Modular Approach (MA) with Core Module (CM) in PHC",
    "AC_PHC_JOINT": "Agricultural Census (AC) and PHC jointly conducted",
    "SHARED_EA_CARTO": "AC and PHC shared Enumeration Areas (EAs), Cartographic Infrastructure, coordination body (e.g. census bureau), human resources and other materials",
    "LINKED_MICRODATA": "Linking of PHC and AC microdata",
    "PHC_HH_LIST": "Use of households list from PHC for AC",
    "COMMON_CONCEPTS": "Use of common concepts only",
    "NO_LINKAGE": "No linking or coordination",
    "NOT_REPORTED": "Not reported (no information available)",
    "MULTI_MODALITY_COMBINATION": "Combination of multiple linkage modalities",
}
PRECEDENCE = [
    "AC_PHC_JOINT", "MA_CORE_IN_PHC", "AM_IN_PHC", "LINKED_MICRODATA",
    "PHC_HH_LIST", "SHARED_EA_CARTO", "COMMON_CONCEPTS", "NO_LINKAGE", "NOT_REPORTED",
]
PRIMARY_PRECEDENCE = [PRIMARY_COMBINATION_CODE] + PRECEDENCE
MR_TYPES = ("AC_MR", "PHC_AM_MR")

ModalityCode = Literal[
    "AM_IN_PHC", "MA_CORE_IN_PHC", "AC_PHC_JOINT", "SHARED_EA_CARTO",
    "LINKED_MICRODATA", "PHC_HH_LIST", "COMMON_CONCEPTS", "NO_LINKAGE", "NOT_REPORTED",
    "MULTI_MODALITY_COMBINATION",
]
MRType = Literal["AC_MR", "PHC_AM_MR"]
Confidence = Literal["high", "medium", "low"]
MRLanguage = Literal["EN", "FR", "ES", "OTHER", "NR"]


class LinkageExtraction(BaseModel):
    """The structured response expected from one extraction call."""

    model_config = ConfigDict(extra="forbid")
    country_name_mr: str
    mr_title: str
    mr_type: MRType
    census_name_original: str
    census_name_en: str
    census_name_en_source: Literal["as_written", "translated"]
    census_reference_year: int | str
    census_reference_year_range: str
    enumeration_year_start: int | str
    enumeration_year_end: int | str
    phc_mentioned: bool
    phc_name: str
    phc_year: int | str
    linkage_modalities: list[ModalityCode] = Field(min_length=1)
    linkage_evidence_quote: str
    linkage_evidence_section: str
    linkage_evidence_quote_en: str
    linkage_notes: str


class ExtractedRecord(LinkageExtraction):
    """A complete interim record before reference joins."""

    source_file: str
    iso3: str
    m49: str
    country_name_en: str
    fao_region: str
    un_subregion: str
    fao_membership_status: str
    official_languages: str
    official_language_primary: str
    mr_language: MRLanguage
    language_source: str
    linkage_modality_primary: ModalityCode
    linkage_modality_primary_label: str
    n_modalities: int
    linkage_confidence: Confidence
    extraction_model: str
    extraction_prompt_version: str
    extraction_run_id: str
    extraction_timestamp_utc: str
    source_char_count: int
    manual_review_status: Literal["pending", "confirmed", "corrected"]
