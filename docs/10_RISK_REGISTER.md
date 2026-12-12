# Risk register

| Risk | Impact | Mitigation and decision point |
| --- | --- | --- |
| Provider capacity or model lifecycle interrupts live calls | Critical for live agent and evaluation | Authentication and model discovery succeeded. Gemini 3.8/3.7 returned temporary 503 capacity errors and 2.5 returned a retirement 404. `gemini-3.5-flash-lite` then completed the native tool/result/structured-output round trip with usage and latency evidence. Pin the verified model, retain the failed attempts, use bounded retries, and require operator approval for spend. |
| Local PostgreSQL becomes unavailable | High for backend integration | Dedicated PostgreSQL 17.12 is healthy on localhost:5433, migrations and SQL queries passed, and no AgentScope service was changed. Recheck Docker health before development. |
| Thin or scripted model behavior | Critical | Contrast live case traces with different tool choices. Retain failures and preserve actual MCP traces. |
| Embedded instructions or cross-session evidence | Critical | Read-only tool context, server-side scope, composite FKs, strict schemas and isolated browser tests. |
| Stale or duplicate approval | Critical | Version binding, locked atomic transactions and idempotent decisions. Verify races and retries. |
| Model latency, retries and public abuse | High | Deadline, usage caps and controlled retry. The Phase 2 API is local and read-only; public rate limiting and bounded concurrency remain mandatory before deployment. Require measured stable smoke runs. |
| Free hosting inactivity/expiry | High | Measure external cold starts, track expiry, record costs and request approval before upgrading if needed. |
| Streaming disconnect or process interruption | High | Resume from numbered events, database stop flag and restart recovery. Keep decision transactions independent of connection lifetime. |
| Reconciliation ambiguity | High | Require valid line links and currency. Use exact decimal arithmetic and surface missing evidence. |
| Deterministic tools mistaken for an agent or MCP | High for assignment credibility | Label Prompt 3 artifacts as deterministic, keep MCP/model selection incomplete, and require real initialize/discovery/call traces in Prompt 4. |
| Lexical policy retrieval misses synonyms | Medium | Publish exact scoring and no-match behavior. Keep the interface stable and consider PostgreSQL full-text search only if the corpus grows. |
| Windows path, launcher and subprocess differences | Medium | Use python directly, invoke npm.cmd if required, use a local environment and verify both Windows and Linux container behavior. |
| Compressed timeline or delayed manual gate | High | Keep one service and eight fixtures. Prioritize testable vertical slices, track external prerequisites in Phase 2, and retain all three human gates. |
| Assignment or configuration leaked through Git | High | Ignore reference PDFs and real env files. Verify prospective tracked files, and review before publishing. |
| MCP or transitive serialization vulnerability | High | Upgrade MCP from 2.0.0 to 2.2.0. Replace the reachable, unfixed native `orjson` dependency with the locked local stdlib compatibility package, test its import through LangGraph, and state that `pip-audit` skips the non-PyPI package rather than calling it upstream-audited. |
| Provider response schema is stricter than local JSON Schema | Medium | Send Gemini a reduced structural schema while keeping strict Pydantic, evidence, money and proposal validation authoritative on the server. Permit one bounded repair and fail closed after it. |
| Model recommends an evidentially inappropriate action | Critical | Resolve proposed categories against deterministic eligibility rules. This rejected an early RO-08 hold recommendation; the final live run produced no proposal and changed no business state. |
| In-process task ownership diverges across API workers | Critical | Enforce and document exactly one Uvicorn worker. Startup marks abandoned active runs interrupted. Move to a durable queue before horizontal scaling. |
| Cancellation cleanup raises after task cancellation | High | Cancellation intent wins over cleanup exceptions, the manager persists a final cancelled event, and live RO-05 plus regression tests verify no proposal or write. |
| Browser misses a terminal SSE event | High | Subscribe to normal, cancelled, failed and interrupted terminal types, reload durable run state, and de-duplicate sequence IDs. A live missed-cancel defect was corrected and retested. |
| Local compatibility package mistaken for audited upstream `orjson` | Medium | Keep its API surface narrow, test JSON behavior on the supported platform, and state that `pip-audit` skips the non-PyPI package. Linux container verification remains a deployment gate. |
