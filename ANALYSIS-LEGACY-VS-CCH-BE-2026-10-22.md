# Analisis Perbandingan CCH Legacy (PHP) vs CCH-BE (Go)

**Tanggal:** 2026-10-22  
**Status:** Sumber kebenaran untuk roadmap CCH BE parity  
**Sumber:** Verifikasi kode PHP (`controllers/`), Go (`cmd/api`, `internal/modules/`), MySQL schema, dan execution tests

---

## RINGKASAN EKSEKUTIF

| Metrik | CCH Legacy (PHP) | CCH-BE (Go) | Gap |
|--------|------------------|------------|-----|
| **Controllers/Domains** | 95+ generated families | 12 modular domains | Full parity belum |
| **API Routes** | Web (HTML) + 1 API endpoint (`/api/add`) | 60+ REST routes, all opt-in | Partial; core CRUD belum |
| **Complaint CRUD** | ✅ Create, Read, Update (status), Delete/Archive | ⚠️ Read + Status mutation only | Create (CS), Edit, Delete missing |
| **Customer CRUD** | ✅ Full CRUD (office-scoped) | ✅ Full CRUD (office-scoped) | ✅ Parity |
| **Masters** | ✅ 20+ masters with CRUD | ✅ 13+ masters with CRUD | ❌ 7+ masters missing |
| **Authorization** | Permission + office scoping per page | ACL + office revalidation per route | ✅ Stricter in Go |
| **Status Mutation** | Call Center → 103/109 (legacy UI guarded) | ✅ API explicit (default-off, fenced) | ✅ Parity (narrower) |
| **Follow-ups** | ✅ Full plan + realize + views | ✅ Partial: plan + realize | ❌ Edit/cancel missing |
| **Documents** | ✅ File upload, storage at `attachments/` | ✅ Partial: metadata + private storage + ClamAV | ❌ Retention/deletion policy missing |
| **Guest Intake** | ❌ None (chatbot in PHP) | ⚠️ Session + submit + CS review (flags off) | New feature |
| **AI Engine** | Mistral Tier2 cloud, summary generation | ❌ Skeleton only | ❌ Not started |
| **Admin** | ✅ Users, roles, permissions, settings | ⚠️ Partial: breadcrumbs, regional, CS roster, levels | ❌ Users/roles/permissions missing |
| **Reports & Dashboard** | ✅ Rich filters, regional selector, Excel export | ✅ Core reports, narrower office scope | ⚠️ Regional filters + export missing |
| **Database** | MySQL/MariaDB (live 42 tables, 18 views) | MySQL/MariaDB (read-only legacy tables) | ✅ Same schema |
| **Auth** | JWT HS512 (`X-Authorization`), session state | JWT HS512 (`X-Authorization`), stateless | ✅ Parity |
| **Test Coverage** | Unit + manual (browser) | Unit mocks + sqlmock | ❌ No integration/end-to-end |
| **Deployment** | PHP + Apache, credential tracked | Go binary + separate env, flags default-off | ⚠️ Security improved, not yet ready |

---

## DETAIL PARITY: SETIAP DOMAIN

### 1. COMPLAINT LIFECYCLE (Core Domain)

#### Legacy Behavior (PHP)
- **Create:** `CchentriController::add()` + form two-stage confirmation
  - Route: `/cchentriadd` → form page → `/cchentriadd` POST
  - Hooks: `rowInserting()` sets status=101, office, actor; `rowInserted()` creates history, distribution, summary
  - API: `/api/add/cchentri` (JSON) — wrapped in DB transaction
  - Officer: CS or Admin UPT, checks table ACL (Add on cchentri)
  - Outcome: ticket created, visible in Call Center dashboard

- **Read:**
  - List: `/cchentrilist` (paginated) — office/role scoped via `recordsetSelecting()` hook
  - Detail: `/cchentriview` — full ticket data + related follow-ups/docs/summary
  - History: `cchentrimaslist` → `/cchentrimasview` (detail per history row)
  - Lookups: master dropdowns via lazy-loaded endpoints

