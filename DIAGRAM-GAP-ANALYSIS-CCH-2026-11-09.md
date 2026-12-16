# ANALISIS GAP DIAGRAM MERMAID — CCH Legacy vs CCH Baru

**Tanggal audit:** 2026-11-09
**Metode:** penelusuran seluruh `*.md` di workspace untuk blok ` ```mermaid `, pembacaan kode aktual (`src/`, `Project-APP-CCH-ke1/CCH-BE`, `CCH-FE`, `CCH-AI-ENGINE`), dan pembacaan metadata `INFORMATION_SCHEMA` schema `cch` (read-only).
**Tujuan:** menginventarisasi diagram mana yang **sudah ada**, mana yang **salah/usang**, dan mana yang **belum ada** — sekaligus menyediakan kode Mermaid yang benar untuk dipakai tim dev.

> ⚠️ **Temuan utama:** dari 11 file diagram di `documents/diagrams/`, **6 di antaranya menggambarkan sistem yang tidak ada** (PostgreSQL, Kafka, Kubernetes, Elasticsearch, Kong). Diagram-diagram itu adalah aspirasi lama, bukan CCH. Yang benar-benar menggambarkan CCH hanya sedikit, dan semuanya ada di dalam dokumen naratif, bukan di folder diagram.

---

## 1. INVENTARIS DIAGRAM YANG ADA SEKARANG

### 1.1 `documents/diagrams/` (folder khusus diagram)

| # | File | Jenis Mermaid | Menggambarkan CCH nyata? | Verdict |
|---|---|---|---|---|
| 1 | `UseCase_CCH.md` | `flowchart LR` | Sebagian | 🟡 **Perlu revisi** — aktor "Mitra B2B (MGW)" dan integrasi webhook tidak ada di kode. Role asli 12 level tidak tercermin. |
| 2 | `ERD_Detailed_CCH.md` | `erDiagram` | ❌ **Tidak** | 🔴 **SALAH TOTAL** — memakai tabel fiktif `TICKETS`, `TICKET_FOLLOWUP`, `TICKET_ATTACHMENTS`, `AI_PREDICTIONS`, `USERS` dengan PK `uuid`. Schema `cch` tidak punya satu pun tabel itu. |
| 3 | `StateMachine_Ticket.md` | `stateDiagram-v2` | ❌ **Tidak** | 🔴 **SALAH** — memakai state `OPEN / ASSIGNED / IN_PROGRESS / PENDING_3RD_PARTY / RESOLVED / CLOSED`. Status asli adalah `101 / 102 / 103 / 104 / 109`. |
| 4 | `Deployment_Topology.md` | `flowchart TB` | ❌ **Tidak** | 🔴 **SALAH** — AWS, WAF, ALB, Kubernetes, Kafka 3 broker, Redis, Elasticsearch, PostgreSQL HA. Realitanya Laragon + MariaDB 10.4 satu host. |
| 5 | `Sequence_Ingestion_API.md` | `sequenceDiagram` | ❌ **Tidak** | 🔴 **SALAH** — alur WhatsApp → API Gateway → Kafka → AI (Llama 3) → Ticketing Service → PostgreSQL → Notification. Tidak ada Kafka, tidak ada PostgreSQL, tidak ada Llama 3 lokal. |
| 6 | `BPMN_Operational.md` | `sequenceDiagram` | ❌ **Tidak** | 🔴 **SALAH** — swimlane pelanggan/bot/CS/supervisor/MGW dengan webhook callback mitra. Bukan alur CCH. |
| 7 | `Component_C4.md` | `C4Component` | ❌ **Tidak** | 🔴 **SALAH** — Kong/NGINX API Gateway, Kafka, Ticketing Service Node.js, Notification Service Node.js, PostgreSQL 15, Elasticsearch. |
| 8 | `Activity_GagalXray.md` | `stateDiagram-v2` | Sebagian | 🟡 **Perlu revisi** — alur bisnis Gagal X-ray benar secara konsep (`cch_kiriman_gagal_xray` memang ada), tapi state akhir memakai `RESOLVED/CLOSED`, bukan `104/109`. |
| 9-10 | `*.drawio` (9 file) | — | Campuran | 🟡 Banyak yang duplikat dari versi `.md` di atas (jadi mewarisi kesalahan yang sama). |

### 1.2 Diagram di dalam dokumen analisis (bukan folder diagram)

| File | Diagram | Verdict |
|---|---|---|
| `ANALYSIS-CCH-LEGACY-ARCHITECTURE-2026-10-27.md` §3.3 | `stateDiagram-v2` status 101→109 | ✅ **BENAR** — satu-satunya state machine status yang akurat di seluruh workspace |
| `ANALYSIS-CCH-LEGACY-BEDAH-TOTAL-2026-11-03.md` §3 | `graph TD` 8 domain legacy | ✅ Benar (konseptual) |
| `ANALYSIS-CCH-BARU-ARCHITECTURE-2026-10-27.md` §2 | `graph TD` topologi baru | 🟡 Arah benar, tapi menyebut `cch_be_audit_logs` yang **tidak ada** di DB |
| `ANALYSIS-COMPARISON-CCH-LEGACY-VS-BARU-2026-10-27.md` §3 | `graph TD` legacy vs baru | ✅ Cukup akurat |
| `RANCANGAN-IMPLEMENTASI-AI-AUTOMATION-CCH-BARU-2026-11-03.md` §8.3 | `stateDiagram-v2` 101→109 | ✅ **BENAR** (sama dengan legacy architecture) |
| `RANCANGAN-…-2026-11-03.md` §8.4 | `flowchart TD` decision tree AI | 🟡 Rancangan, belum = kode |
| `RANCANGAN-…-2026-11-03.md` §8.5 | `erDiagram` transaksi AI | 🟡 Nama kolom sebagian salah (`Id_Mas`, `Kode_Kantor`, `No_Resi`, `Channel` tidak ada di tabel asli) |
| `DESAIN-ARSITEKTUR-AI-OMNICHANNEL-…-2026-11-05.md` §2.1–2.3, §4.1–4.2 | 5 diagram | ✅ Cukup akurat untuk domain AI (sudah sesuai `app/api/routes/*`) |
| `DOKUMENTASI-LENGKAP-AI-CS-VIRTUAL-…-2026-11-05.md` §2, §3.1 | 2 diagram | ✅ Cukup akurat |
| `documents/todo/SWIMLANE_DIAGRAMS_CCH.md` | 5 swimlane | 🔴 Sama dengan `BPMN_Operational.md` — fiktif |

### 1.3 Rekap

```
Total blok mermaid di workspace      : 501 (88 file)
Tapi ~470 di antaranya ada di documents/backup/* dan documents/todo/* → duplikat berlapis
File diagram murni (documents/diagrams) : 10 .md + 9 .drawio
Dari 10 .md diagram murni:
  ✅ akurat                       : 0
  🟡 perlu revisi                 : 3   (UseCase, Activity_GagalXray, Component_C4 sebagian)
  🔴 salah / sistem fiktif         : 6   (ERD, StateMachine, Deployment, Sequence, BPMN, Component_C4)
Diagram domain legacy yang akurat     : 2   (state machine 101→109, 8 domain) — di file analisis
Diagram domain AI yang akurat         : 7   (di 2 dokumen AI 11-05)
Diagram CCH-BE / CCH-FE aktual        : 0   ← nol diagram arsitektur untuk kode Go & React
```

---

## 2. KESALAHAN STRUKTURAL YANG MENYEBABKAN DIAGRAM TIDAK BISA DIPAKAI

| # | Kesalahan | Dampak |
|---|---|---|
| E-01 | Diagram memakai **PostgreSQL** & `uuid` PK | Salah total: CCH pakai MariaDB, PK `VARCHAR(30)` `ID_Pengaduan` |
| E-02 | Diagram memakai **Kafka / K8s / Kong / Elasticsearch** | Tidak ada di repo; menyesatkan saat onboarding dev |
| E-03 | Diagram status memakai `OPEN..CLOSED` | Kode Go memvalidasi `101/102/103/104/109` (`IsValidStatusTransition`) |
| E-04 | ERD & AI ERD memakai nama kolom karangan | Kolom nyata: `Ringkasan_Pengaduan`, `Uraian_Pengaduan`, `Nomor_Kiriman`, tidak ada `No_Resi`/`Channel`/`Id_Mas` |
| E-05 | Tidak ada diagram untuk **22 modul Go** dan **14 folder fitur React** | Area kerja terbesar tim tidak punya peta sama sekali |
| E-06 | Klaim `cch_be_audit_logs` di diagram arsitektur baru | Tabel itu **tidak ada** di DB (hanya 44 base table; verifikasi 2026-11-09) |

---

## 3. GAMBARAN FAKTA AKTUAL (dasar semua diagram yang benar)

Supaya semua diagram baru konsisten, ini fakta yang sudah diverifikasi:

**Runtime nyata (bukan aspirasi)**
- Legacy: Apache/PHP 8.2 (Slim 4 + PHPMaker 2023 + AdminLTE 3) → MariaDB 10.4.32 `127.0.0.1:3306`, schema `cch`.
- Baru: Vite dev `:5173` → proxy `/api/v1`, `/auth/login`, `/dev/*` → Go Fiber `:8081` (bukan 8080; 8080 dipakai nginx Laragon) → MariaDB yang sama. AI Engine FastAPI `:8000`.
- Tidak ada Kafka, tidak ada PostgreSQL, tidak ada Redis, tidak ada Elasticsearch, tidak ada Kubernetes.

**Basis data (verifikasi 2026-11-09)**
- 44 BASE TABLE + 18 VIEW = 62 objek.
- Tidak ada **foreign key constraint** yang dideklarasikan — relasi bersifat **logis** (`ID_Pengaduan`, `ID_Histori`). ERD wajib menandai ini, jangan menggambar `||--o{` seolah FK enforced.
- 2 tabel milik CCH-BE: `cch_be_status_transition_idempotency`, `cch_be_document_files`.
- Tidak ada tabel audit.

**Status (`cch_jenis_penanganan`, aktif semua)**
`101 ENTRI`, `102 RESPON`, `103 KONFIRMASI`, `104 RESOLVED`, `109 SELESAI`.
`Request_Status`: `0` normal, `1` mohon ditutup, `2` belum selesai.

**Role (`cch_userlevels`)** — 12 baris:
`-2 Anonymous`, `-1 Administrator`, `0 Default`, `1 UPT`, `2 UPT dan Bandara`, `3 Call Center`, `9 Admin UPT`, `10 Regional`, `19 Admin Regional`, `20 Kantor Pusat`, `29 Admin Pusat`, `30 Direksi`.

**ACL** — bitmask 19 aksi (`Add=1, Delete=2, Edit=4, List=8, Admin=16, View=32, Search=64, Import=128, Lookup=256, Push=512, Export=1024, Print=2048, Excel=4096, Word=8192, HTML=16384, XML=32768, CSV=65536, PDF=131072, Email=262144`, `AllPermissions=524287`).

**Follow-up status (`cchfust`)** — `101` Follow-Up ke-1 s/d `115` Follow-Up ke-15.

**Intake draft lifecycle** — `creating` → `created` | `pending_cs`.

**Modul CCH-BE (22)** — `announcements, appsettings, auth, authorization, breadcrumbs, complaints, content, core, csofficers, customers, devauth, documents, followups, gagalxray, health, help, intake, masters, regionals, stats, userlevels, users`.

**Folder fitur CCH-FE (14)** — `admin, ai, auth, common-components, complaints, content, customers, documents, followups, gagalxray, home, intake, reports, stats, workspace`.

**Kualitas saat ini (2026-11-09)** — `go build` ✅, `go vet` ✅, `go test` ❌ **3 test gagal** (`complaints/repository`), `gofmt -l` = **3 file**, `eslint` ❌ **1 error + 99 warning**.

---

## 4. DAFTAR DIAGRAM YANG BELUM ADA (GAP)

Dikelompokkan per kebutuhan tim. Kolom **P** = prioritas.

### Grup A — Arsitektur nyata (paling mendesak: dipakai saat onboarding & presentasi)

| ID | Diagram | Jenis Mermaid | P | Kenapa perlu |
|---|---|---|---|---|
| G-A1 | C4 Context CCH aktual | `flowchart LR` | P0 | Menggantikan `Component_C4.md` yang fiktif |
| G-A2 | C4 Container CCH aktual (Legacy PHP + Go + React + FastAPI + MariaDB) | `flowchart TB` | P0 | Menjelaskan coexistence legacy↔baru |
| G-A3 | Deployment topologi aktual (Laragon single host) | `flowchart TB` | P0 | Menggantikan `Deployment_Topology.md` |
| G-A4 | Sequence runtime request LEGACY | `sequenceDiagram` | P1 | Trace 1 request end-to-end (route→controller→page→model→DB→view) |
| G-A5 | Sequence runtime request BARU (React→Go→Repo→DB) | `sequenceDiagram` | P0 | Peta request lifecycle Go |
| G-A6 | Diagram dependensi 22 modul Go | `flowchart LR` | P1 | Aturan import antar modul |

### Grup B — Data model

| ID | Diagram | Jenis | P | Kenapa perlu |
|---|---|---|---|---|
| G-B1 | ERD inti aktual (cchentri/cchentrimas/cchentridet/cchfu/cchentridok/cchentricus/cchmas/cchdet) | `erDiagram` | P0 | Menggantikan `ERD_Detailed_CCH.md` |
| G-B2 | ERD modul CCH-BE baru (`cch_be_*`, `cch_chatbot_intake_drafts`) | `erDiagram` | P0 | Tidak ada diagram sama sekali |
| G-B3 | Peta VIEW (18 view: `cchelesai*`, `cch_status_*`, `cch_regional`, `cch_cs_officer`, …) | `flowchart LR` | P1 | View adalah kontrak baca yang dipakai laporan |
| G-B4 | Data lineage tulis: `cchentri` → `cchentrimas` + `cchentridet` + `cchmas` | `flowchart TD` | P0 | Jantung business rule, belum ada diagram |
| G-B5 | Matriks tulis bersama legacy↔Go (siapa boleh menulis tabel apa) | `flowchart`/tabel | P0 | Risiko konflik tulis (regional admin vs Go vs PHP) |

### Grup C — Workflow / state machine

| ID | Diagram | Jenis | P | Kenapa perlu |
|---|---|---|---|---|
| G-C1 | State machine status 101→109 (**versi kanonik, satu sumber**) | `stateDiagram-v2` | P0 | Sekarang benar tapi terkubur di file analisis; file `diagrams/` justru salah |
| G-C2 | State machine draft intake (`creating→created/pending_cs`) | `stateDiagram-v2` | P1 | Belum ada |
| G-C3 | State machine follow-up (plan → realize / cancel / edit) | `stateDiagram-v2` | P1 | Belum ada |
| G-C4 | State machine dokumen (upload→preview/download→delete) | `stateDiagram-v2` | P1 | Belum ada |
| G-C5 | Lifecycle delete/arsip tiket | `stateDiagram-v2` | P1 | Keputusan soft/hard delete **belum ada** — diagram ini akan jadi alat keputusan |
| G-C6 | State machine Gagal X-ray (revisi `Activity_GagalXray.md`) | `stateDiagram-v2` | P1 | Perbaiki state akhir agar 104/109 |
| G-C7 | Activity diagram regional admin (updatable view `cch_regional` → `cch_kantor`) | `flowchart TD` | P2 | Pola unik yang mudah disalahpahami |

### Grup D — Auth & authorization

| ID | Diagram | Jenis | P | Kenapa perlu |
|---|---|---|---|---|
| G-D1 | Sequence login JWT (bcrypt/legacy MD5 → HS512 → FE sessionStorage) | `sequenceDiagram` | P0 | Belum ada; kritis untuk security review |
| G-D2 | Flowchart keputusan ACL (`RequireTableAction` → EffectiveMask → allows) | `flowchart TD` | P0 | Bitmask 19 aksi belum pernah digambar |
| G-D3 | Flowchart scope kantor (origin / tujuan / tembusan / Semua_Tujuan) | `flowchart TD` | P0 | Sumber bug paling sering; `FIND_IN_SET` vs `LIKE` |
| G-D4 | Sequence idempotensi status write | `sequenceDiagram` | P1 | Klaim key → transaksi → replay 200 / 409 stale |

### Grup E — Frontend

| ID | Diagram | Jenis | P | Kenapa perlu |
|---|---|---|---|---|
| G-E1 | Peta routing React (29 rute workspace/admin + guard) | `flowchart TD` | P0 | Belum ada; 14 folder fitur tak terpetakan |
| G-E2 | Diagram komponen FE (AppShell → fitur → shared/ui) | `flowchart LR` | P1 | Belum ada |
| G-E3 | Sequence alur guest intake di FE (form → review → consent → submit) | `sequenceDiagram` | P1 | Belum ada |
| G-E4 | Sequence review CS (queue → detail → customer search → create ticket) | `sequenceDiagram` | P1 | Belum ada |

### Grup F — AI Engine & integrasi

| ID | Diagram | Jenis | P | Kenapa perlu |
|---|---|---|---|---|
| G-F1 | Component AI Engine (4 router, 9 service) | `flowchart LR` | P1 | Hanya ada diagram alur, belum ada peta modul |
| G-F2 | Sequence AI → Go BE (`cch_backend_client` → `/api/v1/...`) | `sequenceDiagram` | P1 | Kontrak integrasi belum tergambar |
| G-F3 | Status integrasi nyata (mana yang tersambung, mana yang mock) | `flowchart` | P0 | Banyak dokumen AI mengklaim "selesai" padahal belum |

### Grup G — Manajemen & perencanaan

| ID | Diagram | Jenis | P | Kenapa perlu |
|---|---|---|---|---|
| G-G1 | Journey pelanggan (lapor → tiket → follow-up → selesai) | `journey` | P2 | Belum ada satu pun `journey` di workspace |
| G-G2 | Gantt roadmap WP-01..WP-16 | `gantt` | P1 | Belum ada satu pun `gantt` |
| G-G3 | Quadrant prioritas (dampak vs effort) | `quadrantChart` | P2 | Belum ada |
| G-G4 | Timeline kronologi legacy → baru | `timeline` | P2 | Belum ada |
| G-G5 | Class diagram modul `complaints` (Go) | `classDiagram` | P2 | Semua `classDiagram` yang ada hanya di `documents/backup/*` dan menggambar kelas enterprise fiktif |
| G-G6 | Mindmap domain 57 keluarga fitur legacy | `mindmap` | P2 | Belum ada |

**Rekap gap: 6 grup, 32 diagram belum ada.**

---

## 5. DIAGRAM PRIORITAS — SUDAH DITULIS, SIAP PAKAI

Berikut kode Mermaid yang sudah **diverifikasi terhadap kode & DB aktual**. Bisa langsung ditempel ke file baru.

### G-A2 — C4 Container CCH aktual

```mermaid
flowchart TB
    subgraph Actor["Aktor"]
        Publik["👤 Pelanggan / Publik"]
        Staf["👤 Staf POSIND<br/>UPT / CC / Regional / KP"]
    end

    subgraph LegacyLayer["CCH Legacy — PHP 8.2 (Slim 4 + PHPMaker 2023 + AdminLTE 3)"]
        LegacyWeb["index.php<br/>halaman PHPMaker"]
        LegacyApi["api/index.php<br/>/api/{login,list,view,add,edit,delete,export,lookup,upload}"]
        LegacyChatbot["api/chatbot/*<br/>message · intake · sessions<br/>(dev-only, auth dimatikan)"]
        LegacyAiRouter["src/AiRouter.php<br/>3-tier provider routing"]
    end

    subgraph NewLayer["CCH Baru"]
        FE["CCH-FE — React 18 + Vite<br/>:5173 (dev proxy)"]
        BE["CCH-BE — Go + Fiber v3<br/>:8081 · 22 modul · 41 registrar"]
        AI["CCH-AI-ENGINE — Python FastAPI<br/>:8000 · 4 router · 16 endpoint"]
    end

    subgraph Data["Data & Storage"]
        DB[("MariaDB 10.4.32 · schema cch<br/>44 base table + 18 view")]
        Vault["Private file store<br/>cch_be_document_files + SHA-256"]
        Scanner["ClamAV<br/>(upload scan)"]
    end

    Publik --> LegacyWeb
    Publik --> LegacyChatbot
    Publik --> FE
    Staf --> LegacyWeb
    Staf --> FE

    LegacyWeb --> LegacyApi
    LegacyChatbot --> LegacyAiRouter
    LegacyApi --> DB
    LegacyWeb --> DB

    FE -->|"/api/v1, /auth/login, /dev/*"| BE
    FE -->|"/api/ai"| AI
    BE --> DB
    BE --> Vault
    Vault --> Scanner
    AI -->|"cch_backend_client"| BE
    LegacyApi -.->|"sementara masih ditulis PHP"| DB

    style LegacyLayer fill:#fdecea,stroke:#c0392b
    style NewLayer fill:#e8f6ef,stroke:#1e8449
```

### G-A3 — Deployment topologi aktual

```mermaid
flowchart TB
    subgraph Host["Satu host pengembangan (Laragon, Windows)"]
        subgraph Nginx["nginx Laragon :8080"]
            LegacyPHP["PHP-FPM 8.2<br/>root c:\laragon\www\cch"]
        end

        subgraph Node["Node / Vite :5173"]
            Vite["vite dev server<br/>proxy → 127.0.0.1:8081<br/>header cookie dibuang"]
        end

        subgraph GoProc["Go process :8081"]
            FiberApp["cmd/api — Fiber v3"]
            Flags["41 feature flag<br/>(default-off di kode)"]
        end

        subgraph PyProc["Python :8000"]
            Uvicorn["uvicorn app.main:app"]
        end

        subgraph Maria["MariaDB 10.4.32 :3306"]
            SchemaCCH[("schema cch")]
        end

        Files["files/ (legacy, 777)<br/>private store (CCH-BE)"]
    end

    Browser["Browser"] --> Nginx
    Browser --> Vite
    Vite --> FiberApp
    FiberApp --> SchemaCCH
    FiberApp --> Files
    LegacyPHP --> SchemaCCH
    LegacyPHP --> Files
    Uvicorn --> FiberApp
    Uvicorn -.->|"belum wajib"| SchemaCCH

    style Nginx fill:#fdecea
    style GoProc fill:#e8f6ef
    style PyProc fill:#eaf2fb
```

> Catatan: **tidak ada** WAF, ALB, Kubernetes, Kafka, Redis, Elasticsearch, atau PostgreSQL di sistem ini. Port backend **8081**, bukan 8080.

### G-A5 — Sequence request BARU (React → Go → DB)

```mermaid
sequenceDiagram
    autonumber
    actor Staf
    participant FE as React SPA (:5173)
    participant Proxy as Vite proxy
    participant BE as Fiber (:8081)
    participant MW as requestID + JWT verifier
    participant ACL as authorization.AccessService
    participant Svc as modul (complaints/followups/…)
    participant Repo as repository MySQL
    participant DB as MariaDB cch

    Staf->>FE: klik aksi (mis. ubah status)
    FE->>Proxy: POST /api/v1/complaints/call-center/:id/status<br/>X-Authorization: Bearer …
    Proxy->>BE: forward (cookie dibuang)
    BE->>MW: buat X-Request-ID, verifikasi HS512
    MW-->>BE: VerifiedIdentity (userid→office, parentuserid→report_to)
    BE->>ACL: cek List/View/Add cchentri + cchentrimas
    ACL->>DB: muat status akun, office, role, ACL per tabel
    DB-->>ACL: baris otoritas
    ACL-->>BE: EffectiveMask (role OR, lalu AND token mask)
    alt mask tidak mengizinkan
        BE-->>FE: 403 permission_denied
    else diizinkan
        BE->>Svc: Normalize + validasi transisi 101→102/103/109
        Svc->>Repo: ApplyCallCenterStatusTransition
        Repo->>DB: BEGIN · FOR UPDATE · claim idempotency_key
        Repo->>DB: INSERT cchentrimas · INSERT cchentridet · UPDATE cchentri
        DB-->>Repo: commit
        Repo-->>Svc: StatusTransitionResult
        Svc-->>BE: hasil
        BE-->>FE: 201 created / 200 replay
    end
```

### G-B1 — ERD inti aktual (relasi LOGIS, bukan FK)

```mermaid
erDiagram
    cchentricus ||--o{ cchentri : "ID_Pelanggan (logis)"
    cchentri ||--o{ cchentrimas : "ID_Pengaduan + ID_Histori (logis)"
    cchentri ||--o{ cchentridet : "ID_Pengaduan + ID_Histori (logis)"
    cchentri ||--o{ cchfu : "ID_Pengaduan (logis)"
    cchentri ||--o{ cchentridok : "ID_Pengaduan + ID_Histori (logis)"
    cchentri ||--o{ cchmas : "ID_Pengaduan (logis)"
    cchmas ||--o{ cchdet : "ringkasan kasus"
    cch_kantor ||--o{ cchentri : "Kantor_Asal / Kantor_Tujuan"
    cch_users ||--o{ cchentri : "Ditambah_Oleh / Diubah_Oleh"
    cch_jenis_pengaduan ||--o{ cchentri : "Jenis_Pengaduan"
    cch_jenis_layanan ||--o{ cchentri : "Jenis_Kiriman"
    cch_sumber_pengaduan ||--o{ cchentri : "Sumber_Pengaduan"
    cchfust ||--o{ cchfu : "Kode_FollowUp = Status"
    cch_jenis_dokumen ||--o{ cchentridok : "Jenis_Dokumen"

    cchentri {
        varchar(30) ID_Pengaduan PK
        varchar(30) ID_Histori
        varchar(30) ID_Pelanggan
        varchar(100) Nama_Pelanggan
        varchar(100) Email_Pelanggan
        varchar(30) Nomor_HP_Pelanggan
        text Alamat_Pelanggan
        varchar(10) Kantor_Asal
        varchar(10) Kantor_Tujuan
        varchar(255) Kantor_Tembusan
        varchar(255) Semua_Tujuan
        varchar(10) Jenis_Pengaduan
        varchar(10) Sumber_Pengaduan
        varchar(10) Jenis_Kiriman
        varchar(30) Nomor_Kiriman
        datetime Tanggal_Pengaduan
        varchar(10) Kantor_Asal_Kiriman
        varchar(10) Kantor_Tujuan_Kiriman
        text Ringkasan_Pengaduan
        text Uraian_Pengaduan
        varchar(5) Status_Akhir
        datetime Tanggal_Status
        varchar(10) Kantor_Status
        tinyint Request_Status
        varchar(50) Ditambah_Oleh
        varchar(50) Diubah_Oleh
    }
    cchentrimas {
        varchar(30) ID_Pengaduan PK
        varchar(30) ID_Histori PK
        varchar(5) Status_Update PK
        varchar(10) Kantor_Asal_Update PK
        varchar(10) Kantor_Tujuan_Update
        datetime Tanggal_Update
        text Deskripsi_Update
        varchar(50) Petugas_Update
        int Durasi_Antar_Status
    }
    cchentridet {
        varchar(30) ID_Pengaduan PK
        varchar(30) ID_Histori PK
        varchar(5) Status_Update PK
        varchar(10) Kantor_Asal_Update PK
        varchar(10) Kantor_Tujuan_Update PK
    }
    cchfu {
        varchar(30) ID_Pengaduan PK
        varchar(10) Kantor PK
        char(3) Status PK
        text Catatan_Rencana
        datetime Tanggal_Rencana
        varchar(50) Petugas_Rencana
        text Keterangan
        datetime Tanggal_Realisasi
        varchar(50) Petugas_Realisasi
    }
    cchentridok {
        varchar(30) ID_Pengaduan
        varchar(30) ID_Histori
        varchar(10) Jenis_Dokumen
        varchar(255) Nama_File
        varchar(255) Folder
        varchar(10) Kantor_Upload
        varchar(50) Ditambah_Oleh
    }
    cchentricus {
        varchar(30) ID_Pelanggan PK
        varchar(100) Nama_Lengkap
        varchar(100) Email
        varchar(30) Nomor_HP
        text Alamat
        varchar(10) Kantor_Tambah
        varchar(10) Kantor_Ubah
    }
```

> **Penting:** MariaDB tidak mendeklarasikan foreign key. `||--o{` di atas adalah **relasi logis** yang dijaga aplikasi. Jangan menuliskan "ON DELETE CASCADE" — tidak ada.

### G-B2 — ERD modul CCH-BE baru

```mermaid
erDiagram
    cchentri ||--o{ cch_be_document_files : "complaint_id"
    cchentri ||--o{ cch_be_status_transition_idempotency : "complaint_id"
    cch_users ||--o{ cch_be_document_files : "uploaded_by"
    cchentricus |o--o{ cch_chatbot_intake_drafts : "customer_id nullable"
    cchentri |o--o{ cch_chatbot_intake_drafts : "ticket_id nullable"

    cch_be_status_transition_idempotency {
        varchar idempotency_key PK
        char(64) request_hash
        varchar(30) complaint_id
        varchar(30) history_id
        varchar(5) status_code
        datetime applied_at
    }
    cch_be_document_files {
        varchar document_id PK
        varchar(30) complaint_id
        varchar(30) history_id
        varchar(10) document_type
        varchar(10) office_code
        varchar(50) uploaded_by
        varchar(100) media_type
        varchar(10) file_extension
        bigint file_size
        char(64) sha256
        varchar(255) storage_key
        varchar(100) idempotency_key
        char(64) request_hash
        datetime created_at
    }
    cch_chatbot_intake_drafts {
        bigint id PK
        varchar conversation_id
        int user_id
        varchar(20) status "creating / created / pending_cs"
        varchar(30) customer_id
        json intake_payload
        text summary
        datetime consent_at
        varchar(30) ticket_id
        varchar(50) review_reason
        datetime created_at
        datetime updated_at
    }
```

### G-C1 — State machine status kanonik (101→109)

```mermaid
stateDiagram-v2
    [*] --> S101

    S101: 101 ENTRI
    S102: 102 RESPON
    S103: 103 KONFIRMASI
    S104: 104 RESOLVED
    S109: 109 SELESAI

    S101 --> S102 : kantor tujuan mulai telusur
    S101 --> S103 : butuh klarifikasi pengirim
    S101 --> S109 : selesai seketika

    S102 --> S103 : butuh dokumen / cek fisik
    S102 --> S104 : solusi disepakati
    S102 --> S109 : pelanggan puas

    S103 --> S102 : tanggapan diterima
    S103 --> S104 : bukti lengkap
    S103 --> S109 : ditutup manual

    S104 --> S103 : banding / keberatan
    S104 --> S109 : verifikasi akhir

    S109 --> [*] : terkunci permanen (immutable)

    note right of S109
        Kode Go IsValidStatusTransition:
        dari 109 tidak ada transisi keluar.
        expected == target ditolak.
    end note
```

Sumber kebenaran: `internal/modules/complaints/status_transition.go` baris 43-59.

### G-C2 — State machine draft intake

```mermaid
stateDiagram-v2
    [*] --> Draft_baru : POST /intake/submissions
    Draft_baru --> creating : claim conversation_id (atomic UPDATE … WHERE status='creating')
    creating --> created : legacy Add sukses + reconciliation
    creating --> pending_cs : profil tidak cocok / referensi gagal / create gagal
    pending_cs --> creating : CS verifikasi + attestation → create-ticket
    pending_cs --> pending_cs : routing/alamat belum lengkap
    created --> [*] : ticket_id terisi
```

### G-C3 — State machine follow-up

```mermaid
stateDiagram-v2
    [*] --> Rencana : POST .../followups (plan)
    Rencana --> Rencana : PUT (edit rencana)
    Rencana --> Batal : cancel
    Rencana --> Realisasi : PUT .../{followupId} (realize)
    Realisasi --> [*]
    Batal --> [*]
    note right of Rencana
        Status 101..115 dari cchfust
        (Follow-Up ke-1 s/d ke-15).
        cchfuhi = view jatuh tempo hari ini
        yang belum realisasi.
    end note
```

### G-C5 — Lifecycle delete/arsip (BELUM ADA KEPUTUSAN — diagram sebagai alat rapat)

```mermaid
stateDiagram-v2
    [*] --> Aktif : tiket dibuat (101..104)
    Aktif --> Selesai : status 109
    Selesai --> View : cchselesai (view, bukan salinan)
    Aktif --> Dihapus_Draft : DELETE /complaints/:id — saat ini diimplementasi
    Dihapus_Draft --> [*]

    state "BELUM DIPUTUSKAN" as Keputusan
    Selesai --> Keputusan : soft delete? arsip? permanen?
    Keputusan --> Arsip_Soft : opsi A: flag arsip, data tetap
    Keputusan --> Hapus_Hard : opsi B: hapus fisik (butuh audit + retensi)
    Arsip_Soft --> [*]
    Hapus_Hard --> [*]

    note right of Dihapus_Draft
        Saat ini DELETE sudah ada di
        DeleteComplaintService.
        Risiko: cchentrimas/cchentridet/
        cchfu/cchentridok ikut yatim.
        Perlu keputusan produk.
    end note
```

### G-D1 — Sequence login JWT

```mermaid
sequenceDiagram
    autonumber
    actor Staf
    participant FE as React (:5173)
    participant BE as Go (:8081)
    participant DB as MariaDB cch

    Staf->>FE: username + password
    FE->>BE: POST /auth/login
    BE->>DB: SELECT … FROM cch_users WHERE Username=?
    DB-->>BE: Password (bcrypt ATAU MD5 legacy), User_Level, Office, Report_To, Locked, Activated
    alt bcrypt cocok
        BE->>BE: bcrypt.CompareHashAndPassword ✅
    else MD5 legacy cocok
        BE->>BE: verifikasi hash legacy ✅ (jalur migrasi)
    else gagal
        BE-->>FE: 401
    end
    BE->>BE: susun claims HS512<br/>username/userid/parentuserid/userlevelid/permission
    BE-->>FE: { token }
    FE->>FE: simpan di sessionStorage (tab-scoped)
    Note over FE,BE: Setiap request berikutnya membawa<br/>X-Authorization: Bearer …<br/>Server selalu revalidasi ke DB<br/>(status/office/role bisa berubah)
```

### G-D2 — Flowchart keputusan ACL

```mermaid
flowchart TD
    Req["Request terautentikasi"] --> Act["Aksi yang diminta<br/>List / View / Add / Edit / Delete / Export …"]
    Act --> Load["AccessRepository: muat akun<br/>status · Locked · Activated · Office · Report_To"]
    Load --> Gagal1{"Akun aktif?"}
    Gagal1 -- tidak --> Deny["403 permission_denied"]
    Gagal1 -- ya --> Roles["Ambil baris cch_userlevelpermissions<br/>untuk semua role user"]
    Roles --> Or["OR semua mask role"]
    Or --> IsAdmin{"Level -1 (Administrator)?"}
    IsAdmin -- ya --> All["mask = AllPermissions (524287)"]
    IsAdmin -- tidak --> Keep["pakai mask gabungan"]
    All --> Token
    Keep --> Token{"Token mask > 0?"}
    Token -- ya --> And["mask = mask AND token_mask"]
    Token -- tidak --> Cek
    And --> Cek{"mask AND action == action?"}
    Cek -- tidak --> Deny
    Cek -- ya --> Office{"Scope kantor cocok?<br/>origin / tujuan / tembusan / Semua_Tujuan"}
    Office -- tidak --> Deny
    Office -- ya --> Allow["lanjut ke service"]

    style Deny fill:#fdecea,stroke:#c0392b
    style Allow fill:#e8f6ef,stroke:#1e8449
```

### G-D3 — Flowchart scope kantor (sumber bug utama)

```mermaid
flowchart TD
    Start["Tiket dibaca untuk office X"] --> Kind{"Jenis scope?"}
    Kind -- "list terbuka" --> Origin{"cchentri.Kantor_Asal == X?"}
    Kind -- "terima" --> Target{"cchentridet.Kantor_Tujuan_Update == X<br/>AND Status_Update = 101"}
    Kind -- "laporan ringkas" --> Exact["Exact ticket-distribution match"]
    Kind -- "regional admin" --> Reg{"cch_kantor.Regional == X<br/>OR Kode_Kantor == X"}

    Origin -- tidak --> Semi{"Semua_Tujuan / Kantor_Tembusan<br/>memuat X?"}
    Semi -- tidak --> No["404 / tidak terlihat"]
    Semi -- ya --> Yes["terlihat"]

    Target -- ya --> Yes
    Target -- tidak --> No
    Exact --> Yes
    Reg -- ya --> Yes
    Reg -- tidak --> No

    note1["Legacy memakai LIKE '%X%'<br/>(rawan false positive:<br/>'40005' cocok '4000500')"]
    note2["Go memakai exact token / FIND_IN_SET<br/>(lebih aman, deviasi disengaja)"]
    Semi -.-> note1
    Semi -.-> note2
```

### G-E1 — Peta routing React

```mermaid
flowchart TD
    Root["/ (routes.jsx)"] --> Landing["LandingPage"]
    Root --> AuthLayout["AuthLayout"]
    Root --> Shell["AppShell (guard)"]
    Root --> Admin["/admin (guard admin)"]

    AuthLayout --> Login["/login"]
    AuthLayout --> DevLogin["/dev-login"]

    Shell --> Intake["/intake, /intake/result"]
    Shell --> Review["/review, /review/drafts/:id"]
    Shell --> WS["/workspace"]

    WS --> Dashboard["index — WorkspaceDashboard"]
    WS --> FU["follow-ups · all · due-today"]
    WS --> Comp["complaints/create · open · completed<br/>received-open · sent-open · status-list<br/>open/:id · completed/:id"]
    WS --> Rep["reports: received-unresponded · sent-unresponded<br/>breakdown · duration · office-summary"]
    WS --> Xray["gagal-xray"]
    WS --> Stats["stats/visitors"]
    WS --> Sent["analytics/sentiment"]
    WS --> Social["ai/social-monitoring"]
    WS --> Prof["profile"]
    WS --> Masters["admin/masters"]

    Admin --> Users["users"]
    Admin --> Levels["user-levels"]
    Admin --> AMasters["masters"]
    Admin --> AStats["stats/visitors"]
    Admin --> ASent["analytics/sentiment"]
    Admin --> ASocial["ai/social-monitoring"]
```

### G-F1 — Component AI Engine

```mermaid
flowchart LR
    subgraph API["app/api/routes — 4 router"]
        R1["health.py<br/>/healthz"]
        R2["virtual_cs.py<br/>/chat · /analyze · /track/:no<br/>/analytics/sentiment-stats<br/>/copilot/classify · /copilot/suggest-response"]
        R3["social_monitor.py<br/>/agent/status · toggle · poll-now<br/>/ingest · /feed · /webhook/:platform"]
        R4["core.py<br/>/search · /notifications · mark-read"]
    end

    subgraph SVC["app/services — 9 layanan"]
        S1["virtual_cs_agent"]
        S2["social_listener"]
        S3["sentiment_engine"]
        S4["analytics_service"]
        S5["copilot_service"]
        S6["pos_extractor"]
        S7["llm_client"]
        S8["cch_backend_client"]
        S9["agentic_worker"]
        S10["core_service"]
    end

    R2 --> S1
    R2 --> S3
    R2 --> S5
    R3 --> S2
    R3 --> S9
    R4 --> S10
    S1 --> S6
    S1 --> S7
    S1 --> S8
    S2 --> S3
    S4 --> S3
    S9 --> S2

    S8 -->|"HTTP"| Go["CCH-BE :8081"]
```

### G-F3 — Status integrasi nyata

```mermaid
flowchart TB
    FE["React FE"] -->|"✅ /api/v1 tersambung"| BE["Go BE"]
    FE -->|"/api/ai → :8000"| AI["FastAPI"]
    AI -->|"cch_backend_client — perlu verifikasi kontrak"| BE
    BE -->|"✅"| DB[("MariaDB cch")]

    LegacyIntake["api/chatbot/intake.php"] -.->|"⚠️ dev-only, auth dimatikan"| LegacyApi["legacy /api/add/cchentri"]
    LegacyApi --> DB

    Go["Go guest intake flag"] -.->|"❌ MASIH false"| Off["CCH_ENABLE_GUEST_INTAKE_<br/>SUBMISSION_API=false<br/>REVIEW_API=false"]

    style Off fill:#fdecea,stroke:#c0392b
```

### G-G2 — Gantt roadmap

```mermaid
gantt
    title Roadmap CCH Baru (baseline 2026-11-09)
    dateFormat  YYYY-MM-DD
    axisFormat  %d %b

    section P0 Perbaikan
    R-01 selaraskan 3 test Go gagal      :crit, r01, 2026-11-10, 2d
    R-02 hapus duplikat count (eslint)   :crit, r02, 2026-11-10, 1d
    WP-08 gofmt 3 file                   :r03, after r02, 1d
    WP-16 commit baseline                :crit, r04, 2026-11-13, 1d

    section P0 Fitur
    WP-01 route multi-role status        :w01, 2026-11-14, 5d
    WP-03 read scope role lain           :w03, after w01, 5d
    WP-07 integration test MariaDB       :w07, 2026-11-14, 4d

    section P1
    R-03 turunkan 99 warning eslint      :r05, 2026-11-20, 5d
    WP-06 permission matrix WRITE        :w06, 2026-11-20, 8d
    WP-11 export Excel + regional        :w11, 2026-11-25, 6d

    section P1 Keamanan
    WP-09 audit log + PII retention      :w09, 2026-12-01, 8d
    WP-13 rotasi JWT + fence legacy      :w13, 2026-12-01, 5d
    WP-12 aktifkan intake                :w12, after w13, 3d
```

### G-G5 — Class diagram modul complaints (Go)

```mermaid
classDiagram
    class Service {
        -authorization *AccessService
        -repository ComplaintRepository
        +ListOpenForCallCenter()
        +GetForCallCenter()
        +ListHistory()
        +ListStatusOptions()
    }
    class CreateComplaintService {
        +CreateComplaint()
    }
    class UpdateComplaintService {
        +UpdateComplaint()
    }
    class DeleteComplaintService {
        +DeleteComplaint()
    }
    class StatusTransitionService {
        +ApplyForCallCenter()
        +ApplyStatusTransition()
    }
    class CallCenterLookupService {
        +Get()
    }
    class ComplaintRepository {
        <<interface>>
    }
    class MySQLComplaintRepository {
        -db *sql.DB
    }
    class StatusTransitionRequest {
        +ExpectedStatusCode string
        +StatusCode string
        +Normalize()
    }

    Service --> ComplaintRepository
    CreateComplaintService --> ComplaintRepository
    UpdateComplaintService --> ComplaintRepository
    DeleteComplaintService --> ComplaintRepository
    StatusTransitionService --> ComplaintRepository
    CallCenterLookupService --> ComplaintRepository
    ComplaintRepository <|.. MySQLComplaintRepository
    StatusTransitionService ..> StatusTransitionRequest
    note for StatusTransitionService "ApplyForCallCenter = role 3 saja.<br/>ApplyStatusTransition = multi-role<br/>-1,1,2,3,9,10,19,20,29"
```

### G-C4 — State machine dokumen tiket

```mermaid
stateDiagram-v2
    [*] --> Belum_ada : tiket dibuat
    Belum_ada --> Terunggah : POST .../documents (multipart)
    Terunggah --> Terindeks : metadata masuk cch_be_document_files
    Terindeks --> Terverifikasi : ClamAV scan bersih
    Terindeks --> Karantina : ClamAV menemukan ancaman
    Terverifikasi --> Dipratinjau : GET .../preview (inline)
    Terverifikasi --> Diunduh : GET .../file (attachment)
    Dipratinjau --> Terverifikasi
    Diunduh --> Terverifikasi
    Terverifikasi --> Dihapus : DELETE .../documents/:documentId
    Karantina --> Dihapus
    Dihapus --> [*]

    note right of Dihapus
        Hapus = row cch_be_document_files
        + file fisik best-effort.
        TIDAK menyentuh cchentridok
        (tabel legacy) — deviasi disengaja.
    end note
```

### G-D4 — Sequence idempotensi status write

```mermaid
sequenceDiagram
    autonumber
    participant FE as React
    participant BE as Go
    participant DB as MariaDB

    FE->>BE: POST /complaints/call-center/:id/status<br/>{expected:"101", status:"102"}<br/>Idempotency-Key: k-123
    BE->>DB: SELECT * FROM cch_be_status_transition_idempotency<br/>WHERE idempotency_key='k-123'
    alt key belum ada
        BE->>DB: BEGIN
        BE->>DB: SELECT … FROM cchentri WHERE ID_Pengaduan=? FOR UPDATE
        DB-->>BE: Status_Akhir saat ini
        alt status != expected
            BE-->>FE: 409 stale (status sudah berubah)
        else cocok
            BE->>DB: INSERT idempotency_key + request_hash
            BE->>DB: INSERT cchentrimas (snapshot, Durasi_Antar_Status)
            BE->>DB: INSERT cchentridet
            BE->>DB: UPDATE cchentri.Status_Akhir / Tanggal_Status / Kantor_Status
            BE->>DB: COMMIT
            BE-->>FE: 201 created
        end
    else key sudah ada
        alt request_hash sama
            BE-->>FE: 200 replay (tidak menulis ulang)
        else request_hash beda
            BE-->>FE: 409 idempotency_conflict
        end
    end
```

### G-E3 — Sequence guest intake di FE

```mermaid
sequenceDiagram
    autonumber
    actor Pelanggan
    participant FE as React /intake
    participant BE as Go intake
    participant Legacy as Legacy CCH

    Pelanggan->>FE: buka /intake
    FE->>BE: POST /api/v1/intake/sessions (guest)
    BE-->>FE: conversation_id
    Pelanggan->>FE: isi form (keluhan, resi, alamat)
    FE->>FE: validasi lokal
    FE->>Pelanggan: tampilkan ringkasan + checkbox consent
    Pelanggan->>FE: centang consent → submit
    FE->>BE: POST /api/v1/intake/submissions
    BE->>BE: sanitasi PII · cek referensi aktif
    BE->>Legacy: login teknis + /api/add/cchentri
    Legacy-->>BE: ID_Pengaduan
    BE->>BE: reconciliation field-by-field
    BE-->>FE: 201 {status:"created", ticket_id}
    FE->>Pelanggan: tampilkan nomor tiket

    alt profil tidak cocok unik
        BE-->>FE: 202 {status:"pending_cs"}
        FE->>Pelanggan: "menunggu verifikasi CS"
    end

    note over BE: Flag CCH_ENABLE_GUEST_INTAKE_SUBMISSION_API<br/>saat ini = false. Alur belum aktif.
```

### G-E4 — Sequence review CS

```mermaid
sequenceDiagram
    autonumber
    actor CS
    participant FE as React /review
    participant BE as Go intake/review
    participant Legacy as Legacy CCH

    CS->>FE: buka queue
    FE->>BE: GET /api/v1/intake/review/drafts
    BE-->>FE: daftar pending_cs (PII disamarkan)
    CS->>FE: pilih draft
    FE->>BE: GET /api/v1/intake/review/drafts/:id
    BE-->>FE: payload + alasan pending
    CS->>FE: cari profil pelanggan
    FE->>BE: GET lookup customer (limit 20)
    BE-->>FE: kandidat
    CS->>FE: pilih kandidat + centang attestation
    FE->>BE: POST /drafts/:id/create-ticket
    BE->>BE: claim draft (status='creating')
    BE->>Legacy: create ticket via gateway
    Legacy-->>BE: ID_Pengaduan
    BE->>BE: status='created' + ticket_id
    BE-->>FE: 201 {ticket_id}
    FE->>CS: tiket tampil di workspace
```

### G-A4 — Sequence request LEGACY

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Web as Apache/PHP
    participant R as src/routes.php
    participant C as *Controller
    participant P as generated page class
    participant M as Model
    participant DB as MariaDB

    User->>Web: GET /cchentrilist
    Web->>R: dispatch Slim route
    R->>C: CchentriController::list
    C->>C: ControllerBase::runPage
    C->>P: instantiate CchentriList
    P->>M: query via Doctrine DBAL
    M->>DB: Conn() lazy — SELECT …
    DB-->>M: rows
    M-->>P: data
    P-->>C: render
    C-->>Web: PhpRenderer views/…
    Web-->>User: HTML penuh (bootstrap ulang per request)

    Note over Web,M: Setiap klik = bootstrap ulang seluruh<br/>PHPMaker + koneksi DB baru.<br/>Ini sumber utama latensi legacy.
```

### G-A6 — Dependensi 22 modul Go

```mermaid
flowchart LR
    subgraph Platform["internal/platform"]
        Auth["authentication"]
        ACL["httpapi.RequireTableAction"]
        Cfg["config"]
        DBp["database"]
        Http["httpapi"]
    end

    subgraph Core["Fondasi domain"]
        Authorization["authorization"]
        Health["health"]
        Core["core"]
        Content["content"]
    end

    subgraph Business["Domain bisnis"]
        Complaints["complaints"]
        Followups["followups"]
        Documents["documents"]
        Customers["customers"]
        Intake["intake"]
        GagalXray["gagalxray"]
    end

    subgraph Admin["Administrasi"]
        Users["users"]
        DevAuth["devauth"]
        UserLevels["userlevels"]
        Breadcrumbs["breadcrumbs"]
        Regionals["regionals"]
        CsOfficers["csofficers"]
        AppSettings["appsettings"]
        Announcements["announcements"]
        Help["help"]
        Masters["masters (11 sub)"]
        Stats["stats"]
    end

    Auth --> Http
    Cfg --> Http
    DBp --> Http
    Authorization --> ACL
    ACL --> Http

    Complaints --> Authorization
    Followups --> Authorization
    Documents --> Authorization
    Customers --> Authorization
    Intake --> Authorization
    GagalXray --> Authorization

    Complaints --> Followups
    Complaints --> Documents
    Intake --> Customers
    Intake --> Complaints

    Users --> Authorization
    UserLevels --> Authorization
    Regionals --> Masters
    CsOfficers --> Users

    style Platform fill:#eaf2fb
    style Core fill:#f3f0fb
    style Business fill:#e8f6ef
    style Admin fill:#fdf6e3
```

### G-B4 — Data lineage tulis `cchentri`

```mermaid
flowchart TD
    Add["INSERT cchentri<br/>(master tiket)"] --> RowInserted["rowInserted hook legacy"]

    RowInserted --> H1["INSERT cchentrimas<br/>status awal 101 + Durasi_Antar_Status"]
    RowInserted --> H2["INSERT cchentridet<br/>distribusi ke Kantor Asal / Tujuan / Tembusan"]
    RowInserted --> H3["INSERT cchmas + cchdet<br/>ringkasan kasus"]

    H1 --> Upd["UPDATE cchentri<br/>Status_Akhir · Kantor_Status<br/>Tanggal_Status · Request_Status"]
    H2 --> Upd
    H3 --> Upd

    Upd --> Calc["Hitung Durasi_Antar_Status<br/>selisih dari status sebelumnya"]
    Calc --> H1

    H1 --> Views["18 VIEW membaca hasil:<br/>cchelesai · cchselesaimas · cchselesaidok<br/>cch_status_*_kirim/terima · cchfual · cchfuhi"]
    H2 --> Views
    Upd --> Views

    note1["CCH-BE menulis jalur ini lewat<br/>ApplyCallCenterStatusTransition<br/>dalam 1 transaksi + idempotency"]
    note2["Legacy menulis lewat halaman PHP<br/>(masih bisa, belum di-fence)"]
    Views -.-> note1
    Views -.-> note2

    style note2 fill:#fdecea,stroke:#c0392b
```

### G-B5 — Matriks kepemilikan tulis (siapa boleh menulis)

```mermaid
flowchart LR
    subgraph Writers["Penulis tabel"]
        PhpLegacy["PHP legacy<br/>(halaman generated + custom)"]
        GoLegacy["Go: gateway legacycch<br/>(intake submission/review)"]
        GoDirect["Go: repository MySQL<br/>(tulis langsung)"]
        Migration["Migrasi 0001/0002"]
    end

    subgraph Tables["Tabel"]
        T1["cchentri / cchentrimas / cchentridet"]
        T2["cchfu"]
        T3["cchentridok (legacy)"]
        T4["cch_be_document_files"]
        T5["cch_be_status_transition_idempotency"]
        T6["cch_kantor (via view cch_regional)"]
        T7["cch_chatbot_intake_drafts"]
        T8["cch_stats_*"]
    end

    PhpLegacy -->|"⚠️ masih terbuka"| T1
    PhpLegacy -->|"⚠️ masih terbuka"| T2
    PhpLegacy --> T3
    PhpLegacy --> T6

    GoLegacy -->|"via API Add + rowInserted PHP"| T1
    GoLegacy --> T7

    GoDirect --> T1
    GoDirect --> T2
    GoDirect --> T4
    GoDirect --> T5
    GoDirect --> T6
    GoDirect --> T8

    Migration --> T4
    Migration --> T5

    note_risk["RISIKO: 2 penulis pada tabel yang sama<br/>tanpa versioning → stale write.<br/>Perlu fence sebelum deploy."]
    PhpLegacy -.-> note_risk
    GoDirect -.-> note_risk

    style note_risk fill:#fdecea,stroke:#c0392b
```

### G-G1 — Journey pelanggan

```mermaid
journey
    title Perjalanan pelanggan CCH (as-is + target)
    section Lapor
      Sadar ada masalah kiriman: 2: Pelanggan
      Cari kanal (web/chatbot/WA/loket): 3: Pelanggan
      Isi data keluhan: 2: Pelanggan
    section Verifikasi
      Consent data pribadi: 3: Pelanggan
      Tiket terbit atau ditahan CS: 4: Pelanggan, CS
    section Penanganan
      Kantor tujuan mulai telusur: 3: PosIND
      Follow-up 1..15: 2: Petugas
      Butuh dokumen tambahan: 2: Petugas, Pelanggan
    section Selesai
      Solusi disepakati (104): 4: Pelanggan, PosIND
      Tiket ditutup (109): 5: Pelanggan, Supervisor
```

### G-G3 — Quadrant prioritas

```mermaid
quadrantChart
    title Prioritas pekerjaan CCH (dampak vs usaha)
    x-axis "Usaha rendah" --> "Usaha tinggi"
    y-axis "Dampak rendah" --> "Dampak tinggi"
    quadrant-1 "Kerjakan sekarang"
    quadrant-2 "Rencanakan"
    quadrant-3 "Abaikan dulu"
    quadrant-4 "Quick win"
    "R-01 fix 3 test gagal": [0.15, 0.92]
    "R-02 duplikat count": [0.08, 0.85]
    "WP-08 gofmt": [0.05, 0.55]
    "WP-16 commit baseline": [0.12, 0.95]
    "WP-01 route multi-role": [0.55, 0.90]
    "WP-03 read scope role": [0.60, 0.82]
    "WP-06 permission WRITE": [0.70, 0.75]
    "WP-07 integration MariaDB": [0.45, 0.70]
    "R-03 99 warning": [0.40, 0.35]
    "WP-11 export Excel": [0.65, 0.50]
    "WP-09 audit log": [0.75, 0.65]
    "WP-13 rotasi JWT": [0.50, 0.88]
```

---

## 6. URUTAN PENGERJAAN YANG DISARANKAN

| Gelombang | Diagram | Alasan |
|---|---|---|
| **1 — penuhi gap kritis** | G-A2, G-A3, G-A5, G-B1, G-B2, G-C1, G-D1, G-D2, G-E1 | Semua ini menggantikan diagram fiktif atau menutup area yang tim sedang kerjakan |
| **2 — workflow & data** | G-B4, G-B5, G-C2, G-C3, G-C4, G-C5, G-D3, G-D4 | Dibutuhkan saat WP-01/WP-04/WP-06 dikerjakan |
| **3 — pelengkap** | G-A1, G-A4, G-A6, G-B3, G-F1, G-F2, G-F3, G-E2, G-E3, G-E4 | Onboarding & dokumentasi API |
| **4 — manajemen** | G-G1..G-G6 | Presentasi stakeholder |

**Aturan penulisan diagram (supaya tidak terulang kesalahan lama):**
1. Semua nama tabel/kolom **harus** diambil dari `INFORMATION_SCHEMA`, bukan dikarang.
2. Semua kode status **harus** dari `cch_jenis_penanganan` / `status_transition.go`.
3. Jangan menggambar Kafka/PostgreSQL/K8s selama belum ada di repo.
4. Tandai jelas relasi **logis** vs **FK enforced** (di CCH semuanya logis).
5. Satu diagram = satu sumber kebenaran; taruh di `Project-APP-CCH-ke1/docs/diagrams/` (dekat kode), bukan di `documents/diagrams/` yang sudah berisi file fiktif.
6. Kalau diagram menggambarkan hal yang **belum diputuskan** (mis. delete/arsip), beri label eksplisit "BELUM DIPUTUSKAN".

---

## 7. LOKASI FILE YANG DISARANKAN

```
Project-APP-CCH-ke1/docs/diagrams/
├── 01-arsitektur/
│   ├── context-c4.md              (G-A1)
│   ├── container-c4.md            (G-A2)
│   ├── deployment-actual.md       (G-A3)
│   ├── seq-legacy-request.md      (G-A4)
│   ├── seq-new-request.md         (G-A5)
│   └── module-dependencies.md     (G-A6)
├── 02-data/
│   ├── erd-core-actual.md         (G-B1)
│   ├── erd-cch-be.md              (G-B2)
│   ├── view-map.md                (G-B3)
│   ├── write-lineage.md           (G-B4)
│   └── write-ownership.md         (G-B5)
├── 03-workflow/
│   ├── state-status-101-109.md    (G-C1)  ← satu-satunya sumber kebenaran status
│   ├── state-intake-draft.md      (G-C2)
│   ├── state-followup.md          (G-C3)
│   ├── state-document.md          (G-C4)
│   ├── state-delete-archive.md    (G-C5)
│   ├── state-gagal-xray.md        (G-C6)
│   └── activity-regional-admin.md (G-C7)
├── 04-security/
│   ├── seq-login-jwt.md           (G-D1)
│   ├── acl-decision.md            (G-D2)
│   ├── office-scope.md            (G-D3)
│   └── seq-status-idempotency.md  (G-D4)
├── 05-frontend/
│   ├── routing-map.md             (G-E1)
│   ├── component-map.md           (G-E2)
│   ├── seq-guest-intake.md        (G-E3)
│   └── seq-cs-review.md           (G-E4)
├── 06-ai/
│   ├── component-ai-engine.md     (G-F1)
│   ├── seq-ai-to-go.md            (G-F2)
│   └── integration-status.md      (G-F3)
└── 07-manajemen/
    ├── journey-pelanggan.md       (G-G1)
    ├── gantt-roadmap.md           (G-G2)
    ├── quadrant-prioritas.md      (G-G3)
    ├── timeline-kronologi.md      (G-G4)
    ├── class-complaints.md        (G-G5)
    └── mindmap-domain-legacy.md   (G-G6)
```

**Catatan penutup:** `documents/diagrams/*.md` yang fiktif (6 file) sebaiknya diberi header `> ⚠️ DOKUMEN ASPIRASIONAL — BUKAN ARSITEKTUR AKTUAL` atau dipindahkan ke `documents/archive/`, supaya tidak dipakai sebagai acuan.

---

**Verifikasi:** dokumen ini disusun dari pembacaan kode (`status_transition.go`, `permissions.go`, `routes.go`, `main.go`, `vite.config.js`, `main.py`, `app/api/routes/*`) dan metadata `INFORMATION_SCHEMA` schema `cch`. Tidak ada baris data pelanggan yang dibaca, tidak ada write DB, tidak ada commit.
