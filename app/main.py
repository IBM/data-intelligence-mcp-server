#!/usr/bin/env python3

# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

# This file has been modified with the assistance of IBM Bob AI tool

"""WXDI MCP Server"""

import argparse  # noqa: I001 # Baseline
import importlib
import pkgutil
import sys
from pathlib import Path
from typing import Any

from fastmcp import FastMCP
from fastmcp.experimental.transforms.code_mode import (
    GetSchemas,
    GetToolCatalog,
    Search,
)
from fastmcp.server.auth import JWTVerifier, OAuthProxy
from fastmcp.tools.base import Tool
from key_value.aio.stores.redis import RedisStore

from app.core.auth import get_cloud_iam_url_from_service_url
import app.services
from app.core.plan_code_mode import PlanCodeMode
from app.core.workflow_specs import WorkflowSpecs
from app.core.registry import prompt_registry, service_registry
from app.core.settings import settings
from app.core.middleware import (
    ValidationErrorHandlingMiddleware,
    SessionInitMiddleware,
    KNOWN_TOOL_GROUPS,
    DEFAULT_ENABLED_TOOL_GROUPS,
)

# Ensure the project root is in the Python path for module resolution
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


def _import_modules_from_path(module_path: Path, package_prefix: str, module_type: str):  # noqa: ANN202 # Baseline
    """Helper function to import all modules from a given path.

    Args:
        module_path: Path to the directory containing modules
        package_prefix: Package prefix for module names (e.g., "app.services.search.tools")
        module_type: Type of module for error messages (e.g., "tool", "prompt")
    """
    if not module_path.is_dir():
        return

    # First, import the package itself to trigger the __init__.py
    importlib.import_module(package_prefix)

    # Then, iterate over any other modules that might not be in __init__.py
    for _, module_name, _ in pkgutil.iter_modules(
        [str(module_path)], f"{package_prefix}."
    ):
        try:
            importlib.import_module(module_name)
        except ImportError as e:
            print(
                f"Warning: Could not import {module_type} module '{module_name}': {e}",
                file=sys.stderr,
            )


def _load_tools_and_prompts(service_path: Path, service_name: str):  # noqa: ANN202 # Baseline
    """Load tools and prompts from a service directory.

    Args:
        service_path: Path to the service directory
        service_name: Fully qualified service name (e.g., "app.services.search")
    """
    # Discover and import tools
    tools_path = service_path / "tools"
    _import_modules_from_path(tools_path, f"{service_name}.tools", "tool")

    # Discover and import prompts
    prompts_path = service_path / "prompts"
    _import_modules_from_path(prompts_path, f"{service_name}.prompts", "prompt")


def discover_and_import_services(package):  # noqa: ANN001, ANN201 # Baseline
    """Dynamically imports all tool and prompt modules to trigger registration decorators."""
    for _, service_name, _ in pkgutil.iter_modules(
        package.__path__, package.__name__ + "."
    ):
        service_module = importlib.import_module(service_name)
        service_path = Path(service_module.__file__).parent

        # Special handling for 'internal' directory - recursively discover nested services
        if service_name.endswith(".internal"):
            for _, nested_service_name, _ in pkgutil.iter_modules(
                [str(service_path)], f"{service_name}."
            ):
                nested_service_module = importlib.import_module(nested_service_name)
                nested_service_path = Path(nested_service_module.__file__).parent
                _load_tools_and_prompts(nested_service_path, nested_service_name)
        else:
            # Regular service discovery
            _load_tools_and_prompts(service_path, service_name)


def _get_schema_fallback_tool(get_catalog: GetToolCatalog) -> Tool:
    """Build the get_schema tool, documented as a fallback to search."""
    tool = GetSchemas(name="get_schema", default_detail="detailed")(get_catalog)
    tool.description = (
        "Fallback only. Returns parameter schemas for named tools. "
        "Use `search` first: its results already include parameter schemas. "
        "Call this only when `search` did not return the schema you need."
    )
    return tool


