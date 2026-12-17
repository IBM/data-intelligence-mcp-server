---
name: metadata-import
description: Use this skill when user wants to import metadata to orchestrate a guided workflow for lineage or metadata onboarding through data source identification → connection selection → project setup (if needed) → goal selection → advanced options setup → scope setup → metadata import. The user can choose to start from any phase and the skill will guide them through the remaining phases.
---

# Metadata asset/lineage import Guide

## Overview

Use this skill any time the user wants to import metadata assets and/or lineage.
**Common trigger phrases**: import lineage, import assets, import metadata, mdi, metadata assets import, metadata, scan datasource, create metadata import, create lineage import, update metadata import, edit metadata import

## Phase 0: Intent Detection

- Always start by determining the user's intent based on their query. Read the user's request and decide which phase to start from.
- If the user provides a data source type name (e.g., "PostgreSQL", "Azure SQL") in their query, remember it and start from Phase 1 to search for DSDs with that type.
- If the user provides a connection name in their query, remember it for later use. You still need to start from Phase 1 to identify the data source type first, then in Phase 2 you can filter by the remembered connection name.
- If the user provides both data source type and connection name, remember both and start from Phase 1 to search for DSDs with that type, then in Phase 2 filter connections by both the data source type and connection name.
- If the user query is general (e.g., "import metadata", "scan datasource"), start from Phase 1 and ask what data source type they want to scan.
- If the user wants to modify an existing metadata import (e.g., "update the scope of my MDI", "change the description of metadata import X"), skip Phases 1-8 and follow "Updating an existing metadata import" in Phase 9.

## Phase 1: Data Source Identification

Start by identifying the data source definition (DSD) that the user wants to scan for lineage.

<Steps>
<Step>
1. Ask the user: "What data source type would you like to scan?"
   - If the user provides a specific data source type name (e.g., "PostgreSQL", "Azure SQL"), proceed to step 2
   - If the user doesn't provide a name or says "all" or "show me all", proceed to step 3
</Step>
<Step>
2. If a data source type name was provided:
   - Call `search_data_source_definition` with the `datasource_type` parameter set to the provided name
   - If the call returns results, proceed to step 4
   - If the call returns no results (error), inform the user that no DSDs were found for that type and proceed to step 3
</Step>
<Step>
3. If no name was provided or no results were found:
   - Call `search_data_source_definition` with no parameters to retrieve all available DSDs
</Step>
<Step>
4. Present the results to the user in a clear format showing:
   - DSD name
   - Data source type name
   - Creator and creation time
</Step>
<Step>
5. Ask the user to select which DSD they want to use for metadata import
</Step>
<Step>
6. Once the user confirms their selection, save the DSD information (id, name, datasource_type_id, datasource_type_name) for Phase 2
</Step>
</Steps>

## Phase 2: Connection Selection

Select a connection associated with the chosen data source definition.

<Steps>
<Step>
1. If a connection name was provided alongside with project name in the initial user query (from Phase 0):
   - Call `search_connection` with:
     - `datasource_type` parameter set to the datasource_type_id from the selected DSD in Phase 1
     - `container_type` set to "project"
     - `container_name` se to the project name from the initial query
     - `connection_name` parameter set to the connection name from the initial query
   - If the call returns results, proceed to step 3
   - If the call returns no results (error), inform the user that no connection with that name exists for the selected data source type, then proceed to step 2
</Step>
<Step>
2. If no connection name was provided or no results were found in step 1:
   - Call `search_connection` with:
     - `container_type` set to "all" to search across all containers (both projects and catalogs)
     - everything else set to None
     - Do NOT include any other parameter other than `container_type`
</Step>
<Step>
3. Filter the results by `data_source_definition_asset_id` to only include connections of the selected data source definition ID from Phase 1. If no such connections are found, inform the user that there are no connections mapped to the selected DSD. Present all connection (without the filtering by DSD) connections to the user, showing:
   - Connection name
   - Container type (catalog/project)
   - Container name (if available)
   - Data source type name
   - Data source definition name (to find the name, match the `id` from `search_data_source_definition` results with the `data_source_definition_asset_id`, if available)
