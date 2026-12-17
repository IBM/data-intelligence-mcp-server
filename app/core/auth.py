# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

# This file has been modified with the assistance of IBM Bob AI tool

from fastmcp.server.dependencies import (  # noqa: I001 # Baseline
    get_access_token as get_fastmcp_access_token,
    get_context as get_fastmcp_context,
    get_http_headers,
)
import json
import base64

from app.services.constants import (
    CLOUD_IAM_ENDPOINT,
    CPD_IAM_ENDPOINT,
    AWS_IAM_URL,
    AWS_IAM_TEST_URL,
    AWS_IAM_ENDPOINT,
    AWS_DOMAIN_SUFFIX,
    BEARER_PREFIX,
    JSON_CONTENT_TYPE,
)
from app.shared.exceptions.base import ExternalAPIError

# Application-specific imports
from app.core.settings import settings, ENV_MODE_SAAS, ENV_MODE_CPD
from app.shared.utils.http_client import get_http_client

from aiocache import cached

from app.shared.logging import LOGGER

INVALID_DI_ENV_MODE = (
    "DI_ENV_MODE is either not provided in env or not one of SaaS or CPD"
)


def get_cloud_iam_url_from_service_url(service_url: str) -> str:
    """
    Calculate the Cloud IAM URL based on the service URL.

    Mapping:
    - https://api.dataplatform.dev.cloud.ibm.com => https://iam.test.cloud.ibm.com
    - https://api.dataplatform.test.cloud.ibm.com => https://iam.cloud.ibm.com
    - https://api.dataplatform.cloud.ibm.com => https://iam.cloud.ibm.com
    - https://api.dev.aws.data.ibm.com => https://account-iam.platform.test.saas.ibm.com (AWS dev)
    - https://api.test.aws.data.ibm.com => https://account-iam.platform.test.saas.ibm.com (AWS test)
    - https://api.*.aws.data.ibm.com => https://account-iam.platform.saas.ibm.com (AWS production regions)

    Args:
        service_url: The service URL to map from

    Returns:
        str: The corresponding Cloud IAM URL
    """
    service_url_str = str(service_url).lower()

    # Check for AWS regions first
    # AWS dev and test environments use the test IAM URL
    if (
        f"dev{AWS_DOMAIN_SUFFIX}" in service_url_str
        or f"test{AWS_DOMAIN_SUFFIX}" in service_url_str
    ):
        return AWS_IAM_TEST_URL
    # AWS production regions use the production IAM URL
    if AWS_DOMAIN_SUFFIX in service_url_str:
        return AWS_IAM_URL
    # Standard cloud.ibm.com environments
    if "dev.cloud.ibm.com" in service_url_str:
        return "https://iam.test.cloud.ibm.com"
    if "test.cloud.ibm.com" in service_url_str or "cloud.ibm.com" in service_url_str:
        return "https://iam.cloud.ibm.com"
    return "https://iam.cloud.ibm.com"


def _ensure_bearer_prefix(token: str) -> str:
    return token if token.lower().startswith("bearer ") else f"Bearer {token}"


def _get_token_from_fastmcp_oauth() -> str | None:
    """Return a Bearer token from the FastMCP OAuth context, or None."""
    try:
        fastmcp_token = get_fastmcp_access_token()
        if fastmcp_token and getattr(fastmcp_token, "token", None):
            return _ensure_bearer_prefix(fastmcp_token.token)
    except Exception as e:
        LOGGER.debug(f"Could not retrieve FastMCP OAuth token from context: {e}")
    return None


async def _get_token_from_http_headers() -> str | None:
    """Return a Bearer token from HTTP request headers, or None.

    get_http_headers() never raises — returns {} when there is no HTTP context.
    """
    headers = get_http_headers()

    auth = headers.get("authorization", "")
    if auth:
        return auth

    api_key = headers.get("x-api-key", "")
    if api_key:
        return await get_bearer_token_from_apikey(api_key, headers.get("username", ""))

    return None


async def _get_token_from_stdio_settings() -> str | None:
    """Return a Bearer token from STDIO env settings, or None."""

    if settings.server_transport != "stdio":
        return None

    if settings.di_auth_token:
        return _ensure_bearer_prefix(settings.di_auth_token)

    if settings.di_apikey:
        return await get_bearer_token_from_apikey(
            settings.di_apikey, settings.di_username
        )

    return None


