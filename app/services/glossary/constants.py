# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Constants for glossary service."""

from enum import StrEnum  # noqa: I001 # Baseline
from typing import TypeAlias, Optional

Elicitable: TypeAlias = Optional[str]  # noqa: UP045 # Baseline
ELICIT_PLACEHOLDER = "default_value_for_elicitation"
NOT_SPECIFIED_PLACEHOLDER = "default_value_for_placeholder"
EXPLAIN_GLOSSARY_ARTIFACT_TOOL_NAME = "explain_glossary_artifact"


class ContainerType(StrEnum):
    CATALOG = "catalog"
    PROJECT = "project"
    SPACE = "space"
    ALL = "all"
    CATALOG_AND_PROJECT = "catalog,project"


class ArtifactType(StrEnum):
    DATA_ASSET = "data_asset"
    CONNECTION = "connection"
    DATA_SOURCE = "ibm_data_source"
    GLOSSARY_TERM = "glossary_term"
    DATA_ASSET_COLUMN = "data_asset_column"
    DATA_RULE = "data_rule"
    DATA_RULE_DEFINITION = "data_rule_definition"
    DATA_PROTECTION_RULE = "data_protection_rule"
    CATEGORY = "category"
    CLASSIFICATION = "classification"


# Glossary and Global Search field names.
ARTIFACT_ID_FIELD = "artifact_id"
ARTIFACT_TYPE_FIELD = "artifact_type"
GLOBAL_ID_KEY = "global_id"
VERSION_ID_KEY = "version_id"
METADATA_KEY = "metadata"
ENTITY_KEY = "entity"
ROWS_KEY = "rows"
SCORE_KEY = "_score"
CATEGORIES_KEY = "categories"
PRIMARY_CATEGORY_NAME_KEY = "primary_category_name"
ARTIFACTS_KEY = "artifacts"
NAME_KEY = "name"
DESCRIPTION_KEY = "description"
ASSETS_KEY = "assets"
CATALOG_ID_KEY = "catalog_id"
RELATIONSHIP_KEY = "relationship"
# Artifact type of the documents that link two artifacts, and the two ends of such a
# document (`entity.relationship.end1` / `end2`).
RELATIONSHIP_ARTIFACT_TYPE = "relationship"
FIRST_END = "end1"
SECOND_END = "end2"
RELATIONSHIP_ENDS = (FIRST_END, SECOND_END)

# Dotted paths used in GS queries.
PROVIDER_TYPE_ID = "provider_type_id"
# Value of `provider_type_id` for the documents of the glossary.
GLOSSARY_PROVIDER = "glossary"
METADATA_NAME = f"{METADATA_KEY}.{NAME_KEY}"
METADATA_NAME_KEYWORD = f"{METADATA_NAME}.keyword"
METADATA_DESCRIPTION = f"{METADATA_KEY}.{DESCRIPTION_KEY}"
METADATA_ARTIFACT_TYPE = f"{METADATA_KEY}.{ARTIFACT_TYPE_FIELD}"
METADATA_TERM_GLOBAL_IDS = f"{METADATA_KEY}.term_global_ids"
METADATA_CLASSIFICATION_GLOBAL_IDS = f"{METADATA_KEY}.classification_global_ids"
ENTITY_ARTIFACTS_ARTIFACT_ID = f"{ENTITY_KEY}.{ARTIFACTS_KEY}.{ARTIFACT_ID_FIELD}"
ENTITY_ARTIFACTS_GLOBAL_ID = f"{ENTITY_KEY}.{ARTIFACTS_KEY}.{GLOBAL_ID_KEY}"
ENTITY_ASSETS_CATALOG_ID = f"{ENTITY_KEY}.{ASSETS_KEY}.{CATALOG_ID_KEY}"
ENTITY_ASSETS_PROJECT_ID = f"{ENTITY_KEY}.{ASSETS_KEY}.project_id"
ENTITY_ASSETS_SPACE_ID = f"{ENTITY_KEY}.{ASSETS_KEY}.space_id"
ENTITY_DATA_CLASS_ID = f"{ENTITY_KEY}.data_asset_column.data_class_id"
ENTITY_RELATIONSHIP = f"{ENTITY_KEY}.{RELATIONSHIP_KEY}"

# UI path segment (after `/gov/` on CPD or `/governance/` on SaaS) per built-in artifact type.
ARTIFACT_UI_PATHS = {
    "glossary_term": "terms",
    "classification": "classifications",
    "data_class": "data-classes",
    "policy": "policies",
    "rule": "rules/govrules/view",
    "category": "categories",
    "reference_data": "refdata",
}

# Built-in artifact types whose UI page is not versioned (`<path>/<id>` only).
UNVERSIONED_ARTIFACT_TYPES = frozenset({"category"})

UNUSED_KEYS = {
    "last_updated_at",
    "modified_on",
    "created_on",
    "updated_on",
    "tenant_id",
    "state",
    "enabled",
    PROVIDER_TYPE_ID,
    SCORE_KEY,
    "steward_ids",
    "steward_group_ids",
}

ERROR_CODE_INVALID_HEADER = "GIM00013E"
ERROR_CODE_INVALID_ARTIFACT_TYPE = "GIM00006E"
ERROR_CODE_MISSING_CATEGORY = "GIM00010E"

IMPORT_STATUS_SUCCEEDED = "SUCCEEDED"
IMPORT_STATUS_FAILED = "FAILED"
IMPORT_STATUS_COMPLETED = "COMPLETED"
IMPORT_STATUS_ERROR = "ERROR"
IMPORT_STATUS_TIMEOUT = "TIMEOUT"
IMPORT_STATUS_UNKNOWN = "UNKNOWN"

IMPORT_COMPLETION_STATUSES = [
    IMPORT_STATUS_SUCCEEDED,
    IMPORT_STATUS_FAILED,
    IMPORT_STATUS_COMPLETED,
    IMPORT_STATUS_ERROR,
]

# Import endpoints are now built dynamically per artifact type
# Format: /v3/governance_artifact_types/{artifact_type}/import
GLOSSARY_IMPORT_STATUS_ENDPOINT = "/v3/governance_artifact_types/import/status"

DEFAULT_POLL_MAX_WAIT_SECONDS = 45
DEFAULT_POLL_INTERVAL_SECONDS = 2.0
# Max wait time for newly imported categories to become searchable before importing terms
CATEGORY_PROPAGATION_DELAY_SECONDS = 30.0

CSV_FILENAME = "glossary_import.csv"
CSV_CONTENT_TYPE = "text/csv"

MERGE_OPTION_ALL = "all"
MERGE_OPTION_SPECIFIED = "specified"
MERGE_OPTION_EMPTY = "empty"

OPERATION_IMPORT_CREATE = "IMPORT_CREATE"
OPERATION_IMPORT_MODIFY = "IMPORT_MODIFY"

ARTIFACT_TYPE_GLOSSARY_TERM = "glossary_term"
ARTIFACT_TYPE_CATEGORY = "category"


# Display messages
NO_GLOSSARY_ARTIFACTS_FOUND_MESSAGE = "No glossary artifacts found for this asset"
NO_GLOSSARY_ARTIFACTS_FOR_ASSET_IN_CONTAINER_MESSAGE = "No glossary artifacts found for this asset '{asset}' in {container_type} '{container}'"
CSV_COLUMN_ARTIFACT_TYPE = "Artifact Type"
