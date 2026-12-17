# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Models for glossary service."""

from app.services.glossary.models.csv_import import (
    CategoryCSVRow,
    CSVImportRequest,
    CSVImportResult,
    CSVRowError,
    CSVSchemaInfo,
    GlossaryTermCSVRow,
)
from app.services.glossary.models.glossary_artifact import (
    ArtifactCandidate,
    ArtifactRelationships,
    CustomRelationshipGroup,
    ExplainGlossaryArtifactRequest,
    GetGlossaryArtifactsForAssetRequest,
    GetGlossaryArtifactsForAssetResponse,
    GlossaryArtifact,
    GlossaryArtifactDescription,
    GlossaryArtifactType,
    RelatedContent,
    RelatedContentBucket,
    RelationshipDepth,
    RelationshipEntry,
    RelationshipType,
    StandardRelationshipGroup,
)
from app.services.glossary.models.import_status import (
    ImportGlossaryStatusResult,
    ImportStatusApiResponse,
)

__all__ = [  # noqa: RUF022
    # Glossary artifact models
    "ArtifactCandidate",
    "ArtifactRelationships",
    "CustomRelationshipGroup",
    "ExplainGlossaryArtifactRequest",
    "GetGlossaryArtifactsForAssetRequest",
    "GetGlossaryArtifactsForAssetResponse",
    "GlossaryArtifact",
    "GlossaryArtifactDescription",
    "GlossaryArtifactType",
    "RelatedContent",
    "RelatedContentBucket",
    "RelationshipDepth",
    "RelationshipEntry",
    "RelationshipType",
    "StandardRelationshipGroup",
    # CSV import models
    "CategoryCSVRow",
    "CSVImportRequest",
    "CSVImportResult",
    "CSVRowError",
    "CSVSchemaInfo",
    "GlossaryTermCSVRow",
    "ImportGlossaryStatusResult",
    "ImportStatusApiResponse",
]