async def get_access_token() -> str | None:
    """
    Resolve Authorization header from FastMCP OAuth context, HTTP request headers, or STDIO fallback.
    Returns a full 'Bearer ...' string or None if nothing is available.
    If an API key is provided instead of a token, calls the relevant IAM API to obtain a bearer token.
    """
    return (
        _get_token_from_fastmcp_oauth()
        or await _get_token_from_http_headers()
        or await _get_token_from_stdio_settings()
    )


def get_iam_url() -> str:
    if settings.di_env_mode.upper() == ENV_MODE_SAAS:
        if settings.cloud_iam_url:
            return settings.cloud_iam_url + CLOUD_IAM_ENDPOINT
        if settings.di_service_url:
            # Calculate IAM URL dynamically based on service URL
            cloud_iam_url = get_cloud_iam_url_from_service_url(settings.di_service_url)
            service_url_lower = str(settings.di_service_url).lower()
            # Use AWS-specific endpoint for all AWS environments (dev, test, and production)
            if AWS_DOMAIN_SUFFIX in service_url_lower:
                return cloud_iam_url + AWS_IAM_ENDPOINT
            return cloud_iam_url + CLOUD_IAM_ENDPOINT
        raise ExternalAPIError("DI_SERVICE_URL is not set in env")
    if settings.di_env_mode.upper() == ENV_MODE_CPD:
        return settings.di_service_url + CPD_IAM_ENDPOINT
    raise ExternalAPIError(INVALID_DI_ENV_MODE)


async def get_token() -> str:
    """
    Retrieves the current user token from the context.

    This function checks if a user token is present in the context. If a token is found, it returns ONLY the token as a string without "Bearer ".
    If no token is present, it returns an empty string.

    Returns:
        str: The current user token or an empty string if no token is found.
    """
    access_token = await get_access_token()
    return access_token[7:] if access_token else ""


async def _decode_token_payload() -> dict:
    """
    Decodes the JWT token payload into a dictionary.
    First checks if decoded claims are already available in FastMCP OAuth context.

    Returns:
        dict: The decoded JWT payload.

    Raises:
        ExternalAPIError: If the token is missing or not a valid JWT structure.
    """
    try:
        fastmcp_token = get_fastmcp_access_token()
        if fastmcp_token and getattr(fastmcp_token, "claims", None):
            return fastmcp_token.claims
    except Exception:  # noqa: S110 # Baseline
        pass

    token = await get_token()

    min_jwt_parts = 3
    token_parts = token.split(".")
    if len(token_parts) < min_jwt_parts:
        LOGGER.error(
            f"Invalid JWT token format - expected 3 parts separated by dots, got {len(token_parts)} parts"
        )
        raise ExternalAPIError(
            f"Invalid JWT token format - token has {len(token_parts)} parts instead of 3"
        )

    payload_b64 = token_parts[1]
    # Add padding if needed for base64 decoding
    padding = len(payload_b64) % 4
    if padding:
        payload_b64 += "=" * (4 - padding)
    return json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))


@cached(ttl=600)
async def _fetch_account_id_by_email(email: str) -> str:
    """
    Fetches IBM Cloud accounts for the current user and returns the GUID of the
    account whose primary owner email matches *email*.

    If no match is found, returns the GUID of the first account in the list.

    Args:
        email: The email address extracted from the JWT token.

    Returns:
        str: The matching account GUID, the first account GUID as fallback, or empty
            string if the list is empty or the request fails.
    """
    access_token = await get_access_token()
    if not access_token:
        LOGGER.warning("Unable to get access token for accounts lookup")
        return ""

    client = get_http_client()
    headers = {
        "Authorization": access_token,
        "Content-Type": JSON_CONTENT_TYPE,
        "accept": JSON_CONTENT_TYPE,
    }

    try:
        response = await client.get(
            f"{settings.accounts_url}/v1/accounts", headers=headers
        )
    except Exception as exc:
        LOGGER.warning(f"Failed to fetch accounts list: {exc}")
        return ""

    resources = response.get("resources", [])
    if not resources:
        LOGGER.warning("Accounts API returned no accounts")
        return ""

    for account in resources:
        owner_email = (
            account.get("entity", {}).get("primary_owner", {}).get("ibmid", "")
        )
        if owner_email.lower() == email.lower():
            guid = account.get("metadata", {}).get("guid", "")
            LOGGER.debug(f"Matched account GUID {guid} for email {email}")
            return guid

    # No match - fall back to the first account
    first_guid = resources[0].get("metadata", {}).get("guid", "")
    LOGGER.warning(
        f"No account matched email {email}; using first account GUID {first_guid}"
    )
    return first_guid