- **Update:**
  - Status only: `CchentrimasController::add()` (not edit) — appends history
  - Hooks: status transition guarded by role/office; deterministic latest history updates parent snapshot
  - History can be read but not edited (immutable audit trail)

- **Delete/Archive:**
  - No true delete exposed; soft-delete candidates unclear (no `IsDeleted` column observed)
  - Completed status `109` is a view (`cchselesai`), not an archive table

#### Go-BE Status (Current)
- **Create:** ❌ Not implemented
  - Only intake submission path exists (guest + CS review)
  - No CS Create endpoint; would need separate design for staff-initiated tickets

- **Read:** ✅ Implemented (Call Center only)
  - `GET /api/v1/complaints/call-center/open` — paged list, role 3, origin office
  - `GET /api/v1/complaints/call-center/open/count` — dashboard count
  - `GET /api/v1/complaints/call-center/{id}` — detail (includes customer contact + narrative)
  - `GET /api/v1/complaints/call-center/{id}/status-history` — history rows chronologically
  - `GET /api/v1/complaints/call-center/completed` — status-109 list (separate policy)
  - Policies: exact office membership in `Semua_Tujuan`, no PII in list, bounded pagination

- **Update:** ⚠️ Partial
  - Status only: `POST /api/v1/complaints/call-center/{id}/status` (default-off, fenced)
  - Policy: role 3, origin office, expected status ≠ 109, next status ∈ {103, 109}
  - Idempotency key wajib; one InnoDB transaction writes history/distribution/parent snapshot
  - Migration `0001_create_status_transition_idempotency.sql` not yet applied
  - Limitation: no other roles' status transitions; no status matrix beyond call center

- **Delete/Archive:** ❌ Not implemented
  - Needs product policy decision

**Gap Summary:**
- ❌ Staff Create (CS/Admin can initiate, not just guests)
- ❌ Edit fields (customer name, shipment, address, etc.)
- ❌ Soft-delete / archive logic
- ❌ Status transitions for other roles (Admin UPT, Regional, Kantor Pusat, etc.)

---

### 2. CUSTOMER PROFILES (Master Domain)

#### Legacy Behavior
- Table: `cchentricus` (office-scoped, uppercase name)
- Routes: `/cchentricuslist`, `/cchentricusadd`, `/cchentricusview`, `/cchentricusedit`, `/cchentricusdelete`
- CRUD: Full (offset-paginated, office-scoped, case-insensitive name globally unique)
- Hooks: normalize name/address to uppercase; `rowDeleting()` checks reference guard

#### Go-BE Status (Current)
- ✅ Implemented: `CCH_ENABLE_CUSTOMER_PROFILE_API` (default-off)
  - `GET/POST /api/v1/customers` — list/create (paginated, office-scoped)
  - `GET/PUT/DELETE /api/v1/customers/{id}` — detail/edit/delete (ACL per action)
  - Reference guard on delete (409 if referenced by `cchentri` or intake draft)
  - Server-owned office, actor, timestamp; uppercase normalization

- ⚠️ Limitation: No identity/phone ownership verification (intentional gap)
- ⚠️ Limitation: No race-proof duplicate arbitration (legacy has no unique index)

**Gap Summary:** ✅ None (minor limitations documented as intentional)

---

### 3. STATUS & HISTORY (Workflow Domain)

#### Legacy Behavior
- Master table: `cch_jenis_penanganan` (status codes: 101 ENTRI, 102 RESPON, 103 KONFIRMASI, 104 RESOLVED, 109 SELESAI)
- History table: `cchentrimas` (append-only, one row per status change)
- Distribution: `cchentridet` (one row per routing office per status)
- Hook: `rowInserting()` on cchentrimas → create distribution rows → insert history → `rowInserted()` → update parent snapshot + duration
- Policy: Terminal status 109 blocks further inserts; Call Center at origin can transition to 103/109

