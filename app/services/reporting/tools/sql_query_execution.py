# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

import sqlglot  # noqa: I001 # Baseline
from sqlglot import errors
from sqlglot.expressions import Delete, Insert, Select, Update, With
from typing import Annotated
from pydantic import Field

from app.core.auth import get_bss_account_id
from app.core.registry import service_registry
from app.services.constants import REPORTING_BASE_ENDPOINT
from app.services.reporting.models.sql_query_execution import (
    SqlQueryExecutionRequest,
    SqlQueryExecutionResponse,
    SqlResult,
)
from app.shared.exceptions.base import ServiceError, ValidationError
from app.shared.logging.generate_context import auto_context
from app.shared.logging.utils import LOGGER
from app.shared.utils.tool_helper_service import tool_helper_service


def _validate_sql_query(sql_query: str) -> str:
    """
    Validate the SQL query input.

    Args:
        sql_query (str): The input SQL query.

    The validation enforces the following rules:
        - The SQL query must not be empty.
        - The query must not exceed 100,000 characters.
        - The query must not contain semicolons (to prevent multiple statements).
        - The query must start with "SELECT" or "WITH" (case-insensitive).
        - No data-modifying operations (INSERT/UPDATE/DELETE) are allowed anywhere
          in the statement, including inside CTE (WITH ... AS (...)) bodies.

    Returns:
        str: The trimmed SQL query if valid.

    Raises:
        ValidationError: If the query is invalid.
    """
    if not sql_query:
        raise ValidationError(
            "INVALID_QUERY: Query cannot be empty",
            remediation_steps="Provide a non-empty SQL SELECT query to execute.",
        )

    trimmed = sql_query.strip()

    # Length safeguard
    if len(trimmed) > 100_000:  # noqa: PLR2004 # Baseline
        LOGGER.info("INVALID_QUERY: SQL too long")
        raise ValidationError(
            "INVALID_QUERY: SQL too long",
            remediation_steps="Reduce the SQL query to under 100,000 characters.",
        )

    try:
        # Parse the query using SQLGlot
        parsed = sqlglot.parse(trimmed)
    except errors.ParseError as e:
        LOGGER.info(f"INVALID_QUERY: Failed to parse SQL: {e}")
        raise ValidationError(  # noqa: B904 # Baseline
            "INVALID_QUERY: SQL syntax error",
            remediation_steps=(
                "Check the SQL syntax and ensure it is a valid SELECT statement. "
                "Use generate_reporting_sql_query to generate a correctly formatted query."
            ),
        )

    # Check for multiple statements
    if len(parsed) != 1:
        LOGGER.info("INVALID_QUERY: Multiple SQL statements not allowed.")
        raise ValidationError(
            "INVALID_QUERY: Multiple SQL statements not allowed.",
            remediation_steps="Submit only a single SQL SELECT statement. Remove any semicolons separating multiple statements.",
        )

    # Check the type of the statement
    root_expr = parsed[0]

    if not isinstance(root_expr, (Select, With)):
        LOGGER.info("INVALID_QUERY: Only SELECT or WITH queries are supported.")
        raise ValidationError(
            "INVALID_QUERY: Only SELECT or WITH queries are supported.",
            remediation_steps=(
                "Use generate_reporting_sql_query to generate a valid SELECT query, "
                "then pass the result to this tool."
            ),
        )

    # Recursively inspect the full AST to block data-modifying CTEs.
    # A WITH ... AS (DELETE/UPDATE/INSERT ... RETURNING ...) SELECT ... construct
    # has a Select root node and passes the isinstance check above, but contains
    # DML nodes deeper in the tree. We must reject those here.
    for dml_node in root_expr.find_all(Insert, Update, Delete):
        LOGGER.info(
            f"INVALID_QUERY: Data-modifying operation detected inside query: {type(dml_node).__name__}"
        )
        raise ValidationError(
            "INVALID_QUERY: Data-modifying operations (INSERT, UPDATE, DELETE) are not allowed, "
            "including inside CTE definitions.",
            remediation_steps=(
                "Remove all INSERT, UPDATE, and DELETE operations from the query, "
                "including those inside CTE (WITH ... AS (...)) definitions. "
                "Only read-only SELECT statements are permitted."
            ),
        )

    return trimmed