def _get_cpd_account_id(payload: dict) -> str:
    """Extract account_id for CPD mode from decoded JWT payload claims."""
    account_id = (
        payload.get("account_id")
        or payload.get("account", {}).get("bss", "")
        or payload.get("accountId")
    )
    return str(account_id) if account_id else "999"


async def get_bss_account_id() -> str:  # noqa: PLR0911 # Baseline
    """
    Retrieves the BSS Account ID from the JWT token.

    For SaaS environments, the BSS account ID is extracted directly from the
    ``account.bss`` claim of the JWT.  When that claim is absent or empty (e.g.
    during an OAuth flow where the token was issued without an account context),
    the function falls back to listing all IBM Cloud accounts for the user and
    picking the one whose primary-owner email matches the ``email`` claim in the
    token.


    For MCSP (AWS) tokens the account ID lives in the top-level ``accountId``
    claim instead of ``account.bss``.

    Returns:
        str: The BSS Account ID.
    """

    # Per-request override takes priority — stored in session state by the agent
    # to avoid race conditions on the shared settings singleton.
    try:
        ctx = get_fastmcp_context()
        account_id = await ctx.get_state("_account_id")
        if account_id:
            LOGGER.debug(f"Using account_id from session state: {account_id}")
            return account_id
    except Exception as exc:  # noqa: BLE001
        LOGGER.debug(
            "FastMCP context unavailable, skipping session-state lookup: %s", exc
        )

    # Static env-var override (set once at boot, safe for all requests).
    if settings.account_id:
        LOGGER.debug(f"Using account_id from settings: {settings.account_id}")
        return settings.account_id

    if settings.di_env_mode.upper() == ENV_MODE_SAAS:
        payload = await _decode_token_payload()
        bss = payload.get("account", {}).get("bss", "")
        if bss:
            return bss

        # MCSP (AWS) tokens use a top-level accountId claim
        mcsp_account_id = payload.get("accountId", "")
        if mcsp_account_id:
            return mcsp_account_id

        LOGGER.debug("accountId claim empty; falling back to accounts API lookup")
        # bss and accountId are both missing – fall back to accounts API lookup by email  # noqa: RUF003 # Baseline
        email = payload.get("email", "")
        if not email:
            LOGGER.warning(
                "BSS claim empty and no email in token; cannot resolve account ID"
            )
            return ""

        LOGGER.debug(
            f"BSS claim empty, resolving account ID via accounts API for {email}"
        )
        return await _fetch_account_id_by_email(email)

    if settings.di_env_mode.upper() == ENV_MODE_CPD:
        payload = await _decode_token_payload()
        return _get_cpd_account_id(payload)
    raise ExternalAPIError(INVALID_DI_ENV_MODE)


async def get_user_identifier() -> str:
    """
    Retrieves user identifier from JWT token.

    This function extracts user identifier from JWT token by decoding the payload.
    For CPD environments, it returns "uid" field.
    For other environments, it returns "iam_id" field.

    Returns:
        str: The user identifier extracted from the token payload.
    """
    payload = await _decode_token_payload()

    if settings.di_env_mode.upper() == ENV_MODE_CPD:
        return payload.get("uid", "")
    if settings.di_env_mode.upper() == ENV_MODE_SAAS:
        return payload.get("iam_id", "")
    raise ExternalAPIError(INVALID_DI_ENV_MODE)


async def get_user_email_from_token() -> str:
    """
    Retrieves user email from JWT token.

    This function extracts user email from JWT token by decoding the payload.
    It returns the 'email' field from the token if present.

    Returns:
        str: The user email extracted from the token payload, or empty string if not found.
    """
    payload = await _decode_token_payload()
    return payload.get("email", "")


async def get_sub_from_token() -> str:
    """
    Retrieves the 'sub' (subject) claim from JWT token.

    The 'sub' field typically contains the login identifier of the user
    (e.g. 'genai-funcid+test_agents@mail.test.ibm.com').

    Returns:
        str: The 'sub' claim extracted from the token payload, or empty string if not found.
    """
    payload = await _decode_token_payload()
    return payload.get("sub", "")


