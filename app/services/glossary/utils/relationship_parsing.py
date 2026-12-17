# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Pure parsing helpers that turn governance and Global Search payloads into relationship entries."""

from typing import Any

from app.services.glossary.constants import (
    ARTIFACT_ID_FIELD,
    ARTIFACT_TYPE_FIELD,
    ARTIFACTS_KEY,
    ASSETS_KEY,
    CATALOG_ID_KEY,
    DESCRIPTION_KEY,
    ENTITY_KEY,
    FIRST_END,
    GLOBAL_ID_KEY,
    METADATA_KEY,
    NAME_KEY,
    RELATIONSHIP_KEY,
    SECOND_END,
    ArtifactType,
)
from app.services.glossary.models.glossary_artifact import (
    CustomRelationshipGroup,
    RelationshipEntry,
    StandardRelationshipGroup,
)
from app.shared.logging import LOGGER
from app.shared.utils.helpers import is_uuid_bool

# Catalog asset and column identifiers.
COLUMN_DELIMITER = "#COLUMN#"
LEGACY_COLUMN_TYPE = "data_asset#_column"
COLUMN_ARTIFACT_TYPE = ArtifactType.DATA_ASSET_COLUMN
COLUMN_ASSET_TYPES = (COLUMN_ARTIFACT_TYPE, LEGACY_COLUMN_TYPE)
ASSET_TYPES = [ArtifactType.DATA_ASSET, *COLUMN_ASSET_TYPES]
# Relationship type of an artifact (term, classification or data class) assigned directly
# to an asset or column. Global Search stores no relationship type for assignments.
ASSIGNED_TO = "assigned to"

# Governance Artifacts API response parsing.
PARENT_CATEGORY_RELATIONSHIP = "parent_category"
# Global Search custom relationship document IDs: `c___<definition>_c___<end1>_<end2>`
# or `c___<definition>_<uuid>`.
CUSTOM_REL_PREFIX = "c___"
CUSTOM_REL_SEPARATOR = "_c___"
COLLECTION_KEYS = ("resources", "values", "entries")
# Entity keys that hold metadata rather than a relationship collection.
NON_RELATIONSHIP_KEYS = {
    "category",
    "custom_relationships",
    ARTIFACTS_KEY,
    "stewards",
    "steward_groups",
    "tags",
    "custom_attributes",
    "hierarchical_parent_categories",
    "workflow",
    "revisions",
    "drafts",
}


def split_column_id(artifact_id: str) -> tuple[str, str | None]:
    """
    Split a composite column ID into (base asset ID, column name).

    Column IDs use the '#COLUMN#' delimiter or a ':' separator (non-URL IDs only).
    Returns (artifact_id, None) when the ID does not identify a column.
    """
    if COLUMN_DELIMITER in artifact_id:
        parts = artifact_id.split(COLUMN_DELIMITER)
        return parts[0], parts[-1]
    if ":" in artifact_id and not artifact_id.startswith("http"):
        base_id, column_name = artifact_id.rsplit(":", 1)
        return base_id, column_name
    return artifact_id, None


def normalize_asset_type_and_column(
    raw_type: str | None, artifact_id: str
) -> tuple[str, str | None]:
    """
    Normalize artifact type and extract column name if the artifact represents a column.

    Handles 'data_asset#_column', 'data_asset_column', or composite IDs with '#COLUMN#' or ':COLUMN_NAME'.
    """
    col_name = split_column_id(artifact_id)[1]
    is_column = col_name is not None or raw_type in COLUMN_ASSET_TYPES
    return (
        COLUMN_ARTIFACT_TYPE if is_column else (raw_type or ArtifactType.DATA_ASSET)
    ), col_name


def extract_base_asset_id(artifact_id: str) -> str:
    """Extract base data asset ID from composite column artifact IDs."""
    return split_column_id(artifact_id)[0]


def extract_catalog_id(value: Any) -> str | None:
    """Extract catalog ID string from either list or string field."""
    if isinstance(value, list) and value:
        return str(value[0])
    if isinstance(value, str) and value:
        return value
    return None


