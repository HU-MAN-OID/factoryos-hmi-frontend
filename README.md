# FactoryOS ENT.IEDP.UX — Senior Full Stack Engineer Take-Home Assignment

**Position:** Senior Full Stack Engineer  
**Subsystem:** `ENT.IEDP.UX` — Platform User Interfaces and Portals  
**Format:** Take-home assignment  
**Suggested timebox:** 6–8 hours for the Core scope  
**Language:** English  
**AI tools:** Allowed, with mandatory defense/discussion during the follow-up interview

---

## 1. Context

FactoryOS is a distributed, multi-level industrial enterprise management platform aligned with IEC 62264 / ISA-95 principles.

`ENT.IEDP.UX` is the platform UI and portal capability for FactoryOS. It provides platform administration UI, service catalog UI, developer portal, ops/SRE portal, platform status views and a shared industrial UX framework. It is **not** a business application UI and **not** an OT control HMI.

In this assignment you will build a compact vertical slice of a platform UX surface for monitoring a BPMN Execution Engine. The goal is to visualize the execution of a BPMN process instance, receive soft-real-time updates, expose role-aware actions, and submit command intents through a safe backend path.

---

## 2. Assignment goal

Build a small but architecture-revealing **BPMN Execution Monitor**:

```text
React / TypeScript UI
  → Envoy UX Gateway / BFF boundary, conceptual or config fragment
  → FastAPI UX Backend Service
  → mocked BPMN Execution Engine / platform read model
```

The monitor should allow a Platform Operator, Supervisor or Viewer to:

1. see a list of relevant platform services;
2. inspect service health and recent events;
3. select a BPMN process instance;
4. render the BPMN diagram;
5. highlight current execution state on the diagram;
6. receive updates through WebSocket using a snapshot + delta model;
7. submit safe command intents such as diagnostics request or incident acknowledgment;
8. see command status and audit evidence produced by the backend.

The assignment is intentionally small. We are not looking for a full workflow product, a production IAM stack, a real BPMN engine, a real PLC/SCADA connector or Kubernetes deployment. We are looking for senior-level judgment, clean boundaries, safe contracts and a working vertical slice.

---

## 3. Architectural invariants you MUST respect

These are non-negotiable. Violating them is a negative signal.

1. **UI is not an authority layer.** UI gating is cosmetic. Authorization, policy checks, command admission and audit MUST happen on the server side.
2. **No direct Browser → OT path.** Do not create Browser → PLC, Browser → raw OPC UA, Browser → raw MQTT/Sparkplug, Browser → SCADA/DCS internal endpoint or Browser → safety/interlock path.
3. **L3–L4 only.** This task is about a platform portal and soft-real-time process visibility. Hard real-time control is out of browser/backend scope.
4. **Contract-first.** Use the supplied OpenAPI contract or evolve it explicitly. Write operations MUST include an `Idempotency-Key`; requests SHOULD carry `X-Correlation-Id`.
5. **Realtime is soft-real-time.** Use snapshot + delta, reconnect handling and reasonable throttling/conflation. WebSocket is not a fieldbus.
6. **Offline is not autonomous authority.** You MAY demonstrate offline drafts or local cached view state, but offline command execution MUST NOT be treated as authoritative.
7. **Security is server-side.** Production would use OIDC/OAuth2 with BFF-held tokens. For this task, use a mock role/session mechanism, but keep the production boundary in mind.
8. **Accessibility matters.** The UI SHOULD be keyboard-friendly and screen-reader-aware for the main flows.

---

## 4. Scenario

A Platform Operator opens the FactoryOS Ops Portal and monitors the `ENT.IEDP.XAC.BPMN-ENGINE` service. A process instance named **Prefab Wall Panel — Production Preparation** is running. The process includes tasks such as order validation, material availability check, quality gate preparation, and dispatch preparation.

During execution, the engine emits events:

```text
process_started
activity_started
activity_completed
gateway_evaluated
incident_raised
command_requested
command_accepted
command_rejected
command_completed
```

