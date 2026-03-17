# Dataset Schema Definitions

All StreamCore synthetic documents are stored as YAML files under `dataset/raw/`.
There are five document types, each with its own schema. All fields are required unless marked optional.

---

## 1. Architecture Decision Record (ADR)

**File pattern:** `dataset/raw/adrs/ADR-XXX.yaml`

| Field | Type | Notes |
|---|---|---|
| `adr_id` | string | `ADR-NNN` format, matches filename |
| `title` | string | Short imperative title |
| `status` | enum | `accepted` or `superseded` |
| `date` | string | ISO 8601 `YYYY-MM-DD` |
| `context` | string | Situation, forces, constraints |
| `decision` | string | The chosen approach |
| `consequences` | string | Positive/negative outcomes |
| `affected_systems` | list[string] | `SYS-XXX` IDs |
| `supersedes` | string \| null | `ADR-XXX` or null |
| `related_risks` | list[string] | `INC-XXX` IDs |
| `approved_by` | string | `COM-XXX` |

**Vocabulary constraints (demo-critical):**

- **ADR-003** — MUST use: `prior approach`, `legacy design`, `point-to-point integration`, `synchronous API calls`, `direct third-party integration`. MUST NOT use: `deprecated`, `replaced`, `superseded`, `async`, `idempotency`.
- **ADR-005** — MUST use `active users` at least 8 times; also `registered users`, `monthly active users`, `user activation rate`. MUST NOT use: `paying subscribers`, `paying active subscribers`, `subscriber concurrency`, `subscriber tier`.
- **ADR-011** — MUST use throughout: `paying active subscribers`, `paying subscriber concurrency`, `subscriber tier`, `paying user`. MUST NOT use: `active users`, `monthly active users`, `registered users`.

---

## 2. System / Component Card

**File pattern:** `dataset/raw/systems/SYS-XXX.yaml`

| Field | Type | Notes |
|---|---|---|
| `system_id` | string | `SYS-NNN` format, matches filename |
| `name` | string | Human-readable service name |
| `role` | string | Primary responsibility description |
| `owner` | string | `TEAM-XXX` |
| `dependencies` | list[string] | `SYS-XXX` IDs this service calls |
| `domain` | string | e.g. `auth`, `payments`, `cdn`, `users`, `streaming` |
| `sla_or_operational_note` | string | Uptime/on-call/operational constraints |

---

## 3. Incident / Risk Note

**File pattern:** `dataset/raw/incidents/INC-XXX.yaml`

| Field | Type | Notes |
|---|---|---|
| `incident_id` | string | `INC-NNN` format, matches filename |
| `summary` | string | What happened, when detected, initial scope |
| `impacted_systems` | list[string] | `SYS-XXX` IDs |
| `suspected_causes` | list[string] | Free-text cause descriptions |
| `business_impact` | string | Impact on users, revenue, or operations |
| `related_decisions` | list[string] | `ADR-XXX` IDs related or triggered |
| `mitigations` | list[string] | Free-text mitigation actions taken |

**Vocabulary constraints (demo-critical):**

- **INC-001** — MUST use: `revocation registry`, `stateless token`, `invalidation cascade`, `token registry`, `distributed session` (each at least once). MUST NOT use: `JWT authentication`, `JWT token`, `JWT-based`.

---

## 4. Policy / Standard Note

**File pattern:** `dataset/raw/policies/POL-XXX.yaml`

| Field | Type | Notes |
|---|---|---|
| `policy_id` | string | `POL-NNN` format, matches filename |
| `title` | string | Policy title |
| `rule` | string | What is required, prohibited, or constrained |
| `scope` | string | Which systems, teams, or data types |
| `affected_systems` | list[string] | `SYS-XXX` IDs |
| `related_decisions` | list[string] | `ADR-XXX` IDs |

---

## 5. Committee / Change Note

**File pattern:** `dataset/raw/committee/COM-XXX.yaml`

| Field | Type | Notes |
|---|---|---|
| `event_id` | string | `COM-NNN` format, matches filename |
| `meeting_or_change_title` | string | Meeting or change event title |
| `decision_summary` | string | What was decided and why |
| `participants` | list[string] | `TEAM-XXX` or role identifiers |
| `impacted_objects` | list[string] | `ADR-XXX`, `SYS-XXX`, or `INC-XXX` IDs |
| `follow_up_actions` | list[string] | Free-text follow-up items |

---

## Cross-Reference Rules

- `supersedes` in an ADR must point to an existing `ADR-XXX`
- `related_risks` must be valid `INC-XXX` IDs
- `approved_by` must be a valid `COM-XXX` ID
- `affected_systems` and `dependencies` must be valid `SYS-XXX` IDs
- `related_decisions` must be valid `ADR-XXX` IDs
- All edge `source` and `target` values in `generated/edges.json` must be valid document IDs

Run `python dataset/validate.py` to check all constraints.
