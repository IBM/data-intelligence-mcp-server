# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""
Global Search (GS) queries of the explain_glossary_artifact tool.

Builds, validates and runs the GS requests, and turns their rows into related content:
glossary artifact lookups by name or id, catalog assets and columns, and data quality and
data protection content.
"""

import asyncio
from itertools import zip_longest
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.services.constants import GS_BASE_ENDPOINT
from app.services.glossary.constants import (
    ARTIFACT_ID_FIELD,
    ARTIFACT_TYPE_FIELD,
    DESCRIPTION_KEY,
    ENTITY_ARTIFACTS_ARTIFACT_ID,
    ENTITY_ARTIFACTS_GLOBAL_ID,
    ENTITY_ASSETS_CATALOG_ID,
    ENTITY_ASSETS_PROJECT_ID,
    ENTITY_ASSETS_SPACE_ID,
    ENTITY_DATA_CLASS_ID,
    ENTITY_RELATIONSHIP,
    EXPLAIN_GLOSSARY_ARTIFACT_TOOL_NAME,
    GLOSSARY_PROVIDER,
    METADATA_ARTIFACT_TYPE,
    METADATA_CLASSIFICATION_GLOBAL_IDS,
    METADATA_DESCRIPTION,
    METADATA_KEY,
    METADATA_NAME,
    METADATA_NAME_KEYWORD,
    METADATA_TERM_GLOBAL_IDS,
    NAME_KEY,
    PROVIDER_TYPE_ID,
    RELATIONSHIP_ARTIFACT_TYPE,
    RELATIONSHIP_ENDS,
    ROWS_KEY,
    ArtifactType,
)
from app.services.glossary.models.glossary_artifact import (
    DEPTH_LIMIT_MAP,
    GlossaryArtifactType,
    RelatedContentBucket,
    RelationshipEntry,
)
from app.services.glossary.utils.relationship_parsing import (
    ASSET_TYPES,
    ASSIGNED_TO,
    assigned_asset_entry,
    extract_base_asset_id,
    graph_relationship_entry,
    operational_content_entry,
    split_column_id,
)
from app.shared.exceptions.base import ExternalAPIError
from app.shared.logging import LOGGER
from app.shared.utils.tool_helper_service import tool_helper_service

# Maximum number of documents to fetch in Step 1 (covers up to 10 duplicates).
STEP1_SIZE = 10

# Largest page any query asks for: the deepest relationship limit plus one sentinel row.
_MAX_GS_SIZE = max(DEPTH_LIMIT_MAP.values()) + 1

# GS filters applied in every Step 1 query: glossary artifacts only, and only rows that can be
# resolved and linked. Some glossary rows (e.g. reference data values) have no global_id;
# without the `exists` clause they would occupy slots of the Step 1 window.
_GS_GLOSSARY_FILTERS: list[dict[str, Any]] = [
    {"term": {PROVIDER_TYPE_ID: GLOSSARY_PROVIDER}},
    {"exists": {"field": ENTITY_ARTIFACTS_GLOBAL_ID}},
]

# Relevance boosts that keep an exact-name artifact inside the Step 1 window. They only
# reorder rows; the `must` match still decides which rows qualify.
_EXACT_NAME_BOOST = 10
_PHRASE_NAME_BOOST = 5

_CATALOG_ASSET_SOURCE = [
    ARTIFACT_ID_FIELD,
    METADATA_NAME,
    METADATA_DESCRIPTION,
    METADATA_ARTIFACT_TYPE,
    ENTITY_ASSETS_CATALOG_ID,
]


class GSRequest(BaseModel):
    """Validated body of a Global Search request."""

    model_config = ConfigDict(frozen=True)

    query: dict[str, Any] = Field(
        ..., min_length=1, description="Elasticsearch query clause"
    )
    size: int = Field(
        ...,
        ge=1,
        le=_MAX_GS_SIZE,
        description="Maximum number of rows to return",
    )
    source: list[str] | None = Field(
        None,
        min_length=1,
        description="Fields to return; all fields when omitted",
    )

    def to_payload(self) -> dict[str, Any]:
        """Return the JSON body sent to the Global Search endpoint."""
        payload: dict[str, Any] = {"size": self.size, "query": self.query}
        if self.source is not None:
            payload["_source"] = self.source
        return payload


def build_glossary_name_search_request(
    artifact_name: str,
    artifact_type: GlossaryArtifactType | None,
) -> GSRequest:
    """
    Build the GS request for a glossary artifact name lookup.

    The fuzzy `match` in `must` decides which rows are returned. The `should` clauses only
    rank: an exact-case name (keyword) and a whole-phrase name (analysed, so case-insensitive)
    are boosted so they stay inside the `STEP1_SIZE` window on very common names. With a
    `must` clause present `should` is optional, so these clauses never narrow the result set.
    """
    filters: list[dict[str, Any]] = [*_GS_GLOSSARY_FILTERS]
    if artifact_type is not None:
        filters.append({"term": {METADATA_ARTIFACT_TYPE: artifact_type.value}})
    return GSRequest(
        size=STEP1_SIZE,
        query={
            "bool": {
                "must": [{"match": {METADATA_NAME: {"query": artifact_name}}}],
                "should": [
                    {
                        "term": {
                            METADATA_NAME_KEYWORD: {
                                "value": artifact_name,
                                "boost": _EXACT_NAME_BOOST,
                            }
                        }
                    },
                    {
                        "match_phrase": {
                            METADATA_NAME: {
                                "query": artifact_name,
                                "boost": _PHRASE_NAME_BOOST,
                            }
                        }
                    },
                ],
                "filter": filters,
            }
        },
    )


def build_glossary_id_search_request(artifact_id: str) -> GSRequest:
    """Build the GS request for a glossary artifact global_id lookup."""
    return GSRequest(
        size=STEP1_SIZE,
        query={
            "bool": {
                "must": [{"term": {ENTITY_ARTIFACTS_ARTIFACT_ID: artifact_id}}],
                "filter": [*_GS_GLOSSARY_FILTERS],
            }
        },
    )


async def execute_global_search(request: GSRequest) -> dict[str, Any]:
    """
    Execute a request against the Global Search endpoint.

    Raises ExternalAPIError when the body is not a JSON object with a `rows` field, so a
    degraded upstream is not mistaken for "no results".
    """
    response = await tool_helper_service.execute_post_request(
        url=str(tool_helper_service.base_url) + GS_BASE_ENDPOINT,
        json=request.to_payload(),
        params={"auth_cache": True, "tenant_scope": True},
        tool_name=EXPLAIN_GLOSSARY_ARTIFACT_TOOL_NAME,
    )
    if not isinstance(response, dict) or ROWS_KEY not in response:
        raise ExternalAPIError(
            "Global Search returned an unexpected response (no 'rows' field)."
        )
    return response


def _any_of(*clauses: dict[str, Any]) -> dict[str, Any]:
    """Elasticsearch bool clause matching when at least one of the clauses matches."""
    return {"bool": {"should": list(clauses), "minimum_should_match": 1}}


def _any_end(operator: str, field: str, value: Any) -> dict[str, Any]:
    """
    Clause matching a relationship document whose first or second end has `field` set to `value`.

    `operator` is the Elasticsearch query type, `term` for one value or `terms` for a list.
    """
    return _any_of(
        *(
            {operator: {f"{ENTITY_RELATIONSHIP}.{end}.{field}": value}}
            for end in RELATIONSHIP_ENDS
        )
    )


def _page_request(query: dict[str, Any], limit: int, source: list[str]) -> GSRequest:
    """
    Build a request for a page of at most `limit` rows.

    One sentinel row beyond `limit` is requested, so `has_more` does not depend on the
    response metadata.
    """
    return GSRequest(query=query, size=limit + 1, source=source)


async def _search_page(
    request: GSRequest, limit: int
) -> tuple[list[dict[str, Any]], bool]:
    """
    Run a request built by `_page_request` and return (rows capped at `limit`, whether
    more rows exist).
    """
    response = await execute_global_search(request)
    rows = response.get(ROWS_KEY) or []
    return rows[:limit], len(rows) > limit


def _build_assigned_assets_request(global_id: str, limit: int) -> GSRequest:
    """
    GS request for catalog assets and columns the artifact is directly assigned to.

    Each document carries its own assignments: terms and classifications in
    `metadata.*_global_ids`, data classes in `entity.data_asset_column.data_class_id`
    (columns only). Asset-level `column_*` rollups are not matched, they would return the
    parent asset for an assignment made on one of its columns. Project and space copies
    are excluded, like in the UI.
    """
    return _page_request(
        {
            "bool": {
                "must": [
                    _any_of(
                        {"term": {METADATA_TERM_GLOBAL_IDS: global_id}},
                        {"term": {METADATA_CLASSIFICATION_GLOBAL_IDS: global_id}},
                        {"term": {ENTITY_DATA_CLASS_ID: global_id}},
                    ),
                    {"terms": {METADATA_ARTIFACT_TYPE: ASSET_TYPES}},
                    {"exists": {"field": ENTITY_ASSETS_CATALOG_ID}},
                ],
                "must_not": [
                    {"exists": {"field": ENTITY_ASSETS_PROJECT_ID}},
                    {"exists": {"field": ENTITY_ASSETS_SPACE_ID}},
                ],
            }
        },
        limit,
        _CATALOG_ASSET_SOURCE,
    )


def _build_asset_relationships_request(artifact_id: str, limit: int) -> GSRequest:
    """GS request for relationship documents linking the artifact to assets and columns."""
    return _page_request(
        {
            "bool": {
                "must": [
                    {"term": {METADATA_ARTIFACT_TYPE: RELATIONSHIP_ARTIFACT_TYPE}},
                    _any_end("term", ARTIFACT_ID_FIELD, artifact_id),
                    _any_end("terms", ARTIFACT_TYPE_FIELD, ASSET_TYPES),
                ]
            }
        },
        limit,
        [*_CATALOG_ASSET_SOURCE, ENTITY_RELATIONSHIP],
    )


async def _fetch_assigned_assets(
    global_id: str, limit: int
) -> tuple[list[RelationshipEntry], bool]:
    """Fetch assets and columns directly assigned to the term."""
    rows, has_more = await _search_page(
        _build_assigned_assets_request(global_id, limit), limit
    )
    entries = (assigned_asset_entry(row) for row in rows)
    return [entry for entry in entries if entry], has_more


async def _fetch_graph_linked_assets(
    artifact_id: str, limit: int
) -> tuple[list[RelationshipEntry], bool]:
    """Fetch assets and columns linked to the artifact through relationship documents."""
    rows, has_more = await _search_page(
        _build_asset_relationships_request(artifact_id, limit), limit
    )
    entries = (graph_relationship_entry(row, artifact_id) for row in rows)
    return [entry for entry in entries if entry], has_more


async def _fetch_asset_metadata(asset_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Fetch the Global Search metadata (name, description) of the given base data assets."""
    response = await execute_global_search(
        GSRequest(
            size=len(asset_ids),
            query={"terms": {ARTIFACT_ID_FIELD: list(set(asset_ids))}},
            source=[ARTIFACT_ID_FIELD, METADATA_NAME, METADATA_DESCRIPTION],
        )
    )
    return {
        row[ARTIFACT_ID_FIELD]: (row.get(METADATA_KEY) or {})
        for row in (response.get(ROWS_KEY) or [])
        if row.get(ARTIFACT_ID_FIELD)
    }


