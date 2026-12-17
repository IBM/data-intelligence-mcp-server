# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Constants for lineage services."""

# HTTP status code constants
HTTP_STATUS_500_INTERNAL_SERVER_ERROR = "500"

# Response field names
SERVICE_UNAVAILABLE_FLAG = "service_unavailable"

# Error messages
SERVICE_UNAVAILABLE_MESSAGE = (
    "The lineage service is temporarily unavailable. Please try again later."
)

# Text returned by search_lineage_assets when nothing matched (or no criteria were given)
NO_LINEAGE_ASSETS_FOUND_MESSAGE = "No lineage assets found"

# Fields excluded from LDF output produced by ldf.json_to_lineage_format
LDF_EXCLUDE_FIELDS = [
    "children",
    "descendant_statistics",
    "is_favorite",
    "source_code_snippets",
]
