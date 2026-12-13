# ADR-001: Platform and relational data stack

Status: Accepted
Date: 13 December 2026

## Context

The assignment needs a typed browser application, a Python agent backend, relational procurement
records, exact transactions and a reproducible schema. One small team must be able to run it locally
and deploy it as a single service.

## Decisions

### FastAPI backend

- **Chosen approach:** FastAPI with Pydantic request/response models and dependency-based session and
  database scope.
- **Alternatives considered:** Flask with manual validation; Django with its larger integrated stack;
  Node-only backend.
- **Benefits:** Native async endpoints/SSE, generated OpenAPI in development, typed validation and a
  direct fit with the Python model/MCP ecosystem.
- **Trade-offs:** Long-running work still needs explicit ownership and cancellation; FastAPI does not
  provide a durable worker queue.

### React and TypeScript frontend

- **Chosen approach:** React with strict TypeScript and Vite.
- **Alternatives considered:** Server-rendered templates; Next.js; untyped JavaScript.
- **Benefits:** Clear stateful investigation workspace, typed API contracts, component tests and a
  static bundle that FastAPI can serve.
- **Trade-offs:** Separate Node tooling and client-state complexity. Server-side rendering was not
  needed for this authenticated operations interface.

### PostgreSQL relational database

- **Chosen approach:** PostgreSQL for cases, invoices, purchase orders, receipts, payments, runs,
  events, proposals, approvals and audit records.
- **Alternatives considered:** MongoDB/document storage; SQLite; an in-memory demo store.
- **Benefits:** Foreign keys, exact numeric types, row locks, transactions, advisory locks and RLS
  match the relational and authorization requirements.
- **Trade-offs:** Requires a database service and migrations. The free managed instance has limited
  storage/lifecycle and no managed backup.

### SQLAlchemy and Alembic

- **Chosen approach:** SQLAlchemy 2 models/sessions plus versioned Alembic migrations.
- **Alternatives considered:** Raw SQL throughout; another ORM; schema creation during application
  startup without migration history.
- **Benefits:** Typed domain mapping, explicit transaction boundaries and reproducible schema/grant
  changes locally and on Render.
- **Trade-offs:** ORM/session lifecycle and migration ordering require care. Security grants and RLS
  still need explicit SQL in migrations.

## Consequences

The API, UI and schema can evolve independently while retaining one deployment. PostgreSQL is an
operational dependency, and the single-service design does not remove the need for explicit
transactions, migrations or failure recovery.