def extract_custom_relationship_type(doc_id: str | None) -> str | None:
    """
    Extract clean relationship type name from Global Search custom relationship document ID.

    In CP4D / IKC Global Search, custom relationship documents have IDs with pattern:
    `c___<definition_name>_c___<end1>_<end2>` or `c___<definition_name>_<uuid>`.
    """
    if not doc_id or not doc_id.startswith(CUSTOM_REL_PREFIX):
        return None

    content = doc_id.removeprefix(CUSTOM_REL_PREFIX)

    # If followed by another separator, the definition name ends there
    if CUSTOM_REL_SEPARATOR in content:
        definition_name = content.split(CUSTOM_REL_SEPARATOR)[0]
        return definition_name.replace("_", " ")

    # Otherwise the definition name ends before the first UUID segment
    segments = content.split("_")
    for index, segment in enumerate(segments):
        if index and is_uuid_bool(segment):
            return "_".join(segments[:index]).replace("_", " ")

    return None


def side_entry(
    entity: dict[str, Any],
    metadata: dict[str, Any],
    side: str,
    artifact_type: str | None,
) -> RelationshipEntry:
    """Build an entry from the `<side>_id/_name/_description/_global_id` fields of a relationship."""
    return RelationshipEntry(
        artifact_id=entity[f"{side}_id"],
        artifact_type=artifact_type,
        name=entity.get(f"{side}_name") or metadata.get(NAME_KEY),
        description=entity.get(f"{side}_description") or metadata.get(DESCRIPTION_KEY),
        global_id=entity.get(f"{side}_global_id"),
    )


def _has_both_ids(entity: dict[str, Any], first_side: str, second_side: str) -> bool:
    """
    Whether a relationship carries the ids of both of its sides.

    A relationship with exactly one id cannot be attributed to the current artifact, so it is
    skipped with a warning. One with neither id is not a relationship of this kind.
    """
    first_id, second_id = (
        entity.get(f"{first_side}_id"),
        entity.get(f"{second_side}_id"),
    )
    if first_id and second_id:
        return True
    if first_id or second_id:
        LOGGER.warning(
            f"Relationship has '{first_side}_id' or '{second_side}_id' but not both; "
            f"skipping it: {entity!r}"
        )
    return False


def _parent_child_entry(
    entity: dict[str, Any], metadata: dict[str, Any], current_artifact_id: str
) -> RelationshipEntry | None:
    """Entry of a parent/child relationship (standard relationships and parent_category)."""
    if not _has_both_ids(entity, "child", "parent"):
        return None
    if entity["child_id"] != current_artifact_id:
        return side_entry(entity, metadata, "child", entity.get("source_type"))
    if entity.get("relationship_type") == PARENT_CATEGORY_RELATIONSHIP:
        parent_type = ArtifactType.CATEGORY
    else:
        parent_type = entity.get("target_type") or ArtifactType.CATEGORY
    return side_entry(entity, metadata, "parent", parent_type)


def _source_target_entry(
    entity: dict[str, Any], metadata: dict[str, Any], current_artifact_id: str
) -> RelationshipEntry | None:
    """Entry of a source/target relationship (custom relationships)."""
    if not _has_both_ids(entity, "source", "target"):
        return None
    if entity["source_id"] == current_artifact_id:
        return side_entry(entity, metadata, "target", entity.get("target_type"))
    return side_entry(entity, metadata, "source", entity.get("source_type"))


def _flat_entry(
    item: dict[str, Any], entity: dict[str, Any], metadata: dict[str, Any]
) -> RelationshipEntry | None:
    """Entry of a flat dictionary that carries its own id."""
    entry_id = item.get("id") or item.get(ARTIFACT_ID_FIELD) or item.get(GLOBAL_ID_KEY)
    if not entry_id:
        return None
    return RelationshipEntry(
        artifact_id=entry_id,
        artifact_type=item.get(ARTIFACT_TYPE_FIELD)
        or metadata.get(ARTIFACT_TYPE_FIELD),
        name=item.get(NAME_KEY) or metadata.get(NAME_KEY),
        description=item.get(DESCRIPTION_KEY) or metadata.get(DESCRIPTION_KEY),
        global_id=item.get(GLOBAL_ID_KEY)
        or (entity.get(ARTIFACTS_KEY) or {}).get(GLOBAL_ID_KEY),
    )


def extract_related_entry_from_resource(
    item: dict[str, Any], current_artifact_id: str
) -> RelationshipEntry | None:
    """
    Extract a RelationshipEntry from a relationship resource or flat dictionary.
    Handles parent/child (standard), target/source (custom), and flat structures.
    """
    if not isinstance(item, dict):
        return None

    entity = item.get(ENTITY_KEY) if isinstance(item.get(ENTITY_KEY), dict) else item
    metadata = (
        item.get(METADATA_KEY) if isinstance(item.get(METADATA_KEY), dict) else {}
    )

    entry = _parent_child_entry(entity, metadata, current_artifact_id)
    if entry is None:
        entry = _source_target_entry(entity, metadata, current_artifact_id)
    if entry is None:
        entry = _flat_entry(item, entity, metadata)
    return entry