Inform the user that he will need to create a matching connection manually and end the conversation.
</Step>
<Step>
4. Present the available connections to the user, showing ONLY:
   - Connection name
   - Container type (catalog/project)
   - Container name (if available)
   - Data source type name
</Step>
<Step>
5. If a connection name was provided in the initial query and exactly one connection matches, confirm with the user that this is the correct connection. If multiple connections match or no connection name was provided, ask the user to select which connection they want to use.
</Step>
<Step>
6. Once confirmed, save the connection information (id, name, container_id, container_type, datasource_type_id, datasource_type_name) for Phase 3
</Step>
</Steps>

## Phase 3: Project Setup (Conditional)

**IMPORTANT**: This phase is ONLY executed if the connection selected in Phase 2 is from a catalog (container_type = "catalog"). If the connection is from a project, skip this phase and proceed directly to Phase 4.

<Steps>
<Step>
1. Inform the user: "The selected connection is from a catalog. To import metadata, we need to copy it to a project."
</Step>
<Step>
2. Ask the user if they would like to use an existing project or create a new project.
</Step>
<Step>
3. If user wants to use an existing project:
   - Use the `list_containers` tool with `container_type` set to "project" to find all existing projects available to the user
   - Display the list of projects to the user
   - Ask the user to confirm which project they would like to use
   - Save the project details for the next phase
</Step>
<Step>
4. If the user wants to create a new project:
   - Use the `create_project` tool to create a new project
   - Ask the user for the necessary details including the name
   - IMPORTANT: Always ask the user to provide a name for the project
   - Once the project is created, save the project details for the next phase
</Step>
<Step>
5. Copy the connection from catalog to the selected/created project:
   - Use the `copy_connection` tool with:
     - `connection_name` set to the name of the connection selected in Phase 2
     - `source_catalog` set to container_id of the connection
     - `target_container` set to the project name from step 3 or 4
     - `target_container_type` set to "project"
</Step>
<Step>
6. After the connection is successfully copied:
   - Use the `search_connection` tool with `container` set to the project name, `container_type` set to "project", and `connection_name` set to the name of the copied connection
   - Display the details of the new connection
   - Update the saved connection information to use the new project-based connection for the next phase
</Step>
</Steps>

## Phase 4: Goal Detection

<Steps>
<Step>
1. Explain: "Metadata Import jobs extract information from your data source."
  **Options**:
  **Asset metadata**: Tables/columns, data types
  **Lineage metadata**: Data flows, transformations
  **Both** (recommended for initial setup)
</Step>
<Step>
2.Ask: "Would you like to import asset metadata, lineage metadata, or both?" Default to "both".
- Remember which goal was selected - assets/lineage/both
</Step>
</Steps>

## Phase 5: Check connection technology and its specific parameters

