# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Short guides to the LDF text format, appended to the descriptions of the lineage tools
that return it, so the model knows how to read the lineage_graph field.

The LDF output already contains a LEGEND section that expands the section abbreviations,
so the guides only explain semantics that the legend does not."""

LDF_GRAPH_GUIDE = """
HOW TO READ THE lineage_graph FIELD (LDF, Lineage Data Format):
Every asset is a node with a short alias (N1, N2, ...) and all sections refer to nodes by alias. Names can repeat across nodes, aliases never do.
- E: "N1>N2,N3" means data flows from N1 to N2 and N3: N1 is upstream of N2 and N3, and N2 and N3 are downstream of N1. EP: "*>* etype=direct" is the default edge type, and a line like "N1>N2 etype=summary" overrides it.
- ID: "N4=<asset id>" is the id to pass to other tools.
- HP: hierarchy from the root down, segments are <id>:<name>:<type> separated by "|". The LAST segment is the direct parent (for a column, its table). Use it to tell apart nodes that share a name.
- NDEF: tokens that every node has unless its own line says otherwise. A token missing from a node line is inherited from NDEF, so it does not mean the node has none.
- flags is a bitmask: 1 deduced, 2 produced by a transformation, 4 operational, 8 temporary.
- START is the alias of the first node listed. It is not necessarily the asset you asked about; find it through NAME:, ID: and HP:.
To test whether A reaches B, get the graph of A with hop_down, or the graph of B with hop_up. A graph fetched upstream of A only shows what feeds A, so finding B in it means B reaches A, not that A reaches B.
To list the upstream nodes of N7, take the source of every E line whose target list contains N7 and repeat for each of them to go further."""

LDF_SEARCH_GUIDE = """
HOW TO READ THE lineage_graph FIELD (LDF, Lineage Data Format):
Every matching asset is a node with a short alias (N1, N2, ...) and all sections refer to nodes by alias. Names can repeat, aliases never do. There are no edges.
- ID: "N4=<asset id>" is the id to pass to other tools.
- HP: hierarchy from the root down, segments are <id>:<name>:<type> separated by "|". The LAST segment is the direct parent (for a column, its table). Use it to tell apart assets that share a name.
- NDEF: tokens that every node has unless its own line says otherwise. A token missing from a node line is inherited from NDEF, so it does not mean the node has none."""
