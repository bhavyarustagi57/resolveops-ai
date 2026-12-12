# Implementation roadmap

| Phase | Prompts | Delivery and exit |
| --- | --- | --- |
| 1 | 1 | Product, requirements, architecture, initial repository, environment checks |
| 2 | 2–3 | Start PostgreSQL, resolve dependency locks, build migrations and auth-scoped data access, add eight synthetic fixtures, reconcile amounts, expose case/evidence API, run provider and hosting feasibility checks early |
| 3 | 4–5 | Wire native tool selection, LangGraph, real MCP, streaming, server-side cancellation and approval transactions. Ship minimal browser interface. **30 localhost manual tests.** |
| 4 | 6–7 | Operations dashboard, comparison tables, findings, audit and metrics. Integrate and verify accessible layouts. |
| 5 | 8 | Harden quotas, session isolation, prompt-injection handling, recovery, observability, and parallel-request behavior. |
| 6 | 9 | Deploy with authorization, run external smoke checks and verify persistence. **30 public deployment manual tests.** |
| 7 | 10–11 | Publish evaluation evidence and complete the README, limitations, decision records, AI disclosure, and interview preparation. |
| 8 | 12 | Audit final source and configuration, deployment and submission links. **30 final production manual tests.** |

Targets in IST from the project brief: working public deployment by 13 December 2026, internal submission by 4:00 p.m. on 15 December. See assignment requirements for the official deadline. Address model access, database startup, and deployment-account readiness as early as possible. No subsequent prompt starts automatically. The candidate owns recording and submitting the demo video.
