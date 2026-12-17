---
name : lineage
description : Use this skill to explore upstream/downstream data lineage, historical lineage changes, and SQL/transformation source code through a guided 4-phase workflow - asset identification → lineage graph traversal → historical version comparison → source code / transformation logic retrieval. Handles both direct lineage search and catalog-first lookup with ID conversion. Triggers when user asks about data relationships, sources, consumers, SQL, or transformation logic using phrases like - "what feeds", "what feeds into", "what feeds in", "where does X come from", "what sources", "what produces", "upstream", "downstream", "lineage", "impact analysis", "data pipeline", "trace this data", "what depends on", "what consumes", "what changed", "data flow", "source to target", "pipeline history", "lineage changes", "show lineage for", "get lineage of", "what is impacted", "get lineage source code", "show source code", "view SQL", "transformation logic", "stored procedure code", "what does this procedure do", "what does this function do", "how is this column derived"

---

# Data Lineage Guide

## Overview

Use this skill any time the user wants to understand data flow, trace data origins, identify downstream impacts, analyze how data pipelines have changed over time, or inspect the underlying SQL and transformation logic of lineage assets (e.g. stored procedures, views, functions, column flows). This skill guides users through exploring data lineage relationships and extracting transformation logic in a structured way, ensuring proper asset identification before executing graph traversals or source code queries.

## Phase 0: Intent Detection and Entry Path Selection

Always start by understanding what the user wants to accomplish and which entry path is most appropriate:

### Entry Path A: Direct Lineage Search (Lineage-First)
Use when the user mentions an asset name but doesn't specify a catalog/project context, or when they want to search across all lineage assets.
- **Tool**: `search_lineage_assets`
- **Best for**: "Find the lineage for CUSTOMER_360", "What feeds into the sales table?"
- **Supports**: Optional filters for technology type and asset type

### Entry Path B: Catalog Asset Lookup (Catalog-First)
Use when the user references a known catalog or project asset, or provides specific container context.
- **Tools**: `search_asset` → `get_lineage_id`
- **Best for**: "Show lineage for the ORDERS table in the sales catalog", "Trace the customer_data asset in AgentTest project"
- **Requires**: Container context (catalog or project name)

**Decision Logic**:
- If user mentions "catalog" or "project" name → Use Path B (Catalog-First)
- If user only provides asset name without container → Use Path A (Lineage-First)
- If user asks for source code or transformation logic ("what does this procedure do?", "show SQL of view", "how is column derived?") → Identify asset in Phase 1, then proceed directly to Phase 4 (Source Code & Transformation Logic Retrieval).
- If uncertain → Ask user to clarify or default to Path A

## Phase 1: Asset Identification

Locate the starting asset(s) in the lineage graph using the appropriate entry path.

### Path A: Direct Lineage Search

<Steps>
<Step>
1. Call `search_lineage_assets` with the asset name provided by the user. Include optional filters if the user specifies:
   - `technology_name`: Only if user mentions specific technology (e.g., "PostgreSQL", "Azure SQL")
   - `asset_type`: Only if user mentions specific type (e.g., "Table", "Column", "View")
   - `tag`: If user mentions tagged assets
   - `business_term` or `business_classification`: If user mentions governance metadata
   - `data_quality_operator` and `data_quality_value`: If user mentions quality thresholds
</Step>
<Step>
2. The tool returns the matching lineage assets as LDF text in `lineage_graph` (or `No lineage assets found` when nothing matched). The lineage IDs (either 64-character hexadecimal strings or UUID-format strings, e.g. `ffffffff-bbbb-dddd-cccc-aaaaaaaaaaaa`) are in the `ID:` section, names in `NAME:`, hierarchy in `HP:`, and asset types on the node lines.
</Step>
<Step>
3. Present the matched assets to the user in a clear format showing:
   - Asset name
   - Asset type
   - Hierarchy from `HP:` (the last segment is the direct parent)
