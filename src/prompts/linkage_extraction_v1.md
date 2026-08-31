# AC/PHC linkage extraction prompt v1.1.0

Work only from the supplied agricultural census metadata review text. Return a
structured record using the controlled codes in `reference/vocabularies.yaml`.
Return `NOT_REPORTED` when the review is silent. Return `NO_LINKAGE` only when
the review explicitly states that there was no coordination, linkage, or
relationship. Return every applicable operational modality, including
`LINKED_MICRODATA` when unit-level information from one census is included in
or used to construct the other. `COMMON_CONCEPTS`
is allowed only when shared concepts, definitions, or classifications are the
only mechanism described. Quote verbatim evidence in the source language and
give the source section. Do not infer a link from adjacent years, a census
name, or normal practice. State contradictions in notes; do not resolve them.
