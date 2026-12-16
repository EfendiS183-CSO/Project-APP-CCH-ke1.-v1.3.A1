# DOKUMENTASI APLIKASI — CCH (Customer Complaint Handling)
## PT Pos Indonesia (Persero)

| Atribut | Keterangan |
|---|---|
| **Nama Aplikasi** | CCH — Customer Complaint Handling (CCH Baru / CCH Modern) |
| **Organisasi** | PT Pos Indonesia (Persero) |
| **Versi Dokumen** | 1.0 |
| **Tanggal Dokumen** | 16 November 2026 |
| **Status** | Dokumentasi Aplikasi (As-Is Terverifikasi) |
| **Cakupan** | Aplikasi CCH Baru (`Project-APP-CCH-ke1`) meliputi Backend, Frontend, AI Engine |
| **Audiens** | **Non-Teknis**: manajemen, supervisor, petugas operasional, QA, trainer. **Teknis**: developer, arsitek, DBA, DevOps, auditor |
| **Dokumen Terkait** | `MANUAL_BOOK_PENGOPERASIAN_CCH.md` (panduan pengguna), `DIAGRAM-GAP-ANALYSIS-CCH-2026-11-09.md` (inventaris diagram), `LEMBAR-CATATAN-REVISI-TERBARU.MD` (catatan revisi tim) |
| **Dokumen Menyusul** | BRD, SRS, FSD (di luar cakupan dokumen ini) |

> **Cara membaca dokumen ini.**
> Setiap bab punya dua lapis. **Ringkasan Non-Teknis** ditulis tanpa istilah teknis — cukup dibaca manajemen/operasional. **Detail Teknis** memuat angka, nama file, SQL, dan tabel — untuk developer.
> Semua angka di dokumen ini adalah **hasil eksekusi langsung** pada 16 November 2026, bukan kutipan dokumen lain.
> Tanda: ✅ terverifikasi berjalan · 🟡 berjalan dengan catatan · ❌ belum/tidak berjalan.

---

## DAFTAR ISI