def is_aws_environment() -> bool:
    """Check if the current environment is AWS based on the service URL."""
    if settings.di_service_url:
        return AWS_DOMAIN_SUFFIX in str(settings.di_service_url).lower()
    return False


def get_request_body(api_key: str, username: str) -> dict:
    if settings.di_env_mode.upper() == ENV_MODE_SAAS:
        # AWS environments pass only apikey in body
        if is_aws_environment():
            return {"apikey": api_key}
        # Standard IBM Cloud SaaS includes grant_type
        return {
            "apikey": api_key,
            "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
        }
    if settings.di_env_mode.upper() == ENV_MODE_CPD:
        if not username:
            raise ExternalAPIError(
                "For CPD, USERNAME has to be provided in the header if running the server under "
                "http mode else in env if running in stdio mode"
            )
        return {"api_key": api_key, "username": username}
    raise ExternalAPIError(INVALID_DI_ENV_MODE)


def get_header() -> dict:
    """
    Get headers for authentication request.

    Returns:
        dict: Headers for the authentication request
    """
    if settings.di_env_mode.upper() == ENV_MODE_SAAS:
        # AWS environments use JSON content type
        if is_aws_environment():
            return {"Content-Type": JSON_CONTENT_TYPE, "accept": JSON_CONTENT_TYPE}
        # Standard IBM Cloud SaaS uses form-urlencoded
        return {"Content-Type": "application/x-www-form-urlencoded"}
    if settings.di_env_mode.upper() == ENV_MODE_CPD:
        return {"Content-Type": JSON_CONTENT_TYPE}
    raise ExternalAPIError(INVALID_DI_ENV_MODE)


@cached(ttl=3300)  # 55 minutes - shorter than 1 hour token expiration
async def get_bearer_token_from_apikey(api_key: str, username: str) -> str:

    LOGGER.info("Getting bearer token for the api key passed in")

    headers = get_header()
    req_body = get_request_body(api_key, username)
    iam_url = get_iam_url()

    client = get_http_client()

    try:
        if settings.di_env_mode.upper() == ENV_MODE_SAAS:
            # AWS environments use JSON body and return "token" field
            if is_aws_environment():
                response = await client.post(iam_url, headers=headers, json=req_body)
                token = response.get("token", "")
                return BEARER_PREFIX + token
            # Standard IBM Cloud SaaS uses form data and returns "access_token" field
            response = await client.post(
                iam_url,
                headers=headers,
                data=req_body,
            )
            token = response.get("access_token", "")
            return BEARER_PREFIX + token
        # CPD uses JSON body and returns "token" field
        response = await client.post(iam_url, headers=headers, json=req_body)
        token = response.get("token", "")
        return BEARER_PREFIX + token

    except ExternalAPIError:
        # This will catch HTTP errors (4xx, 5xx) that were raised by raise_for_status()
        raise
    except Exception as e:
        raise ExternalAPIError(f"Failed to get bearer token: {e!s}")  # noqa: B904 # Baseline


@cached(ttl=3300)  # 55 minutes - shorter than 1 hour token expiration
async def get_dph_catalog_id_for_user(bearer_token) -> str:  # noqa: ANN001 # Baseline

    LOGGER.info("Getting DPH catalog id")

    headers = get_header()
    headers.update({"Authorization": bearer_token})

    client = get_http_client()

    try:
        response = await client.get(
            f"{settings.di_service_url}/v2/catalogs/ibm-default-hub", headers=headers
        )
        return response.get("metadata", {}).get("guid", "")

    except ExternalAPIError:
        # This will catch HTTP errors (4xx, 5xx) that were raised by raise_for_status()
        raise
    except Exception as e:
        raise ExternalAPIError(f"Failed to get bearer token: {e!s}")  # noqa: B904 # Baseline