The UI must render the BPMN diagram and overlay execution status. If an incident appears, a user with the `supervisor` role may submit an `ACKNOWLEDGE_INCIDENT` command intent. A user with the `operator` role may submit `REQUEST_DIAGNOSTICS`. A `viewer` must not be able to submit sensitive actions even if they manipulate the UI.

---

## 5. Provided scaffold

The repository scaffold contains:

```text
api/openapi.yaml                 REST/OpenAPI contract for the UX BFF
api/asyncapi.yaml                WebSocket message contract
mock-data/services.json          sample platform services
mock-data/processes.json         sample process definitions and instances
mock-data/process_instance_snapshot.json
mock-data/audit_events.json
mock-data/bpmn/order-assembly-v1.bpmn
gateway/envoy.yaml               conceptual Envoy route/filter baseline
backend/mock_server.py           optional FastAPI mock server
backend/requirements.txt
docs/ADR_TEMPLATE.md
docs/ARCHITECTURE_TEMPLATE.md
docs/SUBMISSION_CHECKLIST.md
frontend/README.md               suggested frontend setup notes
```

You MAY use the mock server as-is, extend it, or replace it with your own FastAPI implementation. If you replace it, keep the external API compatible or explain contract changes in your ADR.

---

## 6. Functional requirements

### 6.1. Core requirements — MUST fit the 6–8 hour timebox

#### Frontend — React + TypeScript

Your frontend MUST implement:

1. **Application shell**
   - clear layout with navigation/sidebar/header;
   - current user/role display based on mock session;
   - environment/site indicator, for example `tenant-a / plant-01`.

2. **Service list and service detail**
   - show services from `GET /api/services`;
   - show status, health, freshness timestamp and severity;
   - show recent service events.

3. **BPMN execution view**
   - show process instance list or at least one selectable process instance;
   - render BPMN XML from the API or scaffold data;
   - overlay node states: `pending`, `active`, `completed`, `failed`, `incident`, `skipped`;
   - show token/activity status in a side panel or inspector.

4. **Realtime updates over WebSocket**
   - connect to `/ws/execution/{instance_id}` or equivalent;
   - process an initial `snapshot` message;
   - apply `delta` messages to the local UI state;
   - handle disconnect/reconnect visibly;
   - avoid routing every raw event through top-level React state if you simulate high-frequency updates.

5. **Role-aware actions**
   - display available actions according to the current mock role;
   - submit command intent through backend API only;
   - show accepted/rejected command status and audit reference;
   - demonstrate that frontend gating is not the only protection.

6. **Loading, empty and error states**
   - loading skeleton/spinner or equivalent;
   - empty process/event state;
   - API error state;
   - WebSocket disconnected/degraded state.

7. **Basic accessibility**
   - keyboard-accessible main interactions;
   - accessible labels for action controls;
   - meaningful status text not relying on color alone.

#### Backend — FastAPI UX BFF

Your backend MUST implement or extend:

1. REST endpoints compatible with `api/openapi.yaml`.
2. Pydantic/request validation for all external DTOs.
3. Server-side role/scope validation for command intents.
4. Idempotency handling for write operations using `Idempotency-Key`.
5. Correlation propagation using `X-Correlation-Id` or generated fallback.
6. Audit event generation for accepted and rejected commands.
7. A WebSocket endpoint that sends snapshot + delta messages.
8. Structured errors, preferably Problem Details-compatible.

#### Envoy / UX Gateway boundary

You MUST provide either:

- a working Envoy config in Docker Compose; or
- a clear Envoy config fragment plus explanation in `ARCHITECTURE.md`.

It SHOULD show where the following concerns belong:

```text
TLS termination / mTLS upstream
CORS
security headers
JWT or session validation placeholder
ext_authz placeholder
rate limiting placeholder
/api/* routing to FastAPI
/ws/* WebSocket upgrade routing
request/correlation ID propagation
```

#### Tests