<Steps>
<Step>
1. Call the `get_connection_technology_details` tool with:
   - `project_name` set to the project name (from Phase 3 if connection was from catalog, or from the connection's container if it was already in a project)
   - `connection_name` set to the name of the connection from Phase 2 (or the copied connection from Phase 3)
- Remember if the technology uses unified lineage discovery based on the value from `uses_unified_lineage_discovery` returned by this call
- Remember if the technology uses only manual inputs based on the value from `uses_only_manual_inputs` returned by this call
- If this calls returns the field `dsd` as None, end the conversation by informing the user that a tool the connection is not mapped to any datasource definition and asking the user to either create a new datasource definition or to adjusting the datasource definition to match the connection details through the UI, but only if one of the following conditions are true
  - Goal is to import assets metadata, and this technology uses unified lineage discovery
  - Goal is to import lineage metadata or both
</Step>
<Step>
2. If goal is to import assets metadata, and the technology uses unified lineage discovery and if the previous call returned a list in `imported_asset_types`
- Inform user that by default only the types listed in `imported_asset_types.default` will be imported
- Ask if he wants to select additional ones from the list in `imported_asset_types.optional`, if default list is empty, at least one type must be selected otherwise no asset will be created
- Remember the combined list of default and user selected optional types as `asset_types`
IMPORTANT: Notify the user that no assets will be created if the combined list is empty
</Step>
<Step>
3. If goal is to import lineage or both, and if the previous call returned a list in `scan_phases`
- Inform user that by default the lineage scan will run all of the phases listed in `scan_phases`
- Ask if he wants to select which ones to run or to run them all (recommended for initial setup)
- Remember the selected scan phases as `phases`
</Step>
</Steps>

## Phase 6: Discovery scope
- IMPORTANT: Skip this phase if the goal is both asset and lineage and the technology uses unified lineage discovery. Use `['/']` as discovery scope
<Steps>
<Step>
1. If goal is to import assets metadata or both, and the technology DOES NOT use unified lineage discovery and the user has provided scope (schemas or tables) to import in the initial query, call the `list_connection_paths` tool with `project_name` and `connection_name` from the previous phases to check if the user provided scope is valid. If the scope is invalid, move to step 2, DO NOT default to importing all paths in the connection by default. If the scope is valid, move to Phase 7. If the user did not provide scope, move to step 2.
</Step>
<Step>
2. Call the `list_connection_paths` tool with `project_name` and `connection_name` from the previous phases, and display the schemas and tables available for the user through that connection
</Step>
<Step>
3. Ask the user to define the discovery scope of the metadata import by specifying the schemas and tables they want to import from the list of schemas and tables displayed in the previous step.
</Step>
<Step>
4. Confirm the scope with the user and remember this scope as `discovery_scope`
</Step>
</Steps>

## Phase 7: Lineage scope

## Lineage scope format requirements
- The lineage scope does not support table level
- The lineage scope can be same or different from the discovery scope
- The lineage scope are regex expressions in format `include_list` and `exclude_list`
- If the user wants to scan the entire datasource, use just `['/']` in `include_list`
- For database connections (technologies with database and schema hierarchy), schemas in the lineage scope MUST be in format `DB/schema` (database name, slash, schema name), NOT just `schema` and NOT the `/schema` path returned by `list_connection_paths`. This does not apply to technologies without databases and schemas (e.g. BigQuery), where the scope format of that technology is used as-is
- Collect include patterns (e.g., "myDB", "myDB/mySchema", "myDB2/.*")
- Collect exclude patterns (e.g., "test_.*/", "temp.*/")
- Validate: regex valid, at least one include, no conflicts
- IMPORTANT: Skip this phase if the selected `phases` do not contain `extraction_of_transformations`. Use `['/']` as lineage scope
- IMPORTANT: Skip this phase if the technology uses only manual inputs. Use `['/']` in `include_list` as lineage scope
<Steps>
<Step>
1. If the user has provided scope (schemas or tables) to import in the initial query or in the previous step AND any of the below conditions are true: Ask the user if he wants to use the same scope for lineage metadata, if yes, continue with step 4, otherwise continue with step 2
- goal is to import lineage or both
- goal is to import assets AND the technology DOES NOT use unified lineage discovery
</Step>
<Step>
2. If the `list_connection_path` tool was not called in the previous phase, call it with `project_name` and `connection_name` from the previous phases, to check if the connection technology supports connection paths. If the call fails, continue with the next step and don't mention the failure. If the call succeeds, display the schemas and tables available for the user through that connection and ask user to select what to include, and optionally what to exclude, then continue with step 4.
- IMPORTANT: For database connections, the paths returned by `list_connection_paths` (e.g. `/tm_manta_sandbox`) are discovery paths and MUST NOT be used directly as lineage scope. Convert each selected schema into `DB/schema` (e.g. `MY_DB/tm_manta_sandbox`) by prepending the database name and dropping the leading `/`. If the database name is not known from the connection or the user, ask the user for it. Skip this conversion for technologies without databases and schemas (e.g. BigQuery).
</Step>
<Step>
3. Ask the user to define the lineage scope as a mandatory include and optional exclude list using regex
</Step>
<Step>
4. Adjust the scope based on the defined rules and confirm with the user. Remember this scope as `lineage_scope`
</Step>
</Steps>

## Phase 8: External files

<Steps>
<Step>
1. If goal is to import lineage or both, or the goal is metadata and technology uses unified lineage discovery, ask user if he wants to provide manual inputs for the job. If no, continue with Phase 9, if yes, continue with step 2.  If the technology uses only manual inputs, the user has to provide at least one external file, if it does not, it's optional, but ask him anyway.
</Step>
<Step>
2. Inform the user that the files must be in the correct format depending on the connection technology and imported first into the project
- for the exact format user must consult documentation
- usually zip files must be uploaded
</Step>
<Step>
3. Ask the user to list the names of the assets from the project that he wants to use in the job
</Step>
<Step>
4. Confirm the list of file assets to be used and remember them as `file_assets`
</Step>
</Steps>


## Phase 9: Metadata Import

<Steps>
<Step>
1. Ask the user if he wants to specify a name for Metadata Import, preferred format is `MDI_[DataSourceType]_[Purpose]`. If yes, collect the name, if not, continue with step 2
- IMPORTANT: Do NOT skip this step
</Step>
<Step>
2. Ask if the user wants to import metadata into the same project or into a catalog. If project is selected, continue with step 5
- IMPORTANT: if the technology uses unified lineage discovery and goal is assets metadata or both, he MUST import it into a catalog
- IMPORTANT: Skip this step if the goal is just lineage
</Step>
<Step>
3. Use the `list_containers` tool with `container_type` catalog to find all the existing catalogs available to the user or to confirm the catalog user provided exists.
</Step>
<Step>
4. Ask the user to choose a catalog they would like to use from the list of existing catalogs.
</Step>
<Step>
5. Display a summary of the MDI you want to create to the user to confirm if the details of the metadata import, specifically the scope, are correct
</Step>
<Step>
6. If the user says the details are incorrect, go over the Phase 6 and 7 (when applicable) and ask the user to specify the scope again or make any other changes they want to make to the metadata import
</Step>
<Step>
7. If the user says the details are correct call the `create_or_update_metadata_import` tool in create mode with:
- `metadata_import_name` NOT set (omitting it is what makes the tool create a new metadata import instead of updating an existing one)
- `name` set to name from step 1, only if provided
- `import_type` set according to the goal selected by user
- `project_name` set to the project name from the previous phases
- `catalog_name` set to the catalog name from the previous phases if catalog was provided
- `connection_name` set to the name of the connection from the previous phases
- `scope` set to the list of schemas or tables specified by the user in the previous steps as `discovery_scope`
  - Use ['/'] if goal is lineage
  - Use ['/'] for scope if the user wants to import all schemas
  - Use ['schema1', 'schema2'] for scope if the user wants to import specific schemas
  - Use ["/path/table", "/path/to/table"] for scope if the user wants to import specific tables
- `scope_lineage_include_list` set to the include list and exclude list specified by the user in the previous steps as `lineage_scope`
- `scope_lineage_exclude_list` set to the exclude list specified by the user in the previous steps as `lineage_scope`
  - Only set `scope_lineage_*` if goal is lineage or both, or goal is to import assets AND the technology DOES NOT use unified lineage discovery:
  - Use ['/'] for include list if the user wants to scan the entire datasource
  - Use 'include_list': ['DB/schema1', 'DB/schema2'] for scope if the user wants to import specific schemas from DB
  - Use 'exclude_list': ['DB/schema1', 'DB/schema2'] for scope if the user wants to exclude specific schemas from DB
  - For database connections, NEVER use just `schema` or the `/schema` path from `list_connection_paths` in `scope_lineage_include_list`/`scope_lineage_exclude_list`; always use `DB/schema`.
  - Regexes can be used
  - Validate: regex valid, at least one include, no conflicts in include and exclude lists
- `file_list` set to the `file_assets` from Phase 8 if provided
  - Only set if goal is lineage or both, or goal is to import assets AND the technology DOES NOT use unified lineage discovery
- `imported_asset_types` set to `asset_types` from Phase 5 if provided
  - Only set if goal is lineage or both, or goal is to import assets AND the technology DOES NOT use unified lineage discovery
- `scan_phases` set to `phases` from Phase 5 if provided
  - Only set if goal is lineage or both, or goal is to import only assets AND the technology DOES use unified lineage discovery
</Step>
<Step>
8. Display the results of the `create_or_update_metadata_import` tool call to the user to confirm if the details of the metadata import are correct
</Step>
<Step>
9. If the user says the details are incorrect, ask what they want to change:
- If it is the description, discovery scope, tags, import type, `reimport_options` or `import_options`, call the `create_or_update_metadata_import` tool in update mode (see "Updating an existing metadata import" below), then display the result and ask the user to confirm again
- For anything else (lineage scope, connection, catalog, name, file assets, imported asset types, scan phases) inform the user he will need to make the necessary changes via UI
</Step>
<Step>
10. If the user says the details are correct, call the `run_metadata_import` tool with `project_name` set to the project name from the previous phases and `metadata_import_name` set to the name of the metadata import from the previous step
</Step>
<Step>
11. Display the results of the `run_metadata_import` tool to show that the job is running
</Step>
</Steps>

### Updating an existing metadata import

Use the `create_or_update_metadata_import` tool in update mode, which is selected by setting `metadata_import_name`.

<Steps>
<Step>
1. Make sure you know the project name and the name of the metadata import. If the user does not know the metadata import name, call `search_metadata_import` with the project name to list the available ones and ask the user to select one.
</Step>
<Step>
2. Ask the user what to change and call `create_or_update_metadata_import` with `project_name`, `metadata_import_name` and ONLY the fields to change:
- `description`
- `scope` (discovery scope, same format as in Phase 6)
- `tags`
- `import_type` (only set it if it should change, the default `metadata` is treated as "not provided")
- `reimport_options` / `import_options`: in update mode ALL keys of the supplied object must be provided, so if the user wants to change one option, ask for or confirm the values of the others. Keys of `reimport_options`: `update_name`, `update_description`, `update_column_descriptions`, `delete_when_deleted_at_source`, `delete_when_removed_from_scope`. Keys of `import_options`: `exclude_tables`, `exclude_views`, `import_incremental_changes_only`, `include_foreign_key`, `include_primary_key`, `include_asset_lifecycle_timestamps`, `metadata_from_catalog_table_only`
- At least one field must be supplied
- `connection_name`, `name`, `catalog_name`, lineage scope, `file_list`, `imported_asset_types`, `scan_phases` and `migrate_tags` are ignored in update mode; changing these requires the UI
</Step>
<Step>
3. Display the result to the user. If the user wants to run the job, call the `run_metadata_import` tool as in Phase 9 step 10
</Step>
</Steps>

## Important Guidelines

### Communication

**Terminology**:
- DSD: Unique identifier for data source instance
- Connection: Authentication credentials
- MDI: Job extracting metadata and lineage
- Scope: Databases/schemas to include
- External inputs: Scripts/files for processing

**Recommendations**:
- Import type: "lineage_and_discovery" (comprehensive)
- Scope: Start narrow, expand if needed

### Error Handling
- If creating the MDI job fails with error that MDI for the given DSD already exists, explain to the user that only one MDI for the same Datasource can exist in a project
- If the project is not found when calling `create_or_update_metadata_import`, use `list_containers` to find the correct project name. If the metadata import to update is not found, use `search_metadata_import` to find the correct name
- If the `get_connection_technology_details` returns DSD as None, inform the user that the connection does not have any DSD (Datasource definition) mapped. Suggest that user should inspect the existing DSDs and the selected connection - the mapping is done by comparing the hostname and port and database name (if applicable) from connection to the endpoints defined in available DSDs. Do this only if one of the following conditions is true:
  - Goal is to import assets metadata, and this technology uses unified lineage discovery
  - Goal is to import lineage metadata or both

## Skill Completion

After completing the workflow:
1. Summarize what was created (goal, scopes)
2. If the goal was lineage or both: Direct user to lineage viewer where he will see data after the job finishes: "Navigate to Data > Data lineage > View lineage"
3. If the goal was lineage or both: Mention that after the job finishes, he can use the `lineage` skill to explore the data lineage that was created
4. If the goal was metadata or both and the technology does not use unified discovery: Mention that after the job finished, he can view the imported metadata assets in the catalog or project, based on what was chosen
5. If the goal was metadata or both: Mention that after the job finishes, he can use the `onboard-and-enrich` skill to enrich the imported metadata
6. Confirm with the user if the import job is complete or not, ask the user to check on the UI with the job link.


---

[//]: # (Copyright [2026] [IBM])
[//]: # (Licensed under the Apache License, Version 2.0 \(http://www.apache.org/licenses/LICENSE-2.0\))
[//]: # (See the LICENSE file in the project root for license information.)