1. [Latar Belakang](#bab-1-latar-belakang)
2. [Rumusan Masalah](#bab-2-rumusan-masalah)
3. [Tujuan dan Manfaat](#bab-3-tujuan-dan-manfaat)
4. [Ruang Lingkup dan Batasan](#bab-4-ruang-lingkup-dan-batasan)
5. [Asumsi dan Kebergantungan](#bab-5-asumsi-dan-kebergantungan)
6. [Tabel Mapping Fitur](#bab-6-tabel-mapping-fitur)
7. [Diagram UML](#bab-7-diagram-uml)
   - 7.1 [Use Case](#71-use-case-diagram)
   - 7.2 [BPMN Proses Bisnis Level 0 sampai 3](#72-bpmn-proses-bisnis-level-0-sampai-3)
   - 7.3 [Activity Diagram Teknis](#73-activity-diagram-teknis)
   - 7.4 [Data Flow Diagram (DFD)](#74-data-flow-diagram-dfd-opsional)
   - 7.5 [Class Diagram](#75-class-diagram)
   - 7.6 [Sequence Diagram](#76-sequence-diagram)
   - 7.7 [ERD](#77-entity-relationship-diagram-erd)
   - 7.8 [Topologi dan Arsitektur](#78-topologi-dan-arsitektur)
   - 7.9 [Tech Stack](#79-tech-stack)
8. [Mockup UI](#bab-8-mockup-ui)
9. [Lampiran: Status Kualitas & Verifikasi](#bab-9-lampiran-status-kualitas--verifikasi)

---

# BAB 1: LATAR BELAKANG

## 1.1 Ringkasan Non-Teknis

PT Pos Indonesia (Persero) melayani pengiriman paket, surat, dan jasa keuangan ke seluruh Indonesia. Setiap hari ada kiriman yang bermasalah: terlambat, rusak, hilang, salah antar, atau tertahan di bandara. Semua masalah itu harus dicatat, ditelusuri, dan diselesaikan — inilah pekerjaan **CCH (Customer Complaint Handling)**.

Selama bertahun-tahun pekerjaan ini ditangani satu aplikasi lama berbasis PHP yang sudah sangat besar. Aplikasi itu masih berjalan, tetapi:

- **Tampilannya berat.** Setiap kali petugas klik satu tombol, seluruh halaman harus dimuat ulang dari awal.
- **Pelanggan harus datang atau menelepon.** Belum ada jalur digital yang bisa menerima keluhan langsung dan otomatis.
- **Semua input manual.** Petugas CS harus mengetik ulang data pelanggan yang sudah bercerita panjang di chat/telepon.
- **Di luar jam kerja, keluhan menumpuk.** Tidak ada yang menerima keluhan pukul 20.00 atau 02.00.

Karena itu dibangun **CCH Baru** — versi modern yang memakai tiga bagian terpisah dan bisa saling bicara: aplikasi tampilan yang ringan, mesin layanan yang cepat, dan mesin AI yang bisa menerima keluhan pelanggan otomatis. Yang penting: **database-nya tetap sama** dengan aplikasi lama, sehingga data puluhan tahun tidak hilang dan tidak perlu migrasi besar-besaran.

## 1.2 Detail Teknis

### 1.2.1 Warisan Sistem (Legacy) — Kondisi As-Is

| Aspek | Nilai Terverifikasi |
|---|---|
| Framework | PHP 8.2 + Slim 4 + PHPMaker 2023 + AdminLTE 3 (PHP-DI, Doctrine DBAL, Monolog, firebase JWT) |
| Namespace autoload | `PHPMaker2023\cch2023` dari `src/`, `models/`, `controllers/` |
| Entry point | `index.php` (web), `api/index.php` (API) |
| Definisi rute | `src/routes.php` (863 baris, ~273 definisi rute), `src/apiroutes.php` |
| Konfigurasi | `src/config.php` (ENVIRONMENT=development) merge `src/config.development.php` |
| Aksi API legacy | 11 aksi: `login, list, view, add, edit, delete, export, file, lookup, upload, jupload` |
| Jumlah berkas | 98 controller, 292 view, 331 model |
| Database | MariaDB 10.4.32, schema `cch`, 44 BASE TABLE + 18 VIEW (62 objek) |
| Pola akses | `route → *Controller → ControllerBase::runPage → generated page class → model → Conn() → DB → PhpRenderer view` |
| Sifat penting | Rute legacy **generated per tabel** (list/add/view/edit/delete × tabel). Fitur bisnis nyata hanya **57 keluarga** |

### 1.2.2 Alasan Teknis Pergantian Arsitektur

| Masalah Legacy | Dampak Terukur | Penanganan di CCH Baru |
|---|---|---|
| Render HTML penuh per aksi | Bootstrap ulang PHP-FPM + koneksi DB baru setiap klik | React SPA (React 18 + Vite 8); komunikasi hanya JSON beberapa KB |
| Proses PHP tidak resident | Tidak ada connection pool | Go Fiber v3 proses resident; `database/sql` pool |
| Logika bisnis tersebar di generated code | Sulit dipelihara, rawan regresi | 22 modul Go dengan batas package jelas |
| Tidak ada jalur intake publik | Pelanggan wajib datang/telepon | Modul `intake` (guest session + submission + review CS) |
| Tidak ada triase otomatis | CS membaca manual dari awal | CCH-AI-ENGINE (FastAPI) + 12 service |
| Tidak ada audit mutasi terstruktur | Sulit menelusuri siapa mengubah apa | Idempotency table + histori `cchentrimas` terstruktur |

### 1.2.3 Prinsip Desain yang Ditetapkan

| # | Prinsip | Konsekuensi Nyata |
|---|---|---|
| 1 | **Database legacy dipertahankan apa adanya** | Tidak ada migrasi besar; tabel `cchentri`, `cchentrimas`, `cchentridet`, `cchfu`, `cchentridok` tetap dipakai bersama PHP |
| 2 | **Tanpa PostgreSQL** | Seluruh aplikasi memakai MariaDB/MySQL |
| 3 | **Feature flag default-off** | Setiap API baru mati secara default; dinyalakan per lingkungan |
| 4 | **OOP sesuai idiom bahasa** | Go: struct+interface+composition. React: komponen per tanggung jawab. Python: class seperlunya |
| 5 | **Otorisasi direvalidasi per request** | Status akun, kantor, dan role dibaca ulang dari DB setiap request (tidak mempercayai token usang) |
| 6 | **Penulisan PHP legacy tetap utuh** | PHP tetap dipakai sebagai acuan aturan bisnis; bukan dimatikan paksa |

---

# BAB 2: RUMUSAN MASALAH

## 2.1 Ringkasan Non-Teknis

Ada tujuh persoalan pokok yang harus dijawab sistem baru.

| # | Persoalan | Kenapa penting |
|---|---|---|
| 1 | Bagaimana melayani keluhan pelanggan 24 jam tanpa menambah petugas malam? | Keluhan malam tidak tertangani; pagi hari CS kewalahan |
| 2 | Bagaimana menghilangkan input ulang data pelanggan? | Waktu CS habis untuk mengetik, bukan menyelesaikan kasus |
| 3 | Bagaimana membuat tiket tercatat otomatis dan tidak dobel? | Tanpa pengendali, satu keluhan bisa jadi beberapa tiket |
| 4 | Bagaimana menjamin aturan kantor & wewenang tetap dipatuhi? | Data aduan bersifat sensitif dan terikat kewenangan kantor |
| 5 | Bagaimana memastikan aplikasi lama dan baru tidak saling merusak? | Keduanya menulis ke database yang sama |
| 6 | Bagaimana menyediakan laporan yang bisa diekspor dan dicetak? | Kebutuhan manajerial & audit |
| 7 | Bagaimana membuktikan aplikasi baru benar-benar berjalan? | Tanpa bukti, tidak bisa dinyatakan siap |

## 2.2 Detail Teknis — Rumusan sebagai Pertanyaan yang Dapat Diuji

| # | Rumusan Teknis | Cara Dibuktikan |
|---|---|---|
| RP-1 | Bagaimana menyediakan intake tanpa sesi staf, namun tetap tervalidasi dan berpersetujuan? | Ada `POST /api/v1/intake/sessions` + `POST /api/v1/intake/submissions` dengan consent wajib |
| RP-2 | Bagaimana mencocokkan pelanggan secara unik tanpa duplikasi profil? | `cchentricus` dicocokkan Nama+HP (unaccent exact); >1 hasil → `pending_cs` |
| RP-3 | Bagaimana mencegah tiket ganda untuk satu kiriman? | Butuh guard dedup pada **semua** jalur; saat ini baru ada di jalur Telegram (lihat BAB 9) |
| RP-4 | Bagaimana menegakkan ACL per tabel & per aksi serta scope kantor? | `authorization.AccessService` + bitmask 19 aksi + `RequireTableAction` |
| RP-5 | Bagaimana menjamin penulisan status aman dari dobel-klik & balapan? | Tabel `cch_be_status_transition_idempotency` + transaksi `FOR UPDATE` |
| RP-6 | Bagaimana menyediakan laporan agregat per kantor/per jenis/per durasi? | 20+ endpoint `/api/v1/complaints/reports/*` |
| RP-7 | Bagaimana menentukan aplikasi siap dipakai? | Kriteria kualitas terukur (BAB 9) |

---

# BAB 3: TUJUAN DAN MANFAAT

## 3.1 Ringkasan Non-Teknis

**Tujuan.** Membangun aplikasi penanganan keluhan yang cepat dipakai petugas, bisa menerima keluhan pelanggan langsung dari kanal digital, mencatat setiap langkah penanganan secara rapi, dan tetap memakai data lama sehingga tidak ada kehilangan informasi.

**Manfaat per pihak:**

| Pihak | Manfaat Nyata |
|---|---|
| **Pelanggan** | Bisa melapor tanpa datang; langsung dapat nomor tiket dan kepastian progres |
| **Petugas CS** | Tidak mengetik ulang data; tiket sudah terisi otomatis oleh AI |
| **Petugas UPT/Kantor** | Melihat tiket yang jadi tanggung jawabnya saja; tahu batas waktu |
| **Supervisor** | Dapat memantau beban kerja & SLA, serta mengekspor laporan |
| **Manajemen** | Laporan siap cetak/Excel untuk rapat & audit |
| **Tim IT** | Kode terpisah per modul; bisa diperbaiki tanpa merusak yang lain |
| **Perusahaan** | Aturan bisnis lama tetap berlaku; tidak perlu pelatihan ulang besar |

## 3.2 Detail Teknis — Tujuan Terukur

| # | Tujuan | Ukuran Keberhasilan |
|---|---|---|
| T-1 | Memisahkan tampilan & layanan | FE tidak mengakses DB langsung; seluruh data lewat REST `/api/v1` |
| T-2 | Menjaga kompatibilitas data legacy | 44 tabel lama tidak diubah strukturnya; hanya 2 tabel baru ditambahkan |
| T-3 | Menyediakan otorisasi ketat | Setiap endpoint bisnis memanggil `Authorize` pada tabel + aksi spesifik |
| T-4 | Menyediakan penulisan status idempoten | Balapan & dobel-klik menghasilkan replay `200`, bukan baris ganda |
| T-5 | Menyediakan jejak audit | Setiap perubahan status menulis baris `cchentrimas` dengan durasi |
| T-6 | Menyediakan laporan & ekspor | Endpoint laporan JSON/CSV + cetak eksekutif di FE |
| T-7 | Menyiapkan jalur AI | AI Engine memanggil BE/menulis DB melalui klien terkontrol (`cch_backend_client`) |

---

# BAB 4: RUANG LINGKUP DAN BATASAN

## 4.1 Ringkasan Non-Teknis

### 4.1.1 Termasuk dalam lingkup

CCH Baru mencakup: pembuatan tiket, melihat daftar & detail tiket, riwayat perubahan status, mengubah status penanganan, tindak lanjut (follow-up), unggah/unduh dokumen bukti, data pelanggan, data master (kantor, kategori aduan, layanan, dsb.), modul kiriman gagal X-ray bandara, laporan & ekspor, statistik kunjungan, halaman masuk (login) & pengguna, serta layanan AI (asisten virtual, monitoring media sosial, analisis sentimen).

### 4.1.2 Tidak termasuk dalam lingkup

| Tidak termasuk | Alasan |
|---|---|
| Migrasi data ke database baru | Database legacy sengaja dipertahankan |
| Mematikan aplikasi PHP legacy | Legacy masih jadi acuan aturan bisnis |
| Deteksi spam, sentiment, atau triase AI pada produk (non-medsos) | Saat ini terbatas pada kanal AI |
| Pembayaran/pelaporan keuangan | Di luar domain CCH |
| Pelatihan & sertifikasi pengguna | Ranah operasional, bukan aplikasi |

## 4.2 Detail Teknis — Angka Lingkup Terverifikasi

### 4.2.1 Ruang lingkup terukur

| Dimensi | Jumlah Terverifikasi (2026-11-16) |
|---|---|
| Modul backend Go | **19 direktori** di `internal/modules` (announcements, appsettings, auth, authorization, breadcrumbs, complaints, content, core, csofficers, customers, devauth, documents, followups, gagalxray, health, help, intake, masters, regionals, stats, userlevels, users) |
| Endpoint backend | **224 definisi route / 232 handler** (bukan 390/391 seperti klaim dokumen lama) |
| Sub-modul master | **11** (complainttypes, documenttypes, followupstatuses, handlingstatuses, helpcategories, holidaycalendar, languages, offices, shippingservices, sources, timezones) |
| Feature flag | **41** — default-off semua, **kecuali `CCH_ENABLE_CONTENT_API`** (satu-satunya yang default-on via `envBoolDefault(..., true)`) |
| Halaman FE | **24 halaman** (`.jsx` berakhiran `Page`) di 14 folder fitur |
| Komponen FE | **76 komponen `.jsx`** total |
| Router AI | 4 (`health`, `virtual_cs`, `social_monitor`, `core`) |
| Service AI | **12** (agentic_worker, analytics_service, cch_backend_client, copilot_service, core_service, followup_dispatcher, llm_client, pos_extractor, sentiment_engine, social_listener, telegram_service, virtual_cs_agent) |
| Endpoint AI | 17 |
| Tabel/view DB | 44 BASE TABLE + 18 VIEW = 62 objek |
| Tabel baru milik CCH-BE | 2 (`cch_be_status_transition_idempotency`, `cch_be_document_files`) |
| Migrasi | 2 berkas (`0001_create_status_transition_idempotency.sql`, `0002_create_cch_be_document_files.sql`) |
| Test function Go | 638 fungsi di 143 berkas |

### 4.2.2 Batasan terverifikasi

| # | Batasan | Bukti/Letak | Risiko bila diabaikan |
|---|---|---|---|
| B-1 | **Tidak ada foreign key constraint** di schema `cch` | `INFORMATION_SCHEMA` — semua relasi bersifat logis | Data yatim (orphan) bila penghapusan tidak hati-hati |
| B-2 | **PHP legacy masih menulis tabel yang sama** sebagai Go | `models/Cchentri.php`, `models/Cchentrimas.php` (115 berkas legacy belum di-commit) | Konflik tulis tanpa versioning |
| B-3 | **Binary backend tidak termuat otomatis** | `api.exe` harus dibangun ulang setelah ubah kode | Perubahan tidak aktif meski kode benar |
| B-4 | Backend berjalan di **port 8081**, bukan 8080 | `vite.config.js` (8080 dipakai nginx Laragon) | Salah target proxy |
| B-5 | Integrasi intake guest **masih mati** | `.env`: `CCH_ENABLE_GUEST_INTAKE_SUBMISSION_API=false`, `CCH_ENABLE_GUEST_INTAKE_REVIEW_API=false` | Intake tidak dapat dipakai |
| B-6 | Validasi skema dokumen hanya diperiksa saat startup flag | `VerifyStatusTransitionSchema` dipanggil di `callCenterStatusWriteRoutes` | Flag nyala tanpa tabel → gagal start |
| B-7 | Upload dokumen butuh ClamAV | Modul `documents/storage` | Upload gagal tanpa scanner |
| B-8 | Laporan bersifat baca-saja (JSON/CSV) | Ekspor Excel/PDF dibuat di sisi FE | Tidak ada generator berkas di server |

### 4.2.3 Batasan versi runtime terverifikasi

| Komponen | Versi |
|---|---|
| Go | go1.25.0 windows/amd64 |
| Node.js | v24.13.0 |
| Python | 3.13.5 |
| MariaDB | 10.4.32-MariaDB |
| Fiber | v3.5.0 |
| React / React-DOM | ^18.3.1 |
| react-router-dom | ^7.18.4 |
| Vite | ^8.3.0 |
| Tailwind CSS | ^4.3.3 |
| lucide-react | ^1.48.0 |
| FastAPI | 0.116.1 |
| Uvicorn | 0.35.0 |
| httpx | 0.28.1 |
| go-sql-driver/mysql | v1.8.1 |
| golang-jwt/jwt | v5.3.0 |
| go-sqlmock | v1.5.2 |

---

# BAB 5: ASUMSI DAN KEBERGANTUNGAN

## 5.1 Ringkasan Non-Teknis

**Asumsi** adalah hal yang *dianggap benar* tanpa dibuktikan ulang — kalau ternyata salah, aplikasi bisa bermasalah. **Kebergantungan** adalah hal *lain* yang harus ada agar aplikasi bisa jalan.

Singkatnya: aplikasi ini mengandalkan database lama yang tetap hidup, jaringan kantor yang tersedia, dan layanan tambahan (pemindai virus, layanan AI, kanal media sosial). Bila salah satu tidak ada, fitur tertentu berhenti — tetapi aplikasi inti tetap bisa jalan.

## 5.2 Detail Teknis — Tabel Asumsi

| # | Asumsi | Dampak bila tidak terpenuhi | Status |
|---|---|---|---|
| A-1 | Database `cch` (MariaDB 10.4) tetap tersedia & tidak berubah struktur | Seluruh aplikasi gagal start | ✅ Terverifikasi: `/readyz` → `mysql: connected` |
| A-2 | PHP legacy tidak dimatikan | Kehilangan acuan aturan bisnis & beberapa halaman | ✅ Legacy masih aktif |
| A-3 | Tabel & kolom legacy dianggap kontrak stabil | Query gagal | 🟡 Tidak ada FK, jadi tidak ada proteksi otomatis |
| A-4 | Kode kantor formatnya konsisten (5 digit, atau berakhiran `CC`) | Scope kantor salah → tiket tidak terlihat/berlebih | 🟡 Penanganan via prefix 5-digit & cabang khusus |
| A-5 | Status sah hanya `101, 102, 103, 104, 109` | Transisi ditolak | ✅ Terverifikasi dari `cch_jenis_penanganan` |
| A-6 | Token JWT HS512 ditandatangani kunci yang disepakati | Semua request 401 | 🟡 Kunci legacy masih statis di config |
| A-7 | Jam server akurat & zona waktu konsisten | Durasi & SLA salah | 🟡 Bergantung `DB_TIME_ZONE` |
| A-8 | Data pelanggan tidak boleh dibaca bebas | Pelanggaran UU PDP | 🟡 Kebijakan retensi PII belum disahkan |
| A-9 | Pengguna memakai browser modern | SPA tidak tampil | ✅ Asumsi wajar |
| A-10 | Feature flag dikonfigurasi per lingkungan | Fitur tidak aktif/tidak sengaja aktif | 🟡 Dev: **39 dari 41 nyala** (hanya `GUEST_INTAKE_SUBMISSION` & `GUEST_INTAKE_REVIEW` = false) |

## 5.3 Detail Teknis — Tabel Kebergantungan

| # | Kebergantungan | Dipakai oleh | Wajib? | Dampak bila absen |
|---|---|---|---|---|
| D-1 | MariaDB 10.4 schema `cch` | BE, AI Engine | **Wajib** | Aplikasi tidak berjalan |
| D-2 | Go 1.25 toolchain | Build `api.exe` | **Wajib** (build) | Tidak bisa memperbarui backend |
| D-3 | Node.js 24 + npm | Build/dev FE | **Wajib** (build) | FE tidak bisa dibangun |
| D-4 | Python 3.13 + pip | AI Engine | Wajib untuk AI | Fitur AI mati |
| D-5 | `github.com/gofiber/fiber/v3` v3.5.0 | BE | **Wajib** | Build gagal |
| D-6 | `github.com/go-sql-driver/mysql` v1.8.1 | BE | **Wajib** | Tidak dapat mengakses DB |
| D-7 | `golang-jwt/jwt/v5` v5.3.0 | BE | **Wajib** | Autentikasi gagal |
| D-8 | `golang.org/x/crypto/bcrypt` | BE (login) | Wajib untuk login | Login gagal |
| D-9 | React 18 + react-router-dom 7 | FE | **Wajib** | FE tidak jalan |
| D-10 | Tailwind CSS 4 + `@tailwindcss/vite` | FE | **Wajib** (build) | Gaya tampilan hilang |
| D-11 | Vite 8 dev server / proxy | FE ↔ BE & AI | Wajib saat dev | CORS/preflight gagal |
| D-12 | FastAPI + Uvicorn | AI Engine | Wajib untuk AI | AI mati |
| D-13 | `httpx` | AI Engine memanggil BE/kanal | Wajib untuk AI | Pemanggilan keluar gagal |
| D-14 | ClamAV | Upload dokumen | Opsional | Upload gagal/ditolak |
| D-15 | Penyimpanan privat dokumen | Modul `documents` | Wajib untuk dokumen | Upload/unduh gagal |
| D-16 | Token Telegram Bot (`TELEGRAM_BOT_TOKEN`) | `telegram_service` | Opsional | Bot Telegram mati |
| D-17 | Kredensial Meta / X / WhatsApp | `social_listener` | Opsional | Kanal medsos mati |
| D-18 | Penyedia LLM (OpenAI/Gemini/Mistral/DeepSeek/Ollama) | `llm_client` | Opsional | Fallback ke rule-based |
| D-19 | Tunnel publik (Cloudflare/Ngrok) | Webhook kanal eksternal | Opsional saat dev | Webhook tidak masuk |
| D-20 | nginx Laragon (port 8080) | Legacy PHP | Wajib untuk legacy | Legacy mati; **tidak** memengaruhi CCH Baru |

---

# BAB 6: TABEL MAPPING FITUR

## 6.1 Ringkasan Non-Teknis

Bab ini adalah **daftar lengkap semua kemampuan aplikasi**. Cara membacanya:

- **Modul** = kelompok pekerjaan (misalnya "Tiket Pengaduan", "Tindak Lanjut", "Laporan").
- **Fitur** = kemampuan konkret yang bisa dipakai pengguna (misalnya "membuat tiket baru", "melampirkan dokumen").
- **Dipengaruhi aturan kantor** = apakah staf kantor A boleh melihat pekerjaan kantor B (ya/tidak).
- **Status** = ✅ aktif & terbukti · 🟡 aktif dengan catatan · ❌ ada tetapi belum dinyalakan.

Ada **19 modul backend** dan **24 halaman** di antarmuka pengguna. Sebagian besar fitur sudah aktif di lingkungan pengembangan; beberapa fitur tiket modern (asisten virtual publik dan penerimaan keluhan mandiri) sengaja masih dimatikan sampai kebijakan data pribadi disahkan.

## 6.2 Detail Teknis — Mapping Fitur per Modul

Legenda: **ACL** = aksi yang diperiksa (bitmask). **Flag** = feature flag penentu. **Scope** = pembatasan kantor.

### 6.2.1 Modul Inti: Tiket Pengaduan (`complaints`) — 58 route

| No | Fitur | Endpoint (contoh utama) | ACL | Flag | Scope kantor | Ketergantungan | Status |
|---|---|---|---|---|---|---|---|
| 1 | Daftar tiket terbuka (Call Center) | `GET /api/v1/complaints/call-center/open` | `List cchentri` | `CCH_ENABLE_CALL_CENTER_COMPLAINT_READ_API` | Kantor asal/tujuan/tembusan sesuai peran | MariaDB, JWT | ✅ |
| 2 | Ekspor CSV daftar terbuka | `GET .../open/export` | `List cchentri` + Export | idem | idem | idem | ✅ |
| 3 | Hitung tiket terbuka | `GET .../open/count` | `List cchentri` | idem | idem | idem | ✅ |
| 4 | Hitung tiket diterima terbuka | `GET .../received-open/count` | `List cchentri` | idem | Kantor tujuan | idem | ✅ |
| 5 | Hitung tiket dikirim terbuka | `GET .../sent-open/count` | `List cchentri` | idem | Kantor asal | idem | ✅ |
| 6 | Hitung permohonan tutup | `GET .../request-close/count` | `List cchentri` | idem | Peran kantor | idem | ✅ |
| 7 | Daftar tiket selesai (109) | `GET .../completed` | `List cchentri` | idem | Peran kantor | idem | ✅ |
| 8 | Detail tiket selesai | `GET .../completed/{id}` | `View cchentri` | idem | Peran kantor | idem | ✅ |
| 9 | Riwayat tiket selesai | `GET .../completed/{id}/history` | `List cchentri` + `cchentrimas` | idem | Peran kantor | idem | ✅ |
| 10 | Detail tiket terbuka | `GET .../call-center/{id}` | `View cchentri` | idem | Peran kantor | idem | ✅ |
| 11 | Riwayat perubahan status | `GET .../call-center/{id}/history` | `List cchentri` + `List cchentrimas` | idem | Peran kantor | idem | ✅ |
| 12 | Opsi status berikutnya (Call Center) | `GET .../call-center/{id}/status-options` | `View cchentri` + `Add cchentrimas` | idem | Prefix kantor 5 digit | idem | ✅ |
| 13 | Opsi status berikutnya (multi-peran) | `GET .../complaints/{id}/status-options` | idem | idem | idem | idem | ✅ |
| 14 | Lookup referensi aktif (dropdown) | `GET /complaints/call-center/lookups` | `Lookup` | idem | Kantor | idem | ✅ |
| 15 | **Buat tiket baru** | `POST /api/v1/create` | `Add cchentri` | `CCH_ENABLE_CALL_CENTER_COMPLAINT_CREATE_API` | Kantor login | idem | ✅ |
| 16 | **Ubah data tiket** | `PUT /api/v1/complaints/{id}` | `Edit cchentri` | `CCH_ENABLE_CALL_CENTER_COMPLAINT_UPDATE_API` | Kantor | idem | ✅ |
| 17 | **Hapus/batalkan tiket (soft)** | `DELETE /api/v1/complaints/{id}` | `Delete cchentri` | idem update flag | ⚠️ **tidak ada scope kantor** (lihat BAB 9) | idem | 🟡 |
| 18 | Hapus permanen tiket (hard) | `DELETE /api/v1/complaints/{id}?force=true` | `Delete cchentri` | idem | ⚠️ **tanpa guard role** (lihat BAB 9) | idem | 🟡 |
| 19 | **Mutasi status (Call Center)** | `POST .../call-center/{id}/status` | `View cchentri` + `Add cchentrimas`, role 3 | `CCH_ENABLE_CALL_CENTER_STATUS_WRITE_API` + wajib `CCH_LEGACY_STATUS_WRITES_FENCED=true` | Origin office | Idempotency table, migrasi 0001 | ✅ |
| 20 | **Mutasi status (multi-peran)** | `POST /api/v1/complaints/{id}/status` | role −1,1,2,3,9,10,19,20,29 | idem | Prefix kantor 5 digit + cabang HQ | idem | 🟡 |
| 21 | Daftar 8 status (belum/masih/sudah respon/selesai × kirim/terima) | `GET /complaints/status-list` + 8 endpoint `/complaints/status/*` | `List cchentri` | read flag | Peran kantor | View DB | ✅ |
| 22 | Dashboard: hitung open (semua) | `GET /complaints/dashboard/open/count` | `List cchentri` | read flag | Peran kantor (admin = global) | idem | ✅ |
| 23 | Dashboard: hitung diterima terbuka | `GET /complaints/dashboard/received-open/count` | idem | idem | idem | idem | ✅ |
| 24 | Dashboard: hitung dikirim terbuka | `GET /complaints/dashboard/sent-open/count` | idem | idem | idem | idem | ✅ |
| 25 | Dashboard: hitung selesai | `GET /complaints/dashboard/completed/count` | idem | idem | idem | idem | ✅ |
| 26 | Dashboard: hitung permohonan tutup | `GET /complaints/dashboard/request-close/count` | idem | idem | idem | idem | ✅ |
| 27 | Dashboard: daftar diterima terbuka | `GET /complaints/dashboard/received-open` | idem | idem | idem | idem | ✅ |
| 28 | Dashboard: daftar dikirim terbuka | `GET /complaints/dashboard/sent-open` | idem | idem | idem | idem | ✅ |

### 6.2.2 Modul Laporan (`complaints` — subdomain reports) — 20 route

| No | Fitur | Endpoint | ACL | Scope | Ketergantungan | Status |
|---|---|---|---|---|---|---|
| 29 | Laporan tiket diterima terbuka | `GET /complaints/reports/received-open` | `List cchentri` + `List cchentridet` | Kantor tujuan | wajib `from` & `to` | ✅ |
| 30 | Laporan diterima belum direspons | `GET /complaints/reports/received-unresponded` | idem | idem | idem | ✅ |
| 31 | Kelompok umur (duration buckets) diterima | `GET .../received-open/duration-buckets` | idem | idem | idem | ✅ |
| 32 | Laporan tiket dikirim terbuka | `GET /complaints/reports/sent-open` | `List` × cchentri/cchentridet/cchentrimas | Kantor asal | idem | ✅ |
| 33 | Laporan dikirim belum direspons | `GET /complaints/reports/sent-unresponded` | idem | idem | idem | ✅ |
| 34 | Kelompok umur dikirim | `GET .../sent-open/duration-buckets` | idem | idem | idem | ✅ |
| 35 | Rekap durasi (ringkas) | `GET /complaints/reports/duration-summary` | `List cchentri` + `cch_kantor` (Lookup) | Peran kantor | idem | ✅ |
| 36 | Rincian durasi | `GET /complaints/reports/duration-detail` | idem | idem | idem | ✅ |
| 37 | Rekap diterima per kantor | `GET /complaints/reports/received-summary` | idem | Kantor tujuan | filter produk/regional/hanya-tujuan | ✅ |
| 38 | Rekap dikirim per kantor | `GET /complaints/reports/sent-summary` | idem | Kantor asal | filter produk/regional | ✅ |
| 39 | Rincian diterima per jenis kiriman | `GET .../received-per-shipment` | `List cchentri` + `cch_kantor` | Kantor tujuan | idem | ✅ |
| 40 | Rincian diterima per jenis masalah | `GET .../received-per-problem` | idem | idem | idem | ✅ |
| 41 | Rincian dikirim per jenis kiriman | `GET .../sent-per-shipment` | idem | Kantor asal | idem | ✅ |
| 42 | Rincian dikirim per jenis masalah | `GET .../sent-per-problem` | idem | idem | idem | ✅ |
| 43 | Detail drill-down per jenis | `GET .../{received,sent}-per-{shipment,problem}/detail` | idem | idem | idem | ✅ |
| 44 | Ekspor Excel + cetak PDF | dibuat di sisi FE (`excelExport.js`, `printExecutiveReport`) | — | — | Ekspor **tanpa pustaka pihak ketiga** | ✅ |

> Catatan penting: otorisasi laporan memakai `ActionLookup` (256) untuk `cch_kantor`, **bukan** `ActionList` (8). Ini karena ACL nyata di DB hanya memberi 256 untuk semua level pengguna. Koreksi ini tercatat di `LEMBAR-CATATAN-REVISI-TERBARU.MD` bab I.1.

### 6.2.3 Modul Tindak Lanjut / Follow-Up (`followups`) — 9 route

| No | Fitur | Endpoint | ACL | Flag | Ketergantungan | Status |
|---|---|---|---|---|---|---|
| 45 | Daftar follow-up tiket | `GET .../call-center/{id}/followups` | `View cchentri` + `List cchfual` | read flag | View `cchfual` | ✅ |
| 46 | Daftar follow-up kantor | (query `cchfu` + `LEFT JOIN cchentri` untuk status faktual) | idem | idem | idem | ✅ |
| 47 | Follow-up jatuh tempo hari ini | via View `cchfuhi` | idem | idem | idem | ✅ |
| 48 | Follow-up lewat jatuh tempo | subset query | idem | idem | idem | ✅ |
| 49 | Rencanakan follow-up | `POST .../{id}/followups` | `Add cchfu` | `CCH_ENABLE_CALL_CENTER_FOLLOWUP_PLAN_API` | Status `101`–`130` (30 baris `cchfust`) | ✅ |
| 50 | Realisasi follow-up | `PUT .../{id}/followups/{followupId}` | `Edit cchfu` | `..._REALIZE_API` | idem | ✅ |
| 51 | Batal follow-up | `DELETE .../{id}/followups/{followupId}` | `Delete cchfu` | `..._CANCEL_API` | idem | ✅ |
| 52 | Ubah rencana follow-up | `PUT .../{id}/followups/{followupId}/plan` | `Edit cchfu` | `..._EDIT_API` | idem | ✅ |

### 6.2.4 Modul Dokumen (`documents`) — 12 route

| No | Fitur | Endpoint | ACL | Flag | Ketergantungan | Status |
|---|---|---|---|---|---|---|
| 53 | Daftar metadata dokumen | `GET .../call-center/{id}/documents` | `View cchentri` + `List cchentridok` | `..._DOCUMENT_METADATA_API` | tabel `cch_be_*` | ✅ |
| 54 | Daftar berkas terunggah | `GET .../documents/files` | idem | idem | idem | ✅ |
| 55 | Daftar dokumen tiket selesai | `GET .../completed/{id}/documents` | idem | idem | idem | ✅ |
| 56 | **Unggah dokumen** | `POST .../{id}/documents` | `Add cchentridok` | `..._DOCUMENT_UPLOAD_API` | **ClamAV** + storage privat + migrasi 0002 | ✅ |
| 57 | **Unduh dokumen** | `GET .../documents/{documentId}/file` | `View` | `..._DOCUMENT_DOWNLOAD_API` | verifikasi SHA-256 + ukuran + media type | ✅ |
| 58 | Pratinjau dokumen (inline) | `GET .../documents/{documentId}/preview` | `View` | `..._DOCUMENT_PREVIEW_API` | idem | ✅ |
| 59 | **Hapus dokumen** | `DELETE .../documents/{documentId}` | `Delete cchentridok` | `..._DOCUMENT_DELETE_API` | hanya dokumen milik kantor sendiri | ✅ |

> Catatan: modul dokumen CCH-BE **tidak menyentuh tabel legacy `cchentridok`** maupun folder `attachments/`. Metadata tersimpan di `cch_be_document_files`. Ini deviasi yang disengaja.

### 6.2.5 Modul Pelanggan (`customers`) — 7 route

| No | Fitur | Endpoint | ACL | Ketergantungan | Status |
|---|---|---|---|---|---|
| 60 | Cari profil pelanggan (bounded 20) | `GET` customer search | `Search/Lookup cchentricus` | Kantor tunggal | ✅ |
| 61 | Daftar profil pelanggan | `GET .../customers` | `List cchentricus` | scope kantor | ✅ |
| 62 | Detail profil pelanggan | `GET .../customers/{id}` | `View cchentricus` | idem | ✅ |
| 63 | Buat profil pelanggan | `POST .../customers` | `Add cchentricus` | idem | ✅ |
| 64 | Ubah profil pelanggan | `PUT .../customers/{id}` | `Edit cchentricus` | idem | ✅ |
| 65 | Hapus profil pelanggan | `DELETE .../customers/{id}` | `Delete cchentricus` | idem | ✅ |
| 66 | Pencarian terbatas (PII, no-store) | `GET` search | `Search` | respon private/no-store | ✅ |

### 6.2.6 Modul Master Data (`masters`) — 58 route di 11 sub-modul

| No | Sub-modul | Tabel | Route | Flag | Status |
|---|---|---|---|---|---|
| 67 | Jenis/Kategori Pengaduan | `cch_jenis_pengaduan` | 5 | `CCH_ENABLE_COMPLAINT_TYPE_MASTER_API` | ✅ |
| 68 | Sumber Pengaduan | `cch_sumber_pengaduan` | 5 | `CCH_ENABLE_COMPLAINT_SOURCE_MASTER_API` | ✅ |
| 69 | Layanan Kiriman | `cch_jenis_layanan` | 5 | `CCH_ENABLE_SHIPPING_SERVICE_MASTER_API` | ✅ |
| 70 | Jenis Dokumen | `cch_jenis_dokumen` | 5 | `CCH_ENABLE_DOCUMENT_TYPE_MASTER_API` | ✅ |
| 71 | Status Penanganan | `cch_jenis_penanganan` | 5 | `CCH_ENABLE_HANDLING_STATUS_MASTER_API` | ✅ |
| 72 | Kantor Pos | `cch_kantor` | 6 | `CCH_ENABLE_OFFICE_MASTER_API` | ✅ |
| 73 | Status Follow-Up | `cchfust` | 6 | `CCH_ENABLE_FOLLOWUP_STATUS_MASTER_API` | ✅ |
| 74 | Kategori Bantuan | `cch_help_categories` | 6 | `CCH_ENABLE_HELP_CATEGORY_MASTER_API` | ✅ |
| 75 | Kalender Libur | `cch_kalender_libur` | 5 | `CCH_ENABLE_HOLIDAY_CALENDAR_MASTER_API` | ✅ |
| 76 | Zona Waktu | `cch_timezone` | 5 | `CCH_ENABLE_TIMEZONE_MASTER_API` | ✅ |
| 77 | Bahasa | `cch_languages` | 5 | `CCH_ENABLE_LANGUAGES_MASTER_API` | ✅ |

Data referensi terverifikasi (2026-11-16): **43** kategori pengaduan, **14** saluran pengaduan, **41** layanan kiriman, **267** kantor pos, **456** zona waktu, **3** bahasa, **5** status penanganan (`101,102,103,104,109`), **30** status follow-up (kode `101`–`130`), **12** level pengguna, **6** jenis dokumen, **52** kalender libur.

### 6.2.7 Modul Kiriman Gagal X-Ray (`gagalxray`) — 6 route

| No | Fitur | Endpoint | Tabel | Flag | Status |
|---|---|---|---|---|---|
| 78 | Daftar kiriman tertahan X-ray | `GET /api/v1/gagal-xray` | `cch_kiriman_gagal_xray` | `CCH_ENABLE_GAGAL_XRAY_API` | ✅ |
| 79 | Statistik kargo | `GET /api/v1/gagal-xray/stats` | idem | idem | ✅ |
| 80 | Detail kiriman | `GET /gagal-xray/{asal}/{tujuan}/{id}/{kantong}` | idem | idem | ✅ |
| 81 | Catat kiriman tertahan | `POST /api/v1/gagal-xray` | idem | idem | ✅ |
| 82 | Ubah tindak lanjut | `PUT /gagal-xray/{asal}/{tujuan}/{id}/{kantong}` | idem | idem | ✅ |
| 83 | Hapus data audit | `DELETE /gagal-xray/{asal}/{tujuan}/{id}/{kantong}` | idem | idem | ✅ |

> Kunci primer komposit: (`Kantor_Asal`, `Kantor_Tujuan`, `ID_Kiriman`, `ID_Kantong_Lama`). Kategori muatan berbahaya: BATTERY, PERFUME, LIQUID, POWERBANK, KOSMETIK.

### 6.2.8 Modul Intake Pelanggan (`intake`) — 6 route, 3 sub-modul

| No | Fitur | Endpoint | ACL | Flag | Status |
|---|---|---|---|---|---|
| 84 | Terbitkan sesi tamu | `POST /api/v1/intake/sessions` | (tanpa JWT staf) | `CCH_ENABLE_GUEST_INTAKE_SESSION_API` | 🟡 |
| 85 | Kirim keluhan tamu (butuh consent) | `POST /api/v1/intake/submissions` | idem | `CCH_ENABLE_GUEST_INTAKE_SUBMISSION_API` | ❌ **false di dev** |
| 86 | Antrean draf menunggu CS | `GET /api/v1/intake/review/drafts` | `View cchentricus` + `Add cchentri`, role 3 | `CCH_ENABLE_GUEST_INTAKE_REVIEW_API` | ❌ **false di dev** |
| 87 | Detail draf | `GET /api/v1/intake/review/drafts/{id}` | idem | idem | ❌ |
| 88 | Cari profil untuk draf | `GET` customer lookup | idem | idem | ❌ |
| 89 | Buat tiket dari draf (butuh attestation CS) | `POST .../drafts/{id}/create-ticket` | idem | idem | ❌ |

Siklus draf: `creating` → `created` (tiket terbit) | `pending_cs` (menunggu verifikasi CS).

### 6.2.9 Modul Pengguna & Otorisasi (`users`, `userlevels`, `auth`, `devauth`, `authorization`) — 9+5 route

| No | Fitur | Endpoint | ACL | Status |
|---|---|---|---|---|
| 90 | Daftar pengguna | `GET /api/v1/admin/users` | `List cch_users` | ✅ |
| 91 | Daftar level pengguna | `GET /api/v1/admin/users/levels` | `List cch_userlevels` | ✅ |
| 92 | Detail pengguna | `GET /api/v1/admin/users/{username}` | `View cch_users` | ✅ |
| 93 | Buat pengguna baru | `POST /api/v1/admin/users` | `Add cch_users` | ✅ |
| 94 | Ubah pengguna | `PUT /api/v1/admin/users/{username}` | `Edit cch_users` | ✅ |
| 95 | Reset kata sandi | `POST /api/v1/admin/users/{username}/reset-password` | `Edit cch_users` | ✅ |
| 96 | Katalog level (baca) | `GET /api/v1/admin/user-levels` + `/{id}` | `List`/`View cch_userlevels` | ✅ |
| 97 | Izin per level (baca) | `GET /api/v1/admin/user-levels/{id}/permissions` | `View` | ✅ |
| 98 | **Ubah izin per level (WRITE)** | — | — | ❌ **belum ada** |
| 99 | Login staf (bcrypt + MD5 legacy) | `POST /auth/login` | — | ✅ |
| 100 | Login dev | `POST /dev/login`, `POST /dev/register` | — | ✅ (dev only) |

**Matriks 19 aksi ACL (bitmask):** `Add=1, Delete=2, Edit=4, List=8, Admin=16, View=32, Search=64, Import=128, Lookup=256, Push=512, Export=1024, Print=2048, Excel=4096, Word=8192, HTML=16384, XML=32768, CSV=65536, PDF=131072, Email=262144`. Total `AllPermissions=524287`.

**Mask nyata di DB untuk tabel tiket (`cchentri`):** role 1,2,3,9,10,19,20,29 semuanya = **1901** (= 1024+512+256+64+32+8+4+1 → Export, Push, Lookup, Search, View, List, Edit, Add). **Bit Delete(2) tidak ada** untuk peran operasional.

### 6.2.10 Modul Administrasi & Konten (`regionals`, `csofficers`, `breadcrumbs`, `appsettings`, `announcements`, `help`, `content`, `stats`, `core`, `health`)

| No | Modul | Fitur Utama | Endpoint | Flag | Status |
|---|---|---|---|---|---|
| 101 | `regionals` | Regional admin: list/detail/opsi/edit | `GET/PUT /api/v1/admin/regionals*` | `CCH_ENABLE_REGIONAL_ADMIN_API` | ✅ |
| 102 | `csofficers` | Roster petugas CS: list/detail | `GET /api/v1/admin/cs-officers*` | `CCH_ENABLE_CS_OFFICER_STATUS_API` | ✅ |
| 103 | `breadcrumbs` | Breadcrumb nested-set: list/detail/ancestors/Add/Move/Delete | `/api/v1/admin/breadcrumbs*` | `CCH_ENABLE_BREADCRUMB_LINKS_API` | ✅ |
| 104 | `appsettings` | Pengaturan aplikasi (maintenance mode, announcement) | `/api/v1/app-settings*` | `CCH_ENABLE_APP_SETTINGS_API` | ✅ |
| 105 | `announcements` | Pengumuman CRUD | `/api/v1/app-announcements*` | `CCH_ENABLE_ANNOUNCEMENT_API` | ✅ |
| 106 | `help` | Artikel bantuan CRUD + lookup | `/api/v1/help*` | `CCH_ENABLE_HELP_ARTICLE_API` | ✅ |
| 107 | `content` | Konten publik: about, terms, help, topik | `GET /api/v1/content/*` + rute legacy `/loadaboutus`, `/loadtermsconditions`, `/loadhelponline`, `/printtermsconditions` | `CCH_ENABLE_CONTENT_API` (default **on**) | ✅ |
| 108 | `stats` | Statistik kunjungan: summary, trends, log pengunjung, hit | `/api/v1/admin/stats/*`, `POST /api/v1/stats/hit` | `CCH_ENABLE_STATS_API` | ✅ |
| 109 | `core` | Pencarian cepat global + notifikasi | `GET /search`, `GET /notifications`, `POST /notifications/mark-read` | (publik) | ✅ |
| 110 | `health` | Kesehatan layanan | `GET /healthz`, `GET /readyz` | (selalu aktif) | ✅ |

### 6.2.11 Halaman Antarmuka Pengguna (Frontend) — 24 halaman

| No | Halaman | Rute | Fitur | Peran | Ketergantungan BE |
|---|---|---|---|---|---|
| 111 | Landing | `/` | Halaman publik | Semua | — |
| 112 | Login | `/login` | Masuk staf | Staf | `POST /auth/login` |
| 113 | Dev Login | `/dev-login` | Masuk cepat (dev) | Dev | `POST /dev/login` |
| 114 | Guest Intake | `/intake` | Form keluhan tamu | Pelanggan | `intake/submissions` (❌ mati) |
| 115 | Intake Result | `/intake/result` | Hasil pengiriman keluhan | Pelanggan | idem |
| 116 | Review Queue | `/review` | Antrean draf CS | CS | `intake/review/drafts` (❌ mati) |
| 117 | Review Draft | `/review/drafts/:id` | Verifikasi & buat tiket | CS | idem |
| 118 | Workspace Dashboard | `/workspace` | Dasbor kerja utama | Staf | dashboard counts |
| 119 | Daftar Tiket Terbuka | `/workspace/complaints/open` | Daftar + filter | Staf | `call-center/open` |
| 120 | Daftar Tiket Selesai | `/workspace/complaints/completed` | Arsip | Staf | `call-center/completed` |
| 121 | Tiket Diterima Terbuka | `/workspace/complaints/received-open` | Daftar | Staf | reports |
| 122 | Tiket Dikirim Terbuka | `/workspace/complaints/sent-open` | Daftar | Staf | reports |
| 123 | Daftar 8 Status | `/workspace/complaints/status-list` | 8 tampilan status | Staf | `/complaints/status/*` |
| 124 | **Buat Pengaduan (Wizard)** | `/workspace/complaints/create` | Wizard 3 langkah + unggah BAP | Staf | `POST /create` + dokumen |
| 125 | **Detail Tiket** | `/workspace/complaints/open/:id` & `/completed/:id` | Panel lengkap (info, status, histori, follow-up, dokumen) | Staf | detail+history+docs |
| 126 | Follow-Up Workspace | `/workspace/follow-ups` | Tindak lanjut | Staf | followups |
| 127 | Semua Follow-Up | `/workspace/follow-ups/all` | Daftar kantor | Staf | followups |
| 128 | Follow-Up Jatuh Tempo | `/workspace/follow-ups/due-today` | Peringatan | Staf | View `cchfuhi` |
| 129 | Laporan Diterima Belum Respon | `/workspace/reports/received-unresponded` | Laporan | Staf | reports |
| 130 | Laporan Dikirim Belum Respon | `/workspace/reports/sent-unresponded` | Laporan | Staf | reports |
| 131 | Laporan Rincian Jenis | `/workspace/reports/breakdown` | Per layanan/masalah | Staf | per-shipment/problem |
| 132 | Laporan Durasi | `/workspace/reports/duration` | Kelompok umur | Staf | duration-* |
| 133 | Laporan Ringkasan Kantor | `/workspace/reports/office-summary` | Rekap per kantor | Staf | *-summary |
| 134 | Kiriman Gagal X-Ray | `/workspace/gagal-xray` | Modul X-ray | Staf | gagalxray |
| 135 | Statistik Pengunjung | `/workspace/stats/visitors` | Statistik | Staf | stats |
| 136 | Analitik Sentimen | `/workspace/analytics/sentiment` | Sentimen AI | Staf | AI Engine |
| 137 | Monitoring Medsos | `/workspace/ai/social-monitoring` | Kanal medsos & Telegram | Staf | AI Engine |
| 138 | Profil Pengguna | `/workspace/profile` | Profil sendiri | Staf | users |
| 139 | Studio Master Data | `/workspace/admin/masters` & `/admin/masters` | Kelola 11 master | Admin | masters |
| 140 | Kelola Pengguna | `/admin/users` | CRUD pengguna | Admin | users |
| 141 | Level Pengguna | `/admin/user-levels` | Katalog level | Admin | userlevels |

## 6.3 Detail Teknis — Fitur yang BELUM Ada

| # | Fitur yang belum ada | Dampak | Rujukan |
|---|---|---|---|
| 1 | Tulis matriks izin per level (WRITE) | Admin harus ubah izin lewat DB langsung | BAB 6.2.9 no. 98 |
| 2 | Scope kantor pada operasi hapus tiket | Risiko hapus lintas kantor | BAB 9 |
| 3 | Guard role untuk hapus permanen | Risiko kehilangan data permanen | BAB 9 |
| 4 | Guard dedup pada jalur media sosial | Tiket ganda (terbukti 6 tiket/1 resi) | BAB 9 |
| 5 | Tabel audit imutabel | Jejak audit tersimpan di JSON draf, bukan tabel | — |
| 6 | Kebijakan retensi PII | Risiko kepatuhan UU PDP | BAB 5 A-8 |
| 7 | Integration test MariaDB (DSN) | Perilaku balapan tidak teruji otomatis | BAB 9 |
| 8 | Test end-to-end browser | Tidak ada bukti otomatis alur UI | BAB 9 |
| 9 | Rotasi kunci JWT legacy | Risiko keamanan | BAB 5 A-6 |
| 10 | Fence penulisan status legacy di edge | Dua penulis tabel yang sama | BAB 4 B-2 |

---

# BAB 7: DIAGRAM UML

## 7.1 Ringkasan Non-Teknis

Bab ini memuat **peta bergambar** sistem. Ada sembilan jenis peta:

| Jenis peta | Menjawab pertanyaan |
|---|---|
| **Use Case** | Siapa saja yang memakai aplikasi, dan apa yang bisa mereka lakukan? |
| **BPMN** | Bagaimana alur pekerjaan dari tingkat paling umum sampai paling rinci? |
| **Activity** | Bagaimana langkah teknis satu proses berjalan di dalam sistem? |
| **DFD** | Data mengalir ke mana saja? |
| **Class** | Bagaimana kode program disusun? |
| **Sequence** | Siapa memanggil siapa, dalam urutan apa? |
| **ERD** | Tabel database apa saja yang ada dan bagaimana hubungannya? |
| **Topologi & Arsitektur** | Aplikasi dipasang di mana dan saling terhubung bagaimana? |
| **Tech Stack** | Teknologi apa yang dipakai? |

> **Peringatan penting.** Di folder `documents/diagrams/` masih tersimpan 6 diagram lama yang menggambarkan sistem yang **tidak pernah ada** (PostgreSQL, Kafka, Kubernetes, Kong, Elasticsearch). Diagram di bab ini adalah **pengganti yang benar** karena dibuat dari kode dan database aktual.

## 7.2 Detail Teknis — 7.1 Use Case Diagram

**Aktor terverifikasi** dari `cch_userlevels` (12 level): Anonymous (−2), Administrator (−1), Default (0), UPT (1), UPT dan Bandara (2), Call Center (3), Admin UPT (9), Regional (10), Admin Regional (19), Kantor Pusat (20), Admin Pusat (29), Direksi (30).

```mermaid
flowchart LR
    Pelanggan["👤 Pelanggan / Publik"]
    CS["👩‍💼 Petugas Call Center<br/>(level 3)"]
    UPT["🏢 Petugas UPT / Kantor<br/>(level 1, 2)"]
    Reg["🌏 Regional / Admin UPT<br/>(level 9, 10, 19)"]
    KP["🏛️ Kantor Pusat / Admin Pusat<br/>(level 20, 29)"]
    Admin["🛠️ Administrator<br/>(level -1)"]
    AI["🤖 CS Virtual (AI)"]

    subgraph Sistem["Sistem CCH Baru"]
        UC1("Melaporkan keluhan mandiri")
        UC2("Menanyakan status kiriman")
        UC3("Menerima notifikasi progres")
        UC4("Membuat tiket pengaduan")
        UC5("Melihat daftar & detail tiket")
        UC6("Mengubah data tiket")
        UC7("Mengubah status penanganan")
        UC8("Merencanakan & merealisasikan follow-up")
        UC9("Mengunggah / mengunduh dokumen bukti")
        UC10("Mencari profil pelanggan")
        UC11("Mencatat kiriman gagal X-ray")
        UC12("Melihat laporan & mengekspor")
        UC13("Melihat statistik & analitik sentimen")
        UC14("Memverifikasi draf intake")
        UC15("Mengelola master data")
        UC16("Mengelola pengguna")
        UC17("Mengelola level & izin")
        UC18("Membatalkan / menghapus tiket")
        UC19("Triase & terbitkan tiket otomatis")
        UC20("Memantau kanal media sosial")
    end

    Pelanggan --> UC1
    Pelanggan --> UC2
    Pelanggan --> UC3
    CS --> UC4
    CS --> UC5
    CS --> UC6
    CS --> UC7
    CS --> UC8
    CS --> UC9
    CS --> UC10
    CS --> UC14
    CS --> UC18
    UPT --> UC5
    UPT --> UC7
    UPT --> UC8
    UPT --> UC9
    UPT --> UC11
    Reg --> UC5
    Reg --> UC12
    Reg --> UC13
    KP --> UC12
    KP --> UC13
    Admin --> UC15
    Admin --> UC16
    Admin --> UC17
    Admin --> UC18
    AI --> UC19
    AI --> UC20
    AI --> UC3

    style Sistem fill:#eaf2fb
```

**Catatan akurasi.** Diagram lama `documents/diagrams/UseCase_CCH.md` memuat aktor "Mitra B2B (MGW)" dengan use case webhook masuk/keluar. **Tidak ada implementasinya** di kode. Aktor nyata adalah 12 level pengguna di atas.

## 7.3 Detail Teknis — 7.2 BPMN Proses Bisnis Level 0 sampai 3

### 7.3.1 Level 0 — Peta Proses Utama (Context)

```mermaid
flowchart LR
    IN["Input:<br/>Keluhan pelanggan<br/>(kanal / loket / medsos)"]
    PROC["PROSES CCH<br/>Penanganan Keluhan Pelanggan<br/>PT Pos Indonesia (Persero)"]
    OUT["Output:<br/>Tiket tereksekusi<br/>+ pelanggan terinformasi<br/>+ laporan manajemen"]
    CTRL["Kendali:<br/>Aturan status 101-109<br/>ACL 19 aksi<br/>Scope kantor<br/>SLA & kalender libur"]
    MECH["Sumber daya:<br/>Petugas CS & UPT<br/>MariaDB schema cch<br/>Go BE · React FE · AI Engine"]

    IN --> PROC --> OUT
    CTRL --> PROC
    MECH --> PROC

    style PROC fill:#e8f6ef,stroke:#1e8449
```

### 7.3.2 Level 1 — Rantai Nilai (5 Proses)

```mermaid
flowchart LR
    P1["P1<br/>Penerimaan dan Pencatatan<br/>Keluhan"]
    P2["P2<br/>Routing dan Disposisi<br/>ke Kantor"]
    P3["P3<br/>Investigasi dan Tindak<br/>Lanjut Lapangan"]
    P4["P4<br/>Konfirmasi dan Penutupan<br/>Kasus"]
    P5["P5<br/>Pelaporan, Audit dan<br/>Perbaikan Layanan"]

    P1 --> P2 --> P3 --> P4 --> P5
    P5 -.->|"umpan balik perbaikan"| P1
```

| Proses | Masukan | Keluaran | Penanggung jawab | Tabel DB utama |
|---|---|---|---|---|
| P1 Penerimaan | Keluhan + data pelanggan | Tiket `101 ENTRI` | CS / AI | `cchentri`, `cchentricus`, `cchentrimas` |
| P2 Routing | Tiket `101` | Baris distribusi kantor | Sistem + CS | `cchentridet`, `cchentri.Semua_Tujuan` |
| P3 Investigasi | Tiket di kantor tujuan | Status `102`/`103`, follow-up | Petugas UPT | `cchentrimas`, `cchfu`, `cchentridok` |
| P4 Penutupan | Solusi disetujui | Status `104` → `109` | CS / Supervisor | `cchentri`, `cchentrimas` |
| P5 Pelaporan | Semua tiket | Laporan & ekspor | Regional / KP | 18 View (`cchelesai*`, `cch_status_*`) |

### 7.3.3 Level 2 — Sub-proses P1 (Penerimaan & Pencatatan)

```mermaid
flowchart TD
    A["Keluhan masuk"] --> B{"Dari kanal mana?"}
    B -- "Loket / telepon / email" --> C["CS input manual<br/>(Quick Entry atau Wizard)"]
    B -- "Telegram / Medsos" --> D["AI Engine memproses"]
    B -- "Form publik" --> E["Guest intake (belum aktif)"]

    D --> D1{"Spam?"}
    D1 -- "ya" --> D2["Tolak, tidak buat tiket"]
    D1 -- "tidak" --> D3["Ekstraksi resi + sentimen + urgensi"]
    D3 --> D4["Terbitkan tiket + balasan de-eskalasi"]

    E --> E1["Validasi + consent"]
    E1 --> E2{"Profil cocok unik?"}
    E2 -- "ya" --> E3["Tiket terbit"]
    E2 -- "tidak" --> E4["Simpan draf pending_cs"]

    C --> F["Tiket 101 ENTRI terbit"]
    D4 --> F
    E3 --> F
    F --> G["Histori awal + distribusi kantor + ringkasan kasus"]
```

### 7.3.4 Level 3 — Sub-proses P3 (Investigasi & Follow-up)

```mermaid
flowchart TD
    S["Tiket terlihat di kantor tujuan"] --> S1["Petugas membuka detail tiket"]
    S1 --> S2{"Kiriman ditemukan?"}
    S2 -- "belum" --> S3["Rencanakan follow-up<br/>(status 1..30)"]
    S3 --> S4["Realisasikan follow-up<br/>(catat keterangan + tanggal)"]
    S4 --> S5{"Jatuh tempo terlewat?"}
    S5 -- "ya" --> S6["Tampil di daftar overdue"]
    S5 -- "tidak" --> S7["Tampil di due-today bila hari ini"]
    S6 --> S2
    S7 --> S2

    S2 -- "ya" --> T1["Unggah bukti dokumen<br/>(BAP / foto / resi)"]
    T1 --> T2["Ubah status ke 102 RESPON"]
    T2 --> T3{"Perlu klarifikasi?"}
    T3 -- "ya" --> T4["Status 103 KONFIRMASI"]
    T3 -- "tidak" --> T5["Status 104 RESOLVED"]
    T4 --> T5
    T5 --> T6["Status 109 SELESAI<br/>(terkunci permanen)"]
    T6 --> T7["Pindah ke arsip tiket selesai"]
```

### 7.3.5 Level 3 — Sub-proses P2 Detail (Routing Multi-Kantor)

```mermaid
flowchart TD
    R0["Tiket 101 terbit"] --> R1["Tentukan Kantor Asal<br/>(kantor pembuat)"]
    R1 --> R2["Tentukan Kantor Tujuan<br/>(kantor pemeriksa)"]
    R2 --> R3["Susun Semua_Tujuan<br/>(gabungan kode)"]
    R3 --> R4["Tulis Kantor_Tembusan<br/>(kantor terkait)"]
    R4 --> R5["Insert cchentridet<br/>per kantor terlibat"]
    R5 --> R6{"Pembaca laporan"}
    R6 -- "diterima" --> R7["Filter Kantor_Tujuan_Update = kantor saya"]
    R6 -- "dikirim" --> R8["Filter Kantor_Asal = kantor saya"]
    R6 -- "terbuka" --> R9["Kantor_Asal / Tujuan / Tembusan / Semua_Tujuan"]
    R6 -- "Call Center HQ" --> R10["Cabang khusus:<br/>40005CC, 40000, 10000, 00000, POSIND"]
```

## 7.4 Detail Teknis — 7.3 Activity Diagram Teknis

### 7.4.1 Activity: Membuat Tiket Baru melalui API

```mermaid
flowchart TD
    Start([Mulai]) --> V1["Terima request POST /api/v1/create"]
    V1 --> V2["Middleware: buat X-Request-ID"]
    V2 --> V3["Verifikasi JWT HS512<br/>→ VerifiedIdentity"]
    V3 --> V4{"Token valid?"}
    V4 -- "tidak" --> E401["401 unauthorized"]
    V4 -- "ya" --> V5["Muat akun dari DB:<br/>status, Locked, Activated, Office, Report_To"]
    V5 --> V6{"Akun aktif dan tidak terkunci?"}
    V6 -- "tidak" --> E403["403 forbidden"]
    V6 -- "ya" --> V7["OR semua mask role dari cch_userlevelpermissions"]
    V7 --> V8{"Level = -1?"}
    V8 -- "ya" --> V9["mask = AllPermissions (524287)"]
    V8 -- "tidak" --> V10["pakai mask gabungan"]
    V9 --> V11["mask AND token_mask (bila lebih dari 0)"]
    V10 --> V11
    V11 --> V12{"mask punya bit Add (1)?"}
    V12 -- "tidak" --> E403
    V12 -- "ya" --> V13["Validasi payload + panjang field"]
    V13 --> V14["Generate ID_Pengaduan<br/>[Kantor]+YYYYMMDD+HHMMSS+seq"]
    V14 --> V15["BEGIN TRANSAKSI"]
    V15 --> V16["INSERT cchentri (Status_Akhir=101)"]
    V16 --> V17["INSERT cchentrimas (histori awal)"]
    V17 --> V18["INSERT cchentridet per kantor"]
    V18 --> V19["INSERT cchmas/cchdet ringkasan"]
    V19 --> V20{"Semua sukses?"}
    V20 -- "tidak" --> RB["ROLLBACK → 500 internal_error"]
    V20 -- "ya" --> C1["COMMIT"]
    C1 --> R201["201 created + ID tiket"]
```

### 7.4.2 Activity: Mutasi Status Tiket (Idempoten)

```mermaid
flowchart TD
    Start([Mulai]) --> A1["POST /complaints/call-center/{id}/status"]
    A1 --> A2["Validasi expected & target status"]
    A2 --> A3{"Transisi sah? 101 ke 102/103/109, dst"}
    A3 -- "tidak" --> E1["400 invalid_complaint_status_transition"]
    A3 -- "ya" --> A4{"Role = Call Center (3)?"}
    A4 -- "tidak" --> E2["403 permission_denied"]
    A4 -- "ya" --> A5["BEGIN + claim idempotency_key"]
    A5 --> A6{"Key sudah ada?"}
    A6 -- "ya, hash sama" --> R200["200 replay (tanpa tulis ulang)"]
    A6 -- "ya, hash beda" --> E3["409 idempotency_conflict"]
    A6 -- "tidak" --> A7["SELECT cchentri ... FOR UPDATE"]
    A7 --> A8{"Status DB = expected?"}
    A8 -- "tidak" --> E4["409 stale (status sudah berubah)"]
    A8 -- "ya" --> A9["INSERT cchentrimas (snapshot + durasi)"]
    A9 --> A10["INSERT cchentridet"]
    A10 --> A11["UPDATE cchentri.Status_Akhir dll"]
    A11 --> A12["COMMIT"]
    A12 --> R201["201 created"]
```

### 7.4.3 Activity: Unggah Dokumen

```mermaid
flowchart TD
    U0([Mulai]) --> U1["POST .../{id}/documents (multipart)"]
    U1 --> U2["Cek flag DOCUMENT_UPLOAD_API"]
    U2 --> U3["Verifikasi JWT + ACL Add cchentridok"]
    U3 --> U4["Cek ekstensi + media type + ukuran"]
    U4 --> U5{"Sesuai allowlist?"}
    U5 -- "tidak" --> UE1["400 bad_request"]
    U5 -- "ya" --> U6["Scan ClamAV"]
    U6 --> U7{"Ada ancaman?"}
    U7 -- "ya" --> UE2["Tolak upload"]
    U7 -- "tidak" --> U8["Hitung SHA-256, simpan ke storage privat"]
    U8 --> U9["INSERT cch_be_document_files<br/>(metadata + storage_key + sha256)"]
    U9 --> U10["201 tanpa mengembalikan storage_key"]
```

## 7.5 Detail Teknis — 7.4 Data Flow Diagram (DFD) (Opsional)

### 7.5.1 DFD Level 0 (Context Diagram)

```mermaid
flowchart LR
    P["Pelanggan Publik"]
    S["Staf Pos<br/>(CS / UPT / Regional / Pusat)"]
    A["Administrator"]
    M["Kanal Medsos dan Telegram"]

    SYS(("SISTEM<br/>CCH BARU"))

    P -->|"keluhan, consent"| SYS
    SYS -->|"nomor tiket, status"| P

    S -->|"permintaan tiket/status/laporan"| SYS
    SYS -->|"daftar, detail, laporan, dokumen"| S

    A -->|"konfigurasi master dan pengguna"| SYS
    SYS -->|"hasil konfigurasi"| A

    M -->|"pesan/komentar pelanggan"| SYS
    SYS -->|"balasan de-eskalasi, notifikasi progres"| M

    SYS <-.->|"baca/tulis tabel legacy"| DB[("MariaDB<br/>schema cch")]
```

### 7.5.2 DFD Level 1 — Dekomposisi Proses

```mermaid
flowchart TD
    E1["Entitas: Staf"]
    E2["Entitas: Pelanggan"]
    E3["Entitas: Kanal Medsos"]

    P1(("1.0<br/>Kelola Tiket"))
    P2(("2.0<br/>Kelola Status"))
    P3(("3.0<br/>Kelola Follow-Up"))
    P4(("4.0<br/>Kelola Dokumen"))
    P5(("5.0<br/>Hasilkan Laporan"))
    P6(("6.0<br/>Triase dan Intake AI"))
    P7(("7.0<br/>Kelola Pengguna dan Master"))

    D1[("D1 cchentri")]
    D2[("D2 cchentrimas")]
    D3[("D3 cchentridet")]
    D4[("D4 cchfu")]
    D5[("D5 cch_be_document_files")]
    D6[("D6 cchentricus")]
    D7[("D7 cch_users dan ACL")]
    D8[("D8 cch_kantor dan master")]

    E1 --> P1
    P1 --> D1
    P1 --> D3
    E2 --> P6
    E3 --> P6
    P6 --> D1
    P6 --> D6
    E1 --> P2
    P2 --> D2
    P2 --> D1
    P2 --> D3
    E1 --> P3
    P3 --> D4
    E1 --> P4
    P4 --> D5
    E1 --> P5
    D1 --> P5
    D2 --> P5
    D3 --> P5
    P5 --> E1
    E1 --> P7
    P7 --> D7
    P7 --> D8
    P1 --> D6
    P1 --> D8
```

### 7.5.3 Kamus Data Ringkas

| Data store | Isi | Penulis | Pembaca |
|---|---|---|---|
| D1 `cchentri` | Master tiket (identitas, rute, status akhir) | PHP legacy, Go BE, AI Engine | Semua modul baca |
| D2 `cchentrimas` | Histori mutasi + durasi antar status | PHP legacy, Go BE, AI Engine | Riwayat, laporan |
| D3 `cchentridet` | Distribusi tiket per kantor | PHP legacy, Go BE, AI | Laporan diterima |
| D4 `cchfu` | Rencana & realisasi tindak lanjut | PHP legacy, Go BE | Follow-up, due-today |
| D5 `cch_be_document_files` | Metadata dokumen CCH-BE + hash | Go BE | Detail tiket |
| D6 `cchentricus` | Profil pelanggan | PHP legacy, Go BE, AI | Pencarian profil |
| D7 `cch_users`, `cch_userlevels`, `cch_userlevelpermissions` | Akun, level, matriks izin | PHP legacy | Otorisasi semua modul |
| D8 `cch_kantor`, `cch_jenis_*`, `cch_sumber_*`, `cch_timezone`, dll. | Data referensi | PHP legacy, Go BE (master) | Dropdown & validasi |

## 7.6 Detail Teknis — 7.5 Class Diagram

### 7.6.1 Class Diagram Modul `complaints` (modul terbesar, 26 berkas)

```mermaid
classDiagram
    class ComplaintRepository {
        <<interface>>
        +ListInvolvingOffice(ctx, query)
        +GetForCallCenter(ctx, id, office)
        +ListOpenTicketHistory(ctx, query)
        +ListStatusOptions(ctx, id, office)
        +CreateComplaint(ctx, cmd)
        +UpdateComplaint(ctx, cmd)
        +DeleteComplaint(ctx, cmd)
        +ListReceivedSummary(ctx, query)
        +ListSentSummary(ctx, query)
        +ListBreakdown(ctx, query)
    }

    class Service {
        -authorization *AccessService
        -repository ComplaintRepository
        +ListOpenForCallCenter(...)
        +GetForCallCenter(...)
        +ListHistory(...)
        +ListStatusOptions(...)
    }
    class CreateComplaintService {
        -authorization *AccessService
        -repository ComplaintRepository
        +CreateComplaint(ctx, identity, request)
    }
    class UpdateComplaintService {
        +UpdateComplaint(ctx, identity, request)
    }
    class DeleteComplaintService {
        +DeleteComplaint(ctx, identity, cmd)
    }
    class StatusTransitionService {
        -authorization *AccessService
        -repository CallCenterStatusTransitionRepository
        +ApplyForCallCenter(ctx, identity, request)
        +ApplyStatusTransition(ctx, identity, request)
    }
    class CallCenterLookupService {
        +Get(ctx, identity)
    }
    class MySQLComplaintRepository {
        -db *sql.DB
    }
    class MySQLStatusTransitionRepository {
        -db *sql.DB
        +ApplyCallCenterStatusTransition(ctx, command)
    }
    class StatusTransitionRequest {
        +ExpectedStatusCode string
        +StatusCode string
        +Normalize() StatusTransitionRequest
    }
    class StatusTransitionCommand {
        +StatusTransitionRequest
        +OfficeCode string
        +Actor string
    }
    class DeleteComplaintCommand {
        +ComplaintID string
        +Reason string
        +Force bool
        +Validate() error
    }
    class AccessService {
        +Authorize(ctx, identity, table, action)
    }

    Service --> ComplaintRepository
    CreateComplaintService --> ComplaintRepository
    UpdateComplaintService --> ComplaintRepository
    DeleteComplaintService --> ComplaintRepository
    CallCenterLookupService --> ComplaintRepository
    StatusTransitionService --> MySQLStatusTransitionRepository
    ComplaintRepository <|.. MySQLComplaintRepository
    StatusTransitionService ..> StatusTransitionRequest
    StatusTransitionService ..> StatusTransitionCommand
    DeleteComplaintService ..> DeleteComplaintCommand
    Service --> AccessService
    CreateComplaintService --> AccessService
    StatusTransitionService --> AccessService

    note for StatusTransitionService "ApplyForCallCenter khusus role 3 Call Center. ApplyStatusTransition multi-peran -1,1,2,3,9,10,19,20,29"
    note for DeleteComplaintCommand "Force benar melakukan hard delete ke 5 tabel - lihat BAB 9 risiko"
```

### 7.6.2 Class Diagram Otorisasi (ACL)

```mermaid
classDiagram
    class AccessService {
        -repository AccessRepository
        +Authorize(ctx, identity, tableName, action) TrustedAccess
    }
    class AccessRepository {
        <<interface>>
        +Load(ctx, identity, tableVariable) Account
    }
    class MySQLAccessRepository {
        -db *sql.DB
        +Load(ctx, identity, tableVariable)
        +loadPermissionMask(ctx, tableVariable, levelIDs, tokenMask)
    }
    class Account {
        +UserLevelIDs []int64
        +OfficeCode string
        +ReportTo string
        +Username string
        +PermissionMask int64
    }
    class TrustedAccess {
        +UserLevelIDs []int64
        +OfficeCode string
        +Username string
    }
    class Action {
        <<enumeration>>
        ActionAdd = 1
        ActionDelete = 2
        ActionEdit = 4
        ActionList = 8
        ActionAdmin = 16
        ActionView = 32
        ActionSearch = 64
        ActionLookup = 256
        ActionExport = 1024
        AllPermissions = 524287
    }
    class RequireTableAction {
        <<httpapi middleware>>
        +handler(ctx)
    }

    RequireTableAction --> AccessService
    AccessService --> AccessRepository
    AccessRepository <|.. MySQLAccessRepository
    AccessService ..> Account
    AccessService ..> TrustedAccess
    MySQLAccessRepository ..> Action
    RequireTableAction ..> VerifiedIdentity
```

### 7.6.3 Class Diagram AI Engine (Python)

```mermaid
classDiagram
    class SocialListener {
        +is_spam(content) bool
        +ingest_post(request) SocialIngestResponse
        +create_cch_social_ticket(...) TicketInfo
        +generate_de_escalation_reply(...) str
    }
    class TelegramService {
        +start_poller()
        +stop_poller()
        +send_message(chat_id, text)
    }
    class FollowUpDispatcher {
        +run_cycle()
        +dispatch_key idempotency
    }
    class PosExtractor {
        +extract_all(content) ExtractedComplaint
    }
    class SentimentEngine {
        +analyze(content) SentimentResult
    }
    class CchBackendClient {
        +check_active_ticket(shipment) Optional
        +create_complaint(...)
        +track_shipment(shipment)
    }
    class LlmClient {
        +complete(prompt) str
    }
    class AgenticWorker {
        +run_scrape_cycle()
    }
    class VirtualCsAgent {
        +chat(message) reply
    }
    class CopilotService {
        +classify(text)
        +suggest_response(status)
    }

    AgenticWorker --> SocialListener
    SocialListener --> PosExtractor
    SocialListener --> SentimentEngine
    SocialListener --> CchBackendClient
    TelegramService --> PosExtractor
    TelegramService --> CchBackendClient
    FollowUpDispatcher --> CchBackendClient
    FollowUpDispatcher --> TelegramService
    VirtualCsAgent --> LlmClient
    CopilotService --> LlmClient
    SocialListener --> LlmClient

    note for SocialListener "ingest_post TIDAK memanggil check_active_ticket sehingga sumber duplikasi - lihat BAB 9"
```

## 7.7 Detail Teknis — 7.6 Sequence Diagram

### 7.7.1 Sequence: Login Staf

```mermaid
sequenceDiagram
    autonumber
    actor Staf
    participant FE as React SPA (:5173)
    participant Proxy as Vite Proxy
    participant BE as Go Fiber (:8081)
    participant DB as MariaDB cch

    Staf->>FE: isi username + password
    FE->>Proxy: POST /auth/login
    Proxy->>BE: teruskan (header cookie dibuang)
    BE->>DB: SELECT Password, User_Level, Office, Report_To, Locked, Activated FROM cch_users WHERE Username=?
    DB-->>BE: baris akun
    alt bcrypt cocok
        BE->>BE: bcrypt.CompareHashAndPassword OK
    else hash MD5 legacy cocok
        BE->>BE: verifikasi hash legacy OK (jalur migrasi)
    else gagal
        BE-->>FE: 401 unauthorized
    end
    BE->>BE: susun claims HS512 (username, userid, parentuserid, userlevelid, permission)
    BE-->>FE: 200 { token }
    FE->>FE: simpan token di sessionStorage (per-tab)
    Note over FE,BE: Setiap request berikutnya mengirim<br/>X-Authorization: Bearer TOKEN<br/>Server SELALU revalidasi ke DB
```

### 7.7.2 Sequence: Membuat Tiket (Staf, lewat React)

```mermaid
sequenceDiagram
    autonumber
    actor CS
    participant FE as React
    participant BE as Go
    participant ACL as AccessService
    participant DB as MariaDB

    CS->>FE: isi form (Quick Entry / Wizard)
    FE->>BE: GET /complaints/call-center/lookups
    BE->>ACL: Authorize Lookup
    ACL->>DB: muat akun + mask
    DB-->>ACL: baris
    ACL-->>BE: izin OK
    BE->>DB: ambil referensi aktif (jenis, sumber, layanan, kantor)
    DB-->>BE: opsi
    BE-->>FE: opsi dropdown
    CS->>FE: klik "Terbitkan Tiket CCH"
    FE->>BE: POST /api/v1/create
    BE->>ACL: Authorize Add cchentri
    ACL-->>BE: izin OK
    BE->>DB: BEGIN
    BE->>DB: INSERT cchentri (101) + cchentrimas + cchentridet + cchmas
    DB-->>BE: commit
    BE-->>FE: 201 { id }
    FE->>CS: tampilkan detail tiket + banner sukses
```

### 7.7.3 Sequence: Mutasi Status (Idempoten)

```mermaid
sequenceDiagram
    autonumber
    actor CS
    participant FE as React
    participant BE as Go
    participant Svc as StatusTransitionService
    participant DB as MariaDB

    CS->>FE: pilih status baru + catatan
    FE->>BE: POST /complaints/call-center/[id]/status<br/>expected=101, status=102<br/>+ Idempotency-Key
    BE->>Svc: ApplyForCallCenter
    Svc->>Svc: Normalize + validasi transisi
    Svc->>DB: muat otoritas (View cchentri + Add cchentrimas)
    alt bukan role 3
        Svc-->>BE: ErrCallCenterRoleRequired
        BE-->>FE: 403 forbidden
    else role 3
        Svc->>DB: BEGIN lalu claim idempotency_key
        alt key baru
            Svc->>DB: SELECT cchentri FOR UPDATE
            alt status != expected
                Svc-->>FE: 409 conflict (data sudah berubah)
            else cocok
                Svc->>DB: INSERT cchentrimas (durasi) + cchentridet
                Svc->>DB: UPDATE cchentri.Status_Akhir
                Svc->>DB: COMMIT
                BE-->>FE: 201 created
            end
        else key sudah ada
            alt hash sama
                BE-->>FE: 200 replay
            else hash beda
                BE-->>FE: 409 idempotency_conflict
            end
        end
    end
```

### 7.7.4 Sequence: Intake Tamu (AI / Chatbot)

```mermaid
sequenceDiagram
    autonumber
    actor Pelanggan
    participant FE as React /intake
    participant BE as Go intake
    participant DB as MariaDB
    participant Legacy as Legacy CCH (HTTPS)

    Pelanggan->>FE: buka /intake
    FE->>BE: POST /api/v1/intake/sessions
    BE->>DB: simpan sesi tamu
    BE-->>FE: conversation_id
    Pelanggan->>FE: isi keluhan + resi + alamat
    FE->>Pelanggan: tampilkan ringkasan + consent
    Pelanggan->>FE: setujui consent, kirim
    FE->>BE: POST /api/v1/intake/submissions
    BE->>BE: sanitasi PII, validasi referensi aktif
    BE->>DB: cocokkan profil (Nama + HP exact)
    alt profil cocok unik
        BE->>Legacy: login teknis + POST /api/add/cchentri
        Legacy-->>BE: ID_Pengaduan
        BE->>DB: tandai draf created + ticket_id
        BE-->>FE: 201 { status: created, ticket_id }
    else profil tidak unik / gagal
        BE->>DB: tandai draf pending_cs + alasan
        BE-->>FE: 202 { status: pending_cs }
    end
    Note over BE: Flag CCH_ENABLE_GUEST_INTAKE_SUBMISSION_API<br/>SAAT INI = false (belum aktif)
```

### 7.7.5 Sequence: AI Engine Memproses Keluhan Medsos

```mermaid
sequenceDiagram
    autonumber
    actor Pelanggan
    participant Kanal as Telegram / Medsos
    participant AI as AI Engine (:8000)
    participant Listener as SocialListener
    participant DB as MariaDB

    Pelanggan->>Kanal: kirim pesan keluhan
    Kanal->>AI: webhook / long-polling
    AI->>Listener: ingest_post(request)
    Listener->>Listener: is_spam(content)
    alt terdeteksi spam
        Listener-->>AI: ditolak, 0 tiket
    else lolos
        Listener->>Listener: PosExtractor.extract_all
        Listener->>Listener: SentimentEngine.analyze
        Note over Listener: TIDAK memanggil check_active_ticket()<br/>-> tiket bisa ganda
        Listener->>DB: INSERT cchentricus + cchentri (101) + cchentrimas + cchentridet
        Listener->>Listener: generate_de_escalation_reply
        Listener-->>AI: hasil + nomor tiket
        AI-->>Kanal: balasan de-eskalasi
        Kanal-->>Pelanggan: nomor tiket diterima
    end
```

### 7.7.6 Sequence: Follow-Up Dispatcher (Keluar)

```mermaid
sequenceDiagram
    autonumber
    participant Dispatcher as FollowUpDispatcher
    participant DB as MariaDB
    participant AI as AI Engine
    participant Kanal as Telegram / Medsos

    loop setiap siklus
        Dispatcher->>DB: cari mutasi status tiket AI<br/>(Ditambah_Oleh = AI_SOCIAL_LISTENER)
        DB-->>Dispatcher: daftar mutasi baru
        alt ada mutasi belum terkirim
            Dispatcher->>AI: susun narasi progres
            AI-->>Dispatcher: teks notifikasi
            Dispatcher->>Kanal: kirim notifikasi ke kanal asal
            Dispatcher->>DB: catat dispatch_key (anti duplikat)
        else tidak ada
            Dispatcher->>Dispatcher: idle
        end
    end
```

### 7.7.7 Sequence: Laporan & Ekspor

```mermaid
sequenceDiagram
    autonumber
    actor Staf
    participant FE as React ReportFilterBar + Page
    participant BE as Go
    participant DB as MariaDB

    Staf->>FE: pilih periode + produk + regional
    FE->>BE: GET /api/v1/complaints/reports/{jenis}?from=&to=
    BE->>BE: validasi from dan to wajib
    BE->>BE: Authorize List cchentri (+cchentridet/+cchentrimas)
    BE->>BE: Authorize Lookup cch_kantor (BUKAN List)
    BE->>DB: query agregat (GROUP BY / SUM CASE)
    DB-->>BE: baris agregat
    BE-->>FE: 200 JSON { rows, total, percent }
    Staf->>FE: klik "Excel" atau "Cetak / PDF"
    FE->>FE: excelExport.js (tanpa pustaka pihak ketiga)
    FE->>FE: printExecutiveReport (dialog cetak peramban)
    FE-->>Staf: berkas Excel / pratinjau cetak
```

## 7.8 Detail Teknis — 7.7 Entity Relationship Diagram (ERD)

### 7.8.1 ERD Inti Legacy (relasi LOGIS — tidak ada FK)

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
        varchar ID_Pengaduan PK
        varchar ID_Histori
        varchar ID_Pelanggan
        varchar Nama_Pelanggan
        varchar Email_Pelanggan
        varchar Nomor_HP_Pelanggan
        text Alamat_Pelanggan
        varchar Kantor_Asal
        varchar Kantor_Tujuan
        varchar Kantor_Tembusan
        varchar Semua_Tujuan
        varchar Jenis_Pengaduan
        varchar Sumber_Pengaduan
        varchar Jenis_Kiriman
        varchar Nomor_Kiriman
        datetime Tanggal_Pengaduan
        varchar Kantor_Asal_Kiriman
        varchar Kantor_Tujuan_Kiriman
        text Ringkasan_Pengaduan
        text Uraian_Pengaduan
        varchar Status_Akhir
        datetime Tanggal_Status
        varchar Kantor_Status
        int Request_Status
        datetime Tanggal_Tambah
        varchar Ditambah_Oleh
        datetime Tanggal_Ubah
        varchar Diubah_Oleh
        tinyint Already_Validated
    }
    cchentrimas {
        varchar ID_Pengaduan PK
        varchar ID_Histori PK
        varchar Status_Update PK
        varchar Kantor_Asal_Update PK
        varchar Kantor_Tujuan_Update
        datetime Tanggal_Update
        text Deskripsi_Update
        varchar Petugas_Update
        int Durasi_Antar_Status
    }
    cchentridet {
        varchar ID_Pengaduan PK
        varchar ID_Histori PK
        varchar Status_Update PK
        varchar Kantor_Asal_Update PK
        varchar Kantor_Tujuan_Update PK
    }
    cchfu {
        varchar ID_Pengaduan PK
        varchar Kantor PK
        varchar Status PK
        text Catatan_Rencana
        datetime Tanggal_Rencana
        varchar Petugas_Rencana
        text Keterangan
        datetime Tanggal_Realisasi
        varchar Petugas_Realisasi
    }
    cchentridok {
        varchar ID_Pengaduan
        varchar ID_Histori
        varchar Jenis_Dokumen
        varchar Nama_File
        varchar Folder
        varchar Kantor_Upload
        datetime Tanggal_Tambah
        varchar Ditambah_Oleh
    }
    cchentricus {
        varchar ID_Pelanggan PK
        varchar Nama_Lengkap
        varchar Email
        varchar Nomor_HP
        text Alamat
        varchar Kantor_Tambah
        datetime Tanggal_Tambah
        varchar Ditambah_Oleh
        varchar Kantor_Ubah
        datetime Tanggal_Ubah
        varchar Diubah_Oleh
    }
    cch_kantor {
        varchar Kode_Kantor PK
        varchar Nama_Kantor
        varchar Singkatan
        varchar Jenis
        varchar Regional
        varchar Apakah_Aktif
        varchar Sebagai_Tujuan
        varchar Sebagai_Tembusan
    }
    cch_users {
        varchar Username PK
        varchar Password
        varchar First_Name
        varchar Last_Name
        varchar Email
        varchar Phone
        varchar User_Level
        varchar Report_To
        varchar Office
        varchar Activated
        varchar Locked
        varchar Current_Status
        datetime Last_Login
        varchar Display_In_CS_List
    }
```

> **Penting untuk pembaca teknis.** MariaDB **tidak mendeklarasikan foreign key** pada schema `cch`. Notasi `||--o{` di atas menggambarkan **relasi logis** yang dijaga oleh aplikasi. Jangan menambahkan `ON DELETE CASCADE` — perilaku penghapusan ditangani di kode, dan itulah sumber risiko yang dicatat di BAB 9.

### 7.8.2 ERD Modul Baru CCH-BE

```mermaid
erDiagram
    cchentri ||--o{ cch_be_document_files : "complaint_id"
    cchentri ||--o{ cch_be_status_transition_idempotency : "complaint_id"
    cch_users ||--o{ cch_be_document_files : "uploaded_by"
    cchentricus |o--o{ cch_chatbot_intake_drafts : "customer_id (nullable)"
    cchentri |o--o{ cch_chatbot_intake_drafts : "ticket_id (nullable)"

    cch_be_status_transition_idempotency {
        varchar idempotency_key PK
        varchar request_hash
        varchar complaint_id
        varchar history_id
        varchar status_code
        datetime applied_at
    }
    cch_be_document_files {
        varchar document_id PK
        varchar complaint_id
        varchar history_id
        varchar document_type
        varchar office_code
        varchar uploaded_by
        varchar media_type
        varchar file_extension
        bigint file_size
        varchar sha256
        varchar storage_key
        varchar idempotency_key
        varchar request_hash
        datetime created_at
    }
    cch_chatbot_intake_drafts {
        bigint id PK
        varchar conversation_id
        int user_id
        varchar status
        varchar customer_id
        json intake_payload
        text summary
        datetime consent_at
        varchar ticket_id
        varchar review_reason
        datetime created_at
        datetime updated_at
    }
```

### 7.8.3 Peta VIEW (18 View)

```mermaid
flowchart LR
    subgraph Base["Tabel dasar"]
        E["cchentri"]
        M["cchentrimas"]
        D["cchentridet"]
        F["cchfu"]
        DK["cchentridok"]
        K["cch_kantor"]
        U["cch_users"]
    end

    subgraph Views["18 View"]
        V1["cchelesai<br/>(tiket 109)"]
        V2["cchelesaimas"]
        V3["cchelesaidok"]
        V4["cchfual<br/>(semua follow-up)"]
        V5["cchfuhi<br/>(jatuh tempo hari ini)"]
        V6["cch_cs_officer<br/>(roster CS)"]
        V7["cch_regional<br/>(Divre dan KP, updatable)"]
        V8["cch_pengguna / cch_profil_pengguna / cch_kelola_pengguna"]
        V9["cch_status_belum_respon_kirim / terima"]
        V10["cch_status_masih_terbuka_kirim / terima"]
        V11["cch_status_sudah_respon_kirim / terima"]
        V12["cch_status_sudah_selesai_kirim / terima"]
    end

    E --> V1
    M --> V2
    DK --> V3
    E --> V2
    E --> V3
    F --> V4
    F --> V5
    U --> V6
    K --> V7
    U --> V8
    E --> V9
    E --> V10
    E --> V11
    E --> V12
    M --> V9
    M --> V10
    M --> V11
    M --> V12

    style Views fill:#eaf2fb
```

> Catatan: `cch_regional` adalah **updatable view** atas `cch_kantor` yang hanya menampilkan `Jenis IN ('Divre','KP')`. Menulis ke view ini berarti menulis ke `cch_kantor`.

## 7.9 Detail Teknis — 7.8 Topologi dan Arsitektur

### 7.9.1 Arsitektur Tingkat Tinggi (C4 Container — versi aktual)

```mermaid
flowchart TB
    subgraph Aktor["Aktor"]
        Publik["👤 Pelanggan / Publik"]
        Staf["👤 Staf POSIND"]
    end

    subgraph LegacyLayer["CCH Legacy — PHP 8.2 (masih aktif)"]
        LegacyWeb["index.php<br/>halaman PHPMaker + AdminLTE"]
        LegacyApi["api/index.php<br/>11 aksi API"]
        LegacyChat["api/chatbot/*<br/>dev-only"]
    end

    subgraph Baru["CCH Baru"]
        FE["CCH-FE — React 18 + Vite 8<br/>:5173 (dev proxy)"]
        BE["CCH-BE — Go + Fiber v3<br/>:8081 · 224 route"]
        AI["CCH-AI-ENGINE — FastAPI<br/>:8000 · 17 endpoint"]
    end

    subgraph Data["Data dan Penyimpanan"]
        DB[("MariaDB 10.4.32<br/>schema cch<br/>44 tabel + 18 view")]
        Vault["Penyimpanan privat dokumen<br/>+ SHA-256"]
        AV["ClamAV"]
    end

    Publik --> LegacyWeb
    Publik --> LegacyChat
    Publik --> FE
    Staf --> LegacyWeb
    Staf --> FE

    LegacyWeb --> LegacyApi
    LegacyApi --> DB
    LegacyWeb --> DB
    LegacyChat -.->|"dev only"| DB

    FE -->|"/auth/login, /dev/*, /api/v1"| BE
    FE -->|"/api/ai"| AI
    BE --> DB
    BE --> Vault
    Vault --> AV
    AI -->|"cch_backend_client"| BE
    AI -->|"tulis tabel legacy"| DB
    LegacyApi -.->|"⚠️ tulis tabel yang sama"| DB

    style LegacyLayer fill:#fdecea,stroke:#c0392b
    style Baru fill:#e8f6ef,stroke:#1e8449
```

### 7.9.2 Topologi Deployment Aktual (satu host pengembangan)

```mermaid
flowchart TB
    subgraph Host["Satu host (Laragon, Windows)"]
        subgraph Nginx["nginx Laragon :8080"]
            PHP["PHP-FPM 8.2<br/>root c:\\laragon\\www\\cch"]
        end
        subgraph NodeProc["Node / Vite :5173"]
            Vite["vite dev server<br/>proxy → 127.0.0.1:8081<br/>(header cookie dibuang)"]
        end
        subgraph GoProc["Go :8081"]
            Fiber["cmd/api — Fiber v3<br/>41 feature flag"]
        end
        subgraph PyProc["Python :8000"]
            Uvicorn["uvicorn app.main:app<br/>+ Telegram long-polling"]
        end
        subgraph DBProc["MariaDB :3306"]
            Schema[("schema cch")]
        end
        Files["files/ (legacy)<br/>private store (CCH-BE)"]
    end

    Browser["Browser"] --> Nginx
    Browser --> Vite
    Vite --> Fiber
    Fiber --> Schema
    Fiber --> Files
    PHP --> Schema
    PHP --> Files
    Uvicorn --> Fiber
    Uvicorn -.->|"akses langsung"| Schema
    Cloudflare["Cloudflare Tunnel / Ngrok<br/>(opsional, untuk webhook)"] -.-> Uvicorn

    style Nginx fill:#fdecea
    style GoProc fill:#e8f6ef
    style PyProc fill:#eaf2fb
```

> **Koreksi penting terhadap dokumen lama.** `documents/diagrams/Deployment_Topology.md` menggambarkan AWS, WAF, ALB, Kubernetes, Kafka (3 broker), Redis, Elasticsearch, dan PostgreSQL HA. **Tidak satu pun ada** di sistem ini. Topologi nyata adalah di atas: satu host, satu MariaDB, tanpa broker pesan, tanpa cache terdistribusi, tanpa orkestrasi kontainer.

### 7.9.3 Arsitektur Layered Backend Go

```mermaid
flowchart TB
    L1["Layer 1 — HTTP<br/>cmd/api/main.go · cmd/api/routes.go<br/>41 registrar, 224 route"]
    L2["Layer 2 — Platform<br/>httpapi (RequestID, error envelope, CORS, RequireTableAction)<br/>authentication (JWT HS512) · config · database"]
    L3["Layer 3 — Controller<br/>*controller/*.go — parsing request, mapping error ke status"]
    L4["Layer 4 — Service<br/>*.go — aturan bisnis, validasi, otorisasi"]
    L5["Layer 5 — Repository<br/>repository/mysql_*.go — SQL parameterized"]
    L6["Layer 6 — Data<br/>MariaDB schema cch"]

    L1 --> L2 --> L3 --> L4 --> L5 --> L6
    L4 -.->|"Authorize"| ACL["authorization.AccessService"]
    ACL -.-> L5
```

### 7.9.4 Arsitektur Frontend React

```mermaid
flowchart TB
    subgraph App["src/app"]
        Routes["routes.jsx — 29 rute"]
        Shell["AppShell / AuthLayout"]
        Guards["guards (auth dan admin)"]
    end
    subgraph Features["src/features — 14 folder fitur"]
        F1["complaints (26 komponen)"]
        F2["intake (12)"]
        F3["admin (6)"]
        F4["reports (6)"]
        F5["workspace (6)"]
        F6["gagalxray (4)"]
        F7["auth (3) · content (3)"]
        F8["ai (2) · followups (2) · stats (2) · common-components (2)"]
        F9["customers (1) · home (1)"]
    end
    subgraph Shared["src/shared"]
        Api["api — transport generik"]
        Ui["ui — komponen dasar"]
        Utils["utils — excelExport, printExecutiveReport"]
    end
    subgraph Styles["src/styles"]
        Tokens["tokens dan global styles (Tailwind 4)"]
    end

    Routes --> Shell
    Shell --> Guards
    Guards --> Features
    Features --> Shared
    Features --> Styles
```

## 7.10 Detail Teknis — 7.9 Tech Stack

### 7.10.1 Tabel Tech Stack Lengkap

| Lapisan | Komponen | Teknologi | Versi Terverifikasi | Fungsi |
|---|---|---|---|---|
| **Frontend** | Framework UI | React | ^18.3.1 | Komponen antarmuka |
| | Runtime DOM | react-dom | ^18.3.1 | Render ke browser |
| | Routing | react-router-dom | ^7.18.4 | 29 rute SPA |
| | Build tool | Vite | ^8.3.0 | Dev server + build (proxying) |
| | Plugin React | @vitejs/plugin-react | ^6.1.1 | Fast Refresh |
| | CSS | Tailwind CSS + @tailwindcss/vite | ^4.3.3 | Utility-first styling |
| | Ikon | lucide-react | ^1.48.0 | Ikon SVG |
| | Linter | ESLint + @eslint/js | ^10.10.0 / ^10.0.1 | Kualitas kode |
| | Plugin lint | eslint-plugin-react-hooks / react-refresh | ^7.1.1 / ^0.5.6 | Aturan hooks |
| | Tipe (dev) | @types/react, @types/react-dom | ^18.3.27 / ^18.3.7 | Bantuan editor |
| | Runtime | Node.js | **v24.13.0** | Menjalankan Vite |
| **Backend** | Bahasa | Go | **go1.25.0 windows/amd64** | Layanan inti |
| | Framework web | Fiber | **v3.5.0** | HTTP routing & middleware |
| | Driver DB | go-sql-driver/mysql | **v1.8.1** | Koneksi MariaDB |
| | JWT | golang-jwt/jwt/v5 | **v5.3.0** | Token HS512 |
| | Kriptografi sandi | golang.org/x/crypto (bcrypt) | v0.54.0 | Hash kata sandi |
| | Akses DB | `database/sql` (stdlib) | Go 1.25 | Query parameterized |
| | Mocking DB | DATA-DOG/go-sqlmock | **v1.5.2** | Test tanpa DB hidup |
| | Kompresi HTTP | andybalholm/brotli | v1.2.2 (indirect) | Kompresi respons |
| | HTTP engine | valyala/fasthttp | v1.73.0 (indirect) | Mesin di bawah Fiber |
| | UUID | google/uuid | v1.6.0 (indirect) | Identifier |
| **AI** | Bahasa | Python | **3.13.5** | Layanan AI |
| | Framework API | FastAPI | **0.116.1** | 4 router, 17 endpoint |
| | ASGI server | Uvicorn[standard] | **0.35.0** | Menjalankan app |
| | HTTP client | httpx | **0.28.1** | Panggilan keluar |
| | Testing | pytest | 8.3+ | Test |
| **Database** | RDBMS | MariaDB | **10.4.32-MariaDB** | Penyimpanan utama |
| | Database | schema `cch` | 44 tabel + 18 view | Data legacy + 2 tabel baru |
| | Protokol akses | MySQL wire protocol | port 3306 | Driver `pdo_mysql` / Go mysql |
| **Legacy** | Bahasa | PHP | 8.2 | Aplikasi lama (masih aktif) |
| | Framework | Slim 4 | — | Routing legacy |
| | Generator | PHPMaker 2023 | — | Kode generated |
| | Tema | AdminLTE 3 | — | Tampilan legacy |
| | ORM/DBAL | Doctrine DBAL | — | Query legacy |
| | Logging | Monolog | — | Log legacy |
| | Web server | nginx (Laragon) | port 8080 | Melayani PHP |
| **Keamanan** | Hashing | bcrypt (modern) + MD5 (legacy) | — | Verifikasi dua format |
| | Token | JWT HS512 | — | Header `X-Authorization` |
| | Antivirus | ClamAV | — | Scan upload |
| | Integritas berkas | SHA-256 | — | Verifikasi unduhan |
| **Integrasi** | Bot Telegram | Telegram Bot API (long-polling) | — | Kanal pelanggan |
| | Meta | Graph API (IG/Threads/FB) + WhatsApp Cloud | — | Kanal medsos |
| | X/Twitter | API v2 | — | Kanal medsos |
| | LLM | OpenAI / Gemini / Mistral / DeepSeek / Ollama | dikonfigurasi | Klasifikasi & draf |
| **Ops** | Tunnel dev | Cloudflare Tunnel / Ngrok | — | Webhook publik saat dev |

### 7.10.2 Yang SENGAJA Tidak Dipakai

| Teknologi | Alasan tidak dipakai |
|---|---|
| PostgreSQL | Keputusan arsitektur: database legacy MariaDB dipertahankan apa adanya |
| Apache Kafka / RabbitMQ | Tidak ada kebutuhan broker pesan; belum ada volume yang menuntut |
| Redis | Belum ada kebutuhan cache terdistribusi |
| Elasticsearch | Pencarian masih memadai lewat SQL |
| Kubernetes / Docker Swarm | Deployment saat ini satu host |
| Kong / API Gateway terpisah | Routing langsung di Fiber |
| Pustaka Excel pihak ketiga | Ekspor dibuat sendiri (Spreadsheet XML 2003 + CSV BOM) |
| Pustaka PDF pihak ketiga | Cetak memakai dialog cetak peramban (Save as PDF) |

---

# BAB 8: MOCKUP UI

## 8.1 Ringkasan Non-Teknis

Bab ini menggambarkan **tampilan aplikasi**. Ada dua hal yang perlu dipahami:

1. **Struktur navigasi** — menu apa saja yang muncul di sisi kiri, dikelompokkan bagaimana.
2. **Pola halaman** — bentuk umum setiap layar (dasbor, daftar, detail, form, modal, laporan).

Saat ini **belum ada berkas gambar/screenshot** di repository (0 file PNG/JPG di luar aset vendor). Karena itu bab ini menyajikan **wireframe berbasis teks dan diagram tata letak** yang bisa langsung dijadikan acuan desain maupun dasar pengambilan screenshot nanti.

## 8.2 Struktur Navigasi Terverifikasi

Sumber: `src/features/workspace/workspaceNav.js`. Navigasi dibagi **3 kelompok**.

| Kelompok | Menu | Ikon | Rute |
|---|---|---|---|
| **Monitoring** | Dasbor | LayoutDashboard | `/workspace` |
| | Monitoring Medsos & TG | Share2 | `/workspace/ai/social-monitoring` |
| | Tiket Terbuka | Inbox | `/workspace/complaints/open` |
| | Diterima | Building2 | `/workspace/complaints/received-open` |
| | Dikirim | Send | `/workspace/complaints/sent-open` |
| | Selesai | CheckCircle2 | `/workspace/complaints/completed` |
| | Daftar Status SLA | Layers | `/workspace/complaints/status-list` |
| | Follow Up | CalendarCheck | `/workspace/follow-ups` |
| | Kiriman Gagal X-Ray | PackageX | `/workspace/gagal-xray` |
| | Profil Saya | Users | `/workspace/profile` |
| **Laporan & Rekap** | Rekap Per Kantor Pos | Building2 | `/workspace/reports/office-summary` |
| | Terima Belum Respon | FileSpreadsheet | `/workspace/reports/received-unresponded` |
| | Kirim Belum Respon | FileSpreadsheet | `/workspace/reports/sent-unresponded` |
| | Rekap & Rincian Per Jenis | Layers | `/workspace/reports/breakdown` |
| | Rekap & Rincian Durasi (SLA) | Clock | `/workspace/reports/duration` |
| | Statistik Pengunjung | BarChart3 | `/workspace/stats/visitors` |
| | Analitik Sentimen AI | Sparkles | `/workspace/analytics/sentiment` |
| **Administrator** | Kelola Pengguna | Users | `/admin/users` |
| | Katalog Role | Shield | `/admin/user-levels` |
| | Master Data Studio | Database | `/admin/masters` |

Komponen kerangka: `WorkspaceLayout` (bingkai), `WorkspaceSidebar` (menu kiri), `WorkspaceFooter`, `QuickSearchBox` (bilah atas `Ctrl+K`), `NotificationDropdown` (lonceng notifikasi).

## 8.3 Wireframe: Kerangka Workspace

```mermaid
flowchart TB
    subgraph Shell["WorkspaceLayout"]
        direction TB
        subgraph Topbar["BILAH ATAS (sticky)"]
            T1["🔍 QuickSearchBox — Ctrl+K<br/>cari ID tiket / resi / nama"]
            T2["🔎 Filter periode<br/>Semua · Hari ini · 7 hari · 30 hari · Bulan ini · Kustom"]
            T3["🌗 Mode tampilan<br/>Terang · Gelap · Sistem"]
            T4["🔔 NotificationDropdown"]
            T5["👤 Avatar + nama + role → Profil"]
        end
        subgraph Body["Isi Halaman"]
            direction LR
            subgraph Side["SIDEBAR KIRI"]
                S1["Kelompok: Monitoring"]
                S2["Kelompok: Laporan dan Rekap"]
                S3["Kelompok: Administrator"]
                S4["Footer: avatar, nama, role"]
            end
            Content["AREA KONTEN<br/>(berubah sesuai rute)"]
        end
    end

    style Topbar fill:#eaf2fb
    style Side fill:#f3f0fb
    style Content fill:#e8f6ef
```

## 8.4 Wireframe: Dasbor (`WorkspaceDashboard`)

```mermaid
flowchart TB
    H["Judul: Dasbor — nama kantor petugas"]
    subgraph Cards["Kartu Statistik (baris 1)"]
        C1["Tiket Terbuka<br/>angka besar"]
        C2["Diterima<br/>(tujuan kantor saya)"]
        C3["Dikirim<br/>(asal kantor saya)"]
        C4["Selesai (109)"]
    end
    subgraph Cards2["Kartu Statistik (baris 2)"]
        C5["Follow-Up Overdue<br/>⚠️ lampu peringatan"]
        C6["Mohon Ditutup<br/>Request_Status=1"]
    end
    subgraph Aktions["Aksi Utama"]
        A1["+ Buat Pengaduan Baru<br/>(membuka Quick Entry Modal)"]
    end
    subgraph Tables["Tabel Ringkas"]
        TB1["Diterima Terbuka — baris tiket + tautan detail"]
        TB2["Dikirim Terbuka — baris tiket + tautan detail"]
    end
    H --> Cards --> Cards2 --> Aktions --> Tables
```

Endpoint pengisi dasbor: `GET /complaints/dashboard/{open,received-open,sent-open,completed,request-close}/count` dan `GET /complaints/dashboard/{received-open,sent-open}`.

## 8.5 Wireframe: Daftar Tiket (`ComplaintListPages`)

```mermaid
flowchart TB
    H["Judul halaman sesuai konteks:<br/>Tiket Terbuka · Diterima · Dikirim · Selesai · Daftar Status SLA"]
    B1["Banner sukses (muncul setelah aksi, auto-dismiss 8 detik)<br/>✅ Pemberitahuan Sistem — nomor tiket + keterangan"]
    F["Bilah filter dan aksi<br/>periode · produk · regional · kantor · ekspor CSV · cetak"]
    T["Tabel: ID Tiket · Ringkasan · Resi · Kategori · Rute (Asal→Tujuan) · Status · Tanggal · Aksi"]
    P["Navigasi halaman (bounded pagination)"]
    H --> B1 --> F --> T --> P
```

## 8.6 Wireframe: Detail Tiket (`ComplaintDetailPage`)

```mermaid
flowchart TB
    H["Header: ID tiket (judul) · ringkasan · StatusBadge<br/>[Hapus / Batalkan]  ← tombol ini selalu tampil (lihat BAB 9)"]
    subgraph Grid["Tata letak 2 kolom"]
        direction LR
        subgraph Left["Kolom Kiri"]
            L1["ComplaintInfoPanel<br/>kategori · kanal · banner rute visual (Asal → Tujuan)<br/>tombol salin resi · tautan WhatsApp"]
            L2["TimelinePanel<br/>pin berwarna per status (101 Flag · 102 ArrowRightLeft<br/>103 Clock · 104 CheckSquare · 109 ShieldCheck)<br/>durasi · petugas · kantor"]
        end
        subgraph Right["Kolom Kanan"]
            R1["StatusActionsPanel<br/>pilih status berikutnya<br/>catatan · ✨ Gunakan Catatan Standar<br/>🤖 Draf CS Virtual"]
            R2["FollowUpPanel<br/>rencana dan realisasi<br/>(tidak tersedia bila tiket 109)"]
            R3["DocumentsPanel<br/>daftar berkas · unggah · pratinjau · unduh · hapus"]
        end
    end
    M["DeleteComplaintModal<br/>alasan · (checkbox hard delete hanya untuk Administrator)"]
    H --> Grid --> M
```

## 8.7 Wireframe: Wizard Buat Pengaduan (`CreateComplaintPage`)

```mermaid
flowchart LR
    subgraph Steps["3 Langkah Wizard"]
        direction TB
        S1["LANGKAH 1<br/>Info Pelanggan dan Routing<br/>• pencarian cchentricus (min 3 karakter)<br/>• + Pelanggan Baru (addopt)<br/>• OfficeCombobox + Quick Hub Chips<br/>• ✨ Isi Contoh Data"]
        S2["LANGKAH 2<br/>Detail Kiriman, Rute Fisik dan Berkas<br/>• ☑ Samakan Rute Kiriman dengan Pengaduan<br/>• resi · layanan · sumber · kategori<br/>• ringkasan (min 10) · uraian (min 20)<br/>• Dropzone BAP (001/002/003/004)<br/>• 🤖 Auto-Klasifikasi AI"]
        S3["LANGKAH 3<br/>Konfirmasi dan Terbitkan<br/>• tinjau ringkasan lengkap<br/>• badge: Status Awal 101 - ENTRI<br/>• [Terbitkan Tiket CCH]"]
    end
    S1 --> S2 --> S3
```

Quick Hub Chips terverifikasi: `[50000] Surabaya` · `[40000] Bandung` · `[10000] Jakarta Pusat` · `[20000] Medan` · `[90000] Makassar` · `[40005CC] Call Center`.

Klasifikasi dokumen: `001` Resi · `002` Berita Acara (BAP) · `003` Adpis/Manifest · `004` Foto Kerusakan.

## 8.8 Wireframe: Modal Quick Entry (`QuickComplaintModal`)

```mermaid
flowchart TB
    M["Modal (rounded-2xl border p-6 shadow-2xl)"]
    subgraph Lapis["Arsitektur 3 Lapis (anti terpotong)"]
        L1["STICKY HEADER<br/>badge 'Quick Entry' · ✨ Isi Contoh Data · tombol tutup"]
        L2["SCROLLABLE BODY (flex-1 overflow-y-auto)<br/>• Kantor Asal (default kantor login) + chips<br/>• Kantor Tujuan (dropdown 267 kantor + chips)<br/>• Data Pelanggan (nama, HP, email, alamat)<br/>• Detail Kiriman (resi, layanan, sumber, kategori)<br/>• Ringkasan (counter) · Uraian (counter)"]
        L3["STICKY FOOTER<br/>[Batal]   [+ Terbitkan Tiket CCH]"]
    end
    M --> Lapis
```

## 8.9 Wireframe: Halaman Laporan (`ReportFilterBar` + 5 halaman)

```mermaid
flowchart TB
    H["Header halaman laporan"]
    B["ReportFilterBar<br/>dari tanggal · sampai tanggal · produk · regional/kantor<br/>[Terapkan] [Ekspor Excel/CSV] [🖨 Cetak / PDF]"]
    K["Kartu KPI ringkasan<br/>total · selesai · terbuka · belum respon · ≥4 hari · 2-3 hari"]
    T["Tabel data agregat + tombol drill-down rincian"]
    M["Modal rincian tiket (dengan tombol Cetak/PDF)"]
    H --> B --> K --> T --> M
```

Lima halaman: `ReceivedUnrespondedPage`, `SentUnrespondedPage`, `BreakdownReportPage`, `DurationReportPage`, `OfficeSummaryReportPage`.

## 8.10 Wireframe: Kiriman Gagal X-Ray (`GagalXrayPage`)

```mermaid
flowchart TB
    H["Header: Kiriman Gagal X-Ray<br/>[Ekspor CSV]  [+ Catat Kiriman Tertahan]"]
    K["Kartu statistik<br/>total · dialihkan darat/laut · freighter · retur/disita"]
    C["Chips filter muatan<br/>Semua · 🔋 BATTERY · 🧴 PERFUME · 🧪 LIQUID · ⚡ POWERBANK · 📦 KOSMETIK"]
    F["Filter: pencarian q · kantor asal · kantor tujuan · rentang tanggal"]
    T["Tabel: ID Kiriman · Kantong · Asal→Tujuan · Kantor Penerbangan · Muatan · Keterangan · Aksi"]
    D["DetailGagalXrayModal<br/>rincian lengkap + [+ Terbitkan Tiket CCH]"]
    H --> K --> C --> F --> T --> D
```

## 8.11 Wireframe: Monitoring Medsos & Telegram (`SocialMonitoringPage`)

```mermaid
flowchart TB
    H["Header: Monitoring Medsos dan Telegram"]
    A["Agentic Control Bar<br/>🟢 WORKER AKTIF / 🟡 STANDBY · environment (DEV/STAGING/PROD) · AI model<br/>[⚡ Scrape dan Intake Sekarang] [🔄 Cek dan Kirim Follow-Up] [Toggle Worker]"]
    M["Metrik: Total Scraped · Tiket Terbit · Spam Dicegah · Follow-Up Terkirim"]
    subgraph Tabs["Dua Tab"]
        TB1["📡 Stream Aduan Masuk<br/>filter platform (TG · IG · X · FB · Threads) + urgensi P1/P2/P3"]
        TB2["🚀 Progres Follow-Up Terkirim<br/>riwayat notifikasi ke pelanggan + kutipan catatan petugas"]
    end
    H --> A --> M --> Tabs
```

## 8.12 Wireframe: Halaman Administrasi

| Halaman | Elemen Utama | Endpoint |
|---|---|---|
| Kelola Pengguna (`/admin/users`) | Tabel pengguna + `CreateUserModal` + `EditUserModal`; dropdown **cascading**: Kantor Induk → Kantor (kosong sampai induk dipilih); level pengguna tanpa label angka; `reset-password` | `GET/POST/PUT /api/v1/admin/users*` |
| Katalog Role (`/admin/user-levels`) | Tabel 12 level + izin per level (baca saja) | `GET /api/v1/admin/user-levels*` |
| Master Data Studio (`/admin/masters`) | Tab per master (11 master), CRUD | `GET/POST/PUT/DELETE /api/v1/masters/*` |
| Statistik Pengunjung | Ringkasan, tren, log kunjungan | `GET /api/v1/admin/stats/*` |
| Analitik Sentimen | Statistik sentimen & CSAT | `AI: /api/v1/virtual-cs/analytics/sentiment-stats` |

## 8.13 Inventaris Komponen untuk Pengambilan Screenshot

Saat tim akan mengambil screenshot untuk Manual Book, ini daftar target yang pasti ada di kode.

| No | Target screenshot | Berkas sumber | Untuk bagian Manual Book |
|---|---|---|---|
| 1 | Halaman Login | `auth/pages/LoginPage.jsx` | Kredensial: register & login |
| 2 | Dasbor Workspace | `complaints/pages/WorkspaceDashboard.jsx` | Navigasi dasar |
| 3 | Sidebar + kelompok menu | `workspace/WorkspaceSidebar.jsx`, `workspaceNav.js` | Fungsi menu & ikon |
| 4 | Quick Entry Modal | `complaints/components/create/QuickComplaintModal.jsx` | Langkah operasional (jalur cepat) |
| 5 | Wizard langkah 1 | `complaints/components/create/CustomerInfoStep.jsx` | Langkah operasional (wizard) |
| 6 | Wizard langkah 2 (dropzone) | `complaints/components/create/ComplaintDetailsStep.jsx` | Unggah dokumen |
| 7 | Wizard langkah 3 | `complaints/components/create/ReviewStep.jsx` | Konfirmasi & terbitkan |
| 8 | Daftar tiket + banner sukses | `complaints/pages/ComplaintListPages.jsx` | Mencari data, notifikasi |
| 9 | Detail tiket (kolom kiri) | `complaints/components/ComplaintInfoPanel.jsx`, `TimelinePanel.jsx` | Membaca riwayat |
| 10 | Panel ubah status | `complaints/components/StatusActionsPanel.jsx` | Mengubah status |
| 11 | Modal hapus/batalkan | `complaints/components/DeleteComplaintModal.jsx` | Menghapus data |
| 12 | Modal ubah data | `complaints/components/EditComplaintModal.jsx` | Mengedit data |
| 13 | Panel follow-up | `followups/**` | Tindak lanjut |
| 14 | Panel dokumen | `documents/**` | Unggah & unduh dokumen |
| 15 | 5 halaman laporan + filter bar | `reports/**` | Mencetak laporan |
| 16 | Halaman Gagal X-Ray + modal | `gagalxray/**` | Modul X-ray |
| 17 | Monitoring Medsos (2 tab) | `ai/pages/SocialMonitoringPage.jsx` | Integrasi kanal |
| 18 | Kelola Pengguna + modal | `admin/**` | RBAC & ACL |
| 19 | Master Data Studio | `admin/pages/MasterDataStudioPage.jsx` | Kelola master |
| 20 | Widget CS Virtual | `ai/components/VirtualCSWidget.jsx` | Asisten virtual |

---

# BAB 9: LAMPIRAN — STATUS KUALITAS & VERIFIKASI

## 9.1 Ringkasan Non-Teknis

Bab ini berisi **bukti bahwa aplikasi benar-benar berjalan**, sekaligus **daftar hal yang belum beres**. Sifatnya jujur dan apa adanya — tujuannya supaya tim tahu persis titik mana yang aman dan mana yang belum.

**Kesimpulan singkat:**

- Aplikasi **berjalan** — seluruh layanan hidup dan database tersambung.
- Fitur inti tiket, follow-up, dokumen, master, laporan, dan modul X-ray **aktif dan berfungsi**.
- Ada **3 masalah serius** yang harus dibereskan sebelum dianggap selesai: satu di fitur tiket, satu soal perizinan, dan satu soal integrasi kanal.
- Fitur penerimaan keluhan mandiri pelanggan **masih dimatikan** sesuai rencana.

## 9.2 Bukti Eksekusi (dijalankan 2026-11-16)

| Pemeriksaan | Perintah | Hasil | Status |
|---|---|---|---|
| Build backend | `go build ./...` | exit 0 | ✅ |
| Analisis statis | `go vet ./...` | exit 0 | ✅ |
| **Test backend** | `go test ./...` | exit 1 — **3 test gagal** | ❌ |
| Format kode | `gofmt -l .` | **3 berkas** belum rapi | 🟡 |
| Lint frontend | `npx eslint .` | 0 error / **105 warning** | 🟡 |
| Build frontend | `npx vite build` | sukses 3.42 s | ✅ |
| Test AI | `python -m pytest -q` | 1 passed | ✅ |
| Kesehatan BE | `GET :8081/healthz` | `{"service":"cch-be","status":"ok"}` | ✅ |
| Kesiapan DB | `GET :8081/readyz` | `{"status":"ready","mysql":"connected"}` | ✅ |
| Kesehatan AI | `GET :8000/healthz` | `{"service":"cch-ai-engine","status":"ok"}` | ✅ |
| Port 8081 / 8000 / 5173 / 3306 | `Get-NetTCPConnection` | semuanya LISTENING | ✅ |
| Binary vs sumber | bandingkan timestamp | `api.exe` 2026-11-10 09:12, sumber tidak lebih baru | ✅ |

## 9.3 Tiga Test yang Gagal (diagnosis pasti)

| Test | Akar masalah | Sifat |
|---|---|---|
| `TestMySQLComplaintRepositoryListsOnlyActiveCallCenterOriginOptions` | Test masih mengharap SQL lama: `s.ID_Status IN ('103','109')` + `c.Kantor_Asal = ?` saja | **Test usang** |
| `TestMySQLComplaintRepositoryHidesClosedOrOtherOfficeStatusOptions` | idem — kode kini memakai `IN ('102','103','104','109')` + `FIND_IN_SET` untuk `Kantor_Tembusan`/`Semua_Tujuan` + cabang kantor pusat | **Test usang** |
| `TestMySQLStatusTransitionRejectsStaleAndClosedParent/other_origin_office` | Test mengharap `ErrStatusTransitionNotAvailable` untuk origin `40006CC`, tetapi `isAuthorizedStatusOffice` kini memakai prefix 5 digit sehingga `"40006"` cocok dengan tujuan `"40006CC"` → otorisasi lolos, error berubah jadi conflict | **Perlu keputusan kebijakan** |

**Temuan tambahan:** konstanta `callCenterStatusOptionsQuerySQL` di `mysql_complaints.go` kini **dead code** — fungsi `ListCallCenterStatusOptions` hanya mendelegasikan ke `ListStatusOptions` yang memakai `multiRoleStatusOptionsQuerySQL`. Konstanta lama masih ada hanya karena dipakai test.

**Rekomendasi:** perbaiki test ke perilaku baru (dan hapus konstanta mati), lalu tinjau ulang kebijakan prefix 5 digit apakah memang disengaja.

## 9.4 Temuan Bug & Risiko Serius

### 9.4.1 BUG-A — Operasi hapus tiket tanpa pembatasan kantor dan tanpa penjaga peran

| Aspek | Temuan |
|---|---|
| Berkas | `internal/modules/complaints/delete_service.go`, `repository/mysql_delete.go`, `controller/delete_controller.go` |
| Yang diperiksa | hanya `Authorize(ActionDelete)` pada tabel `cchentri` |
| Yang **tidak** diperiksa | **tidak ada cek kantor**; **tidak ada cek peran** |
| Pintu masuk hapus permanen | `force := ctx.Query("force") == "true"` — tanpa validasi peran di service |
| Aksi saat `force=true` | `DELETE FROM cchentridet`, `DELETE FROM cchentrimas`, `DELETE FROM cchentridok`, `DELETE FROM cchfu`, `DELETE FROM cchentri` |
| Sisa audit | **tidak ada** — data legacy hilang permanen |
| Di sisi tampilan | tombol "Hapus / Batalkan" **selalu dirender** untuk semua peran; checkbox hard delete hanya *disembunyikan* untuk non-Administrator (ini UX, bukan kontrol keamanan) |
| Yang menyelamatkan saat ini | mask ACL nyata untuk `cchentri` pada peran 1,2,3,9,10,19,20,29 = **1901**, yang **tidak** memuat bit `Delete(2)` |
| Risiko tersisa | peran **−1 (Administrator)** dipetakan ke `AllPermissions = 524287` yang **memuat** bit Delete → admin dapat menghapus permanen lintas kantor |

**Rekomendasi:** (1) tambahkan pengecekan scope kantor pada delete; (2) batasi `force=true` hanya untuk peran tertentu secara eksplisit di service; (3) jangan bergantung pada kebetulan isi ACL.

### 9.4.2 BUG-B — Soft delete menulis status 109 tanpa mengubah status induk

| Aspek | Temuan |
|---|---|
| Berkas | `repository/mysql_delete.go` |
| Perilaku | mengubah `cchentri.Request_Status='1'` saja, **tidak** mengubah `Status_Akhir` |
| Tetapi | menyisipkan baris `cchentrimas` dengan `Status_Update="109"` dan `Durasi_Antar_Status=0` |
| Akibat | histori bilang `109`, induk bilang `101` → **data tidak konsisten** |
| Dampak lanjutan | laporan yang membaca histori terbaru dengan filter `<> '109'` akan salah menghitung; tiket yang "dibatalkan" tidak muncul di arsip selesai |
| Pelanggaran aturan | transisi `101 → 109` sah, tetapi seharusnya induk ikut berubah |

**Rekomendasi:** tentukan model yang benar (opsi A: ubah `Status_Akhir` jadi `109` + `Request_Status='1'`; opsi B: pakai kode status tersendiri untuk "dibatalkan" dan jangan menulis `109`), lalu selaraskan repository dan laporan.

### 9.4.3 BUG-C — Tiket ganda dari jalur media sosial (terbukti di data)

| Aspek | Temuan |
|---|---|
| Berkas | `app/services/social_listener.py` — `ingest_post()` |
| Akar masalah | `ingest_post()` **tidak memanggil** `check_active_ticket()`. Guard dedup hanya ada di `telegram_service.py` |
| Bukti DB | `POS991122334ID` → **6 tiket**; `P2408290039578` → **5 tiket**; `EE998877665ID` → 3; `POS112233445ID` → 3; `POS8899001122ID` → 2 |
| Bukti agregat | 11 November 2026: **14 tiket untuk 5 resi unik** |
| Klausa query yang seharusnya mencegah | `WHERE UPPER(Nomor_Kiriman)=%s AND Status_Akhir <> '109'` (ada di klien, tidak dipanggil) |

**Rekomendasi:** panggil `check_active_ticket()` di dalam `ingest_post()` sebelum membuat tiket, dan tambahkan uji regresi yang memastikan satu resi tidak menghasilkan tiket kedua selama tiket pertama belum `109`.

### 9.4.4 Risiko lain

| # | Risiko | Tingkat | Catatan |
|---|---|---|---|
| R-1 | Kebijakan retensi PII belum disahkan | 🔴 Tinggi | Intake menyimpan data pribadi pelanggan |
| R-2 | Kunci JWT legacy masih statis | 🔴 Tinggi | Harus dirotasi sebelum produksi |
| R-3 | `Project-APP-CCH-ke1` belum pernah di-commit | 🔴 Tinggi | Tidak ada titik rollback; `.gitignore` root hanya berisi `.env.ai_intake` |
| R-4 | Dua penulis pada tabel yang sama (PHP + Go + AI) | 🟡 Sedang | Tanpa versioning → risiko stale write |
| R-5 | Tidak ada tabel audit imutabel | 🟡 Sedang | Metadata review CS tersimpan di JSON draf |
| R-6 | Integration test MariaDB dilewati (butuh DSN) | 🟡 Sedang | Perilaku balapan tidak teruji otomatis |
| R-7 | Tidak ada test end-to-end browser | 🟡 Sedang | Bukti alur UI masih manual |
| R-8 | 105 warning lint frontend (86 `no-unused-vars`, 17 `set-state-in-effect`, 2 `exhaustive-deps`) | 🟢 Rendah | Merapikan, bukan memblokir |
| R-9 | 3 berkas Go belum `gofmt` (`core/model.go`, `core/service.go`, `core/controller/controller.go`) | 🟢 Rendah | Kosmetik |
| R-10 | 6 diagram lama di `documents/diagrams/` masih fiktif | 🟢 Rendah | Sudah digantikan BAB 7 |

## 9.5 Ringkasan Status per Modul

| Modul | Aktif | Bukti | Catatan |
|---|---|---|---|
| Tiket: baca (daftar/detail/histori) | ✅ | 20+ endpoint, ACL benar | — |
| Tiket: buat | ✅ | `POST /api/v1/create` berhasil dipakai | — |
| Tiket: ubah | ✅ | `PUT /complaints/{id}` | — |
| Tiket: hapus | 🟡 | Berfungsi | **BUG-A** (tanpa scope kantor & guard role) |
| Tiket: mutasi status (Call Center) | ✅ | Idempoten + transaksi | — |
| Tiket: mutasi status (multi-peran) | 🟡 | Endpoint terpasang | 1 test gagal |
| Follow-up (rencana/realisasi/batal/ubah) | ✅ | 9 endpoint | — |
| Dokumen (unggah/unduh/pratinjau/hapus) | ✅ | Butuh ClamAV | — |
| Pelanggan (CRUD + pencarian) | ✅ | 7 endpoint | PII no-store |
| Master data (11 sub-modul) | ✅ | 58 route, angka referensi cocok | — |
| Laporan (20 endpoint) | ✅ | ACL `Lookup` untuk `cch_kantor` | Ekspor di FE |
| Kiriman Gagal X-Ray | ✅ | 6 endpoint CRUD lengkap | — |
| Statistik kunjungan | ✅ | 5 endpoint | — |
| Pengguna & level | 🟡 | 9+5 route | Tulis izin belum ada |
| Intake tamu | ❌ | Flag = false | Sesuai rencana (menunggu kebijakan PII) |
| AI: asisten virtual & copilot | ✅ | 6 endpoint | — |
| AI: monitoring medsos | 🟡 | Berjalan + terbukti terbit tiket | **BUG-C** (dedup) |
| AI: dispatcher follow-up | ✅ | Terbukti kirim notifikasi | — |
| Legacy PHP | ✅ | nginx :8080, tabel sama | Masih jadi acuan aturan bisnis |

## 9.6 Daftar Perbaikan yang Disarankan (Urutan Prioritas)

| Urutan | Perbaikan | Alasan | Upaya |
|---|---|---|---|
| 1 | Perbaiki 3 test gagal (sesuaikan ke SQL baru, hapus konstanta mati) | Tanpa ini, tidak ada jaring pengaman regresi | Rendah |
| 2 | Tambal **BUG-A** (scope kantor + guard role untuk hapus permanen) | Risiko kehilangan data permanen lintas kantor | Sedang |
| 3 | Tambal **BUG-B** (konsistensi status induk vs histori) | Data laporan jadi salah | Sedang |
| 4 | Tambal **BUG-C** (panggil guard dedup di jalur medsos) | Tiket ganda sudah terbukti | Rendah |
| 5 | `gofmt -w` 3 berkas | Kebersihan baseline | Rendah |
| 6 | Commit pertama `Project-APP-CCH-ke1` dengan `.gitignore` benar | Titik rollback | Rendah |
| 7 | Aktifkan integration test MariaDB (DSN) | Menguji perilaku balapan | Sedang |
| 8 | Rapikan 105 warning lint | Kualitas kode | Sedang |
| 9 | Sahkan kebijakan retensi PII + rotasi kunci JWT | Prasyarat produksi | Sedang |
| 10 | Tambah tabel audit imutabel | Kepatuhan | Sedang |

## 9.7 Catatan Metodologi

Dokumen ini disusun dengan cara berikut, dan semuanya dapat direproduksi:

1. **Membaca kode sumber aktual** — `internal/modules/**`, `controller/*`, `repository/mysql_*.go`, `internal/platform/{httpapi,config,authentication}`, `cmd/api/{main,routes}.go`, `CCH-FE/src/**`, `CCH-AI-ENGINE/app/**`.
2. **Membaca metadata database** — `INFORMATION_SCHEMA.TABLES/COLUMNS` pada schema `cch`, plus tabel referensi (`cch_jenis_penanganan`, `cch_userlevels`, `cchfust`, `cch_userlevelpermissions`, dan master lainnya). **Tidak ada baris data pelanggan yang dibaca.**
3. **Mengeksekusi build/test/lint** pada ketiga aplikasi.
4. **Memeriksa runtime** — endpoint kesehatan, status port, timestamp binary vs sumber.
5. **Verifikasi silang** terhadap `LEMBAR-CATATAN-REVISI-TERBARU.MD`. Klaim yang tidak cocok dengan kenyataan dikoreksi di dokumen ini, antara lain:
   - "390/391 endpoint" → aktual **224 route / 232 handler**
   - "test lolos semua" → aktual **3 test gagal**
   - "production-ready" → aktual **belum ada commit**, masih ada 3 bug serius

**Klaim yang TERBUKTI BENAR** (perlu dicatat sebagai apresiasi): tiket uji `40005CC2026111609541549` memang ada di database dengan `Status_Akhir=101`, `Sumber_Pengaduan=13` (Telegram), rute `40005 → 60000`, resi `POS7766554433ID`, dan `Ditambah_Oleh='AI_SOCIAL_LISTENER'`. Jadi integrasi AI memang benar-benar berjalan, bukan simulasi.

---

**Akhir dokumen.**

| Versi | Tanggal | Perubahan |
|---|---|---|
| 1.0 | 2026-11-16 | Penyusunan awal; seluruh angka diverifikasi lewat eksekusi langsung |