def create_server() -> FastMCP:
    """Creates and configures the MCP server."""
    print("Discovering services...", file=sys.stderr)
    discover_and_import_services(app.services)

    # Import system-level prompts (not in service subdirectories)
    system_prompts_loaded = False
    try:
        importlib.import_module("app.services.system_prompts")
        system_prompts_loaded = True
    except ImportError as e:
        print(f"Warning: Could not import system prompts: {e}", file=sys.stderr)

    auth = None
    if (
        settings.oauth_base_url
        and settings.oauth_upstream_client_id
        and settings.oauth_upstream_client_secret
    ):
        from redis.asyncio.retry import Retry  # noqa: I001 # Baseline
        from redis.backoff import ExponentialBackoff
        import redis.asyncio as redis

        redis_client = redis.from_url(
            settings.redis_url,
            decode_responses=True,
            health_check_interval=30,
            socket_keepalive=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry=Retry(ExponentialBackoff(), retries=3),
            retry_on_error=[ConnectionResetError, ConnectionError],
            ssl_ca_certs=settings.redis_crt,
            ssl_cert_reqs="required",
        )

        redis_store = RedisStore(client=redis_client)

        iam_url = get_cloud_iam_url_from_service_url(str(settings.di_service_url))
        token_verifier = JWTVerifier(
            jwks_uri=iam_url + "/identity/keys",
            issuer=iam_url + "/identity",
        )
        auth = OAuthProxy(
            upstream_authorization_endpoint=iam_url + "/identity/authorize",
            upstream_token_endpoint=iam_url + "/identity/token",
            upstream_client_id=settings.oauth_upstream_client_id,
            upstream_client_secret=settings.oauth_upstream_client_secret,
            base_url=settings.oauth_base_url,
            resource_base_url=settings.oauth_base_url.removesuffix(
                "semantic_agents/public/v1"
            ),
            token_verifier=token_verifier,
            valid_scopes=["openid"],
            extra_token_params={
                "response_type": "cloud_iam",
            },
            client_storage=redis_store,
        )

    mcp = FastMCP("WXDI MCP Server", version="1.0.0", auth=auth)

    # Disable optional tool groups globally at startup.
    # Groups in DEFAULT_ENABLED_TOOL_GROUPS are left enabled so clients that
    # supply no x-tool-groups header / TOOL_GROUPS env var get them.
    # SessionInitMiddleware re-enables non-default groups per session based on
    # the x-tool-groups request header (or TOOL_GROUPS env var for stdio).
    for feature in KNOWN_TOOL_GROUPS - DEFAULT_ENABLED_TOOL_GROUPS:
        mcp.disable(tags={feature})

    # Add middleware for enhanced error messages
    mcp.add_middleware(ValidationErrorHandlingMiddleware())
    mcp.add_middleware(SessionInitMiddleware())

    # Register tools first to get the actual count
    service_registry.register_all(mcp)
    actual_registered_count = service_registry.get_registered_count()

    print(f"Registering {actual_registered_count} discovered tools...", file=sys.stderr)
    print("✅ Tool registration complete.", file=sys.stderr)

    # Code Mode: workflow specs are the primary source of truth. The model reads
    # the matching spec (steps, conditions, tool schemas) via get_workflow_spec and
    # runs the whole workflow in one execute call. search/get_schema remain only
    # as a fallback for requests that no spec covers.
    if settings.code_mode:
        mcp.add_transform(
            PlanCodeMode(
                discovery_tools=[
                    WorkflowSpecs(),
                    Search(default_detail="detailed", default_limit=10),
                    _get_schema_fallback_tool,
                ],
                execute_description=(
                    "Requires a `plan` argument: the plan shown to the user (the "
                    "tools you will call in order, their key arguments, and which "
                    "steps change state or only run conditionally). Write the plan "
                    "first, then the `code` that carries it out. "
                    "Run Python that calls tools with `await call_tool(name, params)`. "
                    "If `get_workflow_spec` returned a spec, execute only the spec's "
                    "modules that the request needs (all of them for a full "
                    "workflow) in this one call, following their step order and "
                    "conditions and passing each step's output to the next, using the "
                    "parameter names from the spec's schemas. A failed `call_tool` "
                    "raises; wrap steps the spec marks as expected-error in "
                    "try/except. `return` a dict with the result of every step. "
                    "Only `call_tool` is in scope."
                ),
            )
        )

    # Register prompts
    prompt_registry.register_all(mcp)
    actual_prompt_count = prompt_registry.get_registered_count()

    if actual_prompt_count > 0:
        if system_prompts_loaded:
            print("✅ System prompts loaded.", file=sys.stderr)
        print(
            f"Registering {actual_prompt_count} discovered prompts...", file=sys.stderr
        )
        print("✅ Prompt registration complete.", file=sys.stderr)

    return mcp


