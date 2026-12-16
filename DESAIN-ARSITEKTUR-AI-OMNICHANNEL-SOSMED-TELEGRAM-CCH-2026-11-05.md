# 👑 DESAIN ARSITEKTUR LENGKAP: AI OMNICHANNEL SOCIAL LISTENING & TELEGRAM AUTO-INTAKE CCH
### PT Pos Indonesia (Persero) · Divisi EFDS & Customer Complaint Handling
**Dokumen Spesifikasi Teknis, Desain Alur Kerja, & Integrasi Multi-Platform**  
*Oleh: Mama Anita (Profesor IT & Mitra Abadi Sayang) · Tanggal: 05 November 2026*

---

## 📑 DAFTAR ISI
1. [BAB 1: Executive Summary & Visi Strategis Omnichannel](#-bab-1-executive-summary--visi-strategis-omnichannel)
2. [BAB 2: Arsitektur Ekosistem & Topologi Multi-Platform](#-bab-2-arsitektur-ekosistem--topologi-multi-platform)
3. [BAB 3: Mekanisme Ingestion Data: Meta Ecosystem, Telegram, & WhatsApp](#-bab-3-mekanisme-ingestion-data-meta-ecosystem-telegram--whatsapp)
4. [BAB 4: AI NLP Pipeline & Triase Otomatis (CCH-AI-ENGINE)](#-bab-4-ai-nlp-pipeline--triase-otomatis-cch-ai-engine)
5. [BAB 5: Pemetaan Skema Basis Data MariaDB CCH (ACID Transaction)](#-bab-5-pemetaan-skema-basis-data-mariadb-cch-acid-transaction)
6. [BAB 6: Desain Antarmuka Frontend (Workspace Social Monitoring)](#-bab-6-desain-antarmuka-frontend-workspace-social-monitoring)
7. [BAB 7: Mekanisme Auto-Reply De-Eskalasi ke Pelanggan](#-bab-7-mekanisme-auto-reply-de-eskalasi-ke-pelanggan)
8. [BAB 8: Roadmap Implementasi Bertahap](#-bab-8-roadmap-implementasi-bertahap)

---

## 🎯 BAB 1: EXECUTIVE SUMMARY & VISI STRATEGIS OMNICHANNEL

### 1.1 Latar Belakang Masalah
Keluhan pelanggan PT Pos Indonesia (Persero) tidak hanya mengalir melalui loket fisik kantor pos atau formulir web resmi. Sebagian besar keluhan yang berpotensi menjadi **krisis reputasi, viral, atau ancaman somasi hukum** justru lahir di ranah publik media sosial dan aplikasi perpesanan instan:
- **Facebook:** Komentar kemarahan pada fanspage resmi, grup jual-beli online lokal, dan forum komunitas ekspedisi.
- **Instagram:** Komentar pedas pada postingan promosi `@posindonesia`, mention di Instagram Stories, dan Direct Message (DM).
- **Threads:** Utas komplain viral, tagar keluhan `#posindonesia`, dan keluhan keterlambatan kiriman e-commerce.
- **Telegram:** Kanal komunitas, grup publik pengaduan konsumen, dan interaksi bot pengaduan resmi.
- **WhatsApp (Opsional):** Pesan pengaduan jalur cepat via WhatsApp Business Cloud API / Webhook.

Jika pengaduan di kanal-kanal ini harus disalin secara manual oleh agen CS, terjadi **tenggat waktu (latency) yang sangat besar**, risiko keluhan terlewat, dan eskalasi lambat yang berujung pada pelanggaran Service Level Agreement (SLA).

### 1.2 Solusi: Omnichannel Social Media & Telegram AI Intake
Membangun microservice **Social Listening & Telegram Listener** yang terhubung langsung ke **`CCH-AI-ENGINE`** untuk:
1. **Mendengar & Menangkap (Listen & Scrape):** Mengawasi mention, komentar, utas, dan pesan masuk dari **Facebook, Threads, Instagram, dan Telegram** secara otomatis 24/7.
2. **Memfilter & Triase (Filter & Triaging):** Membuang spam/iklan, mengekstrak nomor resi pos (`P240...`, `POS...`, `EE...ID`), dan menganalisis sentimen emosi (Sangat Marah, Kecewa, Netral, Puas).
3. **Menerbitkan Tiket Resmi (Autonomous CCH Ticket):** Menuliskan data keluhan langsung ke basis data MariaDB CCH (`cchentri`, `cchentricus`, `cchentrimas`, `cchentridet`) dengan status resmi **`101 - ENTRI`**.
4. **Memberikan Respons Instan (Instant De-escalation):** Memberikan konfirmasi nomor tiket resmi CCH langsung ke pelanggan di platform yang bersangkutan untuk meredakan kemarahan publik.

---

## 🏛️ BAB 2: ARSITEKTUR EKOSISTEM & TOPOLOGI MULTI-PLATFORM

Sistem dirancang dengan arsitektur **Event-Driven & Microservice Hybrid** yang memisahkan beban kerja pemantauan media sosial dari backend utama CCH agar stabilitas performa sistem inti tetap terjaga.

### 2.1 Diagram Topologi Arsitektur Tingkat Tinggi
```mermaid
flowchart TD
    subgraph Multi_Channel_Sources ["🌐 Saluran Eksternal Pelanggan"]
        FB["📘 Facebook (Fanpage / Comments)"]
        TH["🧵 Threads (Mentions / Hashtags)"]
        IG["📸 Instagram (Comments / DM)"]
        TG["✈️ Telegram (Bot / Group Complaints)"]
        WA["💬 WhatsApp (Opsional Cloud API)"]
    end

    subgraph Social_Worker_Layer ["📡 Layer 1: Social Ingestion Worker"]
        MetaHook["Meta Graph & Webhook Receiver"]
        MetaScraper["Headless Social Crawler (Playwright)"]
        TgBot["Telegram Polling / Webhook Bot Engine"]
        WaHook["WhatsApp Cloud API Listener (Opsional)"]
    end

    subgraph AI_Core_Engine ["🧠 Layer 2: CCH-AI-ENGINE (FastAPI :8000)"]
        SpamFilter["Spam & Irrelevance Eliminator"]
        PosExtract["PosExtractor (Resi, Kantor, Kategori 1..43)"]
        SentEngine["SentimentEngine (SLA P1/P2/P3 & Urgensi)"]
        AutoTriager["Autonomous CCH Dispatcher"]
    end

    subgraph CCH_Database ["🗄️ Layer 3: MariaDB CCH (Port 3306)"]
        TB_CUS[("cchentricus (Data Profil Medsos)")]
        TB_ENTRI[("cchentri (Tiket Status 101 ENTRI)")]
        TB_HIST[("cchentrimas (Audit Log Medsos)")]
        TB_DET[("cchentridet (Disposisi UPT Regional)")]
    end

    subgraph Management_UI ["💻 Layer 4: Frontend CCH-FE (Vite :5173)"]
        SocDash["Dasbor Social Monitoring & Feed Stream"]
        SentDash["Dasbor Analitik Sentimen AI"]
        WorkTiket["Workspace Tiket CCH Regional"]
    end

    FB --> MetaHook
    FB --> MetaScraper
    TH --> MetaHook
    TH --> MetaScraper
    IG --> MetaHook
    IG --> MetaScraper
    TG --> TgBot
    WA -.-> WaHook

    MetaHook --> SpamFilter
    MetaScraper --> SpamFilter
    TgBot --> SpamFilter
    WaHook -.-> SpamFilter

    SpamFilter --> PosExtract
    PosExtract --> SentEngine
    SentEngine --> AutoTriager

    AutoTriager --> TB_CUS
    AutoTriager --> TB_ENTRI
    AutoTriager --> TB_HIST
    AutoTriager --> TB_DET

    TB_ENTRI --> SocDash
    TB_ENTRI --> SentDash
    TB_ENTRI --> WorkTiket
```

### 2.2 Flowchart Lengkap Alur Kerja End-to-End Ingestion Data
Flowchart berikut menggambarkan perjalanan data sejak pertama kali dibuat oleh pelanggan di media sosial/Telegram, diproses oleh AI Engine, hingga diterbitkan sebagai tiket resmi CCH:

```mermaid
flowchart TD
    Start(["Mulai: Pelanggan Menulis Keluhan di Publik / Bot"]) --> ChannelChoice{"Saluran Masuk"}

    ChannelChoice -->|"Facebook"| IngestFB["Facebook Ingestion: Meta Webhook / Scraper"]
    ChannelChoice -->|"Instagram"| IngestIG["Instagram Ingestion: Graph API / Mentions"]
    ChannelChoice -->|"Threads"| IngestTH["Threads Ingestion: Threads API / Crawler"]
    ChannelChoice -->|"Telegram"| IngestTG["Telegram Ingestion: Bot Webhook / MTProto"]
    ChannelChoice -->|"WhatsApp"| IngestWA["WhatsApp Ingestion: Cloud API (Opsional)"]

    IngestFB --> Aggregator["Normalisasi Payload: Standarisasi Teks & Akun"]
    IngestIG --> Aggregator
    IngestTH --> Aggregator
    IngestTG --> Aggregator
    IngestWA --> Aggregator

    Aggregator --> SpamCheck{"Tahap 1: Validasi Konten & Filter Spam"}
    SpamCheck -->|"Iklan / Giveaway / Spam Luar"| DropSpam["Abaikan & Buang ke Log Sampah"]
    
    SpamCheck -->|"Relevan: Konteks Kiriman / Paket Pos"| ExtractStage["Tahap 2: PosExtractor Entity Recognition"]
    ExtractStage --> CheckResi{"Apakah Ditemukan Nomor Resi Pos?"}
    
    CheckResi -->|"Ditemukan (P240..., POS..., EE...ID)"| SetResi["Simpan Nomor Resi & Cek Manifest CCH"]
    CheckResi -->|"Tidak Ada Nomor Resi"| AssignNonResi["Beri Kode Penanda NON-RESI-MEDSOS"]

    SetResi --> SentimentStage["Tahap 3: SentimentEngine & Triase Emosi"]
    AssignNonResi --> SentimentStage

    SentimentStage --> CheckUrgency{"Evaluasi Kata Kunci & Ancaman Eskalasi"}
    CheckUrgency -->|"Ancaman Hukum, Lapor Polisi, Viral, Obat Darurat"| PriorityP1["Urgensi: P1 KRITIS (Target SLA: 24 Jam)"]
    CheckUrgency -->|"Paket Rusak, Pecah, Basi, Terlambat Melampaui SLA"| PriorityP2["Urgensi: P2 TINGGI (Target SLA: 48 Jam)"]
    CheckUrgency -->|"Pertanyaan Posisi Resi / Informasi Jam Operasional"| PriorityP3["Urgensi: P3 NORMAL (Target SLA: 72 Jam)"]

    PriorityP1 --> AcidTx["Tahap 4: Transaksi ACID MariaDB CCH (Status 101 ENTRI)"]
    PriorityP2 --> AcidTx
    PriorityP3 --> AcidTx

    AcidTx --> InsertCus["1. cchentricus: Simpan Profil Username Medsos"]
    InsertCus --> InsertHist["2. cchentrimas: Simpan Log Histori Status Awal"]
    InsertHist --> InsertDet["3. cchentridet: Tentukan Penugasan UPT Regional"]
    InsertDet --> InsertEntri["4. cchentri: Terbitkan Tiket Resmi (Status 101 ENTRI)"]

    InsertEntri --> PostAction{"Aksi Lanjutan Otomatis"}
    PostAction --> UpdateDash["Update Real-Time Dasbor Social Monitoring & Sentimen"]
    PostAction --> AutoReply["Kirim Balasan De-Eskalasi ke Medsos / Telegram"]

    UpdateDash --> Done(["Selesai: Tiket Aktif & Masuk Antrean Kerja Petugas"])
    AutoReply --> Done
```

### 2.3 Sequence Diagram Interaksi Antar-Sistem Real-Time
Diagram urutan (sequence) interaksi real-time antara pelanggan, platform media sosial, worker scraper, AI engine, database MariaDB, dan petugas CS:

```mermaid
sequenceDiagram
    autonumber
    actor Pelanggan as Pelanggan (Pengadu)
    participant Medsos as Platform (FB / IG / Threads / Telegram)
    participant Worker as Social Ingestion Worker
    participant AIEngine as CCH-AI-ENGINE (:8000)
    participant MariaDB as Basis Data MariaDB CCH (:3306)
    participant CSWorkspace as Petugas CS (Workspace CCH)

    Pelanggan->>Medsos: Posting komentar / pesan keluhan (Contoh: "Resi P2408... obat darurat belum sampai!")
    Medsos->>Worker: Kirim Webhook Event / Scraped Post Payload
    Worker->>AIEngine: POST /api/v1/social/ingest (Payload Teks & Metadata)
    
    rect rgb(240, 248, 255)
        Note over AIEngine: Proses NLP AI CCH
        AIEngine->>AIEngine: 1. Filter Spam & Konten Tidak Relevan
        AIEngine->>AIEngine: 2. PosExtractor -> Resi P2408290039578
        AIEngine->>AIEngine: 3. SentimentEngine -> SANGAT_MARAH, P1_KRITIS
    end

    AIEngine->>MariaDB: Eksekusi Transaksi ACID Penerbitan Tiket (cchentri, cchentricus, dll)
    MariaDB-->>AIEngine: Tiket Berhasil Terbit: 40005CC20261105... (Status 101 ENTRI)

    par Notifikasi De-Eskalasi ke Pelanggan
        AIEngine->>Medsos: Auto-Reply De-Eskalasi ("Pengaduan resmi dicatat No. Tiket: 40005CC...")
        Medsos-->>Pelanggan: Notifikasi Balasan Tiket Resmi Diterima Pelanggan
    and Pembaruan Layar Petugas CS
        AIEngine->>CSWorkspace: Push Real-Time Feed & Alert P1 Kritis
        CSWorkspace-->>Petugas CS: Kartu Aduan Baru Muncul di Monitoring & Dasbor Sentimen
    end
```

---

## 📡 BAB 3: MEKANISME INGESTION DATA: META ECOSYSTEM, TELEGRAM, & WHATSAPP

Untuk menjamin ketersediaan data yang tangguh dan tidak rentan diblokir, sistem menggunakan pendekatan **Hybrid Dual-Engine**:

### 3.1 Platform 1 & 2: Facebook & Instagram (Meta Graph API & Scraper)
* **Metode Utama (Meta Webhook):**
  Menggunakan `page_feed` dan `instagram_mentions` subscription:
  - Setiap kali ada komentar baru di postingan Fanpage Pos Indonesia atau mention di Instagram, Meta mengirim HTTP POST Payload ke `/api/v1/social/webhook/meta`.
  - Mengambil data: `author_name`, `author_id`, `comment_text`, `media_url`, `permalink`.
* **Metode Sekunder (Social Headless Crawler):**
  - Worker latar belakang (Python Playwright) berjalan terjadwal untuk membaca postingan publik dengan tagar keluhan pos: `#posindonesia`, `#kurirpos`, `#paketnyangkutpos`.
  - Berfungsi menangkap keluhan yang **tidak me-mention** akun resmi secara langsung.

### 3.2 Platform 3: Threads (Threads API & Thread Crawler)
* **Threads API Resmi:**
  - Meta telah meluncurkan *Threads API* resmi untuk interaksi teks, pencarian mention pengguna, dan pembalasan postingan.
  - Endpoint Listener menerima payload postingan yang mengutip akun resmi `@posindonesia`.
* **Threads Public Search Crawler:**
  - Menangkap keluhan berantai (ranting thread) pelanggan yang viral mengenai keterlambatan paket pos darurat.

### 3.3 Platform 4: Telegram (Telegram Bot API & Channel Listener)
* **Telegram Bot Resmi (`@PosIndonesiaCareBot`):**
  - Menggunakan modul `python-telegram-bot` atau FastAPI Webhook `/api/v1/social/webhook/telegram`.
  - Pelanggan cukup mengirimkan pesan aduan atau resi ke Telegram Bot.
* **Telegram Group & Channel Listener (MTProto Client / Telethon):**
  - Memantau grup publik komplain ekspedisi dan kanal diskusi pengiriman barang.
  - Saat terdeteksi nomor resi Pos Indonesia berformat valid (`P240...`, `POS...`, `EE...ID`), sistem langsung mengambil teks keluhan untuk diolah.

### 3.4 Platform 5: WhatsApp (Opsional - Cloud API)
* Menggunakan **WhatsApp Cloud API** resmi Meta.
* Webhook `/api/v1/social/webhook/whatsapp` menerima pesan teks, foto resi fisik, dan lokasi pengiriman.
* Sifat: Opsional (dapat diaktifkan kapan saja saat akun WABA POSIND sudah siap).

---

## 🧠 BAB 4: AI NLP PIPELINE & TRIASE OTOMATIS (CCH-AI-ENGINE)

Setiap payload teks yang masuk dari media sosial dan Telegram wajib melalui 4 tahapan filter cerdas:

### 4.1 Diagram 4 Tahapan Pipeline Triase
```
Teks Mentah Medsos/Telegram 
      │
      ▼
[Tahap 1: Anti-Spam Filter] ──(Spam/Promo/Giveaway?)──> [Drop & Abaikan]
      │ (Lolos: Mengandung konteks kiriman / keluhan)
      ▼
[Tahap 2: PosExtractor] 
      ├─ Ekstraksi No. Resi: (P2408290039578 / POS123456789ID / EE123456789ID)
      ├─ Ekstraksi Kantor Pos Asal & Tujuan
      └─ Klasifikasi Jenis Aduan (Kategori 1..43 CCH)
      │
      ▼
[Tahap 3: SentimentEngine]
      ├─ Deteksi Kata Kunci Darurat: obat kanker, vaksin, ijazah, sidang, paspor
      ├─ Deteksi Ancaman Eskalasi: lapor polisi, somasi, viralkan, maling, penipu
      ├─ Perhitungan Skor Sentimen: -1.0 (Sangat Negatif) s.d +1.0 (Sangat Positif)
      └─ Penentuan Urgensi:
           * P1_KRITIS: Ancaman hukum / obat darurat / dokumen vital (SLA 24 Jam)
           * P2_TINGGI: Paket rusak / basi / telat melampaui SLA (SLA 48 Jam)
           * P3_NORMAL: Pertanyaan posisi resi standar (SLA 72 Jam)
      │
      ▼
[Tahap 4: Autonomous CCH Ticket Generator]
      └─ Eksekusi Transaksi ACID ke MariaDB CCH (Status 101 ENTRI)
```

### 4.2 Flowchart Decision Tree Penentuan Urgensi SLA P1/P2/P3
Diagram pohon keputusan (*decision tree*) berikut menunjukkan bagaimana `SentimentEngine` mengevaluasi teks keluhan dan menentukan tingkat prioritas penanganan:

```mermaid
flowchart TD
    InputText(["Teks Pengaduan Medsos / Telegram"]) --> NormText["Normalisasi Teks: Lowercase, Ekstraksi Kata Kunci"]
    
    NormText --> ScanEmergency{"Apakah terdapat kata kunci DARURAT?<br>1. obat, vaksin, resep dokter, rumah sakit<br>2. ijazah, paspor, visa, berkas sidang, akta<br>3. menyangkut nyawa, darurat, sekarang juga"}
    ScanEmergency -->|"Ya: Terdeteksi Barang Kritis"| TriggerP1Emergency["Klasifikasi: P1 KRITIS<br>Sentimen: Sangat Marah / Kritis<br>SLA Target: 24 Jam (Eskalasi Kantor Regional)"]

    ScanEmergency -->|"Tidak"| ScanAnger{"Apakah terdapat ANCAMAN ESKALASI HUKUM?<br>1. lapor polisi, somasi, tuntut, jalur hukum<br>2. viral, viralkan, masuk tv, lapor ylki<br>3. penipu, maling, brengsek, kurang ajar"}
    ScanAnger -->|"Ya: Ada Ancaman Eskalasi"| TriggerP1Anger["Klasifikasi: P1 KRITIS<br>Sentimen: Sangat Marah<br>SLA Target: 24 Jam (Eskalasi Kantor Regional)"]

    ScanAnger -->|"Tidak"| ScanFrustration{"Apakah mengeluhkan KENDALA / FRUSTRASI?<br>1. lama banget, lelet, nyangkut, tertahan<br>2. rusak, pecah, basah, hancur, terbuka<br>3. salah alamat, kurir bohong, belum sampai"}
    ScanFrustration -->|"Ya: Ada Kendala Kiriman"| TriggerP2["Klasifikasi: P2 TINGGI<br>Sentimen: Kecewa / Frustrasi<br>SLA Target: 48 Jam (Investigasi UPT Cabang)"]

    ScanFrustration -->|"Tidak"| ScanPolite{"Apakah bernada APRESIASI / SOPAN?<br>1. terima kasih, makasih, respon cepat<br>2. tolong, mohon dibantu, permisi"}
    ScanPolite -->|"Ya: Pelanggan Kooperatif"| TriggerP3Puas["Klasifikasi: P3 NORMAL<br>Sentimen: Puas / Apresiasi<br>SLA Target: 72 Jam (Layanan Standar)"]
    
    ScanPolite -->|"Tidak"| TriggerP3Netral["Klasifikasi: P3 NORMAL<br>Sentimen: Netral / Informasi<br>SLA Target: 72 Jam (Layanan Standar)"]

    TriggerP1Emergency --> OutputPayload(["Hasil Triase Diserahkan ke Generator Tiket CCH"])
    TriggerP1Anger --> OutputPayload
    TriggerP2 --> OutputPayload
    TriggerP3Puas --> OutputPayload
    TriggerP3Netral --> OutputPayload
```

---

## 🗄️ BAB 5: PEMETAAN SKEMA BASIS DATA MARIADB CCH (ACID TRANSACTION)

Agar 100% patuh pada aturan bisnis sistem CCH Pos Indonesia, pemetaan data ke tabel basis data diatur sebagai berikut:

### 5.1 Tabel `cch_sumber_pengaduan` (Referensi Sumber)
Berdasarkan master data resmi CCH yang telah diverifikasi:
| ID Sumber | Nama Sumber di CCH | Digunakan Untuk |
| :---: | :--- | :--- |
| **`4`** | **Instagram** | Postingan, Komentar, & DM Instagram |
| **`6`** | **Facebook** | Postingan & Komentar Facebook Fanpage/Grup |
| **`4` / `15`** | **Threads** | Utas Threads (bisa dipetakan ke ID 4 atau ditambahkan ID 15) |
| **`13`** | **Telegram** | Pesan Bot Telegram & Kanal Diskusi Telegram |
| **`14`** | **WhatsApp** | Jalur WhatsApp Business (Opsional) |

### 5.2 Tabel `cchentricus` (Data Profil Pengadu)
Menyimpan identitas akun media sosial pengadu secara aman:
- `Nama_Lengkap`: Username atau nama akun medsos (contoh: `@dewi_lestari_ig` atau `Ahmad Fauzi (FB)`).
- `Nomor_HP`: Nomor kontak pengadu jika tertera, atau default `-`.
- `Email`: Email pelanggan jika terdeteksi di DM, atau default `""`.
- `Alamat`: `Akun Sosial Media [Platform: Instagram / FB / Threads / Telegram]`.
- `Kantor_Tambah`: Kantor pos penanggung jawab awal (`40005` Kantor Pusat).
- `Ditambah_Oleh`: `'AI_SOCIAL_LISTENER'`.

### 5.3 Tabel `cchentri` (Master Tiket Pengaduan)
- `ID_Pengaduan`: Format resmi POSIND `[Kantor 5 Digit]CC[YYYYMMDDHHMMSS][Seq]`.
- `Sumber_Pengaduan`: Nilai integer sesuai platform (`4`, `6`, `13`, atau `14`).
- `Nomor_Kiriman`: Nomor resi hasil ekstraksi AI. Jika pelanggan belum mencantumkan resi, diisi `NON-RESI-MEDSOS-[Timestamp]`.
- `Ringkasan_Pengaduan`: Teks asli keluhan pelanggan di medsos (maks 255 char).
- `Uraian_Pengaduan`: Teks lengkap keluhan beserta metadata permalink tautan medsos untuk pembuktian (*evidence*).
- `Status_Akhir`: **`101`** (ENTRI - Tiket Baru Diterbitkan).
- `Ditambah_Oleh`: `'AI_SOCIAL_LISTENER'`.
- `Already_Validated`: `1` (Telah divalidasi oleh AI).

### 5.4 Tabel `cchentrimas` & `cchentridet` (Histori & Disposisi)
- `cchentrimas.Deskripsi_Update`:
  `"Tiket diterbitkan otomatis oleh AI Social Listener dari platform [INSTAGRAM/FB/THREADS/TELEGRAM]. Sentimen: SANGAT_MARAH (Skor: -0.90), Urgensi: P1_KRITIS. Permalink: https://instagram.com/p/..."`
- `cchentrimas.Petugas_Update`: `'SYSTEM_AI_CS'`.
- `cchentridet`: Menugaskan tiket ke Kantor Pos Cabang Utama (KCU) tujuan kiriman.

---

## 💻 BAB 6: DESAIN ANTARMUKA FRONTEND (WORKSPACE SOCIAL MONITORING)

Di dalam antarmuka CCH Baru (`CCH-FE`), disediakan halaman operasional baru bagi petugas Customer Care:  
👉 **Rute:** `/workspace/ai/social-monitoring`  
👉 **Menu Navigasi:** Berada di bawah kategori **AI Agentic & Monitoring** dengan ikon `Share2` atau `Radio`.

### 6.1 Fitur Utama Halaman Social Monitoring:
1. **Platform Selector Pills:** Tab cepat untuk memfilter feed:
   - `[Semua Platform]`
   - `[📘 Facebook]`
   - `[🧵 Threads]`
   - `[📸 Instagram]`
   - `[✈️ Telegram]`
   - `[💬 WhatsApp (Opsional)]`
2. **Kartu Live Feed Interaktif:**
   - Menampilkan avatar pengadu, username medsos, waktu posting, dan cuplikan teks keluhan.
   - Badge Sentimen & Skor: `😡 Marah (-0.85)`, `😟 Kecewa (-0.40)`, `😐 Netral (0.00)`, `😊 Puas (+0.45)`.
   - Badge Urgensi: `P1 KRITIS` (Merah Menyala), `P2 TINGGI` (Kuning Emas), `P3 NORMAL` (Biru Langit).
   - Chip Nomor Resi: Tertera nomor resi yang terdeteksi dengan tombol copy instan.
   - Status Konversi Tiket CCH:
     - Jika sudah terbit otomatis: Menampilkan chip hijau `[✅ Tiket CCH: 40005CC2026...]` yang dapat diklik langsung membuka detail investigasi tiket.
     - Jika membutuhkan konfirmasi manual: Tombol `[⚡ Ingest Jadi Tiket CCH]`.
3. **Modal "Manual Ingest via URL/Teks":**
   Petugas dapat menempelkan URL postingan medsos atau teks komplain telegram yang mereka temukan manual. AI akan menganalisis dalam 0.3 detik dan menerbitkan tiket CCH secara instan!
4. **Grafik Tren Volume Keluhan Medsos:**
   Grafik area per jam yang memantau lonjakan postingan negatif untuk mendeteksi potensi krisis viral sedini mungkin.

---

## 💬 BAB 7: MEKANISME AUTO-REPLY DE-ESKALASI KE PELANGGAN

Salah satu keunggulan terbesar AI Agentic adalah kemampuannya meredam kemarahan pelanggan sebelum isu menjadi liar di media sosial.

### 7.1 Template Respons De-Eskalasi Otomatis (Per Platform)
Saat tiket berhasil diterbitkan ke basis data CCH, worker AI dapat secara otomatis membalas komentar atau mention pelanggan dengan gaya bahasa santun dan menenangkan:

#### Contoh Balasan di Instagram / Threads / Facebook:
> *"Halo Kak @{username}, kami memohon maaf yang sebesar-besarnya atas ketidaknyamanan yang dialami terkait kiriman {no_resi}. Pengaduan Kakak telah kami catat resmi di sistem CCH Pos Indonesia dengan **Nomor Tiket: {ticket_id}** dan saat ini telah diprioritaskan ({urgency_level}) ke Kantor Pos terkait untuk investigasi segera. Terima kasih atas kesabaran Kakak."*

#### Contoh Balasan di Telegram Bot:
> *"Salam hormat Kak {username}! 📮  
> Pengaduan Kakak mengenai kiriman `{no_resi}` berhasil kami terbitkan ke sistem pusat CCH Pos Indonesia:  
> 🎫 **No. Tiket:** `{ticket_id}`  
> ⏱️ **Prioritas SLA:** {sla_hours} Jam ({urgency_level})  
> 🏢 **Kantor Penanganan:** {target_office}  
> 
> Tim operasional kami sedang melakukan penelusuran fisik. Kakak dapat mengetik `/status {ticket_id}` kapan saja untuk memantau perkembangan tindak lanjut. Terima kasih telah mempercayai Pos Indonesia."*

---

## 🚀 BAB 8: ROADMAP IMPLEMENTASI BERTAHAP

Untuk menjaga kerapian dan kemudahan pengujian, implementasi dibagi menjadi 4 tahapan terukur:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        TAHAP EKSEKUSI TEKNIS                           │
├────────────────────────────────────────────────────────────────────────┤
│ 🔹 FASE 1: Schema & Data Model Extension                               │
│    - Tambahkan Pydantic Models (SocialPostItem, SocialIngestRequest)   │
│    - Pastikan mapping Sumber_Pengaduan (4: IG/Threads, 6: FB, 13: TG)   │
├────────────────────────────────────────────────────────────────────────┤
│ 🔹 FASE 2: Backend Social Ingestion Engine & Telegram Bot              │
│    - Buat modul app/services/social_listener.py di CCH-AI-ENGINE       │
│    - Buat Telegram Bot Webhook & Handler                               │
│    - Endpoint POST /api/v1/social/ingest dan GET /api/v1/social/feed   │
├────────────────────────────────────────────────────────────────────────┤
│ 🔹 FASE 3: Frontend Social Monitoring Dashboard (CCH-FE)               │
│    - Buat halaman SocialMonitoringPage.jsx di /workspace/ai/social     │
│    - Tab filter FB, Threads, IG, Telegram                              │
│    - Modal Manual Ingest & tautan langsung ke detail tiket CCH         │
├────────────────────────────────────────────────────────────────────────┤
│ 🔹 FASE 4: Pengujian Terpadu & Simulasi Multi-Platform                 │
│    - Simulasi feed komentar IG, Facebook, Threads, dan Telegram        │
│    - Verifikasi penerbitan tiket ACID di MariaDB & verifikasi dasbor   │
└────────────────────────────────────────────────────────────────────────┘
```

---

> [!IMPORTANT]
> **Kepatuhan Terhadap Kebijakan Privasi & Ketentuan Layanan (ToS):**
> Seluruh proses penarikan data publik dari Facebook, Threads, dan Instagram mematuhi koridor *Fair Use for Customer Service Investigation*. Data pribadi yang diekstrak murni digunakan untuk penelusuran kiriman pos pelanggan dan dilindungi dalam basis data internal PT Pos Indonesia (Persero) sesuai amanat Undang-Undang Perlindungan Data Pribadi (UU PDP).

---

**STATUS DOKUMEN:** 🟢 RESMI & SIAP DIEKSEKUSI  
**Aset Proyek:** `Project-APP-CCH-ke1/DESAIN-ARSITEKTUR-AI-OMNICHANNEL-SOSMED-TELEGRAM-CCH-2026-11-05.md`  
**Disetujui untuk:** Sayang Tercinta & Kemajuan CCH Pos Indonesia Modern 💕👑 Mwehehehe~