</Step>
<Step>
4. If multiple assets match, ask the user to confirm which asset(s) they want to explore. If only one asset matches, confirm it's the correct one before proceeding.
</Step>
<Step>
5. Extract and save the lineage ID(s) from the confirmed asset(s) for Phase 2.
</Step>
</Steps>

### Path B: Catalog Asset Lookup

<Steps>
<Step>
1. Call `search_asset` with:
   - `search_prompt`: The user's asset description
   - `container_type`: "catalog" or "project" based on user's context
</Step>
<Step>
2. Present the search results to the user, showing asset names, IDs, and container information.
</Step>
<Step>
3. Ask the user to confirm which asset they want to explore.
</Step>
<Step>
4. Once confirmed, call `get_lineage_id` with:
   - `container_id`: The catalog or project ID from the search result
   - `asset_id`: The asset ID from the search result
</Step>
<Step>
5. The tool returns the lineage ID required for lineage graph queries (either a 64-character hexadecimal string or a UUID-format string, e.g. `ffffffff-bbbb-dddd-cccc-aaaaaaaaaaaa`).
</Step>
<Step>
6. Save the lineage ID for Phase 2.
</Step>
</Steps>

**Important Validation**:
- Lineage IDs must match one of two supported formats:
  - **64-character hexadecimal string** (legacy CPD format), e.g. `aaaaaaaaaabbbbbbbbbbccccccccccddddddddddeeeeeeeeee11111111112222`
  - **UUID format** (SaaS format), e.g. `ffffffff-bbbb-dddd-cccc-aaaaaaaaaaaa` (8-4-4-4-12 hex groups separated by dashes)
- If you receive an identifier that matches neither format, you MUST use `get_lineage_id` or `search_lineage_assets` to obtain a valid lineage ID
- Never proceed to Phase 2 without a valid lineage ID in one of the above formats

## Phase 2: Lineage Graph Traversal

Retrieve and present the upstream and downstream lineage relationships.

### Critical: Inform User About Traversal Depth

**BEFORE calling `get_lineage_graph`, you MUST**:

<Steps>
<Step>
1. Explain to the user that the default lineage traversal depth is **3 hops** in each direction (upstream and downstream). This means:
   - **3 hops upstream**: Shows 3 levels of data sources feeding into the asset
   - **3 hops downstream**: Shows 3 levels of consumers using the asset's data
   - **Limitation**: For complex or deeply nested pipelines, 3 hops may not capture the complete data flow
</Step>
<Step>
2. Present the user with traversal depth options:
   - **Immediate lineage (1-2 hops)**: Direct producers and consumers only
   - **Standard lineage (3 hops - default)**: Broader pipeline context, good for most use cases
   - **Full lineage (deep traversal - 50 hops)**: Complete path to ultimate sources and targets
     - Note: If the returned terminal asset ID matches the query asset ID, that asset IS the ultimate source/target
</Step>
<Step>
3. Ask the user which depth they prefer, or confirm if they want to proceed with the default 3 hops.
</Step>
</Steps>

### Executing Lineage Graph Query

<Steps>
<Step>
4. Based on the user's depth preference, call `get_lineage_graph` with:
   - `lineage_ids`: The lineage ID(s) from Phase 1 — either 64-character hex strings or UUID-format strings (can be a single ID or list of IDs)
   - `hop_up`: Number of upstream levels
     - "1" for immediate upstream
     - "3" for standard (default)
     - "50" for full upstream traversal
     - "0" if user only wants downstream
   - `hop_down`: Number of downstream levels
     - "1" for immediate downstream
     - "3" for standard (default)
     - "50" for full downstream traversal
     - "0" if user only wants upstream
   - `ultimate`: Optional parameter for ultimate source/target queries
     - "source" for ultimate source only
     - "target" for ultimate target only
     - "both" for both ultimate source and target
     - "" (empty string) when finding path between two assets
     - None for standard hop-based traversal