def _run_http_server(mcp: FastMCP, args) -> None:  # noqa: ANN001 # Baseline
    """Configure and start the MCP server in HTTP/HTTPS mode."""
    protocol = "http"
    port = settings.server_port

    kwargs = {
        "transport": "streamable-http",
        "host": settings.server_host,
        "port": settings.server_port,
    }

    uvicorn_config: dict[str, Any] = {
        "limit_concurrency": settings.server_limit_concurrency,
        "timeout_keep_alive": settings.server_timeout_keep_alive,
        "backlog": settings.server_backlog,
    }
    kwargs["uvicorn_config"] = uvicorn_config

    print(
        f"   Server concurrency settings: "
        f"limit_concurrency={settings.server_limit_concurrency}, "
        f"timeout_keep_alive={settings.server_timeout_keep_alive}s, "
        f"backlog={settings.server_backlog}",
        file=sys.stderr,
    )

    ssl_cert = settings.ssl_cert_path
    ssl_key = settings.ssl_key_path

    if not settings.use_https:
        highlight = "\033[1;33m"
        reset = "\033[0m"
        print(
            f"⚠️ WARNING: Starting server in HTTP mode because {highlight}SERVER_HTTPS=False{reset}.",
            file=sys.stderr,
        )

    if settings.use_https:
        if ssl_cert and ssl_key:
            ciphers = [
                "ECDHE-ECDSA-AES256-GCM-SHA384",
                "ECDHE-RSA-AES256-GCM-SHA384",
                "ECDHE-ECDSA-AES128-GCM-SHA256",
                "ECDHE-RSA-AES128-GCM-SHA256",
                "DHE-RSA-AES128-GCM-SHA256",
                "DHE-RSA-AES256-GCM-SHA384",
            ]
            if args.port is None:
                kwargs["port"] = 443
                port = 443
            protocol = "https"
            uvicorn_config["ssl_keyfile"] = ssl_key
            uvicorn_config["ssl_certfile"] = ssl_cert
            uvicorn_config["ssl_ciphers"] = ":".join(ciphers)
            kwargs["uvicorn_config"] = uvicorn_config
        else:
            error_msg = (
                "Server cert and key not found. MCP server is by default started in HTTPS mode. "
                "Either set SSL_CERT_PATH and SSL_KEY_PATH environment variables or provide "
                "the cert/keys via --ssl-cert and --ssl-key options OR set SERVER_HTTPS=False "
                "to start the server without HTTPS (i.e., HTTP). For details on cert/key generation for HTTPS, "
                "pls. refer to https://github.com/IBM/data-intelligence-mcp-server/blob/main/readme_guides/SERVER_HTTPS.md"
            )
            print(f"❌ Error: {error_msg}", file=sys.stderr)
            sys.exit(1)

    print(f"   Address: {protocol}://{settings.server_host}:{port}", file=sys.stderr)
    mcp.run(**kwargs)


def apply_cli_settings_overrides(args):  # noqa: ANN001, ANN201 # Baseline
    """Apply command line argument overrides to settings and print notifications.

    Args:
        args: Parsed command line arguments
    """
    if args.transport != settings.server_transport:
        settings.server_transport = args.transport
        print(f"ℹ Transport overridden via CLI: {args.transport}", file=sys.stderr)  # noqa: RUF001 # Baseline

    if args.di_url != settings.di_service_url:
        settings.di_service_url = args.di_url
        print(
            f"Data Intelligence service URL overridden via CLI: {args.di_url}",
            file=sys.stderr,
        )

    if args.wxo:
        settings.wxo = True
        print("✅ Watsonx orchestrator compatibility mode enabled", file=sys.stderr)
    else:
        settings.wxo = False

    if args.host != settings.server_host:
        settings.server_host = args.host

    if args.port is not None:
        settings.server_port = args.port

    if args.ssl_cert is not None:
        settings.ssl_cert_path = args.ssl_cert

    if args.ssl_key is not None:
        settings.ssl_key_path = args.ssl_key


def main():  # noqa: ANN201 # Baseline
    """Main server entry point."""
    parser = argparse.ArgumentParser(description="IKC MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default=settings.server_transport,
        help="Transport protocol",
    )
    parser.add_argument(
        "--host", default=settings.server_host, help="Server host address"
    )
    parser.add_argument("--port", type=int, default=None, help="Server port number")
    parser.add_argument("--ssl-cert", help="Path to SSL certificate file")
    parser.add_argument("--ssl-key", help="Path to SSL private key file")
    parser.add_argument(
        "--di-url",
        default=settings.di_service_url,
        help="Data Intelligence service URL",
    )
    parser.add_argument(
        "--wxo",
        action="store_true",
        help="Enable watsonx orchestrator compatibility mode",
    )
    args = parser.parse_args()

    apply_cli_settings_overrides(args)

    print(" Starting IKC MCP Server...", file=sys.stderr)
    print(f"   Transport: {args.transport}", file=sys.stderr)

    try:
        mcp = create_server()
        # Get the actual registered count after registration
        actual_registered_count = service_registry.get_registered_count()
        print(
            f"✅ Server initialized with {actual_registered_count} registered tools.",
            file=sys.stderr,
        )

        if args.transport == "http":
            _run_http_server(mcp, args)
        else:
            mcp.run()  # Default stdio transport

    except Exception as e:
        print(f"❌ Failed to start server: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
