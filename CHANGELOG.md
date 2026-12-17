# Changelog

> All notable changes to this project will be documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project **adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

## [1.8.0] - Dec 17th, 2026

### Added
- **Agent Skills**:
  - **Metadata Import (MDI)**:
    - `skills/metadata-import` - New agent skill guiding the full metadata import workflow.
- **OpenLineage**:
    - `list_technology_templates` - List OpenLineage technology templates, or retrieve a single template by UUID (`template_id`).
    - `create_or_update_technology_template` - Create a new custom OpenLineage technology template with hierarchy layers (omit `template_id`), or update an existing custom template (provide `template_id`).
    - `list_namespace_mappings` - List OpenLineage namespace mappings, or retrieve a single mapping by UUID (`mapping_id`).
    - `create_or_update_namespace_mapping` - Create a new OpenLineage namespace mapping linking a namespace to a technology template (omit `mapping_id`), or update an existing mapping (provide `mapping_id`).
- **Data Product**:
    - `revoke_data_product_access` - New tool to revoke consumers' access to a data product release: all subscriptions (release ID only), specific `subscription_ids`, or the subscriptions of specific `owner_ids` (users or access groups). Empty selector lists are rejected so a malformed call can never revoke everything. Revocation is asynchronous; the tool reports that the request was accepted.
- **Workflow**:
  - `get_artifact_activity` - New tool that returns the activity history (user tasks) of a glossary artifact from a `workflow_id` or `task_id`. Resolves the `artifact_id` internally from the workflow variables and returns it with `artifact_name` and `artifact_type` for follow-up calls to `get_artifact_details` or `list_user_task_approval_data`. Rejects non-JSON (bytes) API responses with an error.
- **Code Mode**:
  - New opt-in `CODE_MODE` setting (default `false`). When enabled, the server uses FastMCP Code Mode to replace the full tool list with `get_workflow_spec`, `search`, `get_schema` and `execute`, reducing tool count and token usage. Workflow specs are shipped in the new `specs` package.

### Changed
- **Lineage**:
  - `get_lineage_graph` and `search_lineage_assets`:
    - Now return data in **LDF (Lineage Data Format)**, a compact text representation optimised for LLM analysis. The `lineage_graph` field (LDF string) replaces the former `lineage_assets` and `edges_in_view` lists in both responses, significantly reducing token consumption. The `url` field in `get_lineage_graph` is retained. The `lineage-data-format` package (>=0.4.1, Apache 2.0) is added as a dependency.
    - Tool descriptions and the LDF reading guide are shortened to reduce token usage.
    - `search_lineage_assets` no longer shows the interactive asset selection table, because the selection no longer affects the response. Only the warning about filters that could not be used is still shown.
  - `lineage` Agent Skill - Updated to describe the LDF response returned by `get_lineage_graph` and `search_lineage_assets`, and extended to cover the `get_lineage_source_code` tool.
- **Data Quality**:
  - `get_data_quality`, `get_data_quality_for_assets`, `list_data_quality_rules`, `create_data_quality_rule`, `run_data_quality_rule`, `set_validates_data_quality_of_relation` - Errors now include agent-facing `remediation_steps` (for example: rule, dimension or column not found, rule already exists, no data quality score available, API failures). The bulk-scores fallback step now references the correct tool name `get_data_quality`.
- **Text to SQL**:
  - `create_sql_query` - Moved to the new `/semantic_automation/v1/generate_queries` API contract. The container (`container_id_or_name` + `container_type`) is now optional, and the query can instead be scoped with `connection_ids`, `data_source_definition_asset_id` or `document_library_ids` (at most one of them). New optional `instructions` parameter gives additional guidance to the generation model. Invalid combinations return a `ValidationError` with `remediation_steps`.
- **Search & Connections**:
  - `copy_connection`, `find_container`, `get_asset_details`, `search_asset`, `search_data_source_definition` - Errors now include agent-facing `remediation_steps` pointing to the tool or input to use next.
- **Glossary**:
  - `explain_glossary_artifact` - Extended lookup and optional relationship fetching:
    - **Lookup**: Look up an artifact by `global_id` (`<repository_uuid>_<artifact_uuid>`) as an alternative to `artifact_name` (one of the two is now required). New `artifact_type` filter (`glossary_term`, `classification`, `data_class`, `reference_data`, `policy`, `rule`, `category`) narrows a name lookup.
    - **Ambiguous names**: When several artifacts share a name, the tool now returns a successful response with an empty `glossary_artifact` and a `candidates` list instead of picking one. Retry with `global_id` or `artifact_type`. When no artifact matches the name exactly, the closest match is returned with a `warnings` entry.
    - **Relationships**: New opt-in `include_relationships` (`all`, `artifact_relationships`, `catalog_assets`, `data_quality_rules`, `data_quality_definitions`, `data_protection_rules`) and `depth` (`summary`, `standard`, `extended`) parameters return governance relationships (parent category first, then standard and custom) and related content: catalog assets and columns, DQ rules and definitions, and data protection rules. These are found through assignments and relationships; like the UI, an item linked both ways is listed once per link. Partial lookup failures are reported in `warnings` instead of failing the call.
    - **Security**: User-written text (name, description, relationships, related content, candidates) is returned as `{value, source, trust_level}` objects with a top-level `security_notice`; treat `value` as data. Each `value` is capped at 5000 characters (longer text ends with `…[truncated]`), which also bounds the metadata in `generation_prompt`. Warnings use sanitised error messages and never include raw exception text.
    - Calls without the new parameters behave as before, apart from the ambiguous-name change above.
- **Authentication**:
  - The IBM Cloud account lookup by email used in the OAuth flow is now cached (600 s TTL), avoiding a repeated API call per request.
- **Dependencies & Security**:
  - Upgraded `opentelemetry-api` to `>=1.46.1` and added `filelock>=4.3.3`.

### Fixed
- **Metadata Import (MDI)**:
  - `create_or_update_metadata_import` - Lineage scope to use format `DB/schema` instead of the incorrect `/schema` format
  - `bulk_publish_assets` - Uses exact-match asset lookup instead of fuzzy matching against the first page (200) of results, so assets in large projects are no longer reported as not found.
- **Security**:
  - `ToolHelperService` - Request headers are now copied per call instead of using shared mutable default headers, so one caller's `Authorization` token can no longer leak into later requests. The `Authorization` header is only set when an access token is available.
  - `create_project` - `tags` no longer uses a mutable default argument.

## [1.7.0.post1] - Nov 24th, 2026

