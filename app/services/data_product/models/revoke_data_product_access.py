# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

from typing import Literal

from pydantic import BaseModel, Field

from app.shared.models import BaseResponseModel


class RevokeDataProductAccessRequest(BaseModel):
    data_product_release_id: str = Field(
        ..., description="The ID of the data product release (version)."
    )
    subscription_ids: list[str] | None = Field(
        default=None,
        description="Subscription IDs to revoke. When provided, owner_ids is ignored by the service.",
    )
    owner_ids: list[str] | None = Field(
        default=None,
        description="Owner IDs (user IAM IDs or access group IDs) whose subscriptions are revoked.",
    )
    reason: str | None = Field(
        default=None, description="Why access is being revoked (1-1000 characters)."
    )
    expand_access_groups: bool | None = Field(
        default=None,
        description=(
            "Only used with owner_ids (ignored when subscription_ids is given). "
            "If true (service default), access group IDs are expanded into their members "
            "and the members' subscriptions are revoked. If false, only subscriptions "
            "owned by the group ID itself are revoked."
        ),
    )


class RevokeDataProductAccessResponse(BaseResponseModel):
    message: str = Field(..., description="Outcome message for the revoke request.")
    status: Literal["accepted"] = Field(
        default="accepted",
        description="The request was accepted; revocation runs asynchronously.",
    )
    release_id: str = Field(default="", description="The data product release ID used.")
    selector_mode: Literal["all_subscriptions", "subscription_ids", "owner_ids"] = (
        Field(
            default="all_subscriptions",
            description="Which selector the service applies.",
        )
    )
    subscription_ids_count: int = Field(
        default=0, description="Number of subscription IDs supplied."
    )
    owner_ids_count: int = Field(default=0, description="Number of owner IDs supplied.")
    warnings: list[str] = Field(
        default_factory=list, description="Caveats the caller should relay to the user."
    )
