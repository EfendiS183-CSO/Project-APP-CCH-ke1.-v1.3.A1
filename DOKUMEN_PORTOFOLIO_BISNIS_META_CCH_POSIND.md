# 📘 DOKUMEN RANCANGAN & PANDUAN PORTOFOLIO BISNIS META (META BUSINESS PORTFOLIO)
## Integrasi Omnichannel Social Media & Chat Bot — CCH Pos Indonesia v2.0 Enterprise

> **Instansi:** PT Pos Indonesia (Persero) — Kantor Pusat, Jl. Banda No. 30, Kota Bandung, Jawa Barat  
> **Sistem:** Customer Complaint Handling (CCH) v2.0 Enterprise (Tri-Engine: React + Go Fiber + Python FastAPI AI)  
> **Tujuan Dokumen:** Menindaklanjuti *Additional Task #1* Pembimbing Eksternal PT Pos Indonesia untuk penyiapan **Meta Business Portfolio** (Facebook, Instagram, Threads, & WhatsApp Cloud/Official) yang terintegrasi dengan arsitektur AI CCH.  
> **Tanggal Penyusunan:** 8 Desember 2026

---

## 1. Keselarasan dengan Diagram Arsitektur Resmi Pembimbing PT Pos Indonesia

```text
[Customer] ──▶ [Social Media: X, IG, FB, Threads] ──(1-Arah Scraping / Webhook Read)──┐
                                                                                      ├──▶ [AI Engine] ──▶ [CCH Core] ──┬──▶ [Dashboard Pengawas]
[Customer] ──▶ [Chat Bot: Telegram, WA, Web CS]  ──(2-Arah Interaktif)────────────────┘                                 └──▶ [API Aplikasi Mitra]
[Customer] ──▶ [Kantor Pos] ──▶ [Petugas Kantor Pos] ───────────────────────────────────────────────────▶ [CCH Core]
```

Dalam ekosistem **Meta Business Portfolio**, kanal dibagi jelas sesuai diagram di atas:
1. **Facebook Page, Instagram Business, & Threads (`Sumber_Pengaduan` = `4` Instagram / `6` Facebook):** Berfungsi sebagai kanal *Social Listening / Passive Intake* (1-arah ke AI Engine ➔ klasifikasi sentimen/urgensi ➔ CRUD tiket otomatis ke MariaDB CCH).
2. **WhatsApp Business Account / WABA (`Sumber_Pengaduan` = `14` WhatsApp):** Berfungsi sebagai kanal *Chat Bot 2-Arah* resmi (pendamping Telegram Bot `@cch_posind_ai_bot`), baik melalui **WhatsApp Cloud API (resmi Meta)** pada lingkungan produksi maupun **Baileys Bridge** pada fase prototipe/pengujian internal.

---

## 2. Struktur Aset di Dalam Meta Business Portfolio (PT Pos Indonesia)

Untuk menghindari ketergantungan pada akun pribadi pegawai, seluruh aset digital dikonsolidasikan di bawah satu **Meta Business Portfolio** resmi (`business.facebook.com`):

| No | Jenis Aset Meta | Nama / Contoh Aset Resmi | Fungsi di CCH v2.0 | Kode Sumber CCH |
| :-: | :--- | :--- | :--- | :---: |
| 1 | **Business Portfolio** | `PT Pos Indonesia (Persero) — Official` | Induk tata kelola aset, hak akses admin IT, & verifikasi entitas BUMN | — |
| 2 | **Facebook Page** | `Pos Indonesia (Official)` | Sumber deteksi komentar/keluhan publik Facebook | `6` (Facebook) |
| 3 | **Instagram Professional Account** | `@posindonesia.ig` (terhubung ke FB Page) | Sumber deteksi komentar/mention publik Instagram & Threads | `4` (Instagram) |
| 4 | **WhatsApp Business Account (WABA)** | `Pos Indonesia Official CS` (Nomor Resmi) | Chat Bot AI 2-Arah & Notifikasi Status Realtime | `14` (WhatsApp) |
| 5 | **Meta Developer App** | `CCH-PosIND-Omnichannel-App` (Tipe: *Business*) | Penghubung OAuth, Graph API, & Webhook ke `CCH-AI-ENGINE` | — |
| 6 | **System User (Admin)** | `cch-posind-system-bot` | Penerbit *Permanent Access Token* (tidak kadaluarsa saat pegawai rotasi) | — |

---

## 3. Checklist Dokumen Verifikasi Bisnis Meta (*Business Verification*)

Agar Meta membuka kuota produksi dan menyetujui *App Review*, tim IT & Hukum PT Pos Indonesia perlu menyiapkan berkas berikut di menu **Security Center ➔ Business Verification**:

- [ ] **Legalitas Badan Usaha:** Akta Pendirian/Perubahan PT Pos Indonesia (Persero) atau SK Kemenkumham.
- [ ] **Identitas Pajak & Perizinan:** NPWP Perusahaan & Nomor Induk Berusaha (NIB) ber alamat resmi Jl. Banda No. 30, Bandung.
- [ ] **Bukti Alamat & Telepon Resmi:** Rekening koran / tagihan utilitas atas nama PT Pos Indonesia (Persero).
- [ ] **Verifikasi Domain Resmi:** Menambahkan TXT DNS record pada domain `posindonesia.co.id` melalui **Brand Safety & Suitability ➔ Domains**.
- [ ] **Email Korporat Admin:** Akun Meta Business dikelola oleh minimal 2 Admin resmi menggunakan email domain `@posindonesia.co.id` dengan **2FA (Two-Factor Authentication)** aktif.
- [ ] **URL Kebijakan Privasi (Wajib UU PDP):** Menyediakan halaman publik kebijakan privasi (selaras **UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi**) beserta mekanisme *Data Deletion Callback URL*.

