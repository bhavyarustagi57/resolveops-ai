# AI assistance disclosure

ResolveOps AI was developed with substantial AI assistance. This disclosure is intended to make the
development process understandable rather than to imply independent authorship of every line.

## AI-assisted work

AI tools supported:

- requirements decomposition, phased planning and scope tracking;
- architecture discussion and trade-off analysis;
- Python, SQL, TypeScript, React, Docker and documentation implementation;
- debugging of provider retries, structured-output validation, financial semantics, MCP startup,
  cancellation metrics and lifecycle presentation;
- test design, deterministic fixtures, security boundary review and regression execution;
- evaluation framework preparation, evidence consolidation and technical writing; and
- interview-question preparation and explanation formats.

The [development journal](DEVELOPMENT_JOURNAL.md) records concrete AI-assisted mistakes and their
corrections. Examples include an initially elevated managed MCP credential, contradictory
structured-output instructions, a flat financial validator that conflicted with typed findings,
missing cancellation metrics in fallback paths and documentation that lagged the deployed state.

## Owner-operated work and decisions

The owner:

- authorized commits, pushes, public repository creation, cloud resources, migrations and exact
  deployments at explicit checkpoints;
- entered and managed production secrets outside chat and Git;
- made production configuration and security-containment decisions;
- personally executed the Phase 3, Phase 6 and Phase 8 manual acceptance checks and reported their outcomes;
- approved or rejected proposed corrective scopes before implementation;
- reviewed implementation, diagnostic, deployment and evaluation reports; and
- retained responsibility for the candidate-owned demonstration video and final submission.

This does not claim the owner manually typed or independently designed implementation that was
AI-assisted. Manual acceptance testing is also not substituted by automated agent activity.

## Verification boundaries

- Automated tests were executed against the repository and reported with exact denominators.
- Mock-provider evaluation proves deterministic contracts, not live Gemini accuracy.
- Live/provider and production claims use retained traces or owner observations; unavailable metrics
  are not estimated.
- Phase 3, Phase 6 and Phase 8 each have 30/30 owner-operated acceptance. The final Origin and
  hourly-quota checks were completed in Phase 8 and remain distinct from automated evidence.
- The disclosed Browser B session remains unrevoked.

## Applicant responsibility

The applicant is responsible for understanding and explaining the architecture, source code,
security boundaries, test evidence, limitations and trade-offs. AI assistance does not transfer
accountability for correctness or justify unsupported claims. Any final submission should be made
only after the applicant reviews the source and can defend the decisions in their own words.