def _fill_from_asset_metadata(
    entries: list[RelationshipEntry], assets: dict[str, dict[str, Any]]
) -> None:
    """Fill missing names and descriptions in place; a column entry is named `<asset>:<column>`."""
    for entry in entries:
        base_id, column_name = split_column_id(entry.artifact_id)
        asset = assets.get(base_id)
        if asset is None:
            continue
        asset_name = asset.get(NAME_KEY)
        if not entry.name and asset_name:
            entry.name = (
                asset_name if column_name is None else f"{asset_name}:{column_name}"
            )
        asset_description = asset.get(DESCRIPTION_KEY)
        if not entry.description and asset_description:
            entry.description = asset_description


def _name_columns_by_column_name(entries: list[RelationshipEntry]) -> None:
    """Use the column name for column entries that are still unnamed."""
    for entry in entries:
        if not entry.name and entry.artifact_id:
            column_name = split_column_id(entry.artifact_id)[1]
            if column_name is not None:
                entry.name = column_name


async def _resolve_asset_names(entries: list[RelationshipEntry]) -> list[str]:
    """
    Fill missing names and descriptions in place from the base data assets.

    Entries still unnamed afterwards fall back to their column name. When the batch lookup
    fails, the entries are kept and a warning is returned.
    """
    warnings: list[str] = []
    unnamed_ids = [
        extract_base_asset_id(entry.artifact_id)
        for entry in entries
        if not entry.name and entry.artifact_id
    ]
    if unnamed_ids:
        try:
            _fill_from_asset_metadata(entries, await _fetch_asset_metadata(unnamed_ids))
        except Exception as error:
            LOGGER.warning(f"Failed to batch resolve catalog asset names: {error}")
            warnings.append(
                "Failed to resolve catalog asset names; some assets may be unnamed."
            )

    _name_columns_by_column_name(entries)
    return warnings