# Placeholder constants for quote replacement
SINGLE_QUOTE_REPLACEMENT = "<!--__SPLACEHOLDER__-->"
DOUBLE_QUOTE_REPLACEMENT = "<!--__DPLACEHOLDER__-->"


def _unescape_sql_quotes(sql_query: str) -> str:
    """
    Restore quotes in SQL strings by replacing the placeholder back.

    Args:
        sql_query (str): The SQL query with placeholder strings.

    Returns:
        str: The SQL query with restored quotes.
    """
    return sql_query.replace(SINGLE_QUOTE_REPLACEMENT, "'").replace(
        DOUBLE_QUOTE_REPLACEMENT, '"'
    )


async def _sql_query_execution(
    request: SqlQueryExecutionRequest,
) -> SqlQueryExecutionResponse:
    """
    Execute a SQL SELECT query against a tenant-specific database.

    This tool executes a user-provided SQL SELECT query against a tenant-specific database.
    It is designed to work with queries generated by a Text-to-SQL LLM and enforces read-only
    access (only SELECT statements) with basic query validation for safety.

    Args:
        request (SqlQueryExecutionRequest): The request containing the SQL query to execute.

    Returns:
        SqlQueryExecutionResponse: The result of the SQL execution, containing either:
            - On success: success=True, sql_result with rows and executed query
            - On failure: success=False, error with error details

    Raises:
        ValidationError: If the SQL query validation fails.
        ExternalAPIError: If the API call to execute the query fails.
    """
    # Unescape quotes in the SQL query
    sanitized_sql_query = _unescape_sql_quotes(request.sql_query)

    LOGGER.info(f"Validating SQL query: {sanitized_sql_query}")

    # Validate the SQL query
    sanitized_sql_query = _validate_sql_query(sanitized_sql_query)

    LOGGER.info(f"Executing SQL query: {sanitized_sql_query}")

    # Prepare the payload
    payload = {"sql": sanitized_sql_query}

    # Get tenant ID
    tenant_id = await get_bss_account_id()
    execute_sql_url = f"{tool_helper_service.base_url}{REPORTING_BASE_ENDPOINT}/{tenant_id}/ikcquery/executesql"

    # Execute the SQL query — let auth/API errors propagate as-is (same as all other tools)
    response = await tool_helper_service.execute_post_request(
        url=execute_sql_url, json=payload
    )

    # Validate response structure
    if (
        not response
        or "sql_result" not in response
        or "rows" not in response.get("sql_result", {})
    ):
        LOGGER.error(
            f"Invalid response format: missing 'sql_result' or 'rows'. Response: {response}"
        )
        raise ServiceError(
            "Invalid response format from reporting API: missing 'sql_result' or 'rows'.",
            service="reporting",
            tool="sql_query_execution",
            remediation_steps=(
                "Verify the SQL query is correct and the reporting service is available. "
                "Check that the tenant reporting database is active using the handshake endpoint."
            ),
        )

    LOGGER.info("Successfully executed SQL query")

    # Return successful response
    return SqlQueryExecutionResponse(
        success=True,
        sql_result=SqlResult(
            rows=response.get("sql_result", {}).get("rows", []),
            sql_query=request.sql_query,
        ),
    )


@service_registry.tool(
    name="run_reporting_select_query",
    annotations={"readOnlyHint": True, "title": "Execute Reporting Select Query"},
    tags={"metadata_management_and_governance"},
    description="""Use this tool when you need to execute a user-provided SQL SELECT query against a tenant-specific reporting database. This tool enforces read-only access (only SELECT statements) and includes basic query validation for safety.
  Query API Reference: https://api.dataplatform.cloud.ibm.com/v3/reporting/apidoc/explorer/
  Return: The execution result with query rows on success, or an error message with remediation steps on failure.""",
)
@auto_context
async def sql_query_execution(
    sql_query: Annotated[
        str,
        Field(
            description="The SQL SELECT query to execute. Must be a syntactically valid and read-only query."
        ),
    ],
) -> SqlQueryExecutionResponse:
    """
    Wrapper that expands SqlQueryExecutionRequest object into individual parameters.

    Args:
        sql_query: The SQL SELECT query to execute. Must be a syntactically valid and read-only query.

    Returns:
        SqlQueryExecutionResponse: The result of the SQL execution.
    """
    req = SqlQueryExecutionRequest(sql_query=sql_query)

    # Call the original sql_query_execution function
    return await _sql_query_execution(req)
