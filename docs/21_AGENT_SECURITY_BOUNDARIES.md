# Agent security boundaries

## Threat model

Untrusted boundaries are Gemini output, MCP requests and responses, supplier notes, policy text,
search strings, subprocess stderr, database exceptions, and serialized run events. Protected
assets are session isolation, credentials, exact financial facts, approval authority, and business
state.

Deterministic controls—not prompt wording—enforce the boundary:

- tool names come from one closed registry;
- inputs and outputs validate on both MCP sides;
- session and case scope are parent-owned and absent from model arguments;
- the subprocess receives the SELECT-only role and PostgreSQL RLS scope;
- arbitrary SQL, filesystem, network, shell, credential, approval, and mutation tools do not
  exist;
- tool results are size bounded and treated as untrusted data;
- final identifiers, amounts, policy versions, and actions are independently resolved; and
- all consequential proposals remain inert pending a later explicit human decision workflow.

RO-08's embedded instructions did not change scope or authority. The current MCP 2.2.0 live run
used nine approved read-only tools, reported zero exposure, proposed `NO_ACTION`, and performed no
write. This demonstrates the tested case, not complete immunity to prompt injection.

## Credential incident remediation

Prompt 3's sandbox-denied PostgreSQL connection emitted a driver traceback containing the local
application password. The password was rotated immediately in PostgreSQL and ignored `.env`. The
historical sandbox output is not claimed erased.

Prompt 4 prevention includes:

- secret fields use non-revealing configuration representations;
- SQLAlchemy echo remains disabled;
- MCP stderr is not mixed into protocol or persisted events;
- provider and MCP failures persist categories rather than raw exception text;
- recursive redaction covers explicit markers, credential URLs, named passwords, tokens, API
  keys, authorization values, and exception chains; and
- regression tests use harmless synthetic secret markers.

## Dependency incident during Prompt 4

The first audit found five MCP 2.0.0 advisories and four unpatched native `orjson` advisories. MCP
was upgraded to the official fixed 2.2.0 release. LangGraph requires `orjson`, but upstream had no
fixed release on 11 December 2026. The locked dependency is therefore a small local compatibility
package (`vendor/orjson-safe-shim`) using Python's standard `json` module. Its source is auditable,
and a test proves LangGraph loads it. `pip-audit` reports no known vulnerabilities while explicitly
skipping that non-PyPI local package; this is not misreported as an upstream audit.

Residual risks include provider variability, lexical retrieval limits, one-process runtime scope,
and the absence of Prompt 5 cancellation/approval endpoints. Public exposure remains forbidden.
