# ChangeFlow CCB — Enterprise Work Instruction Change Control & Workflow Engine

![Architecture](https://img.shields.io/badge/Architecture-4--Layer%20Clean%20Design-0A66C2)
![Patterns](https://img.shields.io/badge/Patterns-State%20Machine%20%7C%20RBAC%20%7C%20Mock%20Repository-2EA043)
![Reference](https://img.shields.io/badge/Reference%20Impl-Python%203.10%2B%20%7C%20Zero--Dep-3776AB)
![Production Heritage](https://img.shields.io/badge/Production%20Heritage-C%23%20%2F%20.NET%20WPF%20%2F%20SQL%20Server-512BD4)

[docs/ChangeFlowCCB.webp]

*Conceptual UI mockup illustrating the change-control queue, EN/KO toggle, KPI summary, and multi-stage approval stepper.*

> **Portfolio Note:** This repository is an anonymized **engineering case study** paired with a **clean-room Python reference implementation** (with synthetic data and automated tests). It distills the architecture, workflow engine, and reliability lessons from a production enterprise Work Instruction Change Control Board (CCB) desktop application (~37K LOC across C# / .NET Framework, WPF, SQL Server, SharePoint, and Excel Interop). No proprietary employer code, credentials, or internal data are included.

## Ownership & Scope

- **End-to-End Ownership:** Solely designed, implemented, and maintained the production desktop application (~37K LOC across C# / .NET Framework, WPF, SQL Server, SharePoint, and Excel Interop) from initial architecture through multi-release production operation (v2.4.6).
- **Full-Stack Desktop & Data Engineering:** Built all four layers (WPF UI, testable View Logic, Service/Cache/RBAC layer, and SQL/SharePoint/Excel repositories), bilingual English/Korean localization, automated role-based email notifications, and stage-duration audit reporting.

## Problem & Production Context

In high-precision manufacturing environments, every modification to a work instruction, assembly procedure, or standard operating document requires auditable multi-stage sign-off across Technical Writers, Process Engineers, Quality Assurance (QA), and Production Supervisors. Informal email chains and spreadsheets created three recurring bottlenecks:

1. **Unverified Hand-Offs & Deadlocks:** Change requests stalled silently when a mandatory reviewer was unassigned or when a revision needed to be returned to an earlier stage.
2. **Slow Operational Visibility:** Managers lacked real-time visibility into team backlog, throughput (input vs. output), and per-stage verification cycle times.
3. **Tightly Coupled Legacy UI & Database Access:** Direct database calls from UI views slowed down navigation and prevented automated regression testing.

## System Architecture

The production system was structured around a strict **4-layer architecture** designed to isolate external dependencies (SQL Server, SharePoint, Excel, Email) behind repository interfaces so that both the **UI Logic Layer** and **Service Layer** could be unit-tested deterministically using mock repositories.

```mermaid
flowchart TB
    subgraph UI["1. Presentation Layer (UI)"]
        V1["Main Dashboard & Metrics View"]
        V2["Workflow Detail & Approval View"]
        V3["Admin Settings & Role Setup"]
    end

    subgraph Logic["2. UI Logic Layer (Unit Tested)"]
        L1["MainWindowLogic (Filtering, i18n EN/KO, Metrics)"]
        L2["WorkflowViewLogic (State Actions, Validation, Comments)"]
    end

    subgraph Service["3. Service Layer (Unit Tested)"]
        S1["WorkflowService (State Machine & Transition Guards)"]
        S2["PermissionService (RBAC & UI Binding)"]
        S3["CacheService (In-Memory Lookup Cache)"]
        S4["Metrics & Export Service (Backlog/Throughput & Report Export)"]
    end

    subgraph Repo["4. Repository Layer (Interfaces + Mocks)"]
        R1["IWorkflowRepository (SQL Prod / In-Memory Mock)"]
        R2["IPermissionRepository (SQL Prod / In-Memory Mock)"]
        R3["INotificationRepository (Email / Mock Dispatcher)"]
    end

    UI --> Logic
    Logic --> Service
    S1 --> S2
    S2 --> S3
    S1 --> R1
    S1 --> R3
    S2 --> R2
    S3 --> R2
    S4 --> R1
```

### Layer Responsibilities & Testability Boundaries

| Layer | Responsibility | External I/O Allowed? | Automated Test Strategy |
| :--- | :--- | :--- | :--- |
| **UI Layer** | Declarative layout and minimal event forwarding (thin code-behind) | No | Manual / UI smoke testing |
| **UI Logic Layer** | View state, filtering, localization (EN/KO), formatting, action orchestration | No | Unit tests with mocked services/repositories |
| **Service Layer** | State machine rules, RBAC enforcement, caching, cycle-time metrics, exports | No | Unit tests with mocked repositories (80%+ target) |
| **Repository Layer** | SQL stored procedures, SharePoint attachments, email dispatch, config | Yes (isolated here) | Dev-only integration tests (`LiveModify`), blocked on prod |

## Multi-Stage Workflow State Machine

A unified state-transition engine governs multiple engineering change tracks (Engineering Change Management, Work Instruction Redlines, Document Control, and Request Templates). Every transition is validated against **allowed state edges**, **RBAC permissions**, and **mandatory owner gates**, while recording immutable timestamps for cycle-time analytics.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> TechnicalReview: Submit (Owner Assigned)
    TechnicalReview --> PrimaryVerification: Approve (Technical Writer)
    TechnicalReview --> Returned: Request Rework
    PrimaryVerification --> SecondaryVerification: Verify (Process Engineer)
    PrimaryVerification --> Returned: Request Rework
    SecondaryVerification --> Notification: Approve (Quality Assurance)
    SecondaryVerification --> Returned: Request Rework
    Returned --> TechnicalReview: Resubmit Revision
    Notification --> Completed: Acknowledge & Publish
    Completed --> [*]
```

## Key Engineering Highlights & Design Decisions

### 1. Interface + Mock Repository Pattern for Regression Prevention
All external data connectors implement explicit repository interfaces (`IWorkflowRepository`, `IPermissionRepository`, `INotificationRepository`) wired via a `ServiceManager` factory. Every bug fix was paired with a regression unit test running against mock repositories, keeping unit tests fast and isolated from production databases.

### 2. In-Memory Reference Caching (`CacheService`)
Frequently accessed, slowly changing lookup tables (roles, permission assignments, priorities, root causes, and reviewer rosters) are loaded once into `CacheService` and refreshed on demand. `PermissionService` resolves role-to-permission checks directly from the cache rather than issuing repeated SQL queries on every screen navigation.

### 3. Role-Based Access Control (RBAC) & Transition Guards
Permissions are mapped to roles via `HashSet`-backed lookups and bound dynamically to UI actions. Attempting an unauthorized state transition or advancing a change request without a required stage owner raises an explicit domain error before any persistence call executes.

### 4. Stage-Level Cycle-Time Analytics & Audit Export
The metrics pipeline computes both **Global** and **Filtered** Backlog, Input, and Output counters, alongside per-stage verification durations (`Technical Review -> Primary Verification -> Secondary Verification -> Notification -> Completion`). Filtered views export directly to structured audit reports (Excel in production, CSV in this clean-room implementation).

### 5. Bilingual Localization (EN/KO) & Action Telemetry
UI labels and status messages are decoupled into English and Korean resource catalogs, enabling seamless switching across distributed manufacturing sites. User actions are logged asynchronously to support operational auditing and adoption tracking.

## Production Troubleshooting & Reliability Lessons

| Challenge Encountered | Root Cause | Engineering Resolution |
| :--- | :--- | :--- |
| **Workflow stalls on missing supervisor/owner** | State transitions allowed advancing without validating downstream role assignment | Enforced mandatory owner gates before state transitions and added explicit `Returned` rework loops |
| **Brittle email notification maintenance** | Hardcoded individual email lists required code redeployment whenever team rosters changed | Refactored notification triggers to resolve recipients dynamically by workflow role and transition event |
| **Database load spikes during filtering** | Repeated queries for static lookup tables (roles, priorities, root causes) on every UI refresh | Introduced centralized `CacheService` with explicit cache refresh semantics |
| **Risk of integration tests mutating production data** | Shared connection settings between dev and prod environments | Segregated live DB write tests (`LiveModify`) so they fail fast if pointed at production endpoints |

For deeper architectural rationale, see `docs/DESIGN_DECISIONS.md`.

## Clean-Room Reference Implementation

This repository includes a **zero-dependency Python 3** implementation of the 4-layer architecture, workflow state machine, RBAC + `CacheService`, cycle-time analytics, EN/KO localization, and CSV audit exporter.

### Project Structure

```text
changeflow-ccb/
├── README.md
├── LICENSE
├── pyproject.toml
├── demo.py                                 # End-to-end runnable CLI showcase
├── docs/
│   └── DESIGN_DECISIONS.md                 # Concise Architecture Decision Records (ADRs)
├── src/changeflow/
│   ├── models.py                           # Core domain dataclasses & enums
│   ├── i18n/
│   │   └── resources.py                    # English / Korean localization catalog
│   ├── repositories/
│   │   ├── interfaces.py                   # Repository contracts (ABCs)
│   │   └── mock_repositories.py            # Deterministic in-memory mock repositories
│   ├── services/
│   │   ├── cache_service.py                # In-memory lookup cache with refresh tracking
│   │   ├── permission_service.py           # RBAC permission resolver backed by CacheService
│   │   ├── workflow_service.py             # State-transition engine & notification trigger
│   │   ├── metrics_service.py              # Backlog/Input/Output & cycle-time CSV export
│   │   └── service_manager.py              # Factory wiring services & repositories
│   └── logic/
│       └── main_window_logic.py            # Presentation-agnostic UI Logic layer
└── tests/
    └── test_workflow_engine.py             # Automated unit test suite (unittest / pytest)
```

### Quick Start

```bash
# 1. Run the automated unit test suite (zero external dependencies)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# (Or with pytest, if installed)
PYTHONPATH=src pytest -v

# 2. Run the end-to-end interactive demo (RBAC guard, rework loop, EN/KO metrics, CSV export)
PYTHONPATH=src python3 demo.py
```

## License

Released under the MIT License (`LICENSE`).