You MUST include:

1. backend API tests;
2. frontend component or integration tests;
3. at least one authorization/security test, for example viewer cannot submit `ACKNOWLEDGE_INCIDENT`;
4. at least one realtime behavior test or documented test approach.

### 6.2. Stretch requirements — NICE to have

You MAY implement one or more:

1. use `bpmn-js`, SVG, Canvas or another justified renderer for diagram overlays;
2. implement a small stream store with event conflation and render-rate control;
3. implement offline draft queue for low-risk command drafts, with clear “not submitted / not authoritative” state;
4. add OpenTelemetry-style trace IDs in logs and UI diagnostics;
5. add a tiny GraphQL read projection for aggregated BPMN instance view;
6. add WebGL/three.js visualization for a compact process topology view;
7. add PWA installability and controlled cache of static shell only;
8. add Docker Compose for frontend + backend + Envoy;
9. generate TypeScript API types from OpenAPI.

---

## 7. Non-functional requirements

### 7.1. Security

Your solution MUST:

- enforce role/action authorization on the backend;
- require `Idempotency-Key` on command-intent endpoints;
- avoid storing long-lived tokens or secrets in browser storage;
- avoid hard-coded production secrets;
- validate all command payloads on the server;
- return safe error messages without stack traces;
- keep command execution as a simulated intent, not a direct action against OT/control systems.

Your solution SHOULD:

- include a CSP/security headers note or Envoy configuration fragment;
- use `X-Correlation-Id` in logs and responses;
- explain how OIDC/OAuth2+BFF-session would replace the mock role header in production.

### 7.2. Performance and realtime

Your solution SHOULD:

- keep the UI responsive during WebSocket updates;
- implement snapshot + delta rather than replacing all state for every event;
- display data freshness;
- handle reconnects with a new snapshot or cursor-based resume;
- avoid unnecessary refetch loops and client-side N+1 behavior.

### 7.3. Observability

Your solution SHOULD show basic observability thinking:

- correlation ID in backend logs;
- API health endpoint;
- WebSocket connection status in UI;
- visible command lifecycle state;
- a short note on how traces/logs/metrics would flow through Browser → Envoy → FastAPI → downstream services.

### 7.4. Accessibility and i18n

Your solution SHOULD:

- use semantic HTML where possible;
- provide keyboard navigation for primary flows;
- avoid color-only status communication;
- structure labels and headings for screen readers;
- keep strings centralized enough to show i18n readiness.

---

## 8. API contract summary

The full contract is in `api/openapi.yaml`. The key API shape is:

```http
GET  /health
GET  /api/session
GET  /api/services
GET  /api/services/{service_id}
GET  /api/services/{service_id}/events
GET  /api/process-definitions
GET  /api/process-instances
GET  /api/process-instances/{instance_id}
GET  /api/process-instances/{instance_id}/diagram
GET  /api/process-instances/{instance_id}/snapshot
POST /api/process-instances/{instance_id}/commands
GET  /api/audit-events
WS   /ws/execution/{instance_id}
```

### 8.1. Required write headers

```http
Idempotency-Key: <stable unique key per user intent>
X-Correlation-Id: <uuid or trace-like id>
X-Mock-Role: viewer | operator | supervisor | platform_admin
```

`X-Mock-Role` is only for the take-home scaffold. In production, this would be replaced by OIDC/OAuth2 session context handled through the BFF pattern.

### 8.2. Command intent example

```json
{
  "command_type": "ACKNOWLEDGE_INCIDENT",
  "target": {
    "process_instance_id": "pi-wall-panel-001",
    "activity_id": "Activity_QualityGatePrep",
    "incident_id": "inc-001"
  },
  "reason": "Supervisor acknowledged the non-critical data quality incident.",
  "client_observed_version": 7
}
```

Expected response:

```json
{
  "command_id": "cmd-7f1a",
  "status": "accepted",
  "correlation_id": "corr-123",
  "audit_ref": "audit-2026-06-22-0001",
  "message": "Command intent accepted for simulated processing."
}
```

