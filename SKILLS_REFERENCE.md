# MCP Skills

This document provides a comprehensive list of all Model Context Protocol (MCP) skills available in the Data Intelligence MCP Server and instructions on how to use them. These skills are modular, reusable capabilities, that will provide AI agents with specialized instructions to perform specific tasks.

## Table of Contents
- [MCP Skills](#mcp-skills)
  - [Table of Contents](#table-of-contents)
  - [Where to Get the Skills](#where-to-get-the-skills)
    - [Option 1: Direct Download (skills.zip)](#option-1-direct-download-skillszip)
    - [Option 2: From PyPI Package](#option-2-from-pypi-package)
    - [Option 3: From GitHub Repository](#option-3-from-github-repository)
  - [How to Use MCP Skills](#how-to-use-mcp-skills)
    - [Claude Desktop](#claude-desktop)
    - [IBM BOB](#ibm-bob)
    - [VS Code Copilot](#vs-code-copilot)
  - [Available Skills](#available-skills)
    - [Metadata Onboarding and Enrichment Skill](#metadata-onboarding-and-enrichment-skill)
    - [Data Product Creation Skill](#data-product-creation-skill)
    - [Data Lineage Skill](#data-lineage-skill)
    - [Metadata Import Skill](#metadata-import-skill)
    - [Data Quality Skill](#data-quality-skill)
    - [Data Quality Remediation Skill](#data-quality-remediation-skill)
    - [Curate Glossary Skill](#curate-glossary-skill)
    - [Workflow Skills](#workflow-skills)


## Where to Get the Skills

The skills are shipped with the Data Intelligence MCP Server and can be accessed in multiple ways:

### Option 1: Direct Download (skills.zip)

You can directly download the pre-packaged skills archive from the GitHub repository:

**Download Link:** [skills.zip](https://github.com/IBM/data-intelligence-mcp-server/skills.zip)

**How to Use:**

1. **Download the skills.zip file** from the link above
2. **Extract the archive** to your desired location
3. **Use the extracted skills folder** based on your client requirements (see [How to Use MCP Skills](#how-to-use-mcp-skills) section below)

This is the quickest way to get started with the skills without installing the full package or cloning the repository.

### Option 2: From PyPI Package

If you have installed the MCP server via PyPI:

```bash
pip install ibm-watsonx-data-intelligence-mcp-server
```

You can use the included setup command to copy the skills folder to your desired location:

```bash
wxdi-setup-skills
```

**Skills Location in Package:**
- The skills are bundled with the PyPI package at: `site-packages/skills/`
- After running `wxdi-setup-skills`, you can specify any location to copy them to

### Option 3: From GitHub Repository

You can also download the skills directly from the GitHub repository:

**Repository URL:** [https://github.com/IBM/data-intelligence-mcp-server](https://github.com/IBM/data-intelligence-mcp-server)

**Skills Location:** `skills/` directory in the root of the repository

**How to Download:**

1. **Clone the entire repository:**
   ```bash
   git clone git@github.com:IBM/data-intelligence-mcp-server.git
   ```

2. **Navigate to the skills folder:**
   ```bash
   cd data-intelligence-mcp-server/skills
   ```

3. **Copy the skills folder to your desired location** based on your client requirements (see [How to Use MCP Skills](#how-to-use-mcp-skills) section below)

---

## How to Use MCP Skills

### Claude Desktop

In order to use the Data Intelligence skills with Claude Desktop:

- Navigate to the `Customize` tab in the sidebar of Claude Desktop.

- Click on `Skills` icon

- Click on the `+` button -> `Create Skill` -> `Upload a skill`

- Drag and drop or navigate and open the `SKILL.md` file of the skill you would like to use from the `skills` folder in `data-intelligence-mcp-server`

- The skill is now available to use in the chat.

  - You can invoke the skill by using the `/` command and selecting the skill from the list. Example: `/onboard-and-enrich`

  - Claude will also invoke the skill automatically if it detects that the user is asking a question related to the skill.

### IBM BOB

In order to use the Data Intelligence skills with IBM BOB:

- Copy the `skills` folder located in `data-intelligence-mcp-server` to your `.bob` directory. You can find the `.bob` directory in your workspace in IBM BOB IDE. The following directory structure is expected:
  ```
  .bob/
  |---- skills/
  |     |---- skill 1
  |     |     |---- SKILL.md
  |     |---- skill 2
  |     |     |---- SKILL.md
  |     |---- skill 3
  |     |     |---- SKILL.md
  ...
  ```

- The skill is now available to use in the chat in the `Advanced` mode.

  - You can invoke the skill by sending the `use_skill` command followed by the skill name in the chat. Example: `use_skill onboard-and-enrich`

  - IBM BOB will also invoke the skill automatically if it detects that the user is asking a question related to the skill.

- Ask IBM BOB `"What skills do you have?"` to see the list of available skills.

### VS Code Copilot

In order to use the Data Intelligence skills with VS Code Copilot:

- To use the skill as a project skill, copy the `skills` folder located in `data-intelligence-mcp-server` to your `.github` ot `.agents` directory. You can find the `.github` or `.agents` directory in your workspace in VS Code. The following directory structure is expected:
  ```
  .github/ or .agents/
  |---- skills/
  |     |---- skill 1
  |     |     |---- SKILL.md
  |     |---- skill 2
  |     |     |---- SKILL.md
  |     |---- skill 3
  |     |     |---- SKILL.md
  ...
  ```
  - **NOTE**: The above steps are to use the skill as a project skill limited to your workspace. If you want to use the skill globally as a personal skill, you can copy the `skills` folder to the global directory `~/.copilot/skills` or `~/.agents/skills/`.
- The skill is now available to use in the chat.

  - You can invoke the skill by using the `/` command and selecting the skill from the list. Example: `/onboard-and-enrich`

  - Copilot will also invoke the skill automatically if it detects that the user is asking a question related to the skill.

## Available Skills

### Metadata Onboarding and Enrichment Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| onboard-and-enrich | Walks user through executing a metadata onboarding, data cataloging and metadata enrichment workflow starting from project setup to connection configuration to metadata import and finally metadata enrichment | "Onboard our Postgres sales database" or "I want to enrich the data I already imported last week" or "Set up a new project for the Finance team and enrich their IBM DB2 data" | >=0.9.0 | TBD |

### Data Product Creation Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| data-product-creation | Guides user through creating and publishing data products in IBM watsonx.data intelligence (Data Product Hub) using a file-based specification approach. Creates JSON specification files for review and refinement before batch-submitting to DPH, enabling version control, collaboration, and reusability | "Create a data product from our customer database" or "Publish the sales dataset as a data product" or "I want to share this data as a product" or "Set up a data product for marketing analytics" | >=0.9.0 | TBD |

### Data Lineage Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| lineage | Guides users through exploring upstream/downstream data lineage and historical lineage changes via a 3-phase workflow: asset identification → lineage graph traversal → historical version comparison. Handles both direct lineage search and catalog-first lookup with ID conversion | "Show lineage for CUSTOMER_360" or "What feeds into the sales table?" or "Trace the customer_data asset in AgentTest project" or "What would break if we changed this table?" or "Where does this data come from originally?" or "Has anything changed in the pipeline since last month?" | >=1.1.0 | TBD |

### Metadata Import Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| metadata-import | Guides users through importing asset metadata and/or lineage from a data source via a guided workflow: data source definition identification → connection selection → project setup (conditional, copies catalog connections into a project) → goal selection (assets, lineage, or both) → connection technology check and advanced options → discovery scope → lineage scope → external files → metadata import creation and run. Users can start from any phase, and the skill also supports updating an existing metadata import (description, discovery scope, tags, import type, reimport and import options) | "Import metadata from our PostgreSQL database" or "Scan my Azure SQL datasource for lineage" or "Create a metadata import for the Finance connection" or "Import assets and lineage for my Snowflake data" or "Update the scope of my metadata import" or "Change the description of metadata import X" | >=1.8.0 | TBD |

### MDI Job Control Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| mdi-job-control | Guides users through pausing, resuming, or cancelling an active metadata import job run via a 3-phase workflow: intent detection → project/MDI resolution → action confirmation and execution using the unified pause_resume_or_cancel_mdi_job_run tool | "Pause my metadata import job" or "Resume the import I paused earlier" or "Cancel the running MDI job in my project" or "Stop the import job for the Finance MDI" | >=1.5.0 | TBD |

### Data Quality Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| data-quality | Guides users through the full data quality lifecycle: running DQ pipelines (via MDE jobs with objectives `analyze_quality`, `dq_gen_constraints`, `dq_sla_assessment`, and `profile`), monitoring results against SLA rules, creating new SLA rules, and visualising scores via Mermaid charts. Covers project setup, connection configuration, metadata import, and DQ enrichment execution across four phases: intent detection → project setup → metadata import (conditional) → DQ enrichment and monitoring | "Generate a DQ pipeline for my sales data" or "Run data quality checks on my Postgres tables" or "How good is my data?" or "Validate my tables and score completeness" or "Analyze data quality for the tables in my BANK database" or "Create SLA rules for my datasets" or "Monitor data quality against defined SLAs" | >=1.5.0 | TBD |

### Data Quality Remediation Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| data-quality-remediation | Automatically remediates data quality and contract violations by fetching a GitHub issue and applying the appropriate fix path for each violation detected. Supports three paths: **Schema Drift (dropped column)** — updates the ODCS contract via the Data Product Exchange or Contract Direct API to remove the dropped column and referencing quality rules; **Remediation Plan** — generates and executes a Python script that fetches the dataset via CPD Data Flight and applies column-level data fixes (e.g. imputation) directly to the source database; **General DQ/Contract Violation** — locates and patches the producer code, generates a data migration script, and opens a pull request. Handles multi-violation issues, child issue resolution, user confirmation at each step, and posts outcome comments back to GitHub | "Remediate the data quality violation in issue #42" or "Fix the ODCS schema drift in this GitHub issue" or "Apply the remediation plan from this contract violation issue" or "Fix the dropped column violation" or "Run the data quality fix for our sales table" | >=1.7.0 | TBD |

### Curate Glossary Skill

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| curate-glossary | Guides users through an interactive, step-by-step workflow for curating glossary terms from IBM Knowledge Catalog. Supports three curation modes — Definitions (generate or update term descriptions), PI/SPI Classification (classify personal and sensitive personal information), and Translations (translate term descriptions into a target language). Orchestrates the full pipeline via `glossary_curator`: selecting a category, choosing a project, picking a curation type, running parallel sub-agent chunks, and importing the results back into the catalog | "I want to work on my glossary" or "Add definitions to my glossary terms" or "Translate my glossary to French" or "Classify personal information in my glossary" or "Enrich glossary terms in the Finance category" or "Update definitions for terms in Risk Management" | >=1.7.0 | TBD |

### Workflow Skills

Skills that activate automatically during data governance workflow tasks. They assist data stewards in evaluating and approving glossary artifacts such as business terms and data classes.

| Skill Name | Description | Sample Prompts | pypi version | CPD version |
|-----------|-------------|---------------|-------------|-------------|
| business-term-evaluation | Loads on demand when a data steward claims a business-term publication task. Evaluates wording quality (clarity, jargon, accessibility) and ontological fit (category alignment, clash detection against existing terms using BM25 similarity). Includes a Security Protocol block to prevent context poisoning from untrusted draft content. | "Should I approve this term?" or "Evaluate this business term" or "Review this term for approval" or "Check if this term is good" or "Is this term ready?" or "What do I need to know before approving?" | >=1.6.0 | TBD |
| data-class-evaluation | Activates when a data steward claims a data-class publication task. Evaluates column-oriented data classes for global name uniqueness, description clarity, column-scope fingerprint quality, data-quality violation readiness, and sensitivity or likely PII exposure. Java and JavaScript classifier rules are out of scope for this first stage. | "Evaluate this data class" or "Review this data class for approval" or "Check the Global Location Number data class" or "Assess this data class" or "Is this data class ready to approve?" | >=1.6.0 | TBD |

