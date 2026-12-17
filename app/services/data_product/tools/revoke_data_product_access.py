# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""revoke_data_product_access tool.

Spec: docs/design/app/services/data_product/001-revoke-access-feature-spec.md
Wraps POST /data_product_exchange/v1/data_products/-/releases/{release_id}/revoke_access.
"""

import re
from typing import Annotated, Any, Literal

from pydantic import Field

from app.core.registry import service_registry
from app.services.data_product.models.revoke_data_product_access import (
    RevokeDataProductAccessRequest,
    RevokeDataProductAccessResponse,
)
from app.shared.exceptions.base import ServiceError
from app.shared.logging import LOGGER, auto_context
from app.shared.utils.tool_helper_service import tool_helper_service

SelectorMode = Literal["all_subscriptions", "subscription_ids", "owner_ids"]

MAX_RELEASE_ID_LENGTH = 73
MAX_OWNER_IDS = 1000
MAX_REASON_LENGTH = 1000
ACCESS_GROUP_PREFIX = "AccessGroupId-"
# Deliberately stricter than the service pattern: the ID is placed in a URL path.
_RELEASE_ID_PATTERN = re.compile(r"^[\w\-]+(?:@[\w\-]+)?$")

_ASYNC_NOTICE = (
    "Revoke access was accepted and runs asynchronously; it is not complete yet. "
    "Track progress in the Data Product Hub UI."
)


def _validate_release_id(value: str) -> str:
    release_id = (value or "").strip()
    if (
        not release_id
        or len(release_id) > MAX_RELEASE_ID_LENGTH
        or not _RELEASE_ID_PATTERN.match(release_id)
    ):
        raise ServiceError(
            "data_product_release_id is missing or malformed.",
            remediation_steps=(
                "Get the release ID from get_data_product_details (the version ID, "
                "optionally with an '@<catalog_id>' suffix) and retry."
            ),
        )
    return release_id


def _clean_id_list(values: list[str] | None, field: str) -> list[str] | None:
    """Trim, drop blanks and de-duplicate. None means 'not provided'.

    A list that was supplied but is empty after cleaning is rejected so that it can
    never widen the revocation to every subscription.
    """
    if values is None:
        return None
    cleaned = list(dict.fromkeys(v.strip() for v in values if v and v.strip()))
    if not cleaned:
        raise ServiceError(
            f"{field} was provided but contains no usable IDs.",
            remediation_steps=(
                f"Ask the user for the exact {field} to revoke, or omit {field} entirely "
                "only if they want a different selector."
            ),
        )
    return cleaned


def _clean_reason(reason: str | None) -> str | None:
    if reason is None:
        return None
    cleaned = reason.strip()
    if not cleaned or len(cleaned) > MAX_REASON_LENGTH:
        raise ServiceError(
            f"reason must be between 1 and {MAX_REASON_LENGTH} characters.",
            remediation_steps="Provide a shorter, non-empty reason or omit it.",
        )
    return cleaned


def _build_request_body(
    subscription_ids: list[str] | None,
    owner_ids: list[str] | None,
    reason: str | None,
    expand_access_groups: bool | None,
) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if subscription_ids:
        body["subscription_ids"] = subscription_ids
    if owner_ids:
        body["owner_ids"] = owner_ids
        if expand_access_groups is not None and not subscription_ids:
            body["expand_access_groups"] = expand_access_groups
    if reason:
        body["reason"] = reason
    return body


def _determine_selector_mode_and_warnings(
    subscription_ids: list[str] | None,
    owner_ids: list[str] | None,
    expand_access_groups: bool | None,
) -> tuple[SelectorMode, list[str]]:
    warnings: list[str] = []
    if subscription_ids and owner_ids:
        warnings.append(
            "owner_ids was ignored by the service because subscription_ids takes "
            "precedence; only the listed subscriptions are revoked."
        )
        return "subscription_ids", warnings

    if subscription_ids:
        return "subscription_ids", warnings

    if owner_ids:
        has_access_groups = any(o.startswith(ACCESS_GROUP_PREFIX) for o in owner_ids)
        if expand_access_groups is not False and has_access_groups:
            warnings.append(
                "Access group IDs are expanded into their members. If a group is not "
                "found or has no members, the service may revoke ALL subscriptions. "
                "Verify the group before relying on this result."
            )
        return "owner_ids", warnings

    return "all_subscriptions", warnings


def _build_payload(
    request: RevokeDataProductAccessRequest,
) -> tuple[dict[str, Any], SelectorMode, list[str], int, int]:
    """Return (body, selector_mode, warnings, subscription_count, owner_count)."""
    subscription_ids = _clean_id_list(request.subscription_ids, "subscription_ids")
    owner_ids = _clean_id_list(request.owner_ids, "owner_ids")
    reason = _clean_reason(request.reason)

    if owner_ids is not None and len(owner_ids) > MAX_OWNER_IDS:
        raise ServiceError(
            f"owner_ids supports at most {MAX_OWNER_IDS} IDs.",
            remediation_steps="Split the request into several smaller calls.",
        )

    body = _build_request_body(
        subscription_ids=subscription_ids,
        owner_ids=owner_ids,
        reason=reason,
        expand_access_groups=request.expand_access_groups,
    )
    mode, warnings = _determine_selector_mode_and_warnings(
        subscription_ids=subscription_ids,
        owner_ids=owner_ids,
        expand_access_groups=request.expand_access_groups,
    )

    return (
        body,
        mode,
        warnings,
        len(subscription_ids or []),
        len(owner_ids or []),
    )


async def _revoke_data_product_access(
    request: RevokeDataProductAccessRequest,
) -> RevokeDataProductAccessResponse:
    release_id = _validate_release_id(request.data_product_release_id)
    body, mode, warnings, sub_count, owner_count = _build_payload(request)

    LOGGER.info(
        f"In the revoke_data_product_access tool, release={release_id} mode={mode} "
        f"subscription_ids={sub_count} owner_ids={owner_count}."
    )

    response = await tool_helper_service.execute_post_request(
        url=(
            f"{tool_helper_service.base_url}/data_product_exchange/v1/data_products/-"
            f"/releases/{release_id}/revoke_access"
        ),
        json=body,
        tool_name="revoke_data_product_access",
    )

    service_message = response.get("message") if isinstance(response, dict) else None
    message = f"{service_message} {_ASYNC_NOTICE}" if service_message else _ASYNC_NOTICE
    return RevokeDataProductAccessResponse(
        message=message,
        status="accepted",
        release_id=release_id,
        selector_mode=mode,
        subscription_ids_count=sub_count,
        owner_ids_count=owner_count,
        warnings=warnings,
    )


@service_registry.tool(
    name="revoke_data_product_access",
    description="""Use this tool to revoke consumers' access to a published or retired data product release in Data Product Hub.
    This is destructive: ALWAYS confirm with the user (release, and who or what is revoked) before calling it.
    Never guess IDs. Get data_product_release_id from get_data_product_details and subscription IDs from search_data_product_subscriptions.

    Selectors:
    - Only data_product_release_id: revokes ALL active subscriptions of the release. Confirm explicitly first.
    - subscription_ids (one or many): revokes only those subscriptions.
    - owner_ids (one or many): revokes the subscriptions owned by those users (IAM IDs such as IBMid-...) or access groups (AccessGroupId-...).
    - If both subscription_ids and owner_ids are given, owner_ids is ignored by the service and a warning is returned.

    expand_access_groups (optional, only used together with owner_ids; ignored when subscription_ids is given):
    - Controls how AccessGroupId-... values in owner_ids are handled. Service default is true.
    - true (default): each access group is expanded into its members, and the subscriptions owned by those members are revoked.
    - false: no expansion; only subscriptions owned by the access group ID itself are revoked.
    - Has no effect on user IDs (IBMid-...). If an expanded group is not found or has no members, the service may revoke ALL subscriptions, so a warning is returned.
    - Leave it unset unless the user explicitly asks to include or exclude group members.
    An empty list is rejected; omit a selector instead of passing an empty list.

    The request is asynchronous: success means accepted, not completed.
    Returns: acceptance message, selector used, counts and any warnings. Relay warnings to the user.
    """,
    tags={"update", "data_product", "subscriptions"},
    meta={"version": "1.0", "service": "data_product"},
    annotations={
        "title": "Revoke Data Product Access",
        "destructiveHint": True,
    },
)
@auto_context
async def revoke_data_product_access(
    data_product_release_id: Annotated[
        str,
        Field(
            description="Data product release (version) ID, with or without the '@<catalog_id>' suffix."
        ),
    ],
    subscription_ids: Annotated[
        list[str] | None,
        Field(description="Subscription IDs to revoke (one or many)."),
    ] = None,
    owner_ids: Annotated[
        list[str] | None,
        Field(
            description="Owner IDs whose subscriptions to revoke (one or many): IBMid-... or AccessGroupId-...."
        ),
    ] = None,
    reason: Annotated[
        str | None,
        Field(description="Reason for revoking access (1-1000 characters)."),
    ] = None,
    expand_access_groups: Annotated[
        bool | None,
        Field(
            description="Only used with owner_ids (ignored when subscription_ids is given). If true (service default), AccessGroupId-... values are expanded into their members and the members' subscriptions are revoked. If false, only subscriptions owned by the group ID itself are revoked."
        ),
    ] = None,
) -> RevokeDataProductAccessResponse:
    """Wrapper that expands individual parameters into RevokeDataProductAccessRequest."""
    request = RevokeDataProductAccessRequest(
        data_product_release_id=data_product_release_id,
        subscription_ids=subscription_ids,
        owner_ids=owner_ids,
        reason=reason,
        expand_access_groups=expand_access_groups,
    )
    return await _revoke_data_product_access(request)