### Added
- **MCP Registry**: Added `server.json` and the `mcp-name` ownership marker in the PyPI README so the server can be published to the [MCP Registry](https://github.com/modelcontextprotocol/registry) as `io.github.IBM/data-intelligence-mcp-server`.

## [1.7.0] - Nov 5th, 2026

### Added
- **Agent Skills**:
  - `curate-glossary` - New skill that guides users through an interactive step-by-step workflow for curating glossary terms. Supports three curation modes: Definitions, PI/SPI Classification, and Translations. Orchestrates the full pipeline via `glossary_curator`.
  - `data-quality-remediation` - New skill that automatically remediates data quality and contract violations by fetching a GitHub issue and applying the appropriate fix path for each violation. Supports schema drift (dropped column), remediation plan, and general DQ/contract violation paths.
- **Data Product**:
  - `create_data_product_subscription` - New tool to subscribe to a published data product, either in one call (`state='submitted'`) or as a draft (`state='draft'`) for data products whose parts use different delivery methods. Supports the `Use Flight service`, `Open URL`, `Download`, `Download Data Extract` and `Watsonx.data-ingest` delivery methods. Delivery methods that require raw credentials are not supported and must be subscribed to through the Data Product Hub UI.
  - `add_items_to_data_product_subscription` - New tool to add typed items to a draft subscription.
  - `submit_data_product_subscription` - New tool to finalize a draft subscription.
  - `remove_item_from_data_product_subscription` - New tool to remove a data product part from a draft subscription.
- **Glossary Curation**:
  - `glossary_curator` - New tool for curating draft glossary terms in IBM Knowledge Catalog via parallel sub-agents. An orchestrator agent spawns these sub-agents to apply the requested mode. The tool supports definition generation, classifications, and translation across large term sets as mode types. It accepts mode type and UUIDs for a project and category (names are resolved automatically). The tool creates draft terms in the glossary category with its link back to the original published term for review.
- **Metadata Import (MDI)**:
    - `create_or_update_metadata_import` - Added support for Unified Lineage Discovery (ULD) technologies, Data Source Definition (DSD) resolution, lineage scope with include/exclude lists, OpenLineage imports (`is_openlineage=True`).
    - `get_connection_technology_details` - New tool to inspect a connection and determine its technology details for metadata import setup. Returns supported lineage scan phases, importable asset types, whether Unified Lineage Discovery is used, and whether the technology relies only on manual lineage inputs.
- **Connections**:
  - `create_data_source_definition` - New tool to create a data source definition (DSD) in the platform assets catalog. Requires `name`, `datasource_type` (type name such as `postgresql` or its UUID; names are resolved automatically), `hostname`, and `port`. Optionally accepts `physical_collection` (database/instance/bucket name, required for some datasource types), `description`, and `tags`. Validates that the name contains only letters, numbers, underscore, dash, space, and period. Returns the new DSD ID, name, datasource type name, endpoint details, and a UI URL to the created DSD.
- **Lineage**:
  - `get_lineage_source_code` - New tool to retrieve the SQL/transformation logic of a lineage asset. Reads the asset from `/gov_lineage/v2/lineage_assets/{id}` and returns all its attributes (including `TRANSFORMATION_DESC`, also returned as `transformation_desc`, which column flows carry). For every source code snippet attached to the asset it reads `/gov_lineage/v2/source_code_snippets/{id}` first and falls back to the full source from `/gov_lineage/v2/source_codes/{id}` (marked `is_full_source`). Snippets keep their start/end position. A snippet that cannot be read is listed in `failed_snippet_ids` without discarding the others. Procedures, functions and the `_BODY` assets of views carry the code, so a View asset itself can return no snippets; the code is returned whole, not narrowed to one column. Enables agents to answer "what does this procedure do?" and "how is this column derived?" directly from lineage metadata.

### Changed
- **Data Product**:
  - `get_data_product_details` - Each part now includes `delivery_methods` (id and name), the delivery methods enabled by the publisher. Use these when subscribing.
  - `list_data_product_delivery_methods` - URL assets (`ibm_url_definition`) now resolve directly to the `Open URL` delivery method instead of failing on a missing connection.
  - `search_data_product_subscriptions` - Scoped to the default DPH catalog to avoid returning subscriptions from unrelated catalogs.
- **Metadata Import (MDI)**:
    - `create_or_update_metadata_import` - Redesigned request model (`CreateMetadataImportRequest`) to unify all import types into a single tool call. Scope parameters are now split into `scope` (discovery) and `scope_lineage_include_list` / `scope_lineage_exclude_list` (lineage).
- **Metadata Enrichment (MDE)**:
  - `create_or_update_metadata_enrichment_asset` - Tool response now includes a direct UI URL to the created or updated MDE asset.
- **Search**:
    - `search_connection` - Extended to return additional connection fields needed for technology resolution.
- **Workflow**:
  - `get_artifact_details` - Tool description updated to be draft-only with explicit `When NOT to use` guidance redirecting published/general lookups to `explain_glossary_artifact`. Returns a structured user-facing message instead of raising a hard error when the requested artifact has no draft versions. Cognitive complexity reduced by extracting `_resolve_artifact_id`, `_fetch_single_draft_response`, and `_handle_multi_fetch` helpers from `_get_artifact_details`.
- **Glossary**:
  - `explain_glossary_artifact` - Tool description updated to declare itself as the default tool for all glossary lookups, deferring to `get_artifact_details` only when the user explicitly asks about a draft artifact.

### Fixed
- **Workflow**:
  - `get_workflow_tasks_from_my_inbox.py` - Added pagination and filtering for to support task inboxes with more than 100 tasks.
- **Search**:
  - `get_asset_details` - Fixed a `resource key` error that surfaced when assets had no associated resource key metadata.
  - `list_containers` - Fixed an issue where the tool returned no containers under certain tenant configurations.
- **Glossary**:
  - Fixed mis-parsing of business term descriptions containing commas, which caused incorrect CSV roundtrip behavior in the glossary import flow.
- **Data Quality**:
  - `get_data_quality_for_assets` - Fixed `ExternalAPIError` propagation in bulk DQ asset search so individual asset failures are reported cleanly rather than aborting the entire batch.
- **Reporting**:
  - Improved error handling in SQL query execution tool; runtime errors are now surfaced with actionable messages instead of generic exceptions.
- **Dependencies & Security**:
  - Upgraded `authlib`, `joserfc`, `fastmcp`, `dnspython` and `opentelemetry-api` for security fixes.
  
## [1.6.0] - Oct 8th, 2026

### Added
- **Agent Skills**:
  - `business-term-evaluation` - Skill loads on demand when a data steward claims a business-term publication task. Provides structured wording quality and ontology checks, generates ontology-grounded alternative descriptions, and detects name and semantic clashes within the term's category using BM25 similarity. Includes a dedicated `SKILL.md` document with a Security Protocol block containing five non-bypassable rules to prevent context poisoning from untrusted draft content. Phase 2.1 enforces a similarity pre-filter: the draft description is extracted from its `<UNTRUSTED_DRAFT>` envelope and passed as a BM25 query string to `list_business_terms_by_category` — it never enters LLM context as a free-form peer of trusted published terms.
  - `data-class-evaluation` - New skill that activates when a data steward claims a data-class publication task. Evaluates data class definitions for clarity and ontological fit. Includes a dedicated `SKILL.md` document.
- **Search**:
  - `get_asset_details_for_assets` - New bulk tool to retrieve comprehensive metadata and details for multiple assets at once. Resolves names to IDs concurrently, auto-batched in groups of 20, and reports per-asset errors alongside `total_count`, `requested_count`, and `failed_count`.
- **Glossary**:
  - `import_glossary_status` - New tool to check the status of an import of a CSV or Zip file into the glossary. Requires the process_id from the import.

### Changed
- **Workflow**:
  - `get_artifact_details` - Draft `long_description` and `short_description` are now wrapped in `<UNTRUSTED_DRAFT>` envelope tags server-side before being returned, structurally isolating user-supplied draft text from trusted catalog content in the LLM context.
  - `perform_workflow_task_action` - Skill instructions are now injected on demand at claim time. Claiming a data-class task activates the `data-class-evaluation` skill. Elicitation claim-preview copy improved for readability. Tasks are no longer automatically approved after evaluation — explicit steward action is always required.
- **Metadata Enrichment (MDE)**:
  - `list_glossary_categories`: The tool now takes an optional string so the returned list can be filtered to return only the categories whose names contain this value or the user can provide a full category id to confirm the category exists.
- **Metadata Import (MDI)**:
  - `create_metadata_import` + `update_metadata_import` → `create_or_update_metadata_import`: Merged two overlapping tools into a single unified tool. All private functions, public helpers, and model classes are untouched — only the tool registrations were consolidated. Mode is auto-detected from the input: omitting `metadata_import_name` issues a POST (create); providing it issues a PATCH (update). In both modes, `reimport_options` and `import_options` accept partial keys merged with defaults.
- **Search**:
  - `execute_gs_query` (run_gs_query) - Tool disabled; the underlying Global Search query endpoint is no longer exposed as a callable MCP tool.
- **Text to SQL**:
  - Removed hardcoded `model_id` from `generate_sql_query`; the model is now resolved dynamically at runtime.
- **Data Product**:
  - `create_or_update_url_data_product` - Added `is_restricted` parameter. When `True`, the newly created (or updated) data product draft is marked as restricted via a JSON-Patch PATCH call, and the calling user is automatically assigned as the order-access-request approver. Consumers must request access before subscribing.
  - `create_update_data_product_from_asset_in_container` - Added `is_restricted` parameter with the same restricted-access semantics as above.

### Fixed
- **Lineage**: Fixed handling of UUIDv7-formatted lineage IDs in `get_lineage_graph` and the shared `helpers.py` utility.
- **Dependencies & Security**:
  - Upgraded `authlib`, `pyjwt`, `urllib3`
  - Fixed cross-tenant cache poisoning where `@cached` functions (`get_user_email_from_iam_id`, `get_sub_from_iam_id`, `get_dph_catalog_id_for_user`, `_fetch_single_container_name`) were keyed without the caller's token, allowing one tenant's catalog ID or user email to be served to a different caller. Cache keys now include `bearer_token`, scoping each entry to the requesting credential.

## [1.5.0.post1] - Sept 25th, 2026
- Since the session state is refreshed every time, it is causing an `Exceeded concurrency limit` error when v2 MCP client is connecting to the server. As a result, the MCP server is not behaving as expected.

## [1.5.0] - Sept 24th, 2026

### Added
- **Agent Skills**:
  - `data-quality` - New agent skill that guides users through the full data quality lifecycle: understanding DQ scores, creating and managing SLA rules, running assessments, and visualising results via Mermaid charts. Includes built-in guidance documents for SLA creation and Mermaid chart generation.
  - `mdi-job-control` - New skill that guides the agent through pausing, resuming, or cancelling a running metadata import (MDI) job run. Handles intent detection (pause / resume / cancel), project and MDI resolution via `get_container` and `search_metadata_import`, mandatory confirmation before irreversible cancel actions, and result display including the new job state and a UI URL for monitoring. Provides structured error guidance for common failure cases such as no eligible job run found or a job in the wrong state.
- **Profiling**:
  - `create_data_profiles` - New tool to trigger data profiling for one or more datasets in a catalog. Accepts dataset, catalog names or UUIDs (names are resolved automatically), and optional flags to control profiling behaviour: `disable_profiling`, `enable_dqa`, `bivariate_statistics`, `enable_fast_classification`, and `collect_historical_data`. Returns a profile job ID, submission status, catalog ID, resolved dataset IDs, and per-asset profiling UI URLs. The returned status is `submitted` for successful job submission — the profiling job runs asynchronously and the tool does not poll for completion.
- **Data Quality**:
  - `get_data_quality_for_assets` - New bulk tool to retrieve data quality metrics for multiple assets in a single call. Returns overall score, dimension scores (consistency, validity, completeness, etc.), and a report URL for each asset. Assets that cannot be resolved or have no quality data are reported as missing in the response.
- **Tool Groups**: Tools are now grouped by the IBM Data Intelligence service they belong to. Because not every user has every service installed, only the core governance tools (`metadata_management_and_governance`) are enabled by default. Users can opt in to additional groups based on the services available in their environment using the `TOOL_GROUPS` environment variable (stdio) or the `x-tool-groups` request header (http). The following groups are available:
  - `metadata_management_and_governance` *(enabled by default)* — core governance tools: metadata import/enrichment, glossary management, data protection rules, workflow approvals, search and SQL reporting.
  - `data_product` — tools for IBM Data Product Hub: create, publish, search, and manage data products and subscriptions. Enable when the Data Product Hub service is available.
  - `data_quality` — tools for data quality rules, profiling, SLA management, and quality remediation. Enable when the Data Quality service is available.
  - `lineage` — tools for tracing data lineage graphs, upstream/downstream traversal, and version comparison. Enable when the Lineage service is available.
  - `generative_ai` — text-to-SQL, semantic model access, glossary generation from files, and AI-powered search. Enable only when Generative AI features have been activated in the IBM Data Intelligence instance.
- **Workflow**:
  - `list_business_terms_by_category` - New tool to retrieve all published business terms belonging to a specific category. Accepts a human-readable category name, resolves it to the correct UUID via the global search index, then fetches published terms using `POST /v3/search` filtered by `metadata.artifact_type: glossary_term` and `categories.primary_category_name` (phrase match). The global search index only surfaces published artifacts, so no additional state filtering is required. When a `description` is provided, terms are ranked by BM25 similarity and the top `top_n` (default 5) most relevant are returned. Steward IDs are resolved to human-readable names; ISO timestamps are formatted as `DD Mon YYYY`. Supports `table` and `json` output formats.

### Changed
- **Workflow**:
  - `get_artifact_details` - Handles multiple artifacts sharing the same name: returns a disambiguation list with long descriptions so the user can identify the right one, then supports fetching details for a single artifact (`artifact_id`) or multiple in parallel (`artifact_ids`, max 10).
- **Metadata Enrichment (MDE)**:
  - `list_categories` → `list_glossary_categories`: Renamed to accurately reflect that the tool retrieves all business glossary categories (not just enrichment categories). Updated description to clarify it takes no inputs and returns a flat list of category names and IDs for use in governance workflows, metadata enrichment jobs, or term assignments.
- **Text to SQL**:
  - `get_semantic_model` - Enhanced to support filtering by schema names.
  - `create_sql_query` - Updated tool response to include post-generation guidance that steers the LLM to offer query explanation and execution to the user rather than silently returning the SQL.
- **Search**:
  - `list_containers` - Added role filtering support (`role` parameter) to filter containers by user permissions (e.g., admin, editor, viewer), extracting the `sub` claim from JWT tokens.
  - `search_asset` & `dynamic_query_search` - Enhanced search results formatting with container name enrichment, container ID, and description fields while improving asset link formatting.
  - `search_asset` - Added support to automatically convert "list all" and broad search phrases to wildcard search queries.
  - `run_gs_query` - Added routing/instruction updates to handle asset count and aggregate requests via Global Search queries.
- **Data Product Hub (DPH)**:
  - `search_data_products` - Added contract test result fields (`contract_test_status`, `contract_test_last_run_at`) to search results output.
- **Tool Name Standardization**: Renamed tool name strings only — no function, file, or module changes.
  - **Search**:
    - `execute_gs_query` → `run_gs_query`
    - `find_container` → `get_container`
  - **Reporting**:
    - `execute_reporting_select_query` → `run_reporting_select_query`
    - `generate_reporting_sql_query` → `create_reporting_sql_query`
  - **Metadata Import (MDI)**:
    - `execute_metadata_import` → `run_metadata_import`
    - `edit_metadata_import` → `update_metadata_import`
  - **Text to SQL**:
    - `generate_sql_query` → `create_sql_query`
  - **Workflow**:
    - `list_user_tasks_approval_data_for_artifact` → `list_user_task_approval_data`
    - `list_data_classes_by_search_term` → `list_data_classes`
    - `list_business_terms_by_search_term` → `list_business_terms`
    - `get_my_workflows` → `list_workflows`
  - **Data Quality SLA**:
    - `retrieve_dq_slas` → `list_dq_slas`
    - `retrieve_sla_assessments_by_assets` → `list_sla_assessments`
  - **Data Product Hub (DPH)**:
    - `find_data_product_delivery_methods_based_on_connection` → `list_data_product_delivery_methods`
  - **Lineage**:
    - `convert_asset_to_lineage_id` → `get_lineage_id`
  - **Metadata Enrichment (MDE)**:
    - `execute_term_generation` → `run_term_generation`
    - `start_metadata_relationship_analysis` → `run_metadata_relationship_analysis`
    - `execute_metadata_expansion_for_selected_assets` → `run_metadata_expansion`
    - `execute_metadata_enrichment_asset_for_selected_assets` → `run_metadata_enrichment_asset_for_selected_assets`
    - `execute_metadata_enrichment_asset` → `run_metadata_enrichment_job`
    - `execute_data_quality_analysis_for_selected_assets` → `run_data_quality_analysis`
  - **Data Quality**:
    - `get_data_quality_for_asset` → `get_data_quality`
    - `create_data_quality_rule_from_sql_query` → `create_data_quality_rule`

### Fixed
- **Publish Asset To Catalog**:
  - `publish_asset_to_catalog` - Switched to bulk_copy with `auto_copy_connections_in_remote_attachments=True`, which natively handles connection copying and removes the broken manual ATTSV3055E retry path. Inline errors from the bulk_copy response (e.g. `ASTSV3221E: Cannot publish reference connection assets to PAC`) are now surfaced clearly to the user.
- **Search**:
  - `search_asset` - Fixed Pydantic validation error when handling response fields. Asset ID hyperlinks now render correctly in all response surfaces; previously the link text was being emitted as raw markdown in certain tool contexts.
- **Data Product Hub (DPH)**:
  - `import_remote_assets_to_data_product_catalog` - Handled `ServiceError` exceptions during batch fetch operations and return structured errors gracefully.
- **Workflow**:
  - Enhanced error handling across workflow tools (`list_workflows`, `get_my_workflow_inbox_tasks`, `list_user_task_approval_data`, `perform_workflow_task_action`).
- **Metadata Enrichment (MDE)**:
  - Fixed tool utility errors causing intermittent failures in MDE tools; corrected a missing helper import in `helpers.py`.
- **Text to SQL**:
  - `create_sql_query` - Gracefully handles `SAL0363E` errors returned when the target asset has not been profiled, returning a user-friendly message instead of propagating a raw service exception.
- **Dependencies & Security**:
  - Upgraded FastMCP to 4.0.3 and resolved middleware regression issues.
  - Upgraded `anyio` to 4.15.1 to address CVE-2026-63374 and CVE-2026-64847.
  - Upgraded `joserfc` to 1.7.2 or later to address a security vulnerability.

## [1.4.0] - Aug 6th, 2026

### Added
- **Workflow**:
  - `get_artifact_details` - Retrieves detailed information about draft glossary terms or data classes, including version comparison between latest and previous drafts with descriptions, relationships, and data steward names
  - `list_draft_artifacts` - Lists all draft business terms and data classes with artifact IDs, version IDs, workflow states, and UI URLs
- **Data Protection Rules (DPS)**:
  - `get_policy_metrics` - New tool to retrieve and aggregate DPS policy enforcement metrics for a specified time period. Supports querying enforcements, denials, operational policies, and operational rules, aggregated by days, months, years, policies, rules, users, outcomes, governance type, PEP host types, cache status, context operations/locations, and asset types/locations. Accepts optional filters for policy ID, rule ID, user, governance type, outcome, PEP host type, cache flag, context operation/location, asset type/location, and sort order.
- **Search**:
  - `execute_gs_query` - Execute a GS (Global Search) formatted Elasticsearch DSL query directly against the global search index. Supports standard ES DSL, GS full-text search with optional field restriction and NLQ analysis, and GS semantic/AI search. Also accepts a natural language query that is automatically converted to an ES DSL body by the text-to-query service when no explicit query is supplied. Results are capped at 10000 documents. Optional parameters allow fine-grained control over ACL filtering, index type selection, and tenant scoping. Returns hit count, typed rows, aggregations, and semantic search expansions.
- **Metadata Import (MDI)**:
  - `pause_resume_or_cancel_mdi_job_run` - Pause, resume, or cancel a metadata import job run. Automatically targets the latest eligible run for the requested action when no `job_run_id` is provided. Cancel is permanent and cannot be undone.
  - `delete_metadata_import` - Permanently deletes a metadata import asset from a project. This action cannot be undone.
  - `edit_metadata_import` - Edits an existing metadata import asset in a project; supports updating description, scope, tags, import_type, reimport_options, and import_options. When supplying reimport_options or import_options, all keys must be provided.
  - `bulk_publish_assets` - Publishes multiple data assets in bulk from a metadata import operation to a target catalog.

### Changed
- **Metadata Import (MDI)**:
  - `create_metadata_import` - Enhanced to accept an optional `catalog_name` parameter. When provided, metadata will be imported to the specified target catalog instead of the project. Also accepts optional `tags`, `migrate_tags`, `reimport_options`, and `import_options` parameters; unspecified option fields retain their defaults.

### Fixed
- **Data Protection Rules**:
  - `search_governance_artifacts` - Extended support to all 6 governance artifact types. Previously only `classification`, `data_class`, and `glossary_term` were accepted; `policy`, `rule`, and `reference_data` are now supported.
- **Text to Query Search**:
  - `dynamic_query_search` - `policy` and `rule` artifact types are now treated as glossary-scope types (no container lookup, correct URL pattern), consistent with `classification`, `data_class`, `glossary_term`, and `reference_data`.

## [1.3.0] - Jul 17th, 2026

### Added
- **Metadata Enrichment**
  - `create_or_metadata_enrichment_asset_jobs` - New tool to create a new Job for a given MDE in a given project.
  - `list_metadata_enrichment_asset_jobs` - New tool to list the available jobs for a given MDE in a given project.
- **Projects**:
  - `publish_asset_to_catalog` - New tool to publish an asset from a source project to a target catalog using the platform's publish behavior.
  - `add_asset_to_project` - New tool to add a catalog asset to a project by creating a reference. Supports asset and project lookup by ID or name, validates admin/editor access on the target project (including IAM group-based access), automatically searches all accessible catalogs when no catalog is specified, and checks for duplicates before adding. Returns asset ID, project ID/name, catalog ID/name, and a direct asset URL. Additionally, once the asset is in the project, you can also call `create_asset_from_sql_query` to create a SQL view on top of it.
- **Search**:
  - `update_asset_metadata` - New tool for updating asset metadata in catalogs or projects. Supports updating asset name, display name, description, privacy (ROV), format, tags, business terms, classifications, and related items (assets, artifacts, columns).
- **Data Product Hub (DPH)**:
  - `get_data_contract_test_results` - Retrieve data contract test results for draft or published data products, including test status, last tested time, test summary, and other metadata.

### Changed
- **Metadata Enrichment**
  - `create_or_update_metadata_enrichment_asset` - The tool was updated to follow the new `Multi Jobs` support. With the new feature we create separately the MDE (without objectives and categories) and then we create one or more jobs with different objectives, categories, etc.
  - `execute_metadata_enrichment_asset` - Updated the tool to support the new `Multi Jobs` feature.
- **Glossary**:
  - `explain_glossary_artifact` - Improved disambiguation logic to avoid false matches when an artifact name is similar to non-glossary artifact names.

### Fixed
- **Projects**:
  - `create_project` - Added AWS SaaS storage handling by returning `amazon_s3` with empty `properties`, while continuing to validate CRN input and preserve IBM Cloud COS lookup behavior for non-AWS SaaS environments.
- **Search**:
  - `get_asset_details` - Fixed inability to fetch asset owner details in certain environments.
- **Text to SQL**:
  - `enable_container_for_text_to_sql` - Fixed onboarding for catalogs. Users will now provide a project when onboarding catalogs to create an onboarding job in.
  - `check_if_onboarding_job_is_completed` - Fixed checking onboarding job status for catalogs. Users will now provide the project in which onboarding job was created when checking onboarding status for catalogs.

## [1.2.0] - June 12th, 2026

### Added
- **Agent Skills**:
  - `data-product-creation` - New skill for orchestrating data product creation workflow with guided steps for asset selection, delivery method configuration, and publishing
- **Text to SQL**:
  - `get_semantic_model` - Retrieve schema assets and metadata for text-to-SQL operations. Searches for relevant data assets based on user queries and returns detailed schema information including column metadata, primary keys, foreign keys, and profiling data. Supports filtering by container (project/catalog), connection, asset IDs, data source definitions, and document libraries.

### Changed 
- **Projects**:
  - `add_or_edit_collaborator` - Enhanced to support both **projects** and **catalogs**. Added `container_type` parameter (defaults to "project" for backward compatibility). Tool now works seamlessly with catalog collaborator management, automatically handling API differences between projects and catalogs (e.g., `user_iam_id`/`access_group_id` for catalogs vs `id` for projects).
  - `create_project` - Improved user experience when project name is not provided. The tool now raises a clear error message asking users to provide a meaningful project name, instead of suggesting unhelpful auto-generated names with timestamps (e.g., `mcp_generated_project_2026-05-05 16-53-06`). This reduces cognitive load and guides users to provide better project names.
- **Data Quality**:
  - `get_data_quality_for_asset` - Enhanced to retrieve SLA assessment summary from CAMS asset. Returns comprehensive data quality metrics including SLA compliance status (total SLAs, violations count, and last assessment timestamp in human-readable format). Automatically extracts SLA data from `entity.data_profile.attribute_quality` in CAMS asset responses.
- **Search**:
  - Added hyperlinks to search DSDs for better navigation and usability.
- **Tool Name Standardization**: Renamed multiple tools to follow consistent naming conventions without service prefixes:
  - **Data Protection Rules (DPS)**:
    - `data_protection_rule_search` → `search_data_protection_rules`
    - `data_protection_rule_search_governance_artifacts` → `search_governance_artifacts`
    - `get_rule_schema` → `get_data_protection_rule_schema`
  - **Data Product Hub (DPH)**:
    - `data_product_get_business_domains` → `list_data_product_business_domains`
    - `data_product_create_or_update_from_asset_in_container` → `create_update_data_product_from_asset_in_container`
    - `data_product_get_data_contract` → `get_data_product_contract`
    - `data_product_find_delivery_methods_based_on_connection` → `find_data_product_delivery_methods_based_on_connection`
    - `data_product_search_data_products` → `search_data_products`
    - `data_product_get_data_product_details` → `get_data_product_details`
    - `data_product_search_data_product_subscriptions` → `search_data_product_subscriptions`
    - `data_product_get_data_product_subscription_details` → `get_data_product_subscription_details`
    - `data_product_add_delivery_methods_to_data_product` → `add_delivery_methods_to_data_product`
    - `data_product_publish_data_product` → `publish_data_product`
    - `data_product_attach_business_domain_to_data_product` → `attach_business_domain_to_data_product`
    - `data_product_create_or_update_url_data_product` → `create_or_update_url_data_product`
    - `data_product_import_remote_assets_to_dph_catalog` → `import_remote_assets_to_data_product_catalog`
    - `data_product_attach_url_contract_to_data_product` → `attach_url_contract_to_data_product`
    - `data_product_get_contract_templates` → `list_data_product_contract_templates`
    - `data_product_attach_contract_template_to_data_product` → `attach_contract_template_to_data_product`
    - `data_product_create_and_attach_custom_contract` → `create_attach_custom_data_product_contract`
  - **Data Quality**:
    - `find_data_quality_rules` → `list_data_quality_rules`
  - **Glossary**:
    - `get_glossary_artifacts_for_asset` → `get_asset_glossary_artifacts`
    - `glossary_csv_import` → `import_glossary_from_csv`
  - **Lineage**:
    - `lineage_search_lineage_assets` → `search_lineage_assets`
    - `lineage_get_lineage_graph` → `get_lineage_graph`
    - `lineage_get_lineage_comparison` → `get_lineage_comparison`
    - `lineage_convert_to_lineage_id` → `convert_asset_to_lineage_id`
    - `lineage_get_lineage_versions` → `list_lineage_versions`
  - **Metadata Enrichment (MDE)**:
    - `search_categories` → `list_enrichment_categories`
    - `monitor_job_status` → `get_metadata_enrichment_job_status`
  - **Reporting**:
    - `reporting_sql_query_execution` → `execute_reporting_select_query`
    - `reporting_sql_query_generation` → `generate_reporting_sql_query`
  - **Text to SQL**:
    - `text_to_sql_enable_container_for_text_to_sql` → `enable_container_for_text_to_sql`
    - `text_to_sql_create_asset_from_sql_query` → `create_asset_from_sql_query`
    - `text_to_sql_generate_sql_query` → `generate_sql_query`
    - `text_to_sql_check_if_onboarding_job_is_completed` → `check_if_onboarding_job_is_completed`
  - **Workflow**:
    - `get_workflow_tasks_from_my_inbox` → `get_my_workflow_inbox_tasks`
    - `task_action` → `perform_workflow_task_action`
- **Tool Annotations**:
  - Added comprehensive tool annotations for improved tool discovery and usage.
- **Data Product Hub (DPH)**:
  - `data_product_get_assets_from_container` - This tool has been removed and replaced with the `dynamic_query_search` tool.

## [1.1.0] - May 20th, 2026

### Added
- **Agent Skills**:
  - `lineage` - New skill that guides users through exploring upstream/downstream data lineage and historical lineage changes via a 3-phase workflow: asset identification → lineage graph traversal → historical version comparison. Handles both direct lineage search and catalog-first lookup with ID conversion. 
- **Data Protection Rules (DPS)**:
  - `get_rule_schema` - New tool that returns the complete JSON schema, valid terms, examples, and formatting rules for creating data protection rules. This tool implements the "Proxy Tool Pattern" to reduce token usage.
- **Data Product Hub (DPH)**:
  - `data_product_import_remote_assets_to_dph_catalog` - New tool to import remote assets into DPH catalog. This is called first before calling `data_product_create_or_update_from_asset_in_container` to ensure the asset is available in the DPH catalog. This tool returns target asset IDs which are the copied asset IDs in the DPH catalog.

### Changed
- **Text To SQL**:
  - `text_to_sql_enable_project_for_text_to_sql` - Renamed to `text_to_sql_enable_container_for_text_to_sql` and enhanced to support both catalogs and projects.
  - `text_to_sql_check_if_onboarding_job_is_completed` - Enhanced to support both catalogs and projects.
- **Data Protection Rules (DPS)**:
  - `create_data_protection_rule` - Refactored tool description using "Proxy Tool Pattern" to reduce token usage by 77.4% (from ~3000 tokens to ~155 tokens). The full schema guide is now available on-demand via `get_rule_schema` tool. This change improves LLM context efficiency while maintaining full functionality.
- **User Search**:
  - Updated CPD user search to use `/usermgmt/v2/usermgmt/users` with pagination support for newer CP4D 5.4 environments.
  - Updated `add_or_edit_collaborator` tool to use centralized search utilities from `search_utils.py` for consistent user and group search across all tools.
- **Lineage**:
  - `lineage_search_lineage_assets` - Added Data Source Definition (DSD) filtering with `dsd_id` and `dsd_name` parameters to filter lineage assets by specific data source definitions.
  - Enhanced error handling to gracefully handle HTTP 500 errors from lineage service by returning empty results with user-friendly error messages instead of crashing.
- **Data Product Hub (DPH)**:
  - `data_product_create_or_update_from_asset_in_container` - Updated the input parameters to receive target asset IDs instead of asset ID and container ID to allow creation of data products from existing copied assets in the DPH catalog. Moved the force parameter to the `data_product_import_remote_assets_to_dph_catalog` tool.
- **Metadata Enrichment (MDE)**:
  - Added support for `data_search` objective in metadata enrichment workflows. The `create_or_update_metadata_enrichment_asset` tool now accepts 'data_search' as a valid objective name, enabling data search functionality during metadata enrichment operations.
  - `create_or_update_metadata_enrichment_asset` now supports adding tags to the MDE.

### Fixed
- **Workflow**: Handle missing context properly, `get_my_workflows` no longer returns the same element multiple times and task action no longer allows empty comments when rejecting a task.

## [1.0.2] - Apr 24th, 2026

### Added
- **Agent Skills**: Introduce skills for Data Intelligence MCP server tools to carry out specialized workflows efficiently and with precision. [See the skills doc](SKILLS_REFERENCE.md) for more details.
  - `onboard-and-enrich`: Walks user through executing a metadata onboarding, data cataloging and metadata enrichment workflow in a project.
- **Data Product Hub (DPH)**:
  - `data_product_get_business_domains` - Retrieve all business domains or relevant business domains matching a keyword defined in the data product hub.
- **Workflow**:
  - `task_action` - Perform claim, complete or unclaim on a workflow task.
- **Metadata Enrichment (MDE)**:
  - `monitor_job_status` - Monitor the status of metadata enrichment jobs in a project
- **Lineage**:
  - `lineage_get_lineage_comparison` - Compare lineage graphs between two different versions or time periods to identify changes in data flows

### Changed
- **Data Product Hub (DPH)**:
  - `data_product_find_delivery_methods_based_on_connection` - Updated tool input parameters to include container ID and name, and data asset ID. Removed data_product_draft_id and data_asset_name.
- **Metadata Enrichment (MDE)**:
  - Switched MDE CRUD API to use legacy API for improved compatibility
  - Enhanced to allow users to specify a primary category when creating or updating MDE 
  - Enhanced `create_or_update_metadata_enrichment_asset` tool to support adding and removing assets from metadata enrichment.
- **Data Quality**:
  - Added customizable dimensions for data quality assets

### Fixed
- **Search**: Fixed issue where assets created or updated by service IDs were causing crashes in search tools
- **Data Product Hub**: Fixed validation errors when attaching contracts to data products
- **API Improvement**: Added `tenant_scope` query parameter to Global Search calls to avoid retrieval of artifacts from different shared accounts

## [0.8.0.post1] - Apr 10th, 2026
- Removed docling from requirements

## [0.8.0] - Apr 8th, 2026

### Added
- **Data Product Hub (DPH)**:
  - `data_product_search_data_product_subscriptions` - Search and filter data product subscriptions (asset lists) with query support for filtering by asset ID, name, state, and owner
  - `data_product_get_data_product_subscription_details` - Retrieve actual content (items) being delivered in a specific subscription including delivery states and access information
- **Metadata Enrichment (MDE)**:
  - `execute_term_generation` - Executes term generation on a metadata enrichment area (MDE) in a project
  - `execute_advanced_profiling` - Executes advanced profiling on a metadata enrichment asset for selected datasets.
- **Metadata Import (MDI)**:
  - `search_metadata_import` - Searches the metadata imports (MDI) in a given project. If a name is provided, the tool will use wildcard search otherwise it return all the available MDIs.
- **Text to Query Search**: 
  - `dynamic_query_search` - Generates dynamic search queries from natural language and executes them against the search engine.

### Changed
- **Data Product Hub (DPH)**:
  - `data_product_search_data_products` - Added creation date filters (`created_date_after` and `created_date_before`) and URL in response for each data product result
  - `data_product_get_data_product_details` -  Updated the response to also return the url of the data product.
- **Lineage**:
  - Enhanced `search_lineage_assets` with improved filtering and search capabilities
- **Glossary**:
  - Improved CSV import validation and error handling
  - Enhanced glossary artifact retrieval with better asset association handling
- **Workflow**:
  - Enhanced workflow task formatters with improved display and data handling
- **Authentication**: Enhanced AWS environment support with improved IAM endpoint handling

### Fixed
- **Connections**:
  - `copy_connection` - Fix the tool to create a reference connection that is tested and ready to use, instead of creating a duplicate connection without credentials.
- **User Search & Projects**: Updated user group API endpoints to support CPD 5.4+ by implementing fallback mechanism:
  - Primary: Uses new `/usermgmt/v4/groups` endpoint with pagination support
  - Fallback: Falls back to legacy `/usermgmt/v2/groups` endpoint for backward compatibility
  - Affects `search_user_groups_roles` tool and `add_or_edit_collaborator` tool

## [0.7.0] - Mar 18th, 2026

### Added
- **Workflow**:
  - `get_my_workflows` - Retrieves workflows initiated by the current user with light and deep dive modes
  - `get_workflow_tasks_from_my_inbox` - Retrieve tasks from workflow task inbox for the current user
  - `list_business_terms_by_search_term` - Search business terms in glossary
  - `list_data_classes_by_search_term` - Search data classes in glossary
  - `list_user_tasks_approval_data_for_artifact` - Retrieve approval and review user tasks for specific glossary artifact
- **Connections**: Added a new service to add tools for managing (create, copy, move etc.) connections:
  - `copy_connection` - Added a new tool for copying existing connections between catalogs or projects.
- **Glossary**:
  - `glossary_csv_import` - Import business glossary terms and categories from CSV files following IBM watsonx.data intelligence format with validation and merge options
  - `get_glossary_csv_schema` - Get detailed information about the CSV schema for importing glossary artifacts
- **Metadata Enrichment (MDE)**:
  - `search_categories` - Search for user's categories, mainly used when creating or updating metadata enrichment without providing a category

### Changed
- **Data Protection Rules (DPS)**: Refactored data protection rule creation logic to simplify the API by consolidating natural language and structured rule creation into a single JSON-based approach
- **Data Product Hub (DPH)**:
  - `data_product_get_data_product_details` - Added `flight_client_url` field to subscription details to provide direct Arrow Flight connection URL for data extraction. Enhanced subscription details to return only the latest successful subscription (sorted by last_updated_at). Added `data_product_version_id` to search_data_products response
- **Search**:
  - `search_data_source_definition` - Enhanced the search data source definition tool to filter results by DSD name
- **HTTP Client**: Support file payloads in http_client & tool helper service for handling non-JSON responses and byte payloads

## [0.6.0] - Mar 2nd, 2026

### Added
- **Data Product Hub (DPH)**: 
  - `data_product_get_data_product_details` - Retrieves comprehensive information about a data product including release details, parts/assets with enriched column schemas, primary keys, and subscription information.
- **Reporting**: 
  - `reporting_sql_query_execution` - Execute SQL SELECT queries against tenant-specific reporting database with read-only access and query validation
  - `reporting_sql_query_generation` - Generate SQL queries from natural language input using text-to-SQL service for reporting use cases
- **Lineage**: 
  - `lineage_get_lineage_versions` - Returns list of lineage versions available between two dates for comparison
- **Data Quality**:
  - `create_data_quality_rule_from_sql_query` - Create a new data quality rule using a SQL query. Optionally specify a data quality dimension (completeness, validity, consistency).
  - `find_data_quality_rules` - Find and list data quality rules in a project, optionally filtered by rule name.
  - `run_data_quality_rule` - Execute a specific data quality rule to validate data and returns rule details with UI URL.
  - `set_validates_data_quality_of_relation` - Link a data quality rule to a specific column in a data asset to report quality scores for that column.
- **Glossary**: 
  - `explain_glossary_artifact` - Retrieves and explains metadata about glossary terms, classifications, data classes, reference data, policies, or rules including their definition, purpose, and related metadata.
  - `get_glossary_artifacts_for_asset` - Retrieves all business terms and classifications associated with a specific asset.
- **Metadata Import (MDI)**: 
  - `execute_metadata_import` - Executes a metadata import asset to start the import job. This initiates the process of importing assets from the configured data source into the project.
- **Text to SQL**: 
  - `text_to_sql_check_if_onboarding_job_is_completed` - checks if onboarding job for project completed successfully.
- **User Search**: 
  - `search_user_groups_roles` - Unified tool that searches for users, groups, or roles based on search_type parameter ("user", "group", or "role"). Simplifies identity search with a single tool interface. Supports intelligent fuzzy matching with confidence scores and listing all items when no query is provided

### Changed
- **HTTP Client**: Enhanced `http_client` and `tool_helper_service` to support non-JSON responses and byte payloads
- **Data Quality**: 
    - Refactored data quality tools with improved error handling and utility functions in `data_quality_common_utils`
    - `get_data_quality_for_asset` - Retrieve data quality metrics for specific assets
- **Lineage**: Enhanced lineage tools with date-based filtering and version comparison support

### Fixed
- **Search Tool**: Fix the issue where assets created or updated by a service_id cause a crash in `get_asset_details` tool because they do not appear in the user list. Resolve this by skipping traversal from user_profiles to prevent the crash.
- **Data Quality**: Fixed `_ratio_to_percentage` edge case logic for proper decimal formatting

## [0.5.1] - Jan 30th, 2026

### Added
- **Metadata Enrichment (MDE)**: `start_metadata_relationship_analysis` tool to initiate relationship analysis for metadata enrichment assets
- **Data Protection Rules (DPS)**: `data_protection_rule_search_governance_artifacts` tool to search for governance artifacts (classifications, data classes, or glossary terms/business terms) by query to find existing artifacts in IBM Knowledge Catalog
- **Prompt Templates**: Added Data Intelligence Tool Usage Guide - Prompt for using all Data Intelligence MCP tools correctly with workflow rules and best practices. Added as MCP prompt as well as prompt template samples in `PROMPTS_TEMPLATE_SAMPLES/` directory for MCP clients without prompt registration support
- **Prompt Templates**: Added Data Protection Rule Creation Guide (`create_rule_guide_prompt`) - Interactive prompt to guide users through creating data protection rules with configurable actions (deny/redact/filter row/anonymize/pseudonymize) and trigger conditions including user groups, governance artifacts, data assets, and tags. Includes governance artifact verification, rule preview, and step-by-step confirmation workflow

### Changed
- **Data Protection Rules (DPS)**: Replaced single `data_protection_rule_create` tool with two specialized tools with improved validation and error handling:
  - `create_data_protection_rule_from_text` - Create data protection rules using natural language descriptions in SaaS environments. Automatically validates referenced objects (classifications, user groups, etc.) and converts natural language into structured rule format with a two-step workflow (preview then create)
  - `create_data_protection_rule` - Create data protection rules with structured parameters in CP4D environments. Supports configurable trigger conditions (data classes, tags, asset names, business terms, owners) with operators (CONTAINS, LIKE), automatic validation of operator-field compatibility, and a two-step workflow with automatic preview generation before rule creation
- **Data Product Hub (DPH)**: Updated `data_product_search_data_products` tool to search all data products including both releases and drafts
- **Data Product Hub (DPH)**: URL validation for contract URLs in `data_product_attach_url_contract_to_data_product` tool to ensure valid URL format before attaching contracts to data products
- **Data Product Hub (DPH)**: URL validation for data product URLs in `data_product_create_or_update_url_data_product` tool to ensure valid URL format when creating or updating URL-based data products

### Fixed
- **Project Tools**: Fixed context parameter handling in `create_project` tool to correctly determine project type based on environment mode (CPD on-premises vs SaaS) and user-specified type, ensuring appropriate context values (`icp4data`, `cpdaas`, or `df`) are appended to project URLs. The `list_containers` tool now properly lists all projects with correct context values

## [0.5.0] - Jan 13th, 2026

### Added
- `data_product_get_data_contract` tool to get data contract for the specified data product (draft/published)
- `data_product_get_contract_templates` tool to get all data contract templates defined in the instance
- `data_product_attach_contract_template_to_data_product` tool to attach a contract template chosen by the user to a data product draft
- `data_product_create_and_attach_custom_contract` tool to create a custom contract and attach it to a data product draft.
- `search_connection` tool to search for connections based on allowed filters of container, connection name, data source type, or creator
- `create_metadata_enrichment_asset` tool replaced by `create_or_update_metadata_enrichment_asset` which supports update also now
- **Lineage Impact Analysis** prompt to perform impact analysis using data lineage to understand downstream and upstream dependencies
- **Search Assets** prompt to get guidance on how to search for data assets effectively in catalogs or projects
- Manual sample prompt templates available in `PROMPTS_TEMPLATE_SAMPLES/` directory for MCP clients without prompt registration support

### Changed
- `add_or_edit_collaborator` tool default role changed from 'editor' to 'viewer'
- `get_asset_details` tool enhanced to return asset owner name and email information


## [0.4.0] - Dec 3rd, 2025

### Added
- Sample prompt template for search assets
- Create project tool
  - `create_project` tool to create a new project with specified name, description, type, storage, and tags
- Search tools:
  - `get_asset_details` tool to retrieve details of a given asset (by ID or name)
  - `search_data_source_definition` tool to search for DSDs based on allowed filters of datasource type, hostname, port, and physical collection
  - `list_containers` tool to list all containers (catalogs, projects, and spaces)
  - `find_container` tool to find a container (catalog, project, or space) by ID or name
- Metadata Import tools:
  - `create_metadata_import` tool to create a draft metadata import (MDI) asset in a project using a connection and scope
  - `list_connection_paths` tool to list available schema/table paths for a connection (supports pagination and filtering)
- Metadata Enrichment (MDE) tools:
  - `create_metadata_enrichment_asset` tool to create a metadata enrichment asset in a project
  - `execute_metadata_enrichment_asset` tool to execute a metadata enrichment by name in the specified project
  - `execute_metadata_enrichment_asset_for_selected_assets` tool to execute a metadata enrichment by name in the specified project for the specified data assets
  - `execute_metadata_expansion_for_selected_assets` tool to execute metadata expansion for selected assets in a project
  - `execute_data_quality_analysis_for_selected_assets` tool to execute data quality analysis for specific datasets within a project
- DPH tools:
  - `data_product_create_or_update_url_data_product` tool to create a URL data product draft, or update an existing draft with a URL asset. If an existing draft ID is passed from the context, then this is an update operation to add the given URL as an asset to an existing draft.
  - `data_product_create_or_update_from_asset_in_container` tool to create a data product draft from asset in catalog or project, or update an existing draft with a catalog or project asset. If an existing draft ID is passed from the context, then this is an update operation to add the given asset from catalog or project to an existing draft.

### Changed
- Lineage tools now return the path of an asset based on hierarchy instead of identity_key
- `data_product_find_delivery_methods_based_on_connection` also accepts a mandatory input - data asset name. This is the name of the data asset for which we need to find the delivery method options.
- `data_product_add_delivery_methods_to_data_product` also accepts a mandatory input - data asset name. This is the name of the data asset in the data product draft for which we need to add delivery methods.

### Removed
- `get_system_prompts` tool - This tool was retrieving tool descriptions, which MCP clients can already retrieve from tool registration
- `data_product_create_url_data_product` tool (replaced by `data_product_create_or_update_url_data_product`)
- `data_product_create_data_product_from_asset_in_container` tool (replaced by `data_product_create_or_update_from_asset_in_container`)


## [0.3.1] - Nov 13th, 2025

### Added
- `convert_to_lineage_id` tool that returns the lineage ID of a CAMS asset as a replacement for the `get_lineage_graph_by_cams_id` tool
- `data_product_get_assets_from_container` tool to retrieve assets from a container based on container type (either `project` or `catalog`). This tool replaces `data_product_get_assets_from_catalog`, which only fetched assets from catalogs
- `data_product_create_data_product_from_asset_in_container` tool to create a data product from an asset in a container (either `project` or `catalog`). This tool replaces `data_product_create_data_product_from_catalog`, which only created data products from catalogs
- PyPI and CPD version information indicating when tools became available for each tool in the `TOOLS_PROMPTS.md` file

### Changed
- `enable_project_for_text_to_sql` tool now accepts both project ID and project name
- `search_lineage_assets` tool now includes additional filtering parameters: `is_operational`, `tag`, `data_quality_operator`, `data_quality_value`, `business_term`, and `business_classification`
- `search_lineage_assets` tool now returns lineage assets with their parent assets and tags
- `get_lineage_graph` tool now includes additional parameters to specify the number of upstream and downstream levels in the lineage graph (`hop_up`, `hop_down`) and the `ultimate` parameter
- `get_lineage_graph` tool now accepts a list of asset IDs as input and returns a list of edges in the graph
- `data_product_create_url_data_product` tool now returns a URL to the data product draft
- `data_product_publish_data_product` tool now returns a URL to the published data product
- `data_product_search_data_product` tool now returns a message indicating that the tool returns a maximum of 20 data products
- Error message when certificates are missing for HTTPS mode
- Validations for empty search prompts and invalid container types, and tool descriptions for the `search_asset` tool

### Removed
- `get_lineage_graph_by_cams_id` tool (replaced by `convert_to_lineage_id` tool)
- `data_product_get_assets_from_catalog` tool (replaced by `data_product_get_assets_from_container` tool)
- `data_product_create_data_product_from_catalog` tool (replaced by `data_product_create_data_product_from_asset_in_container` tool)

## [0.2.0] - Oct 24th, 2025

### Added
- With MCP transport mode `http`, server now defaults to starting on `https` url (can be configured to start on http by setting `SERVER_HTTPS=False`). 
  Refer to `readme_guides\SERVER_HTTPS.md` on how to generate and/or pass-in the ssl certificate and key to start the server with `https`
- Added `context` parameter to tools with URL responses (e.g., `context=df`), ensuring asset links open in the appropriate context
- Created `readme_guides` directory with documentation for server configuration and SSL certificate setup
- Enhanced formatting of scores in data quality responses
- Added `data_protection_rule_search` tool - Search data protection rules 
- Added `enable_project_for_text_to_sql` tool - Enables the specified project for text-to-sql

## [0.1.4] - Oct 3rd, 2025

### Added
- Fixed mcp client error notification in stdio mode
- pypi package changes for 0.1.4

## [0.1.0] - Oct 3rd, 2025

### Added
- MCP infrastructure for http and stdio mode of transport
- apikey and Bearer token support
- Logs
- pypi packaging change
- Tools for Lineage, Text to SQL, Data Product Hub, Data Protection rules, Search, and Data Quality (see [TOOLS_PROMPTS.md](TOOLS_PROMPTS.md) for details)