---

## 9. Suggested UI structure

A good solution can be compact. One possible layout:

```text
┌────────────────────────────────────────────────────────────────────┐
│ FactoryOS ENT.IEDP.UX — BPMN Execution Monitor                     │
│ user: supervisor · tenant-a / plant-01 · ws: connected             │
├───────────────┬────────────────────────────────────────────────────┤
│ Services      │ BPMN Process Instance                              │
│ - BPMN Engine │ ┌──────────────────────────────┐ ┌───────────────┐ │
│ - Event Fabric│ │ BPMN Diagram + overlays       │ │ Activity info │ │
│ - OBS         │ └──────────────────────────────┘ └───────────────┘ │
│ - SEC         │ Recent events · Command status · Audit refs         │
└───────────────┴────────────────────────────────────────────────────┘
```

You do not need pixel-perfect design. Prioritize clarity, state handling, safe actions and explainable architecture.

---

## 10. Deliverables

Submit a Git repository or ZIP archive containing:

1. `README.md`
   - setup instructions;
   - run commands;
   - test commands;
   - assumptions and shortcuts;
   - use-of-AI disclosure, if applicable.

2. `ARCHITECTURE.md` or equivalent
   - architecture diagram;
   - frontend/backend/gateway boundaries;
   - command path;
   - realtime snapshot + delta approach;
   - security notes;
   - production hardening backlog.

3. `docs/ADR-0001.md`
   - short ADR explaining key choices and trade-offs.

4. Source code
   - frontend;
   - backend BFF or extended mock service;
   - Envoy config fragment or Docker Compose setup.

5. Tests
   - backend API tests;
   - frontend test(s);
   - authorization/security test;
   - realtime test or documented strategy.

6. API contracts
   - OpenAPI contract, updated if changed;
   - optional AsyncAPI/protobuf if used.

---

## 11. Out of scope

Do not spend time on:

- production IAM / real OIDC provider;
- real ERP, MES, SCADA, DCS, PLC, OPC UA or MQTT/Sparkplug connector;
- full BPMN execution semantics;
- full Kubernetes deployment;
- production-grade design system;
- complex 3D digital twin visualization;
- advanced algorithmic challenges unrelated to the domain;
- replacing OT HMI/SCADA or implementing hard real-time control.

---

## 12. What we evaluate

We evaluate whether you can design and implement a compact but production-aware slice of a platform HMI/UX system.

We care about:

- boundary thinking;
- contract-first API design;
- frontend UX composition;
- safe command intent flow;
- server-side authorization;
- realtime state handling;
- pragmatic tests;
- clear trade-offs;
- respect for industrial HMI/UX constraints.

We do not evaluate:

- pixel-perfect design;
- amount of code;
- proprietary industrial tool knowledge;
- real OT integration;
- production Kubernetes sophistication;
- algorithm puzzles unrelated to the assignment.

---

## 13. Evaluation rubric