async def _fetch_user_id_from_management_api(iam_id: str) -> str:
    """
    Call the User Management API to retrieve the user_id field for the given IAM ID.

    Returns the user_id string from the API response, or the original iam_id as fallback.
    Only called for SaaS environments when the iam_id does not belong to the calling user.

    Args:
        iam_id: The IAM ID (user ID) to look up

    Returns:
        str: The user_id from the API response, or the original iam_id on failure.
    """
    account_id = await get_bss_account_id()

    if not account_id:
        LOGGER.warning(
            f"Unable to get BSS account ID, falling back to iam_id: {iam_id}"
        )
        return iam_id

    # Build user management API URL
    user_management_url = settings.user_management_url
    api_url = f"{user_management_url}/v2/accounts/{account_id}/users/{iam_id}"

    LOGGER.debug(f"Fetching user info for IAM ID {iam_id} from {api_url}")

    # Get access token for authentication
    access_token = await get_access_token()
    if not access_token:
        LOGGER.warning(f"Unable to get access token, falling back to iam_id: {iam_id}")
        return iam_id

    client = get_http_client()
    headers = {
        "Authorization": access_token,
        "Content-Type": JSON_CONTENT_TYPE,
        "accept": JSON_CONTENT_TYPE,
    }

    try:
        response = await client.get(api_url, headers=headers)
        user_id = response.get("user_id", "")
        if user_id:
            LOGGER.debug(f"Retrieved user_id {user_id} for IAM ID {iam_id}")
            return user_id
        LOGGER.warning(
            f"User management API response missing user_id field for {iam_id}"
        )
        return iam_id
    except Exception as api_error:
        LOGGER.warning(f"Failed to fetch user info for IAM ID {iam_id}: {api_error!s}")
        return iam_id


@cached(ttl=3600)  # Cache for 1 hour to avoid repeated API calls
async def get_user_email_from_iam_id(bearer_token: str, iam_id: str) -> str:
    """
    Retrieve user email address from IAM ID using User Management API.

    This function first checks if the IAM ID matches the calling user. If so, it retrieves
    the email from the JWT token directly to avoid unnecessary API calls. Otherwise, it calls
    the IBM Cloud User Management API to get the email address. It is only applicable for SaaS environments.

    Args:
        iam_id: The IAM ID (user ID) to look up

    Returns:
        str: The user email address if found, otherwise the original iam_id
    """
    # Only applicable for SaaS environment
    if settings.di_env_mode.upper() != ENV_MODE_SAAS:
        return iam_id

    # Skip if iam_id is empty or None
    if not iam_id:
        return iam_id

    try:
        # Check if the IAM ID is the calling user
        # If so, get email from token to avoid API call
        calling_user_id = await get_user_identifier()
        if iam_id == calling_user_id:
            email = await get_user_email_from_token()
            if email:
                LOGGER.debug(
                    f"Using email from token for calling user {iam_id}: {email}"
                )
                return email
            LOGGER.warning(
                f"Email not found in token for calling user {iam_id}, falling back to IAM ID"
            )
            return iam_id

        return await _fetch_user_id_from_management_api(iam_id)

    except Exception as e:
        LOGGER.warning(f"Error in get_user_email_from_iam_id for {iam_id}: {e!s}")
        return iam_id


@cached(ttl=3600)  # Cache for 1 hour to avoid repeated API calls
async def get_sub_from_iam_id(bearer_token: str, iam_id: str) -> str:
    """
    Retrieve the sub (login identifier) for an IAM ID.

    This function first checks if the IAM ID matches the calling user. If so, it retrieves
    the sub claim from the JWT token directly to avoid unnecessary API calls. Otherwise, it
    calls the IBM Cloud User Management API (user_id field). Only applicable for SaaS environments.

    Args:
        iam_id: The IAM ID (user ID) to look up

    Returns:
        str: The sub/login identifier if found, otherwise the original iam_id
    """
    # Only applicable for SaaS environment
    if settings.di_env_mode.upper() != ENV_MODE_SAAS:
        return iam_id

    # Skip if iam_id is empty or None
    if not iam_id:
        return iam_id

    try:
        # Check if the IAM ID is the calling user
        # If so, get sub from token to avoid API call
        calling_user_id = await get_user_identifier()
        if iam_id == calling_user_id:
            sub = await get_sub_from_token()
            if sub:
                LOGGER.debug(f"Using sub from token for calling user {iam_id}: {sub}")
                return sub
            LOGGER.warning(
                f"Sub not found in token for calling user {iam_id}, falling back to IAM ID"
            )
            return iam_id

        return await _fetch_user_id_from_management_api(iam_id)

    except Exception as e:
        LOGGER.warning(f"Error in get_sub_from_iam_id for {iam_id}: {e!s}")
        return iam_id