---

## 4. Konfigurasi Teknis Meta App & Permissions untuk CCH v2.0

### A. Daftar *Permissions* yang Diajukan saat *App Review*
| Kanal | Permission Meta Graph API | Kegunaan pada `CCH-AI-ENGINE` | Mode Komunikasi |
| :--- | :--- | :--- | :---: |
| **Facebook** | `pages_show_list`, `pages_read_engagement`, `pages_read_user_content` | Membaca komentar & mention keluhan pada postingan resmi Pos Indonesia | **1-Arah (Scraping/Read)** |
| **Instagram** | `instagram_basic`, `instagram_manage_comments` | Membaca mention & komentar keluhan pelanggan di Instagram resmi | **1-Arah (Scraping/Read)** |
| **WhatsApp** | `whatsapp_business_management`, `whatsapp_business_messaging` | Menerima pesan pelanggan & mengirim notifikasi update status tiket (`102`/`104`/`109`) | **2-Arah (Chat Bot)** |

### B. Endpoint Webhook CCH yang Sudah Siap di `CCH-AI-ENGINE`
Backend `CCH-AI-ENGINE` sudah menyediakan endpoint webhook universal untuk Meta Graph API:
- **Callback URL (Produksi HTTPS):** `https://<domain-cch-posind>/api/v1/social/webhook/meta` (atau `/api/v1/social/webhook/instagram`, `/api/v1/social/webhook/facebook`)
- **Verify Token:** Dikonfigurasi via `META_VERIFY_TOKEN` di `CCH-AI-ENGINE/.env`
- **Keamanan Signature:** Verifikasi `X-Hub-Signature-256` menggunakan `META_APP_SECRET` (HMAC-SHA256).
- **Variabel `.env` yang Sudah Disiapkan di `CCH-AI-ENGINE/app/core/config.py`:**
  ```env
  META_APP_ID=<isi_app_id_meta>
  META_APP_SECRET=<isi_app_secret_meta>
  META_ACCESS_TOKEN=<permanent_system_user_token>
  META_VERIFY_TOKEN=cch_posind_meta_verify_token_2026
  ```

---

## 5. Kontrak Pemetaan Data ke CRUD Tiket CCH (MariaDB 4 Tabel ACID)

Setiap keluhan yang masuk dari **Meta (IG/FB/Threads/WA)** maupun **X/Twitter (Apify 1-Arah)** dipetakan seragam ke skema CRUD resmi CCH MariaDB:

| Field MariaDB (`cchentri`) | Sumber Nilai | Validasi / Aturan |
| :--- | :--- | :--- |
| `ID_Pengaduan` | Generator `[Kantor 5 Digit]CC[YYYYMMDDHHMMSS][Seq]` | Unik, mengikuti standar operasional Pos Indonesia |
| `Sumber_Pengaduan` | `4` (Instagram/Threads), `5` (Twitter/X), `6` (Facebook), `13` (Telegram), `14` (WhatsApp) | Sesuai tabel master `cch_sumber_pengaduan` |
| `Nomor_Kiriman` | Diekstrak otomatis oleh `PosExtractor` + AI (misal `POS...ID`, `P26...`, `EE...ID`) | Dilindungi **Guard Anti-Duplikat** (`Status_Akhir <> '109'`) |
| `Jenis_Pengaduan` & `Jenis_Kiriman` | Klasifikasi otomatis 3-Tier AI (`1..43` & kode layanan `cch_jenis_layanan`) | Valid terhadap tabel master CCH |
| `Kantor_Asal` & `Kantor_Tujuan` | Lookup 3-lapis (Tracking DB ➔ Ekstraksi Kota/Kode Pos ➔ Default `40005` / `10000`) | Masuk antrean **Tiket Terbuka**, **Diterima**, & **Dikirim** |
| `Status_Akhir` | `101` (ENTRI) + sinkron 4 tabel (`cchentricus`, `cchentrimas`, `cchentridet`, `cchentri`) | ACID Transaction (`commit` / `rollback`) |

---

## 6. Tahapan Implementasi & Go-Live Rekomendasi

1. **Fase 1 (Selesai — Siap Demo):** Integrasi **1-Way X/Twitter Scraping via Apify** (`POST /api/v1/social/apify/scrape-twitter`) + **Telegram 2-Arah + Webhook Realtime** + endpoint siap-pakai Meta di `CCH-AI-ENGINE`.
2. **Fase 2 (Pengajuan Internal PosIND):** Tim IT & Hukum PT Pos Indonesia menyelesaikan *Business Verification* Meta di `business.facebook.com`, mengaitkan FB Page + IG Business + WABA, dan membuat *System User Token*.
3. **Fase 3 (Aktivasi Produksi):** Masukkan kredensial Meta (`META_APP_ID`, `META_APP_SECRET`, `META_ACCESS_TOKEN`) ke `.env` produksi, daftarkan Callback URL HTTPS, dan lakukan uji *App Review* bersama Meta.