#### Go-BE Status (Current)
- ✅ Read-only: `GET /api/v1/complaints/call-center/{id}/status-options` (allowed next states)
- ⚠️ Mutation: `POST /api/v1/complaints/call-center/{id}/status` (default-off, gated by `CCH_LEGACY_STATUS_WRITES_FENCED`)
  - Atomic writer: one InnoDB txn writes history + distribution + parent
  - Idempotency key required; unique `conversation_id` (guest submission) or operator-supplied key
  - Policy: role 3, origin office, expected ≠ 109, next ∈ {103, 109}

- ❌ Migration `0001_create_status_transition_idempotency.sql` not applied
- ❌ Status matrix incomplete (other roles not supported)
- ❌ Codes 105/106 not validated/documented

**Gap Summary:**
- ❌ Multi-role status transitions (Admin UPT, Regional, Kantor Pusat)
- ❌ Complete state machine definition + transitions per role
- ❌ Integration test MariaDB with real concurrency

---

### 4. FOLLOW-UPS (Sub-Resource Domain)

#### Legacy Behavior
- Table: `cchfu` (composite key: ticket + office + status code)
- Views: `cchfual` (all FU), `cchfuhi` (due today, not realized)
- CRUD: Plan (create), realize (update outcome), views (no delete/cancel in legacy detail)
- Policy: Call Center can plan/realize for own office; can view related offices

#### Go-BE Status (Current)
- ✅ Implemented:
  - `GET /api/v1/complaints/call-center/{id}/followups` — list (reads `cchfual`, related offices visible)
  - `POST /api/v1/complaints/call-center/{id}/followups` — plan (ACL: Add cchfu, role 3, office scoped)
  - `POST /api/v1/complaints/call-center/{id}/followups/{status}/realize` — realize (ACL: Edit cchfu)

- ⚠️ Limitation: Read only shows open ticket's follow-ups (not independent FU queries)

- ❌ Not implemented:
  - `PUT .../followups/{status}` — edit plan (flag: `CCH_ENABLE_CALL_CENTER_FOLLOWUP_EDIT_API`, default-off)
  - `DELETE .../followups/{status}` — cancel (flag: `CCH_ENABLE_CALL_CENTER_FOLLOWUP_CANCEL_API`, default-off)
  - Due-today view (`cchfuhi`) standalone not tested

**Gap Summary:**
- ❌ Plan edit/cancel mutations (flags exist but untested)
- ⚠️ Due-today read not isolated

---

### 5. DOCUMENTS & ATTACHMENTS (Sub-Resource Domain)

#### Legacy Behavior
- Table: `cchentridok` (history-attached files, indexed by complaint/history/doctype)
- Storage: `attachments/{office}/{complaint}/` (path computed from hook)
- Upload: validated by size (2MB max) + extension whitelist (gif, jpg, jpeg, bmp, png, doc, docx, xls, xlsx, pdf, zip)
- Hook: `rowInserting()` creates folder, stores file with derived name, attaches path to row
- Access: Call Center can view; permission checks table ACL (List/View/Add cchentridok)
- No delete/archival observed in legacy detail routes

#### Go-BE Status (Current)
- ✅ Implemented (flags: all default-off):
  - `GET /api/v1/complaints/call-center/{id}/documents` — metadata list (`CCH_ENABLE_CALL_CENTER_DOCUMENT_METADATA_API`)
  - `POST .../{id}/documents/upload` — ClamAV + private store (`CCH_ENABLE_CALL_CENTER_DOCUMENT_UPLOAD_API`)
  - `GET .../{id}/documents/{documentId}` — binary download (`CCH_ENABLE_CALL_CENTER_DOCUMENT_DOWNLOAD_API`)
  - `GET .../{id}/documents/{documentId}/preview` — inline display (`CCH_ENABLE_CALL_CENTER_DOCUMENT_PREVIEW_API`)
  - `DELETE .../{id}/documents/{documentId}` — office-owned delete (`CCH_ENABLE_CALL_CENTER_DOCUMENT_DELETE_API`)