async def fetch_catalog_assets(
    artifact_id: str,
    global_id: str,
    limit: int,
) -> tuple[RelatedContentBucket, list[str]]:
    """
    Fetch catalog data assets and columns linked via assignments or relationships.
    Uses split queries for direct term assignments and graph relationships.

    Args:
        artifact_id: Artifact ID
        global_id: Global ID of the artifact
        limit: Max number of items to return

    Returns:
        Tuple of (RelatedContentBucket of catalog asset entries, warnings for non-fatal failures)
    """
    (assigned, assigned_has_more), (linked, linked_has_more) = await asyncio.gather(
        _fetch_assigned_assets(global_id, limit),
        _fetch_graph_linked_assets(artifact_id, limit),
    )

    # Balanced combination up to limit (dual-quota allocation)
    combined = [
        entry
        for pair in zip_longest(assigned, linked)
        for entry in pair
        if entry is not None
    ][:limit]
    warnings = await _resolve_asset_names(combined)

    has_more = (
        assigned_has_more
        or linked_has_more
        or len(assigned) + len(linked) > len(combined)
    )
    return RelatedContentBucket(entries=combined, has_more=has_more), warnings


def _build_related_content_request(
    artifact_id: str, global_id: str, target_artifact_type: str, limit: int
) -> GSRequest:
    """
    GS request for items of the given type linked to the artifact in either way.

    One query matches both the items that name the artifact in `metadata.term_global_ids`
    and the relationship documents linking the artifact to items of the given type.
    """
    return _page_request(
        _any_of(
            {
                "bool": {
                    "must": [
                        {"term": {METADATA_TERM_GLOBAL_IDS: global_id}},
                        {"term": {METADATA_ARTIFACT_TYPE: target_artifact_type}},
                    ]
                }
            },
            {
                "bool": {
                    "must": [
                        {"term": {METADATA_ARTIFACT_TYPE: RELATIONSHIP_ARTIFACT_TYPE}},
                        _any_end("term", ARTIFACT_ID_FIELD, artifact_id),
                        _any_end("term", ARTIFACT_TYPE_FIELD, target_artifact_type),
                    ]
                }
            },
        ),
        limit,
        [
            ARTIFACT_ID_FIELD,
            METADATA_NAME,
            METADATA_DESCRIPTION,
            METADATA_ARTIFACT_TYPE,
            ENTITY_RELATIONSHIP,
        ],
    )