</Step>
<Step>
5. The tool returns:
   - `lineage_graph`: The whole lineage graph as LDF (Lineage Data Format) text: assets as nodes with metadata, and the `E:` section with edges showing data flow (`N1>N2,N3` means data flows from N1 to N2 and N3)
   - `url`: Direct link to visualize the lineage graph in the UI
</Step>
</Steps>

### Presenting Lineage Results

<Steps>
<Step>
6. Present the lineage graph results in a structured format:
   - **Upstream Sources**: List assets that feed data into the queried asset, organized by hop level if possible
   - **Downstream Consumers**: List assets that consume data from the queried asset, organized by hop level if possible
   - **Transformation Steps**: Highlight any transformation or processing assets in the pipeline
   - **Data Flow Connections**: Summarize key relationships from the `E:` section of the LDF graph
</Step>
<Step>
7. **ALWAYS include the UI visualization URL** in your response so users can explore the interactive lineage graph.
</Step>
<Step>
8. If the user requested ultimate source/target and the returned asset ID matches the query asset ID, explicitly state: "This asset IS the ultimate [source/target] - there are no further [upstream/downstream] dependencies."
</Step>
</Steps>

### Special Cases

**Finding Path Between Two Assets**:
- If user asks "trace from Asset A to Asset B" or "path between X and Y":
  1. Get lineage IDs for both assets (Phase 1)
  2. Call `get_lineage_graph` with:
     - `lineage_ids`: [lineage_id_A, lineage_id_B]
     - `hop_up`: "50"
     - `hop_down`: "50"
     - `ultimate`: "" (empty string)
  3. Search the returned graph for the path connecting the two assets

**Impact Analysis**:
- If user asks "what would break if we changed X?":
  1. Focus on downstream traversal
  2. Set `hop_down` to "50" for complete impact view
  3. Highlight all dependent tables, reports, and data products

**Source Tracing**:
- If user asks "where does this data come from originally?":
  1. Focus on upstream traversal
  2. Set `hop_up` to "50" or use `ultimate`: "source"
  3. Identify the terminal source asset(s)

## Phase 3: Historical Lineage Comparison (Optional)

**Note**: This phase depends on the `list_lineage_versions` tool which provides version timestamps for historical comparison.

Use this phase when the user wants to understand how the data pipeline has changed over time.

<Steps>
<Step>
1. Determine if the user wants historical comparison by looking for phrases like:
   - "what changed in the pipeline"
   - "has anything changed since [date]"
   - "compare lineage from [date] to [date]"
   - "pipeline changes over time"
   - "what's new in the data flow"
</Step>
<Step>
2. If historical comparison is requested, convert any natural language dates to ISO 8601 format, then call `list_lineage_versions` with:
   - `since`: Start date in ISO 8601 format (e.g., "2025-01-01T00:00:00Z" or "2025Z" for year)
   - `until`: End date in ISO 8601 format (e.g., "2025-12-31T23:59:59Z" or "2025Z" for year)
   
   **Natural Language Date Conversion**:
   - "since Friday" → Calculate the date of the most recent Friday and convert to ISO 8601
   - "since last week" → Calculate 7 days ago from current date
   - "since last month" → Calculate 30 days ago or first day of previous month
   - "in the last 3 days" → Calculate 3 days ago from current date
   - "this year" → Use current year start (e.g., "2026-01-01T00:00:00Z")
   - Use the current time to calculate relative dates accurately
</Step>
<Step>
3. The tool returns a list of available lineage version timestamps between the specified dates.
</Step>
<Step>
4. Select two versions to compare (typically first and last, or user-specified dates).
</Step>
<Step>
5. If user wants version comparison done for assets, call `search_lineage_assets` with `dates` parameter. Otherwise, if user wants comparison to be done for graph, use `get_lineage_graph` with the `dates` parameter:
   - Call with `dates` parameter containing the two version timestamps
   - This retrieves the lineage graph as it existed at those two points in time