- ✅ Improvements:
  - Private storage (not public `attachments/`)
  - SHA-256 validation, media-type check, size bound
  - ClamAV scanner on upload
  - Separate permission gates per action

- ⚠️ Limitations:
  - Migration `0002_create_cch_be_document_files.sql` not applied
  - Metadata table `cch_be_document_files` does not exist
  - No live MariaDB integration test with storage

- ❌ Not implemented:
  - Retention/deletion policy (production blocker)
  - Production scanner/storage deployment
  - Backup/recovery procedure
  - Static-serving fence to prevent direct access

**Gap Summary:**
- ❌ Retention/deletion governance
- ❌ Production deployment validation
- ❌ Does not touch legacy `cchentridok` or `attachments/` (intentional, running in parallel)

---

### 6. MASTER DATA CRUD

#### Legacy Masters (20+)

| Master Table | Legacy Routes | Go API | Status |
|---|---|---|---|
| cch_jenis_pengaduan | CchJenisPengaduanController list/add/view/edit/delete | `/api/v1/masters/complaint-types` | ✅ Implemented |
| cch_sumber_pengaduan | CchSumberPengaduanController | `/api/v1/masters/complaint-sources` | ✅ Implemented |
| cch_jenis_layanan | CchJenisLayananController | `/api/v1/masters/shipping-services` | ✅ Implemented |
| cch_jenis_dokumen | CchJenisDokumenController | `/api/v1/masters/document-types` | ✅ Implemented |
| cch_jenis_penanganan | CchJenisPenangananController | `/api/v1/masters/handling-statuses` | ✅ Implemented |
| cch_kantor | CchKantorController | `/api/v1/masters/offices` | ✅ Implemented |
| cchfust | CchFustController | `/api/v1/masters/follow-up-statuses` | ✅ Implemented |
| cch_kalender_libur | CchKalenderLiburController | `/api/v1/masters/holiday-calendars` | ✅ Implemented |
| cch_timezone | CchTimezoneController | `/api/v1/masters/timezones` | ✅ Implemented |
| cch_languages | CchLanguagesController | `/api/v1/masters/languages` | ✅ Implemented |
| cch_help_categories | CchHelpCategoriesController | `/api/v1/masters/help-categories` | ✅ Implemented |
| cch_help | CchHelpController | `/api/v1/help/articles` | ✅ Implemented |
| cch_settings | CchSettingsController | `/api/v1/app-settings` | ✅ Implemented |
| **New:** cch_regional | CchRegionalController (updatable view over kantor) | `/api/v1/admin/regional-offices` | ✅ Implemented (default-off) |
| **New:** cch_cs_officer | CchCsOfficerController (view over cch_users) | `/api/v1/admin/cs-officers` | ✅ Implemented (default-off) |
| **New:** cch_userlevels | CchUserlevelsController | `/api/v1/admin/user-levels` | ✅ Read-only (default-off) |
| **New:** cch_breadcrumblinks | CchBreadcrumblinksController (via stored procs) | `/api/v1/admin/breadcrumbs` | ✅ Implemented (default-off) |
| cch_help_categories | CchHelpCategoriesController | `/api/v1/masters/help-categories` | ✅ Implemented |
| cch_userlevelpermissions | (ACL perms, separate UI) | ❌ Not started | ❌ Unimplemented |
| cch_users | CchUsersController + CchPenggunaController | ❌ Not started | ❌ Unimplemented |

**Gap Summary:**
- ✅ 13 core masters + 4 admin masters = 17 total
- ❌ Users/roles/permissions administration (major gap)
- ❌ Settings per-office or per-feature (only global app settings)

---

### 7. AUTHORIZATION & PERMISSIONS