def collection_items(collection: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Return the items of a relationship collection (`resources`, `values` or `entries`).

    The first populated key wins; a warning is logged when others are populated too.
    """
    populated = [key for key in COLLECTION_KEYS if collection.get(key)]
    if len(populated) > 1:
        LOGGER.warning(
            f"Relationship collection has several populated keys {populated}; "
            f"using '{populated[0]}'"
        )
    return collection[populated[0]] if populated else []


def collection_has_more(collection: dict[str, Any], shown: int, count: Any) -> bool:
    """Whether a paginated collection holds more items than the `shown` ones."""
    return bool(
        collection.get("next")
        or collection.get("href")
        or (isinstance(count, int) and count > shown)
    )


def collect_entries(
    raw_items: list[dict[str, Any]], artifact_id: str
) -> list[RelationshipEntry]:
    """Convert raw relationship resources to entries, dropping the ones without an artifact ID."""
    entries = (
        extract_related_entry_from_resource(item, artifact_id) for item in raw_items
    )
    return [entry for entry in entries if entry and entry.artifact_id]


def parse_standard_relationships(
    entity: dict[str, Any], artifact_id: str, limit: int
) -> list[StandardRelationshipGroup]:
    """
    Parse every relationship collection of the governance entity into a standard relationship group.

    The parent category group (absent only for root categories) is always listed first.
    """
    groups: list[StandardRelationshipGroup] = []
    for key, value in entity.items():
        if key in NON_RELATIONSHIP_KEYS:
            continue
        if isinstance(value, dict) and any(
            collection_key in value for collection_key in COLLECTION_KEYS
        ):
            raw_items = collection_items(value)
            has_more = collection_has_more(value, len(raw_items), value.get("count"))
        elif isinstance(value, list):
            raw_items, has_more = (
                [item for item in value if isinstance(item, dict)],
                False,
            )
        else:
            continue

        entries = collect_entries(raw_items, artifact_id)
        if entries:
            groups.append(
                StandardRelationshipGroup(
                    relationship_type=key,
                    entries=entries[:limit],
                    has_more=has_more or len(entries) > limit,
                )
            )

    groups.sort(
        key=lambda group: (
            group.relationship_type != PARENT_CATEGORY_RELATIONSHIP,
            group.relationship_type,
        )
    )
    return groups


def parse_custom_relationships(
    entity: dict[str, Any], artifact_id: str, limit: int
) -> list[CustomRelationshipGroup]:
    """Parse `entity.custom_relationships` into groups, one per definition and direction."""
    raw_groups = entity.get("custom_relationships")
    groups: list[CustomRelationshipGroup] = []
    for group in raw_groups if isinstance(raw_groups, list) else []:
        if not isinstance(group, dict):
            continue
        collection = group.get("relationships", group)
        if not isinstance(collection, dict):
            continue

        entries = collect_entries(collection_items(collection), artifact_id)
        if not entries:
            continue

        count = collection.get("count", group.get("total_count", len(entries)))
        shown = entries[:limit]
        groups.append(
            CustomRelationshipGroup(
                definition_id=group.get("definition_id", ""),
                name=group.get(NAME_KEY, ""),
                description=group.get(DESCRIPTION_KEY),
                is_reversed=bool(group.get("is_reversed", False)),
                entries=shown,
                has_more=collection_has_more(collection, len(shown), count),
            )
        )
    return groups


def with_parent_category_collection(entity: dict[str, Any]) -> dict[str, Any]:
    """
    Expose the parent category as a regular `parent_category` collection.

    Some responses return it as a single relationship in `parent_category_relationship`.
    """
    single = entity.get("parent_category_relationship")
    if (
        isinstance(single, dict)
        and isinstance(single.get(ENTITY_KEY), dict)
        and not entity.get("parent_category")
    ):
        return {**entity, "parent_category": {"resources": [single]}}
    return entity


def assigned_asset_entry(row: dict[str, Any]) -> RelationshipEntry | None:
    """Build a catalog asset entry for a directly assigned asset or column; None without an ID."""
    metadata = row.get(METADATA_KEY) or {}
    artifact_id = row.get(ARTIFACT_ID_FIELD)
    if not artifact_id:
        LOGGER.warning(f"Assigned asset row has no 'artifact_id'; skipping it: {row!r}")
        return None
    asset_type, column_name = normalize_asset_type_and_column(
        metadata.get(ARTIFACT_TYPE_FIELD), artifact_id
    )
    return RelationshipEntry(
        artifact_id=artifact_id,
        artifact_type=asset_type,
        name=metadata.get(NAME_KEY) or column_name,
        description=metadata.get(DESCRIPTION_KEY),
        catalog_id=extract_catalog_id(
            ((row.get(ENTITY_KEY) or {}).get(ASSETS_KEY) or {}).get(CATALOG_ID_KEY)
        ),
        relationship_type=ASSIGNED_TO,
    )


def _relationship_ends(
    relationship: dict[str, Any], artifact_id: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Split a relationship document into (end of the artifact, opposite end)."""
    first_end = relationship.get(FIRST_END) or {}
    second_end = relationship.get(SECOND_END) or {}
    if first_end.get(ARTIFACT_ID_FIELD) == artifact_id:
        return first_end, second_end
    return second_end, first_end


def _own_relationship_name(own_end: dict[str, Any]) -> str:
    """
    Relationship name from the point of view of the artifact being viewed.

    Each end of a relationship document names the relationship for itself; the UI shows the
    name of the end that belongs to the viewed artifact.
    """
    return (own_end.get("relationship_name") or "").replace("_", " ")


def operational_content_entry(
    row: dict[str, Any], artifact_id: str
) -> RelationshipEntry | None:
    """
    Build an entry for the end of a relationship document opposite to the artifact.

    Used for data quality rules, definitions and data protection rules. Returns None when
    that end has no artifact ID.
    """
    relationship = (row.get(ENTITY_KEY) or {}).get(RELATIONSHIP_KEY) or {}
    own_end, other_end = _relationship_ends(relationship, artifact_id)
    other_id = other_end.get(ARTIFACT_ID_FIELD)
    if not other_id:
        LOGGER.warning(
            f"Relationship document has no linked 'artifact_id'; skipping it: {row!r}"
        )
        return None
    return RelationshipEntry(
        artifact_id=other_id,
        artifact_type=other_end.get(ARTIFACT_TYPE_FIELD),
        name=other_end.get("artifact_name") or other_end.get(NAME_KEY),
        relationship_type=_own_relationship_name(own_end) or None,
        relationship_artifact_id=row.get(ARTIFACT_ID_FIELD),
    )


def graph_relationship_entry(
    row: dict[str, Any], artifact_id: str
) -> RelationshipEntry | None:
    """
    Build a catalog asset entry for the end of a relationship document opposite to the artifact.

    Returns None when that end has no artifact ID.
    """
    metadata = row.get(METADATA_KEY) or {}
    entity = row.get(ENTITY_KEY) or {}
    doc_id = row.get(ARTIFACT_ID_FIELD)
    relationship = entity.get(RELATIONSHIP_KEY) or {}
    first_end = relationship.get(FIRST_END) or {}
    own_end, other_end = _relationship_ends(relationship, artifact_id)
    own_relationship_name = _own_relationship_name(own_end)

    other_id = other_end.get(ARTIFACT_ID_FIELD)
    if not other_id:
        LOGGER.warning(
            f"Relationship document has no linked 'artifact_id'; skipping it: {row!r}"
        )
        return None
    asset_type, column_name = normalize_asset_type_and_column(
        other_end.get(ARTIFACT_TYPE_FIELD) or metadata.get(ARTIFACT_TYPE_FIELD),
        other_id,
    )
    # A column is named by its own column name; the other name fields hold its parent asset name.
    name = column_name or (
        other_end.get("artifact_name")
        or other_end.get(NAME_KEY)
        or metadata.get(NAME_KEY)
    )
    return RelationshipEntry(
        artifact_id=other_id,
        artifact_type=asset_type,
        name=name,
        description=other_end.get(DESCRIPTION_KEY) or metadata.get(DESCRIPTION_KEY),
        catalog_id=extract_catalog_id(
            other_end.get(CATALOG_ID_KEY)
            or (entity.get(ASSETS_KEY) or {}).get(CATALOG_ID_KEY)
        ),
        relationship_type=(
            own_relationship_name
            or extract_custom_relationship_type(doc_id)
            or relationship.get("relationship_type")
            or other_end.get("relationship_name")
            or first_end.get("relationship_name")
            or relationship.get(NAME_KEY)
            or other_end.get("relationship_type")
            or metadata.get(NAME_KEY)
        ),
        relationship_artifact_id=doc_id,
    )