| Category | Weight | Below Senior | Meets Senior | Exceeds Senior |
|---|---:|---|---|---|
| System design, trade-offs and invariants | 20% | Blurs UX/domain/OT boundaries; no clear architecture; ignores invariants. | Clear boundaries, reasonable architecture diagram, explains trade-offs, respects FactoryOS invariants. | Excellent layered design, explicit failure modes, clear evolution path, strong reasoning about edge/plant profiles and authority. |
| Backend / BFF / contract-first / command path | 20% | Unvalidated endpoints; no idempotency; command logic mixed with UI or gateway; no contract thinking. | FastAPI BFF with OpenAPI-compatible endpoints, validation, command-intent path, idempotency, audit and correlation. | Strong DTO modeling, clean service boundaries, Problem Details, contract tests, robust command guard abstraction. |
| Frontend / React+TS / realtime UX / performance | 20% | Fragile UI, weak state handling, poor TypeScript, no meaningful BPMN overlay. | Clean React+TS components, BPMN rendering, role-aware UI, loading/error states, reasonable realtime updates. | Elegant state model, good accessibility, efficient rendering, clear separation of UI state and stream state, strong UX polish. |
| Realtime/offline correctness | 10% | Treats WebSocket as raw fieldbus; no reconnect/backpressure thinking; offline commands become authority. | Snapshot + delta implemented or clearly modeled, reconnect handled, offline limitations documented. | Cursor/resume or conflation strategy, slow-consumer awareness, local draft/outbox with explicit non-authoritative semantics. |
| Security | 10% | Frontend-only authorization; secrets in browser; unsafe errors; no role validation. | Server-side role checks, safe mock session, required idempotency, audit, no direct OT path. | Strong threat reasoning, CSP/gateway notes, object-level checks, step-up/authZ production path explained. |
| Tests, quality and observability | 10% | No tests or only trivial tests; no logs/correlation. | Backend/API tests, frontend test, auth test, realtime test/strategy, basic health/logging/correlation. | Contract tests, meaningful component tests, structured logs, trace propagation, useful diagnostics. |
| Documentation and communication | 10% | Hard to run; no trade-offs; no limitations. | Clear README, architecture/ADR, known limitations, production hardening backlog. | Excellent concise documentation, reviewer-friendly structure, strong defense notes and realistic next steps. |

---

## 14. Bonus tasks

Bonus work is not required. It can help demonstrate depth when Core is solid.

- Generate TypeScript API clients from OpenAPI.
- Add Docker Compose for frontend, backend and Envoy.
- Add basic OpenTelemetry-style spans or structured trace logs.
- Add a small GraphQL projection for process-instance detail.
- Add WebGL/three.js mini-topology view.
- Add PWA static-shell caching.
- Add browser-side e2e tests.
- Add a small load/backpressure simulation for WebSocket updates.

---

## 15. Anti-patterns and strong negative signals

The following are red flags:

- frontend-only authorization;
- direct Browser → PLC/SCADA/DCS/raw OPC UA/MQTT path;
- command execution directly from UI;
- no backend validation;
- no idempotency for write operations;
- no audit/correlation for command intents;
- gateway contains business workflow logic;
- FastAPI exposed directly in the proposed production model without Envoy/BFF boundary;
- WebSocket accepts arbitrary subscriptions without authorization;
- offline queue executes authoritative commands;
- secrets or long-lived tokens stored in browser local storage;
- candidate cannot explain trade-offs or copied code.

---

## 16. AI tools policy

AI tools are allowed. You MUST disclose meaningful AI usage in the README, for example:

```text
AI tools used: yes/no
Used for: scaffolding, code generation, refactoring, tests, documentation, etc.
Candidate-reviewed: yes/no
Known AI-generated parts: ...
```

During the follow-up interview, expect a defense/discussion section. You may be asked to explain, modify or extend any part of the submitted solution live.

---

## 17. Follow-up interview topics

Be prepared to discuss:

1. why your frontend state model is appropriate for snapshot + delta;
2. where Envoy stops and FastAPI begins;
3. how production OIDC/BFF session handling would replace the mock role header;
4. how command intent differs from command execution;
5. how you would harden WebSocket subscriptions;
6. how you would support plant-local deployment without violating OT boundary;
7. which parts you would move to Rust/C++ if realtime fan-out or decimation became hot paths;
8. what you would improve with another two days.

---

## 18. Suggested repository layout for your solution

You may reorganize this scaffold, but keep it reviewer-friendly.

```text
.
├── README.md
├── ARCHITECTURE.md
├── docker-compose.yml                  # optional
├── api/
│   ├── openapi.yaml
│   └── asyncapi.yaml
├── backend/
│   ├── app/
│   ├── tests/
│   └── pyproject.toml / requirements.txt
├── frontend/
│   ├── src/
│   ├── tests/
│   └── package.json
├── gateway/
│   └── envoy.yaml
└── docs/
    └── ADR-0001.md
```