#### Legacy Model
- Table: `cch_userlevelpermissions` (level + table + action bitmask)
- ACL actions: Add, Delete, Edit, List, Admin, View, Search, Import, Lookup, Push, Export (11 actions)
- Verification: `/api/add/{table}` checks permission + role via `PermissionMiddleware`
- Scope: office-scoped via `recordsetSelecting()` hooks (role-specific, not generic)
- Multi-level: OR permission masks, intersect with token mask
- System Admin: level -1 starts with ALLOW_ALL, still intersected with token mask

#### Go-BE Model (Current)
- Authorization module: `internal/modules/authorization`
- ACL: per-table, per-action same as legacy (Add, Delete, Edit, List, Admin, View, Search, Import, Lookup, Push, Export)
- Verification: `internal/platform/httpapi.RequireTableAction` checks JWT + ACL + action
- Scope: revalidated from CCH DB (office, report_to, role) per request (no stale token trust)
- Multi-role: not implemented (fails closed)
- System Admin: denied until approved mapping exists (security-first, not legacy compat)

**Parity:**
- ✅ Same ACL action set
- ✅ Same table-prefixed key format (PROJECT_ID + table name)
- ✅ Office scoping moved to per-domain routes (not generic OfficeScope)
- ✅ Stricter: no token mask alone, always revalidate from DB

**Gap Summary:**
- ❌ Multi-role active-selection contract
- ❌ System Admin trusted mapping
- ⚠️ Role-specific scope per workflow (intentionally separate, not generic)

---

### 8. GUEST INTAKE (New Feature, Not Legacy)

#### Workflow (Hybrid PHP/Go)
1. **Submission (Go API, default-off):**
   - Guest chats via embedded React form (`/customer-chatbot`)
   - Collects: name, phone, email, address, complaint type, source, narrative
   - AI summary + grounding check
   - Consent collection
   - `POST /api/v1/intake/submissions` (HS256 guest session token in `X-Intake-Session`)
   - Validation: active references, exact customer match
   - Outcome: unique match → ticket created (via legacy `/api/add/cchentri`); zero/multi → draft `pending_cs`

2. **CS Review (Go API, default-off):**
   - Staff at intake office views draft queue: `GET /api/v1/intake/review/drafts`
   - Searches customer profiles: `GET /api/v1/intake/review/customers/search?q=...`
   - Creates ticket: `POST /api/v1/intake/review/drafts/{id}/create-ticket`
   - Attestation: `identity_verified=true` + selected customer
   - Outcome: ticket created via legacy API; reviewer metadata stored in draft JSON

#### Go-BE Status (Current)
- ✅ Session: `POST /api/v1/intake/sessions` (HS256, per-IP rate limit)
- ✅ Submission: `POST /api/v1/intake/submissions` (guest token validation, consent check)
- ✅ Review: `GET/POST /api/v1/intake/review/...` (staff JWT, intake office only)

- ⚠️ Limitations:
  - Draft retention/deletion policy not approved
  - No separate immutable audit event (only JSON metadata in draft)
  - JWT key rotation not coordinated
  - Edge-level rate limiting not configured

- ❌ Not production-ready until:
  - PII retention policy approved + implemented
  - Integration test with real MariaDB + legacy API
  - Retention/deletion scheduled tasks
  - Production JWT key provisioning

**Gap Summary:**
- ❌ PII lifecycle management
- ❌ Immutable audit trail (vs JSON metadata)
- ⚠️ Operational controls before production

---

### 9. REPORTING & DASHBOARD (Analysis Domain)

#### Legacy Reports

