# Architecture Decision Records (ADRs)

Concise engineering decision records summarizing key architectural trade-offs in ChangeFlow CCB.

## ADR-001: Four-Layer Separation with Thin UI Code-Behind

- **Context:** Desktop UI frameworks (WPF) make it tempting to place SQL queries and business rules directly inside view code-behind files, which blocks automated testing and creates brittle regressions.
- **Decision:** Restrict the UI layer strictly to layout and event forwarding. Move all view orchestration into a testable **UI Logic Layer** (`logic/`) and all domain rules into a **Service Layer** (`services/`), with external I/O confined to the **Repository Layer** (`repositories/`).
- **Consequences:** Enables fast, deterministic unit tests for both UI Logic and Service layers without launching a desktop window or connecting to SQL Server.

## ADR-002: Interface + Mock Repository Pattern via `ServiceManager`

- **Context:** Running regression tests against a live shared database is slow, flaky, and risks corrupting production records.
- **Decision:** Define an interface for every repository (`IWorkflowRepository`, `IPermissionRepository`, `INotificationRepository`) paired with an in-memory mock implementation. Wire dependencies through a `ServiceManager` factory.
- **Consequences:** Every bug fix can be locked down with a regression test in milliseconds; live database tests are strictly gated to development environments.

## ADR-003: Centralized In-Memory `CacheService` for RBAC & Reference Tables

- **Context:** Role definitions, permission mappings, priorities, and root-cause categories change infrequently but are queried on nearly every user interaction.
- **Decision:** Load reference tables once into `CacheService` and have `PermissionService` resolve `role_id -> permission` checks in memory using hash sets (`O(1)` lookup).
- **Consequences:** Eliminates redundant database round-trips while keeping explicit `refresh()` hooks for administrative updates.