</Step>
<Step>
6. Compare the two lineage graphs and identify changes:
   
   **If user is comparing assets:**
   - Call `get_lineage_comparison` with:
     - `compared_lineage_assets`: Asset IDs to compare
     - `base_version`: Later date (more recent version)
     - `compared_version`: Earlier date (older version)
   
   **If user is comparing graphs:**
   - Call `get_lineage_comparison` with:
     - `initial_lineage_assets`: Asset IDs that were passed to `get_lineage_graph` as `lineage_ids`
     - `compared_lineage_assets`: All asset IDs returned by `get_lineage_graph`
     - `base_version`: Later date (more recent version)
     - `compared_version`: Earlier date (older version)
</Step>
<Step>
7. Present a clear summary of changes:
   - List new assets with their types and roles
   - List removed assets and their previous roles
   - Highlight significant changes in data flow patterns
   - Note any changes in data quality or governance metadata
</Step>
</Steps>

### Historical Comparison Example Workflow

User: "Has anything changed in the pipeline for our revenue dashboard in the last month?"

1. Find the revenue dashboard asset (Phase 1)
2. Call `list_lineage_versions` with since="2025-11-01Z" and until="2025-12-01Z"
3. Get version timestamps (e.g., ["2025-11-01T00:00:00Z", "2025-11-15T00:00:00Z", "2025-12-01T00:00:00Z"])
4. Call `get_lineage_graph` with dates=["2025-11-01T00:00:00Z", "2025-12-01T00:00:00Z"]
5. Call `get_lineage_comparison` with:
   - `initial_lineage_assets`: Same asset IDs used as `lineage_ids` in `get_lineage_graph`
   - `compared_lineage_assets`: All asset IDs returned by `get_lineage_graph`
   - `base_version`: "2025-12-01T00:00:00Z" (later date)
   - `compared_version`: "2025-11-01T00:00:00Z" (earlier date)

## Phase 4: Source Code & Transformation Logic Retrieval

Use this phase when the user wants to see the actual SQL, stored procedure/function logic, view definitions, or column transformation expressions behind lineage assets.

**Tool**: `get_lineage_source_code`

### Trigger Questions & Scenarios
- "Show me the source code for the procedure `borrow_book`"
- "What does the function `returnstableint` actually do?"
- "Show me the SQL behind view `CUSTOMERS_VIEW`"
- "What is the transformation logic behind asset `CUSTOMER`?"
- "What is the transformation expression for column flow `1 c1`?"

### Steps

<Steps>
<Step>
1. **Identify the Asset**: Obtain a valid lineage ID for the asset using Phase 1 (`search_lineage_assets` or `get_lineage_id`).
   - For **Views**: A View asset itself might not directly contain snippet code; search for its corresponding `<name>_BODY` asset (e.g., `CUSTOMERS_VIEW_BODY`) if the view returns empty snippets.
   - For **Column Flows**: Search for the `ColumnFlow` asset associated with the column mapping.
</Step>
<Step>
2. **Execute Source Code Retrieval**: Call `get_lineage_source_code` with:
   - `lineage_id`: The 64-character hexadecimal or UUID-format lineage ID from Phase 1.
</Step>
<Step>
3. **Parse the Response**:
   - `snippets`: List of source code snippets containing the DDL/SQL text (e.g. `CREATE PROCEDURE`, `CREATE FUNCTION`, `CREATE VIEW`).
   - `transformation_desc`: Transformation expression string (e.g., `foo2.RETVAL := 42`), extracted from the `TRANSFORMATION_DESC` attribute.
   - `attributes`: All asset attributes by name (e.g. `TRANSFORMATION_DESC`, `ORDER`, `CONNECTION`).
   - `is_full_source`: If `True`, the snippet endpoint was unavailable and the full parent source code is returned with `start_position` and `end_position` indicating the snippet boundaries.
   - `failed_snippet_ids`: Any snippets that could not be retrieved due to lineage service failure.