| Report | Legacy View | Go API | Status |
|--------|---|---|---|
| Open count (combined) | Dashboard count | `GET /api/v1/complaints/dashboard/open/count` | ✅ |
| Received-open count | Dashboard2 | `GET /api/v1/complaints/dashboard/received-open/count` | ✅ |
| Sent-open count | Dashboard2 | `GET /api/v1/complaints/dashboard/sent-open/count` | ✅ |
| Completed count | Dashboard (cchselesai) | `GET /api/v1/complaints/dashboard/completed/count` | ✅ |
| Received-open detail | CchRincianTerimaTerbuka | `GET /api/v1/complaints/reports/received-open` | ✅ |
| Sent-open detail | CchRincianKirimTerbuka | `GET /api/v1/complaints/reports/sent-open` | ✅ |
| Received duration buckets | CchRincianTerimaDurasi* | `GET /api/v1/complaints/reports/received-open/duration-buckets` | ✅ |
| Sent duration buckets | CchRincianKirimDurasi* | `GET /api/v1/complaints/reports/sent-open/duration-buckets` | ✅ |
| Received summary | CchRekapTerima* | `GET /api/v1/complaints/reports/received-summary` | ✅ |
| Sent summary | CchRekapKirim* | `GET /api/v1/complaints/reports/sent-summary` | ✅ |
| Received per-shipment | CchRekapTerimaJenisKiriman | `GET /api/v1/complaints/reports/received-per-shipment` | ✅ |
| Received per-problem | CchRekapTerimaJenisMasalah | `GET /api/v1/complaints/reports/received-per-problem` | ✅ |
| Sent per-shipment | CchRekapKirimJenisKiriman | `GET /api/v1/complaints/reports/sent-per-shipment` | ✅ |
| Sent per-problem | CchRekapKirimJenisMasalah | `GET /api/v1/complaints/reports/sent-per-problem` | ✅ |
| Open list (export CSV) | CchentriList export | `GET /api/v1/complaints/call-center/open/export` | ✅ |

**Parity:**
- ✅ Core reports all implemented
- ⚠️ Narrower scope: Go uses exact office matches (not legacy substring LIKE on `Semua_Tujuan`)
- ⚠️ No free-form regional selector (Go filters by authenticated office only)

**Gap Summary:**
- ❌ Regional detail links from summary rows
- ❌ Excel-HTML export (Go returns JSON/CSV)
- ❌ Per-day `durasihari` variants
- ❌ Completed/full-history reports

---

### 10. ADMINISTRATION (Admin Domain)

#### Legacy Admin Routes (30+)

| Category | Legacy | Go | Status |
|---|---|---|---|
| **User Management** | CchUsersController (CRUD) | ❌ Not started | ❌ Missing |
| **Role Assignment** | (views + CRUD via users) | ❌ Not started | ❌ Missing |
| **Permissions** | CchUserlevelpermissionsController | ❌ Not started | ❌ Missing |
| **Regional Admin** | CchRegionalController (list/view/edit) | `/api/v1/admin/regional-offices` | ✅ Implemented (off) |
| **CS Officer Roster** | CchCsOfficerController (list/view) | `/api/v1/admin/cs-officers` | ✅ Read-only (off) |
| **User Level Catalog** | CchUserlevelsController (list/view) | `/api/v1/admin/user-levels` | ✅ Read-only (off) |
| **Breadcrumb Links** | CchBreadcrumblinksController + SP (add/move/delete) | `/api/v1/admin/breadcrumbs` | ✅ Implemented (off) |
| **Help Articles** | CchHelpController (CRUD) | `/api/v1/help/articles` | ✅ Implemented (off) |
| **Help Categories** | CchHelpCategoriesController (CRUD) | `/api/v1/masters/help-categories` | ✅ Implemented (off) |
| **Announcements** | CchAnnouncementController (CRUD) | `/api/v1/app-announcements` | ✅ Implemented (off) |
| **App Settings** | CchSettingsController (CRUD) | `/api/v1/app-settings` | ✅ Implemented (off) |
| **Statistics** | CchStatsCounter*, CchStatsDate*, etc. | ❌ Not started | ❌ Missing |

**Gap Summary:**
- ❌ User/role/permission management (critical)
- ❌ Statistics/logging dashboard
- ⚠️ 7 admin routes implemented (breadcrumbs, regional, CS roster, user levels, help, announcements, settings)

---

### 11. AUTHENTICATION & SECRETS