async def fetch_related_content_by_type(
    target_artifact_type: str,
    artifact_id: str,
    global_id: str,
    limit: int,
) -> RelatedContentBucket:
    """
    Fetch related operational content by artifact type using one Global Search query.

    Items are found in two ways: items that name the artifact in `metadata.term_global_ids`
    (terms, classifications and data classes), and items linked through relationship
    documents (any artifact type, e.g. policies, categories). Like the UI, an item found
    both ways is returned once per link: data quality rules found through
    `term_global_ids` are labelled "assigned to", links from relationship documents carry
    their own label. Data quality definitions and protection rules found through
    `term_global_ids` have no label. Both kinds of rows share the same `limit` window.

    Args:
        target_artifact_type: Artifact type to search for (e.g. data_rule, data_rule_definition, data_protection_rule)
        artifact_id: Artifact ID of the glossary artifact
        global_id: Global ID of the glossary artifact
        limit: Max number of items to return

    Returns:
        RelatedContentBucket of matching entries
    """
    rows, has_more = await _search_page(
        _build_related_content_request(
            artifact_id, global_id, target_artifact_type, limit
        ),
        limit,
    )
    assigned_label = (
        ASSIGNED_TO if target_artifact_type == ArtifactType.DATA_RULE else None
    )
    named: list[RelationshipEntry] = []
    linked: list[RelationshipEntry] = []
    descriptions: dict[str, Any] = {}
    for row in rows:
        metadata = row.get(METADATA_KEY) or {}
        if metadata.get(ARTIFACT_TYPE_FIELD) == RELATIONSHIP_ARTIFACT_TYPE:
            entry = operational_content_entry(row, artifact_id)
            if entry is not None:
                linked.append(entry)
            continue
        named_id = row.get(ARTIFACT_ID_FIELD) or ""
        descriptions[named_id] = metadata.get(DESCRIPTION_KEY)
        named.append(
            RelationshipEntry(
                artifact_id=named_id,
                artifact_type=metadata.get(ARTIFACT_TYPE_FIELD),
                name=metadata.get(NAME_KEY),
                description=metadata.get(DESCRIPTION_KEY),
                relationship_type=assigned_label,
            )
        )
    for entry in linked:
        entry.description = descriptions.get(entry.artifact_id)

    return RelatedContentBucket(entries=named + linked, has_more=has_more)