</Step>
<Step>
4. **Present the Code/Logic**:
   - Present the SQL code inside formatted code blocks (e.g., ```sql).
   - If `transformation_desc` is present, highlight the transformation expression.
   - Explain what the procedure, function, or transformation does in plain language to the user.
</Step>
</Steps>

### Asset-Specific Guidelines
- **Stored Procedures & Functions**: Contain full source code in `snippets` (e.g., `CREATE PROCEDURE ...`).
- **Views**: Check the View asset. If no snippets are found, search for and retrieve the `_BODY` asset (e.g. `SALES_SUMMARY_VIEW_BODY`).
- **ColumnFlow**: Logic is stored in `transformation_desc` / `attributes["TRANSFORMATION_DESC"]`, not in snippets.
- **Tables & Columns**: Plain tables and columns do not carry source code; snippets and transformation_desc will be empty.

### Example Workflow

User: "What does the stored procedure `process_orders` do?"
1. Call `search_lineage_assets(name_query="process_orders", asset_type="Procedure")`
2. Extract lineage ID: `"01a1335c-89af-7025-a742-6ff722743302"`
3. Call `get_lineage_source_code(lineage_id="01a1335c-89af-7025-a742-6ff722743302")`
4. Extract SQL snippet from `snippets[0].source_code`
5. Display the SQL and explain its business logic to the user.

## Important Guidelines

### Lineage ID Validation
- **CRITICAL**: Lineage tools (`get_lineage_graph`, `get_lineage_source_code`) accept lineage IDs in two formats:
  - **64-character hexadecimal string** (legacy CPD format), e.g. `aaaaaaaaaabbbbbbbbbbccccccccccddddddddddeeeeeeeeee11111111112222`
  - **UUID format** (SaaS format), e.g. `ffffffff-bbbb-dddd-cccc-aaaaaaaaaaaa` (pattern: 8-4-4-4-12 hex chars separated by dashes)
- Before calling `get_lineage_graph`, verify each lineage_id matches one of the above formats
- If validation fails, use `get_lineage_id` or `search_lineage_assets` to get valid IDs

### Hop Depth Best Practices
- **Always inform the user** about the 3-hop default limitation before executing
- **Always confirm** the user's preferred traversal depth
- Use hop values strategically:
  - "1": Immediate neighbors only
  - "3": Standard view (default)
  - "50": Deep traversal for complete pipeline view
  - "0": Exclude that direction entirely

### Response Completeness
- **Always return complete results** - never truncate lineage assets or edges
- **Always include the UI visualization URL** in your response
- **Always explain** what the lineage graph shows in business terms, not just technical details

### Error Handling
- If no assets found in Phase 1, suggest alternative search terms or filters
- If lineage graph is empty, explain possible reasons (asset not yet scanned, no relationships, etc.)
- If historical versions not available, explain that lineage versioning may not be enabled

### Multi-Asset Queries
- When user provides multiple asset names, get lineage IDs for all of them
- Pass all lineage IDs together to `get_lineage_graph` to see relationships between them
- Use hop_up="50" and hop_down="50" for multi-asset queries to capture connections

## Skill Completion

After completing the lineage exploration workflow:
1. Summarize what was discovered (sources, consumers, changes, or source code/transformations)
2. Provide the UI visualization link for further exploration (when graph traversal was performed)
3. Offer to explore related aspects (e.g., "Would you like to see the data quality metrics for these assets?" or "Would you like to inspect the source code/transformation logic for any of these assets?")
4. If historical comparison was performed, highlight the most significant changes
5. If source code was retrieved, explain the logic and highlight relevant SQL constructs

---

[//]: # (Copyright [2026] [IBM])
[//]: # (Licensed under the Apache License, Version 2.0 \(http://www.apache.org/licenses/LICENSE-2.0\))
[//]: # (See the LICENSE file in the project root for license information.)