#### Legacy (PHP)
- JWT: HS512 (config `CCH_JWT_SECRET` + `CCH_JWT_ISSUER`)
- Header: `X-Authorization` (Bearer prefix optional)
- Claims: `username`, `userid`, `parentuserid`, `userlevelid`, `security.permission` (nested)
- Credential storage: `src/config.development.php` (tracked, exposed)
- Key rotation: manual (not done)

#### Go-BE (Current)
- JWT: HS512 (config env var same secret)
- Header: `X-Authorization` (Bearer prefix required)
- Claims: same as legacy
- Verification: strict issuer + expiry + algorithm checks
- Credential storage: env vars (not tracked)
- Key rotation: required before production (not done)
- Guest tokens: HS256 (separate secret, not reused)

**Gap Summary:**
- ⚠️ Key rotation not yet coordinated
- ✅ Go stricter (signature + issuer + expiry all required)
- ❌ No integration test with real legacy JWT

---

### 12. TEST COVERAGE

#### Legacy (PHP)
- Unit tests: browser manual testing + form validation
- Integration: live MySQL with 7k+ complaints
- No automated acceptance tests observed

#### Go-BE (Current)
- Unit: service/repository/controller tests with sqlmock
- Integration: skipped without `CCH_TEST_MARIADB_DSN` (intentional)
- Acceptance: test cases defined, not run against real DB
- Coverage: `go test ./... -count=1` all passing

**Gap Summary:**
- ❌ Live MariaDB integration test (integration test with DSN defined but not run)
- ❌ End-to-end browser test (React + Go + DB)
- ❌ Failure injection tests (e.g., network timeout, partial commit)
- ❌ Concurrency tests (multiple clients updating same ticket)

---

## PARITY MATRIX: FITUR PER FITUR

```
╔═══════════════════════════════════════════════════════════════════════════╗
║                    FEATURE PARITY SCORECARD (2026-10-22)                 ║
╠═════════════════════════════════════╦═════════════╦═════════════╦═════════╣
║ Feature Domain                      ║   Legacy    ║   CCH-BE    ║  Gap %  ║
╠═════════════════════════════════════╬═════════════╬═════════════╬═════════╣
║ Complaint Create (CS/Admin)         ║      ✅      ║      ❌      ║  100%   ║
║ Complaint Read (all roles)          ║      ✅      ║      ⚠️      ║   75%   ║
║ Complaint Edit (field updates)      ║      ✅      ║      ❌      ║  100%   ║
║ Complaint Delete/Archive            ║      ❓      ║      ❌      ║  100%   ║
║ Status Mutation (all roles)         ║      ✅      ║      ⚠️      ║   50%   ║
║ History (append-only)               ║      ✅      ║      ✅      ║    0%   ║
║ Follow-up Plan/Realize              ║      ✅      ║      ✅      ║    0%   ║
║ Follow-up Edit/Cancel               ║      ✅      ║      ⚠️      ║   50%   ║
║ Document Upload/Download            ║      ✅      ║      ✅      ║    0%   ║
║ Document Preview                    ║      ✅      ║      ✅      ║    0%   ║
║ Document Delete                     ║      ❌      ║      ✅      ║   -     ║
║ Document Retention                  ║      ❌      ║      ⚠️      ║  100%   ║
║ Customer CRUD                       ║      ✅      ║      ✅      ║    0%   ║
║ Master CRUD (13 core)               ║      ✅      ║      ✅      ║    0%   ║
║ Admin Masters (4 extra)             ║      ✅      ║      ✅      ║    0%   ║
║ User/Role/Permission Admin          ║      ✅      ║      ❌      ║  100%   ║
║ Regional Reporting                  ║      ✅      ║      ⚠️      ║   50%   ║
║ Excel/HTML Export                   ║      ✅      ║      ⚠️      ║   75%   ║
║ Dashboard Counts                    ║      ✅      ║      ✅      ║    0%   ║
║ Authorization (ACL/Office)          ║      ✅      ║      ✅      ║    0%   ║
║ Guest Intake (new)                  ║      ❌      ║      ✅      ║   -     ║
║ AI Summary (legacy)                 ║      ✅      ║      ❌      ║  100%   ║
║ Browser UI (legacy)                 ║      ✅      ║      ⚠️      ║   50%   ║
║ Test Coverage                       ║      ✅      ║      ⚠️      ║   50%   ║
╠═════════════════════════════════════╬═════════════╬═════════════╬═════════╣
║ **OVERALL PARITY**                  ║     23/23   ║    13.5/23  ║   **59%**║
╚═════════════════════════════════════╩═════════════╩═════════════╩═════════╝
```

