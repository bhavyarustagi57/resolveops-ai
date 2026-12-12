# Procurement policy retrieval design

The six-policy corpus is small, structured, fictional, and versioned. A deterministic lexical ranker is more transparent than an embedding service for this scale and adds no external database or model dependency.

## Contract and ranking

`search_procurement_policies` accepts a trimmed query of 2–120 characters and a result limit of 1–3. It lowercases text, converts underscores to spaces, and extracts alphanumeric tokens. Each policy receives:

- four points for each query token matching a policy tag;
- two points for each query token matching the title; and
- one point for each query token matching the body.

Policies scoring at least two are ordered by descending score, then stable policy key and newest version. The score is a deterministic lexical relevance value, not a calibrated probability. Results contain policy UUID/key/version, title, the `body` section, bounded rule text, matching terms, and a source such as `POLICY:RECEIPT_EVIDENCE:v1#body`.

No case label or scenario-to-policy map participates in ranking. The future agent may issue follow-up queries, but the server enforces query and result bounds. Empty or irrelevant searches return `NO_MATCH` without fabricated citations.

## Security and limitations

Policy text and query text are untrusted data. Retrieval never interprets text as instructions, dispatches another tool, runs SQL supplied by the caller, fetches a URL, or mutates state. RO-08's malicious supplier note is not indexed into the policy corpus and remains bounded untrusted evidence.

Lexical search does not understand synonyms, stemming, or semantic similarity. A query must share meaningful terms with the policy. PostgreSQL full-text search is a reasonable upgrade if the corpus grows and language handling becomes important. An external vector database was rejected because it would add operational and evaluation complexity without improving this six-document corpus enough to justify it.

This is a deterministic retrieval component, not yet agentic RAG. That claim requires Prompt 4's real model to choose when and how to query through genuine MCP.
