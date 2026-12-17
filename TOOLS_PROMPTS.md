# MCP Tools Reference

This document provides a comprehensive list of all Model Context Protocol (MCP) tools available in the Data Intelligence MCP Server.

## Table of Contents

- [MCP Tools Reference](#mcp-tools-reference)
  - [Table of Contents](#table-of-contents)
  - [Regional Limitations](#regional-limitations)
  - [Connections Service](#connections-service)
  - [Data Product Service](#data-product-service)
  - [Data Protection Rule Service](#data-protection-rule-service)
  - [Data Quality Service](#data-quality-service)
  - [Glossary Service](#glossary-service)
  - [Glossary Curation Service](#glossary-curation-service)
  - [Lineage Service](#lineage-service)
  - [Metadata Enrichment Service](#metadata-enrichment-service)
  - [Profiling Service](#profiling-service)
  - [Metadata Import Service](#metadata-import-service)
  - [OpenLineage Service](#openlineage-service)
  - [Projects Service](#projects-service)
  - [Reporting Service](#reporting-service)
  - [Search Service](#search-service)
  - [Text to SQL Service](#text-to-sql-service)
  - [Workflow Service](#workflow-service)
  - [User Service](#user-service)
  - [Usage Guidelines](#usage-guidelines)
  - [Multi-step Workflows](#multi-step-workflows)
    - [Create and Publish URL Data Product](#create-and-publish-url-data-product)
    - [Create and Publish Data Product from an asset in a container](#create-and-publish-data-product-from-an-asset-in-a-container)

## Regional Limitations

The following tools depend on SAL (Semantic Automation Layer) and will not work on the AWS US East region (https://us-east-1.aws.data.ibm.com):

| Tool | Service |
|------|---------|
| `get_semantic_model` | Text to SQL Service |
| `create_sql_query` | Text to SQL Service |
| `enable_container_for_text_to_sql` | Text to SQL Service |
| `check_if_onboarding_job_is_completed` | Text to SQL Service |
| `create_reporting_sql_query` | Reporting Service |
| `dynamic_query_search` | Search Service |
| `create_glossary_from_files` | Glossary Service |

## Connections Service

Tools for managing connections.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `copy_connection` | Creates a new connection in any catalog or project by copying an existing connection from any catalog. By default, connection to be copied is assumed to reside in the `Platform Assets Catalog`, and the target container type is `project`. | "Create a new connection in AgentTests project from birddb connection in MCPTest catalog" or "Copy connection employee to WorkInfo" | >=0.7.0 | >=5.3.0 | `metadata_management_and_governance` |
| `create_data_source_definition` | Creates a new data source definition in the `Platform Assets Catalog`. | "Create a Apache Impala data source definition called test_dsd with endpoint localhost:0000 and database db1" | >=1.7.0 | >=5.3.0 | `metadata_management_and_governance` |

## Data Product Service

Tools for managing data products.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `create_or_update_url_data_product` | Creates a URL data product draft with specified name and URL details or updates an existing draft with a URL asset. Supports creating restricted data products where access requires approval. | "Create a url data product draft with Name: Customer360, URL name: service, URL value: https://example.com/" or "Add a URL asset with name: service, URL value: https://example.com/ to the draft" or "Create a restricted URL data product with Name: SensitiveData, URL value: https://internal.example.com/" | >=0.4.0 | >=5.2.1 | `data_product` |
| `create_update_data_product_from_asset_in_container` | Creates a data product draft from catalog or project assets or updates an existing draft with catalog or project assets. Supports creating restricted data products where access requires approval. | "Create a data product draft from catalog using CustomerReview asset and name the product as Customer Reviews" or "Create a data product draft from project using Sales asset and name the product as Sales Target" or "Add Sales asset from project to the draft" or "Create a restricted data product from the Sales asset in the catalog" | >=0.4.0 | >=5.2.1 | `data_product` |
| `attach_business_domain_to_data_product` | Attaches a business domain to a data product draft. | "Attach a business domain to this draft with domain name: Business Management" | >=0.1.4 | >=5.2.1 | `data_product` |
| `attach_url_contract_to_data_product` | Attaches a URL contract to a data product draft. | "Attach a url contract to this draft with contract name as policy and contract url as https://example.com/" | >=0.1.4 | >=5.2.1 | `data_product` |
| `list_data_product_delivery_methods` | Finds available delivery methods based on connection for a specific data asset attached to a draft. | "What delivery methods are available for CustomerReview asset in my data product?" | >=0.1.4 | >=5.2.1 | `data_product` |
| `add_delivery_methods_to_data_product` | Adds delivery methods to a data asset item of a data product draft. | "Add Download and Data Extract delivery methods to CustomerReview asset in my draft" | >=0.1.4 | >=5.2.1 | `data_product` |
| `publish_data_product` | Publishes a data product draft to make it available. | "Publish this draft" | >=0.1.4 | >=5.2.1 | `data_product` |
| `search_data_products` | Searches data products based on a search query or in a domain | "Find me stock related data products" or "Find me data products in Audit domain" | >=0.1.4 | >=5.2.1 | `data_product` |
| `get_data_product_contract` | Gets data contract for a specified data product (draft/published) | "Get me data contract for CustomerReview data product" | >=0.5.0 | >=5.3 | `data_product` |
| `get_data_contract_test_results` | Retrieves data contract test results for a specified data product version, whether it's in draft or published (available) state. Returns contract test details including status, last tested time, test summary, and other metadata. | "Get me data contract test results for CustomerReview data product" or "Show me the contract test status for the Sales data product draft" or "What are the test results for data product version abc-123?" | >=1.2.0 | >=5.4.1 | `data_product` |
| `list_data_product_contract_templates` | Gets all data contract templates defined in the instance | "What are my contract templates?" | >=0.5.0 | >=5.3 | `data_product` |
| `attach_contract_template_to_data_product` | Attaches a contract template chosen by the user to a data product draft | "Attach ContractTemplate1 contract template to CustomerReview data product" | >=0.5.0 | >=5.3 | `data_product` |
| `create_attach_custom_data_product_contract` | Attaches a custom contract created by the user to a data product draft. This will create a odcs contract from scratch (not from a template) and attach it to the draft. | "I would like to create a contract with name MyCustomContract for research purpose with a limitation that it is only for authorized users. Attach it to CustomerReview data product" | >=0.5.0 | >=5.3 | `data_product` |
| `get_data_product_details` | Retrieves comprehensive information about a data product including release details, parts/assets with enriched column schemas, primary keys, and subscription information. Provide either data_product_id or data_product_name. | "Get me the details of the CustomerReview data product" or "Show me details for data product with id 12345" or "What are the columns and schema for the Sales data product?" | >=0.6.0 | >=5.3 | `data_product` |
| `search_data_product_subscriptions` | Searches and filters data product subscriptions (asset lists of type "order") with support for CEL query filtering, pagination, and sorting. Returns subscription metadata including ID, name, state, and associated data product information. | "Show me all my data product subscriptions" or "Find subscriptions for CustomerReview data product" or "List all succeeded subscriptions" or "Search for subscriptions created after 2024-01-01" | >=0.8.0 | >=5.3 | `data_product` |
| `get_data_product_subscription_details` | Retrieves detailed information about a specific data product subscription including all items with their delivery states, access information, and asset details. Requires subscription_id from search_data_product_subscriptions tool. | "Get details for subscription ac6d5c6c-0d8c-447a-99ce-ef5473a78644" or "Show me the items in my CustomerReview subscription" or "What's the delivery status of subscription 12345?" | >=0.8.0 | >=5.3 | `data_product` |
| `list_data_product_business_domains` | Retrieves all business domains or relevant domains matching a keyword with their ID, name, and description. | "Show me all business domains" or "List all domains" or "What domains exist in the system?" or " What are the domains for the customer data?" | >=1.0.2 | >=5.2.1 | `data_product` |
| `import_remote_assets_to_data_product_catalog` | Imports remote assets into the Data Product Hub catalog. This is the first tool that gets called when creating a data product from assets in catalogs or projects | "Create a data product from <asset-1>, <asset-2> in my catalog/project" | >=1.1.0 | >=5.2.1 | `data_product` |
| `create_data_product_subscription` | Subscribes to a published data product. Use `state='submitted'` to finalize in one call, or `state='draft'` when parts use different delivery methods. Supports Use Flight service, Open URL, Download, Download Data Extract and Watsonx.data-ingest delivery methods. | "Subscribe to the CustomerReview data product" or "Subscribe to the Sales data product and download it as parquet" | >=1.7.0 | >=5.3 | `data_product` |
| `add_items_to_data_product_subscription` | Adds one or more typed items (one per data product part) to a draft subscription. | "Add the Orders part to my draft subscription using Use Flight service" | >=1.7.0 | >=5.3 | `data_product` |
| `submit_data_product_subscription` | Finalizes a draft subscription once every data product part has an item. | "Submit my draft subscription" | >=1.7.0 | >=5.3 | `data_product` |
| `remove_item_from_data_product_subscription` | Removes a data product part from a draft subscription. | "Remove the Orders part from my draft subscription" | >=1.7.0 | >=5.3 | `data_product` |
| `revoke_data_product_access` | Revokes consumers' access to a data product release: all subscriptions (release ID only), specific subscription IDs, or the subscriptions of specific owners (users or access groups). Asynchronous; asks for confirmation first. | "Revoke access to the CustomerReview data product for everyone" or "Revoke subscription 12345 of CustomerReview" or "Revoke access for user IBMid-123 from CustomerReview" | >=1.8.0 | >=5.3 | `data_product` |

## Data Protection Rule Service
Tools for managing data protection rules.

| Tool Name                     | Description                    | Sample Prompt                                                                                                                | pypi version | CPD version | Tool Group |
|-------------------------------|--------------------------------|------------------------------------------------------------------------------------------------------------------------------|-------------|-------------|------------|
| `create_data_protection_rule` | Creates data protection rules from natural language descriptions. The tool converts natural language requests into the appropriate JSON format and creates the rule using a two-step workflow: preview first, then create after user confirmation. Works in both SaaS and CP4D environments. | "Create a data protection rule: Mask the CreditCardNumber column in the customer_transactions table for all users except those in the Fraud Analysts user group" or "Create a rule to deny access to PII data" or "Mask SSN column for all users except HR group" | >=0.5.1 | >=5.2.1 | `metadata_management_and_governance` |
| `get_policy_metrics` | Retrieves and aggregates DPS (Data Privacy and Security) policy enforcement metrics for a specified time period. Requires a metrics type (`enforcements`, `denials`, `operational_policies`, `operational_rules`) and an aggregation dimension (`days`, `months`, `years`, `policies`, `rules`, `users`, `outcomes`, `governance_type`, `pep_host_types`, `is_pep_cache`, `context_operations`, `context_locations`, `asset_types`, `asset_locations`). Optional filters scope results by policy, rule, user, governance type, outcome, or other dimensions. | "Show me enforcement counts grouped by policy for 2024" or "How many denials were there per user in Q1 2025?" or "Show me enforcement trends by month for 2024" or "How many enforcements happened for policy ID abc-123 in 2024?" or "Show denials grouped by outcome between 2024-06-01 and 2024-09-30" | >=1.1.0 | >=5.2.1 | `metadata_management_and_governance` |
| `search_data_protection_rules` | Search data protection rules.  | "Show me all data protection rules with Deny name" or "Find rules related to customer data" | >=0.2.0 | >=5.2.1 | `metadata_management_and_governance` |
| `search_governance_artifacts` | Search for governance artifacts (classifications, data classes, or glossary terms/business terms) by query to find existing artifacts in IBM Knowledge Catalog. | "Find all classifications related to Personally Identifiable Information data" or "Look up glossary terms about customer information" or "Search for data classes social security data" or "Check if we already have a classification for sensitive personal data" | >=0.5.1 | >=5.2.1 | `metadata_management_and_governance` |

## Data Quality Service

Tools for working with data quality of assets.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `get_data_quality` | Gets the data quality of a data asset including overall score, consistency, validity, and completeness metrics. | "What is the data quality of 'CustomerTable' asset in 'AgentsDemo' project?" or "Show me quality metrics for 'sales_data' in 'Analytics' catalog" or Following on assets retrieved by `search_asset` tool "What is the data quality of 'eu_daily_trades' asset?" | >=0.6.0 | >=5.3.1 | `data_quality` |
| `get_data_quality_for_assets` | Retrieve data quality metrics for multiple assets in bulk, returning overall score and dimension scores for each. | "Get data quality for 'CustomerTable', 'OrdersTable', and 'ProductTable' in 'AgentsDemo' project" or "Show me quality metrics for all these assets: sales_data, inventory, customers in 'Analytics' catalog" or "Check data quality for assets asset-uuid-1 and asset-uuid-2 in my project" | >=1.5.0 | >=5.4.0 | `data_quality` |
| `list_data_quality_rules` | Find and list data quality rules in a project, optionally filtered by rule name. Returns empty list if no rules found. | "Show me all data quality rules in 'DataGovernance' project" or "Find data quality rule named 'validate_email_format' in project 'CRM'" or "List all quality rules in my project" | >=0.6.0 | >=5.3.1 | `data_quality` |
| `run_data_quality_rule` | Execute a specific data quality rule to validate data and returns rule details with UI URL. | "Run the 'check_completeness' data quality rule in 'Analytics' project" or "Execute data quality rule 'validate_customer_data' in project 'CRM'" or "Re-run the email validation rule" | >=0.6.0 | >=5.3.1 | `data_quality` |
| `create_data_quality_rule`                 | Create a new data quality rule using a SQL query. Optionally specify a data quality dimension (completeness, validity, consistency). | "Create a data quality rule named 'null_check' in project 'DataQuality' using connection 'db_conn' with SQL 'SELECT COUNT(*) FROM customers WHERE email IS NULL'" or "Create a completeness rule 'check_required_fields' with query 'SELECT * FROM orders WHERE customer_id IS NULL'" | >=0.6.0 | >=5.3.1 | `data_quality` |
| `set_validates_data_quality_of_relation`  | Link a data quality rule to a specific column in a data asset to report quality scores for that column. | "Link the 'email_validation' rule to the 'email' column in 'customers' asset in 'CRM' project" or "Associate 'check_nulls' rule with 'customer_id' column in 'orders' table" | >=0.6.0 | >=5.3.1 | `data_quality` |

## Glossary Service

Tools for working with glossary artifacts (business terms, classifications, data classes, reference data, policies, and rules).

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `explain_glossary_artifact` | Explains detailed information about a glossary artifact by its name or global ID. Retrieves and explains metadata about glossary terms, classifications, data classes, reference data, policies, rules, or categories including their definition, purpose, and related metadata. Can filter a name lookup by artifact type, returns a list of candidates when several artifacts share a name, and optionally retrieves relationships (parent category, standard and custom relationships) and related content (catalog assets and columns, data quality rules and definitions, data protection rules; found through assignments and relationships). | "Explain the glossary term Customer" or "Explain the classification Sensitive Data" or "Show the relationships and linked catalog assets for the glossary term Customer"| >=0.6.0 | >=5.3.1 | `metadata_management_and_governance` |
| `get_asset_glossary_artifacts` | Retrieves all business terms and classifications associated with a specific asset. Helps understand the business context and semantic meaning of assets by finding all glossary artifacts that have been assigned to them. | "Get glossary artifacts from catalog GlossaryTestCatalog for asset glossary_asset" | >=0.6.0 | >=5.3.1 | `metadata_management_and_governance` |
| `get_glossary_csv_schema` | Returns detailed CSV schema information for importing glossary artifacts. Provides required/optional columns, allowed values, validation constraints, and example CSV format. Use this to understand how to generate properly formatted CSVs from documents or validate user-provided CSVs before import. | "What is the CSV format for importing glossary terms?" or "Show me the schema for glossary CSV import" or "What columns are required for importing business terms?" | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `import_glossary_from_csv` | Imports business glossary terms and categories from CSV files following IBM watsonx.data intelligence format. Supports validation-only mode (validate_only=true) to check format without importing, or full import mode. Creates categories first, then terms with all relationships. Returns detailed errors with row numbers for validation issues. | "Import this CSV content into the glossary" or "Validate this CSV before importing: [CSV content]" or "Create glossary terms from this CSV file" | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `import_glossary_status` | Checks the status of the imported zip/csv | "Check the status of the glossary import for process 123456789abc" | >=1.6.0 | >=6.0.0 | `metadata_management_and_governance` |

## Glossary Curation Service

Tools for curating large sets of IBM Knowledge Catalog glossary terms via parallel sub-agents. Supports three curation modes: definition generation/improvement, classifications, and translation.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `glossary_curator` | Curate, define, enrich, translate, and classify IKC glossary terms at scale via parallel sub-agents. One tool, six operations — set `operation` to select: `start_session` to extract terms and partition into chunks; `get_chunk_prompt` to fetch the spawn prompt for a single chunk (sub-agent); `submit_chunk` to save curated CSV for one chunk (idempotent); `session_status` to poll progress; `complete_session` to merge all chunks and import into the catalog; `list_sessions` to list all sessions with status. Supports three curation modes: `definition` (generate or improve term definitions), `classification` (set classifications on glossary terms), and `translation` (translate term names and definitions into another language). A prerequisite to running the tool is having a project created already. | "Curate the definitions of all terms in category HR in project DataGov" or "Translate glossary terms in the Finance category to French" or "Classify terms in the Customer category as PI or SPI" | >=1.7.0 | >=6.0.0 | `metadata_management_and_governance` |

## Lineage Service

Tools for working with data lineage.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `get_lineage_id` | Returns lineage ID of a CAMS asset | "What is the lineage id of asset 'asset_id' from project id 'project_id'" or following on a response of `search_asset` tool "Could you show me lineage id of the 'asset name'" | >=0.3.1 | >=5.2.1 | `lineage` |
| `get_lineage_graph` | Returns lineage graph in LDF (Lineage Data Format) — a compact text representation of assets and data-flow edges optimized for LLM analysis. Response contains `lineage_graph` (LDF string) and `url` (link to UI). | "I would like to get the full lineage graph of lineage asset 'lineage_id'" or following on a response of `search_lineage_assets` tool "Can you point to the upstream and downstream lineage of this one 'asset name'" or "What are the immediate downstream assets of 'asset name'?" | >=0.1.4 | >=5.2.1 | `lineage` |
| `search_lineage_assets` | Searches assets in the Lineage system. Results are returned in LDF (Lineage Data Format) — extract the asset `id` (64-char hex or UUID format) from the `lineage_graph` field to pass to `get_lineage_graph`. | "Find lineage asset named ACCOUNT_TYPES_STG", "What is the lineage of orders, it's a table with IBM Db2 technology" or "Find lineage asset that has quality score of less than 65, has a tag dp_source and has business classification PI" | >=0.1.4 | >=5.2.1 | `lineage` |
| `list_lineage_versions` | Searches for available versions of lineage. | "What are the available versions between 2024 and 2025?" | >=0.6.0 | >=5.4.0 | `lineage` |
| `get_lineage_comparison` | Performs a comparison of assets between two versions. Can compare singular assets from search_lineage_assets or graphs from get_lineage_graph. Returns a list of assets with their status (added, removed, descendant_added, descendant_removed, edge_type_changed, source_code_snippet_added, source_code_snippet_removed, source_code_snippet_changed) and optionally a list of edges with statuses for graphs. This tool should be used after search_lineage_assets or get_lineage_graph, with dates from list_lineage_versions. | "Compare lineage graph for asset CUSTOMER_TABLE between September 24th 2025 and October 10th 2025" or "How did lineage asset CUSTOMER_TABLE change between September 24th 2025 and October 10th 2025" | >=1.0.2 | >=5.4.0 | `lineage` |
| `get_lineage_source_code` | Retrieves the SQL/transformation logic of a lineage asset. Returns all attributes of the asset (including `TRANSFORMATION_DESC`, carried by column flows) and, for each attached source code snippet, the targeted snippet from `/gov_lineage/v2/source_code_snippets/{id}` with a fallback to the full source from `/gov_lineage/v2/source_codes/{id}`. Procedures, functions and the `_BODY` assets of views carry code; column flows carry the transformation attribute; a View asset itself can be empty. The code is returned whole, not narrowed to one column. Requires a lineage ID, so asset names are resolved first with `search_lineage_assets`. | Following on a response of `search_lineage_assets` tool: "Show me the source code of the lineage asset 'returnstableint'" or "What does the function 'returnstableint' do?" or "Show me the SQL behind the view 'returnstableintview_BODY'" or "Show me the source code of the procedure 'borrow_book'" or "What is the transformation logic of the column flow '1 c1'?" or with a known lineage ID: "Get the source code of lineage asset '01a1335c-89af-7025-a742-6ff722743302'" | >=1.7.0 | >=5.4.0 | `lineage` |

## Metadata Enrichment Service

Tools for working with metadata enrichment assets.

| Tool Name                                               | Description                                                                                                                                                                           | Sample Prompt                                                                                                                                                                                                                                                  | pypi version | CPD version | Tool Group |
|---------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|--------------|-------------|------------|
| `create_or_update_metadata_enrichment_asset`            | Creates a metadata enrichment asset in a project.                                                                                                                                     | "Create a metadata enrichment `MDE_HR` for dataset `EMPLOYEE.csv` and `DEPARTMENT.csv` in project `HR_GOVERNANCE` with category `uncategorized` and with objectives `profile`, `dq_gen_constraints` and `analyze_quality`."                                    | >=0.5.0      | >=6.0.0     | `metadata_management_and_governance` |
| `run_metadata_enrichment_job`                           | Executes a metadata enrichment by name in the specified project.                                                                                                                      | "Execute the metadata enrichment `MDE_HR` in the project `HR_GOVERNANCE`."                                                                                                                                                                                     | >=0.4.0      | >=5.2.1     | `metadata_management_and_governance` |
| `run_metadata_enrichment_asset_for_selected_assets`     | Executes a metadata enrichment by name in the specified project for the specified data assets.                                                                                        | "Execute the metadata enrichment `MDE_HR` for dataset `EMPLOYEE.csv` in the project `HR_GOVERNANCE`."                                                                                                                                                          | >=0.4.0      | >=5.2.1     | `metadata_management_and_governance` |
| `run_data_quality_analysis`                             | Executes data quality analysis for selected assets in a project.                                                                                                                      | "Execute the data quality analysis for dataset `STAFF.csv` in the project `HR_GOVERNANCE` with category `Sales`."                                                                                                                                              | >=0.4.0      | >=5.2.1     | `metadata_management_and_governance` |
| `run_metadata_expansion`                                | Execute metadata expansion for selected assets in a project.                                                                                                                          | "Execute the metadata expansion for dataset `ORG.csv` in the project `HR_GOVERNANCE` with category `Finance`."                                                                                                                                                 | >=0.4.0      | >=5.2.1     | `metadata_management_and_governance` |
| `run_metadata_relationship_analysis`                    | Starts a relationship analysis for a metadata enrichment area (MDE). Supports primary key (PK) and foreign key (FK) analysis at shallow and deep levels, as well as overlap analysis. | "Start a deep primary key analysis for all datasets in MDE area `MDE_HR` in project `HR_GOVERNANCE`" or "Start a foreign key analysis for datasets `EMPLOYEE.csv` and `DEPARTMENT.csv` in MDE area `MDE_HR` in project `HR_GOVERNANCE` with 50% sampling"      | >=0.5.1      | >=5.2.1     | `metadata_management_and_governance` |
| `list_glossary_categories`                            | Retrieves available business glossary categories from IBM Data Intelligence. Returns a flat list of category names and IDs that can be used to scope governance workflows, metadata enrichment jobs, or term assignments. The returned list can be filtered to return only the categories whose names contain a string value or a specific category can be found using it's id. | "List categories available" or "List categories containing the word finance" or "Check for category abcd1234566"                                                                                                                                                                                                                            | >=1.6.0      | >=6.0.0     | `metadata_management_and_governance` |
| `run_term_generation`                                   | Executes term generation on a metadata enrichment area (MDE) in a project.                                                                                                            | "Execute term generation for a metadata enrichment `MDE_HR` in the project `HR_GOVERNANCE`"                                                                                                                                                                    | >=0.8.0      | >=5.2.1     | `metadata_management_and_governance` |
| `execute_advanced_profiling`                            | Executes advanced profiling on a metadata enrichment asset for selected datasets.                                                                                                     | "Execute advanced data profiling for all datasets in MDE area `MDE_HR` in project `HR_GOVERNANCE`" or "Execute advanced data profiling for datasets `EMPLOYEE.csv` and `DEPARTMENT.csv` in MDE area `MDE_HR` in project `HR_GOVERNANCE` with `basic` sampling" | >=0.8.0      | >=5.2.1     | `metadata_management_and_governance` |
| `get_metadata_enrichment_job_status`                            | Monitors a job status for a given job ID and project name / ID.                                                                                                                       | "What is the status of the job id:25475614-795c-486e-aacc-9a820ffc4d17 in the project `HR_GOVERNANCE`"                                                                                                                                                         | >=1.0.2      | >=5.2.1     | `metadata_management_and_governance` |
| `create_or_metadata_enrichment_asset_jobs`              | Creates a new job for a given MDE and project.                                                                                                                                        | "Create a new job for the MDE `MDE_HR` in the project `HR_GOVERNANCE`, select category `my cat` and objectives `profile`"                                                                                                                                      | >=1.0.2      | >=6.0.0     | `metadata_management_and_governance` |
| `list_metadata_enrichment_asset_jobs`                   | Retrieves and list the jobs for a given MDE and project.                                                                                                                              | "What are the jobs in the MDE `MDE_HR` in the project `HR_GOVERNANCE`", "List all the jobs created in the MDE `MDE_HR` in the project `HR_GOVERNANCE`"                                                                                                         | >=1.0.2      | >=6.0.0     | `metadata_management_and_governance` |

## Profiling Service

Tools for creating data profiles for catalog assets.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `create_data_profiles` | Creates data profiles for one or more datasets in a catalog. Dataset names or UUIDs are both accepted — names are resolved to IDs automatically. Optional flags control profiling behaviour: `disable_profiling` (skip analysis), `enable_dqa` (data quality assessment), `bivariate_statistics`, `enable_fast_classification`, and `collect_historical_data`. Returns a profile job ID, submission status, resolved dataset IDs, and per-asset profiling UI URLs. The job runs asynchronously; a status of `submitted` means the job was accepted successfully. | "Create a data profile for dataset 'ACCOUNT_HOLDERS (1).csv' in catalog 'my-catalog'" or "Profile datasets 'sales_data' and 'orders' in catalog 'Analytics' with DQA enabled" or "Create a data profile for asset uuid-123 in catalog uuid-456 with bivariate statistics enabled" | >=1.5.0 | >=5.4.0 | `metadata_management_and_governance` |

## Metadata Import Service

Tools for managing metadata import assets and executing import jobs.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|--------------|-------------|------------|
| `create_or_update_metadata_import` | Create or update a metadata import asset. **Create** (omit `metadata_import_name`): supports three import types — `metadata` (discovery only, default), `lineage` (lineage only), and `lineage_and_discovery` (combined). Accepts `scope`, `scope_lineage_include_list`, `scope_lineage_exclude_list`, `tags`, `migrate_tags`, `reimport_options`, `import_options`, and OpenLineage support via `is_openlineage`. **Update** (provide `metadata_import_name`): patches any combination of `description`, `scope`, `tags`, `import_type`, `reimport_options`, and `import_options`. At least one field must be supplied for update. | "Create a metadata import in project `MyProject` using connection `my-connection` for first 5 schemas" or "Create a lineage import for `DataStage` connection in project `Analytics`" or "Update the description of metadata import `customer_import` in project `MyProject`" or "Change the scope of `sales_mdi` to include schema1 and schema2" | >=1.6.0      | >=5.4.0 | `metadata_management_and_governance` |
| `list_connection_paths` | List schema/table paths for a connection (paginated). | "List schemas for connection `my-connection` in project `MyProject`" | >=0.4.0      | >=5.2.1 | `metadata_management_and_governance` |
| `run_metadata_import` | Executes a metadata import asset to start the import job. This initiates the process of importing assets from the configured data source into the project. The tool returns job details including run ID, current state, and a UI URL for monitoring progress. | "Execute the metadata import `MDI_DB2_Import` in project `DataGovernance`" or "Run the metadata import named `Customer_DB_Import` in project `Analytics`" or "Start the import job for `Sales_Database_MDI` in project `SalesAnalytics`" | >=0.6.0      | >=5.2.1 | `metadata_management_and_governance` |
| `search_metadata_import` | Searches the metadata imports (MDI) in a given project. If a name is provided, the tool will use wildcard search otherwise it return all the available MDIs | "List all the available metadata imports in the project `HR_GOVERNANCE`" or "Find the metadata import with name `HR` in the project `HR_GOVERNANCE`" | >=0.8.0      | >=5.2.1 | `metadata_management_and_governance` |
| `delete_metadata_import` | Permanently deletes a metadata import asset from a project. This action cannot be undone. | "Delete the metadata import `old_import` from project `MyProject`" or "Remove metadata import named `test_mdi` from project `Analytics`" | >=1.2.0      | >=5.2.1 | `metadata_management_and_governance` |
| `bulk_publish_assets` | Publishes multiple data assets from a metadata import operation to a catalog. | "Publish assets `Customer_Table`, `Orders_Table`, and `Products_Table` from metadata import `Sales_MDI` in project `Analytics` using connection `DB2_Conn` to catalog `Production_Catalog`" or "Bulk publish the assets `Employee`, `Department`, `Payroll` from `HR_Import` in project `HR_Project` with connection `Oracle_HR` to catalog `HR_Catalog`" | >=1.3.0      | >=5.2.1 | `metadata_management_and_governance` |
| `pause_resume_or_cancel_mdi_job_run` | Pause, resume, or cancel a metadata import (MDI) job run. Automatically targets the latest eligible run for the requested action. Use `action='pause'` for Running/Queued jobs, `action='resume'` for Paused jobs, or `action='cancel'` to permanently stop a job. | "Pause the metadata import job for Finance MDI in project Analytics" or "Resume the paused MDI job in project HR" or "Cancel the running metadata import in project DataGovernance" or "Stop the import job for the Sales MDI in project Analytics" | >=1.3.0      | >=5.2.1 | `metadata_management_and_governance` |
| `get_connection_technology_details` | Retrieves information about the technology used in a specified connection, namely whether the connection is mapped to any DSD, whether it uses unified lineage discovery and advanced options available when running an MDI | "Get details of the technology used in connection `my-connection` in project `MyProject`" | >=1.7.0      | >=5.4.0 | `metadata_management_and_governance` |

## OpenLineage Service

Tools for managing OpenLineage technology templates and namespace mappings, used when documenting custom lineage from systems without automated scanning.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|--------------|-------------|------------|
| `list_technology_templates` | Search OpenLineage technology templates, or retrieve a single template by UUID (`template_id`). Use it to check whether a template already exists before creating a new one. Returns id, technology name, branch name, type (`predefined`, `predefined_with_specific_handling`, `custom`), group, and hierarchy layers. | "List OpenLineage technology templates matching `postgres`" or "Get OpenLineage technology template `<template-uuid>`" | >=1.8.0 | >=5.4.0 | `lineage` |
| `create_or_update_technology_template` | Create or update a custom OpenLineage technology template. **Create** (omit `template_id`): requires `technology_name`, `branch_name`, `group`, and `layers`. **Update** (provide `template_id`): patches any combination of `technology_name`, `branch_name`, `group`, and `layers`. Predefined templates cannot be modified. | "Create an OpenLineage technology template `MySystem` with layers `server`, `database`, `schema`" or "Add a `table` layer to the custom technology template `<template-uuid>`" | >=1.8.0 | >=5.4.0 | `lineage` |
| `list_namespace_mappings` | List OpenLineage namespace mappings, optionally filtered by namespace, technology name or namespace type, or retrieve a single mapping by UUID (`mapping_id`). | "List OpenLineage namespace mappings for `postgresql://`" or "Get OpenLineage namespace mapping `<mapping-uuid>`" | >=1.8.0 | >=5.4.0 | `lineage` |
| `create_or_update_namespace_mapping` | Create or update an OpenLineage namespace mapping. **Create** (omit `mapping_id`): requires `namespace`, `technology_template_id`, `matching_mode` (exact or prefix) and `namespace_type` (job or dataset). **Update** (provide `mapping_id`): patches any combination of the mapping fields. | "Map the namespace prefix `postgresql://` to the PostgreSQL technology template" or "Change the technology template of namespace mapping `<mapping-uuid>`" | >=1.8.0 | >=5.4.0 | `lineage` |

## Projects Service

Tools for managing projects.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `create_project` | Creates a new project with specified name, description, type, storage, and tags. | "Create a new project named CustomerAnalytics with description 'Customer data analysis project'" or "Create a CPD project named SalesData with storage crn:v1:bluemix:public:cloud-object-storage:global:a/abc123:def456::" or "Create a watsonx project named MarketingInsights" | >=0.4.0 | >=5.2.1 | `metadata_management_and_governance` |
| `add_or_edit_collaborator` | Add or update one or more collaborators (users or groups) in a project with specified roles. Intelligently searches for users or access groups using fuzzy matching on names and emails. Automatically detects whether members are new or existing and handles them appropriately. Supports role assignment (admin, editor, viewer) with 'viewer' as the default role. | "Add john.doe@example.com as an viewer to project CustomerAnalytics" or "Add users alice@example.com and bob@example.com as admins to project SalesData" or "Update jane.smith@example.com to viewer role in project MarketingInsights" or "Add access group DataScientists as viewer to project Analytics" or "Add user mike@example.com and group Analysts with admin and editor roles to project Research" | >=0.4.0 | >=5.2.1 | `metadata_management_and_governance` |
| `add_asset_to_project` | Add a catalog asset to a project by creating a reference, enabling downstream work. Validates admin or editor access on the target project. Accepts asset and project by name or UUID; optionally accepts a catalog, otherwise searches all accessible catalogs. Returns asset ID, name, project ID/name, catalog ID/name, and a direct URL to the asset. Additionally, once the asset is in the project, you can also call `create_asset_from_sql_query` to create a SQL view on top of it. | "Add asset orders to project mcpbvtproject" or "Add catalog asset customer_data to project SalesData from catalog DataWarehouse" or "Create a SQL view on top of sales_orders from the Enterprise Catalog in my Analytics project" or "Reference the inventory_master table in the Supply Chain project so I can write SQL against it" | >=1.2.0 | >=5.4.1 | `metadata_management_and_governance` |
| `publish_asset_to_catalog` | Publishes an asset from a source project to a target catalog using the platform's publish behavior | "Publish asset CustomerTable from project AgentsDemo to catalog BusinessCatalog" or "Publish asset 12345678-1234-1234-1234-123456789abc from project DataOps to catalog FinanceCatalog" | >=1.2.1 | >=5.4.0 | `metadata_management_and_governance` |

## Reporting Service

Tools for generating and executing SQL queries for reporting purposes.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `create_reporting_sql_query` | Generates SQL queries from natural language requests for reporting databases. Supports querying data assets, governance artifacts, quality scores, and other metadata. | "Write an SQL query for the project 'Reporting Database' that retrieves the name, quality score, number of rows analyzed, table type, and record count for all data assets where the asset type is 'data_asset'. Sort the results by container ID and asset ID" or "Show the percentage of governance artifacts with assigned stewards for project 'Reporting Database'" | >=0.6.0 | >=5.2.1 | `metadata_management_and_governance` |
| `run_reporting_select_query` | Executes SQL queries against reporting databases and returns the results. | "Execute the sql query SELECT ca.name AS \"Name\", cda.quality_score AS \"Quality Score\", cda.num_rows_analysed AS \"Num Rows Analysed\", cda.table_type AS \"Table Type\", cda.number_of_records AS \"Number Of Records\" FROM container_assets ca INNER JOIN container_data_assets cda ON cda.container_id = ca.container_id AND cda.asset_id = ca.asset_id WHERE ( ca.asset_type = 'data_asset' ) ORDER BY ca.container_id,ca.asset_id" | >=0.6.0 | >=5.2.1 | `metadata_management_and_governance` |

## Search Service

Tools for searching artifacts.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `run_gs_query` | Executes a GS (Global Search) formatted Elasticsearch DSL query directly against the global search index. Results are capped at 10 000 documents. Accepts either a pre-formulated ES DSL JSON string (standard ES DSL, GS full-text search with optional field restriction and NLQ analysis, or GS semantic/AI search) or a natural language query that is auto-converted to ES DSL by the text-to-query service (the explicit query always takes precedence). Optional parameters allow fine-grained control over ACL filtering, index type selection, and tenant scoping. Returns hit count, typed rows (provider type, tenant, metadata, artifact ID, CAMS entity fields, custom attributes, score), aggregations, and semantic search expansions (non-empty only for semantic searches). | "Run a match-all GS query" or "Search the global index for all data assets named Customer" or "Find all PII-tagged assets in the Finance catalog using semantic search" or "Search for assets about revenue by name and description" | >=1.3.6 | >=5.2.1 | `metadata_management_and_governance` |
| `dynamic_query_search` | Generates dynamic search queries from natural language and executes them against the search engine. Capable of finding various artifact types (data assets, columns, connections, data sources, data quality rules, glossary terms, categories, jobs, classifications, data classes, data protection rules, reference data, metadata imports, metadata enrichment areas) based on metadata like linked connections, tags, assigned business terms, schema details, creation/modification dates, etc. Supports searching across projects, catalogs, or both. Can resolve named entities (connections, metadata imports, metadata enrichment areas, categories) to IDs for precise filtering. Returns generated query along with search results. | "Give me assets tagged customer in project AgentTest" or "Find assets with business term Address in catalogs" or "Find connections with 'postgresql' in name in project AgentTest" or "Find data source definitions" or "Find assets modified today in AgentTest" or "List data with classification PII" or "Search for columns with naming pattern 'orders'" or "Find data quality rules" or "List business terms" or "Search for assets in project AgentsDemo that are sourced from connection testConnName" or "Search for assets in project AgentsDemo that are from MDI testMDIName" | >=0.8.0 | >=5.2.1 | `metadata_management_and_governance` |
| `search_asset` | Searches for data assets based on a search prompt. | "I'm searching for assets about stocks in projects" or "Please search for data related to vehicles in projects" | >=0.1.4 | >=5.2.1 | `metadata_management_and_governance` |
| `get_asset_details` | Searches for details of a specific asset including owner name and email. | "Find details of asset TestAsset in TestCatalog catalog" or "Please search for total ratings of asset TestAsset in TestProject project"  or "Find asset attributes of asset TestAsset in TestCatalog catalog" or "Who is the owner of asset TestAsset in TestCatalog catalog?" | >=0.4.0 | >=5.2.1 | `metadata_management_and_governance` |
| `get_asset_details_for_assets` | Retrieves comprehensive metadata and details for multiple assets at once using the bulk API. More efficient than calling `get_asset_details` repeatedly. Returns per-asset details or error, plus `total_count`, `requested_count`, and `failed_count`. | "Get details for assets CustomerData, SalesRecords and Inventory in catalog Analytics" or "Fetch metadata for assets abc-123 and def-456 in project DataLab" | >=1.6.0 | >=5.2.1 | `metadata_management_and_governance` |
| `search_data_source_definition` | Searches for DSDs based on allowed filters of name, datasource type, hostname, port, and physical collection. | "Find DSDs with datasource type twitter" or "Find DSDs with database db1" or "Find DSDs with hostname localhost and port 0000" or "Find azure dsd" | >=0.4.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_containers` | Lists all available containers - catalogs, projects or spaces. | "List all catalogs" or "Show me all projects" or "List all catalogs and projects" or "Show me all available containers" | >=0.4.0 | >=5.2.1 | `metadata_management_and_governance` |
| `get_container` | Finds a specific container (catalog, project or space) by ID or name. | "Find catalog named CustomerData" or "Find project with ID abc-123-def" or "Find the Sales catalog" | >=0.4.0 | >=5.2.1 | `metadata_management_and_governance` |
| `search_connection` | Searches for connections based on allowed filters of container, connection name, data source type, or creator. | "Find all connections" or "Find connections with data source type twitter" or "Find connections with connection name test" or "Find connections created by user-123" | >=0.5.0 | >=5.2.1 | `metadata_management_and_governance` |
| `update_asset_metadata` | Updates asset metadata including name, description, privacy, tags, business terms, classifications, and related items. | "Update asset customer_data in catalog Analytics: set description to 'Customer master data', add tags 'PII'" or "For asset claims in catalog DataGovernance add business term 'Customer ID'" or "For asset orders in catalog 'Sales' add related asset 'account' from catalog 'AgentsTest'" | >=1.2.0 | >=5.4.1 | `metadata_management_and_governance` |

## Text to SQL Service

Tools for creating assets and generating queries from SQL.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `get_semantic_model` | Retrieves schema assets for text-to-SQL operations by accessing the semantic_automation API. Returns detailed schema information including asset metadata, column/property details, primary key indicators, foreign key relationships, data profiling information, and sample values when available. Takes a query and optionally container information (project or catalog), connections, DSD, and schema names as input. | "Find schema and assets to answer questions about mortgage applicants in project SAL-WithLLM-Enrichments" or "Get semantic model for customer data in catalog CustomerAnalytics" | >=1.2.0 | >=5.4.0 | `generative_ai` |
| `create_asset_from_sql_query` | Creates a new asset from a SQL query. | "Create an asset 'Kilmers actors' in project `project_id` using connection `connection_id` from 'SELECT * FROM schema.actors a WHERE a.surname = 'Kilmer';'" | >=0.1.4 | >=5.2.1 | `generative_ai` |
| `create_sql_query` | Generates a SQL query from a natural language question. Container is optional — scope the query to a project or catalog, or pass a connection UUID, data source definition UUID, or document library IDs instead. Supports optional `instructions` for additional guidance to the generation model. | "Find all films with rating R in project named Commercials" or "Find all actors with last name Kilmer from a project named Commercials" or "How many students attended Women's Soccer? Use connection <connection_uuid>" | >=0.1.4 | >=5.2.1 | `generative_ai` |
| `enable_container_for_text_to_sql` | Enables project or catalog for text to sql. | "Please enable project <project_name> for text to SQL" or "Enable text to SQL for my catalog <catalog_name> with project <project_name>" | >=0.2.0 | >=5.2.1 | `generative_ai` |
| `check_if_onboarding_job_is_completed` | Checks if onboarding job for project or catalog completed successfully | "Tell me if project <project_name> has been successfully onboarded for text to SQL?" | >=0.6.0 | >=5.2.1 | `generative_ai` |

## Workflow Service

Tools for managing data governance workflows and glossary entities.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `get_my_workflow_inbox_tasks` | Retrieve tasks from workflow task inbox for the current user. Returns tasks assigned to you or tasks you are candidates for in governance workflows. Displays tasks in a formatted table with task title, claimed status, assigned time, and due date with status indicators (normal, at risk, overdue). Use format='json' for raw task data or format='table' (default) for formatted output. | "Show me my workflow tasks" or "What tasks are in my inbox?" | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_workflows` | Retrieve workflows initiated by current user with two modes: Light mode (deep_dive=False, default) for basic workflow information, or Deep dive mode (deep_dive=True) for comprehensive analysis with task details, activity tracking, stalled detection, and assignee information. Shows workflow instances you have created/initiated with their current state and progress. This is different from get_my_workflow_inbox_tasks which shows tasks assigned to you by others. | "Show me workflows I've created" or "List my initiated workflows" or "What requests haven't moved in two weeks?" (use deep_dive=True, stalled_days=14) or "Who is assigned to my request for Business term X?" (use deep_dive=True, workflow_id) or "How many open requests do I have?" (use deep_dive=True, state='active') or "Show me all my completed requests" (use deep_dive=True, state='completed') | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_business_terms` | Returns a list of all business terms as objects of a data governance workflow with the artifact_id included. Use the draft parameter to retrieve business terms waiting for approval (draft=true) or published terms (draft=false). Always define the draft parameter based on whether the text refers to future approvals or existing artifacts. | "Find business terms for customer" (with draft=false) or "Show me pending business term approvals" (with draft=true) | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_business_terms_by_category` | Returns all published business terms belonging to a specific category. Resolves the human-readable category name to a category UUID automatically. When a description is also provided, ranks the results by BM25 similarity and returns the top N most relevant terms. Use when the user asks to list, browse, or find terms scoped to a particular category rather than by a keyword search. | "List all business terms in the Risk Management category" or "Show me terms under the Finance category" or "Which terms in the Customer category are about account identifiers?" or "Find terms in the Compliance category similar to 'data retention policy'" | >=1.5.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_data_classes` | Returns a list of all data classes as objects of a data governance workflow with the artifact_id included. Use the draft parameter to retrieve data classes waiting for approval (draft=true) or published classes (draft=false). Always define the draft parameter based on whether the text refers to future approvals or existing artifacts. | "Find data classes for PII" (with draft=false) or "Show me pending data class approvals" (with draft=true) | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_user_task_approval_data` | Returns user tasks in a data governance workflow for a specific artifact id along with the final state of the workflow to find out approvers in user task data. Always define the draft parameter: if the text refers to future approvals set it true, otherwise false. Use the formatted output in your answer. Requires artifact_id parameter. | "Show me the approval tasks for business term Customer Address" or "Who approved data class PII?" | >=0.7.0 | >=5.2.1 | `metadata_management_and_governance` |
| `get_artifact_activity` | Get the activity history (user tasks) of a glossary artifact from a workflow_id or task_id. Resolves the artifact_id internally, so the user never needs to provide it. Returns the activity history plus the resolved artifact_id, artifact_name, and artifact_type for follow-up calls to get_artifact_details or list_user_task_approval_data. Use draft=true for active workflows and draft=false for completed ones. | "Show me the activity history for workflow 12345" or "What happened on the artifact from task abc-def-123?" | >=1.8.0 | >=5.2.1 | `metadata_management_and_governance` |
| `get_artifact_details` | Retrieves detailed information about draft glossary terms or data classes, including version comparison between latest and previous drafts. Returns comprehensive details including short/long descriptions, relationships, data steward names (not just IDs), version IDs, states, and formatted UI URLs for both versions. Use this when you need to review draft artifact details before approval or compare changes between versions. | "Get details for draft business term Customer ID" or "Show me the details of draft data class Email Address" or "Compare versions of the Customer business term draft" | >=1.3.0 | >=5.2.1 | `metadata_management_and_governance` |
| `list_draft_artifacts` | Lists all draft business terms and/or data classes with their artifact IDs, version IDs, workflow states, and UI URLs. Use artifact_type='all' for both types, 'glossary_term' for business terms only, or 'data_class' for data classes only. Returns an overview of all artifacts currently in workflow. | "List all draft artifacts" or "Show me all draft business terms" or "What data classes are in draft state?" or "List all artifacts waiting for approval" | >=1.3.0 | >=5.2.1 | `metadata_management_and_governance` |
| `perform_workflow_task_action` | Performs actions on workflow tasks: claim (assign to yourself), complete (finish a task with optional publish/reject/delete outcome), or unclaim (release a claimed task). For claim and complete actions, required form properties are collected through elicitation. Use action="claim" to start working on a task, action="complete" to finish it, or action="unclaim" to release a previously claimed task. | "Claim task 12345" or "Complete workflow task 67890" or "Unclaim task abc-def-123" or following on a response from get_my_workflow_inbox_tasks "Claim this task" or "Complete this task" | >=1.0.2 | >=5.2.1 | `metadata_management_and_governance` |

## User Service

Tools for searching and retrieving users, user groups, and user roles.

| Tool Name | Description | Sample Prompt | pypi version | CPD version | Tool Group |
|-----------|-------------|---------------|-------------|-------------|------------|
| `search_user_groups_roles` | Unified tool to search and retrieve users, user groups, or user roles in watsonx.data intelligence. Enables AI agents to quickly find the right identity record by specifying the search type (user, group, or role) and an optional query. Uses intelligent fuzzy matching to find the best matches and returns results with confidence scores and match metadata. Works in both SaaS and CP4D environments (roles search is CP4D only). | "Find user jacob" or "Search for user with email jacob@ibm.com" or "List all users" or "Find group marketing" or "Search for analysts group" or "List all groups" or "Show me all user roles" (CP4D only) or "Find administrator roles" (CP4D only) | >=0.6.0 | >=5.2.1 | `metadata_management_and_governance` |

## Usage Guidelines

When using these tools:

1. Ensure you have the necessary permissions for the operation
2. Provide all required parameters as specified in the tool documentation
3. Handle any returned errors appropriately
4. For data product operations, follow the proper sequence (create → attach domain/contract → add delivery methods → publish)

## Multi-step Workflows

Some common multi-step workflows:

### Create a SQL View on a Catalog Table

Use `add_asset_to_project` to bring a catalog table into a project. Additionally, once the asset is in the project, you can also call `create_asset_from_sql_query` to create a SQL view on top of it using the connection that backs the table.

**Example prompts:**
- "Create a SQL view that shows only shipped orders from the sales_orders table"
- "I want to query customer_data from the Enterprise Catalog in my Analytics project"
- "Reference the inventory_master asset in the Supply Chain project so we can create SQL queries against it"

### Publish Asset from Project to Catalog

1. `search_asset` → Find the asset in the source project if you only know its name or need to confirm it exists
2. `publish_asset_to_catalog` → Publish the project asset to the target catalog using native platform publish behavior

Note: Use `publish_asset_to_catalog` when the source is a project and the destination is a catalog. This operation follows the platform publish flow rather than creating a simple copy.

### Create and Publish URL Data Product

1. `create_or_update_url_data_product` → Create a URL data product draft
2. `attach_business_domain_to_data_product` → Attach a business domain
3. `attach_url_contract_to_data_product` → Attach a URL contract
4. `publish_data_product` → Publish the data product

### Create and Publish a Restricted URL Data Product

Use `is_restricted=True` to require consumers to request access before they can subscribe. The calling user is automatically assigned as the access-request approver.

1. `create_or_update_url_data_product` → Create a restricted URL data product draft (set `is_restricted=True`)
2. `attach_business_domain_to_data_product` → Attach a business domain
3. `attach_url_contract_to_data_product` → Attach a URL contract
4. `publish_data_product` → Publish the data product

### Create and Publish Data Product from an asset in a container

Note: Container can be a catalog or a project.

1. `create_update_data_product_from_asset_in_container` → Create a data product draft from catalog/project
2. `attach_business_domain_to_data_product` → Attach a business domain
3. `attach_url_contract_to_data_product` → Attach a URL contract
4. `list_data_product_delivery_methods` → Find available delivery methods
5. `add_delivery_methods_to_data_product` → Add delivery methods
6. `publish_data_product` → Publish the data product

### Create and Publish a Restricted Data Product from an asset in a container

Use `is_restricted=True` to require consumers to request access before they can subscribe. The calling user is automatically assigned as the access-request approver.

1. `create_update_data_product_from_asset_in_container` → Create a restricted data product draft (set `is_restricted=True`)
2. `attach_business_domain_to_data_product` → Attach a business domain
3. `attach_url_contract_to_data_product` → Attach a URL contract
4. `list_data_product_delivery_methods` → Find available delivery methods
5. `add_delivery_methods_to_data_product` → Add delivery methods
6. `publish_data_product` → Publish the data product