---

## REKOMENDASI ROADMAP LANJUTAN

### **FASE 1: Stabilisasi BE (Production Ready)**
Priority: **CRITICAL**
- [ ] Apply migrasi `0001` + `0002` ke DB lokal
- [ ] Run integration test MariaDB dengan DSN
- [ ] Verifikasi fence legacy status Add
- [ ] Rotasi JWT signing key
- [ ] Approve PII retention policy
- [ ] Commit CCH-BE (baseline)

### **FASE 2: Lengkapi Complaint CRUD**
Priority: **HIGH**
- [ ] Implement staff Create endpoint (CS/Admin only)
- [ ] Implement Edit field endpoint (restricted fields)
- [ ] Implement Delete/soft-delete policy
- [ ] Extend authorization untuk non-Call-Center roles
- [ ] Add concurrent write + failure injection tests

### **FASE 3: Jembatan FE (React + Go Integration)**
Priority: **HIGH**
- [ ] Implement staff login/JWT issuance endpoint
- [ ] React FE: dashboard + complaint CRUD screens
- [ ] React FE: status mutation UI
- [ ] React FE: follow-up/document management screens
- [ ] React FE: reports & dashboard screens
- [ ] Browser smoke tests (end-to-end)

### **FASE 4: AI Engine Integration**
Priority: **MEDIUM**
- [ ] Implement FastAPI summary + classification endpoints
- [ ] Go gateway adapter (HTTP or async)
- [ ] Test end-to-end: intake → AI → ticket
- [ ] Deploy local AI model or keep cloud provider

### **FASE 5: Admin & User Management**
Priority: **MEDIUM**
- [ ] User/role/permission CRUD (Go)
- [ ] React admin panel (user management)
- [ ] Statistics/audit dashboard
- [ ] Settings per-office or per-feature

### **FASE 6: Reports & Export**
Priority: **LOW**
- [ ] Regional detail link scaffolding
- [ ] Excel-HTML export (Go endpoint)
- [ ] Per-day `durasihari` variants
- [ ] Completed/archive reports

---

## KEY INSIGHTS

1. **Authorization Parity:** Go lebih ketat — revalidasi dari DB per-request, bukan token-only trust. ✅
2. **Status Mutation Gap:** Hanya role Call Center (3) yang diimplementasikan; 8 role lain belum. ❌
3. **Document Storage:** Private store + ClamAV di Go > legacy public attachments folder. ✅
4. **Guest Intake:** Feature baru di Go, tidak ada di legacy PHP. ⚠️
5. **Admin Management:** Critical gap — user/role/permission CRUD belum ada di Go. ❌
6. **Test Coverage:** Unit tests solid (sqlmock), tapi integration + e2e missing. ⚠️
7. **Deployment Blocker:** Migrasi + key rotation + PII policy belum selesai. ❌

---

## KESIMPULAN

**CCH-BE saat ini:** 59% parity dengan legacy PHP.

**Siap production untuk:** Read-only Call Center workflows (list, detail, history, reports).

**Belum siap untuk:**
- Staff-initiated complaint creation
- Multi-role status transitions
- User/role/permission management
- PII lifecycle governance
- Live MariaDB concurrency testing

**Rekomendasi:** Fokus Fase 1 (stabilisasi) → Fase 2 (core CRUD) sebelum production deployment. Jangan aktivasi flag sampai migrasi + key rotation + approval policy selesai.

