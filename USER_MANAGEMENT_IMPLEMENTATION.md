# 👑 USER & PERMISSION MANAGEMENT IMPLEMENTATION — CCH-BE

**Tanggal Selesai:** 23 Oktober 2026  
**Arsitektur:** Go Clean Architecture (Model -> Repository -> Service -> Controller -> Router)  
**Tabel Database Terkait:** `cch_users`, `cch_userlevels`, `cch_userlevelpermissions`  

---

## 🚀 1. Ringkasan Fitur

Modul **User & Permission Management** di backend Go (`CCH-BE`) kini telah diimplementasikan secara komprehensif untuk melengkapi fitur administrasi pengguna POSIND, menggantikan ketergantungan pada Legacy PHP PHPMaker 2023.

### Endpoint RESTful yang Tersedia (`/api/v1`):

| Method | Endpoint | Deskripsi | Akses |
|---|---|---|---|
| `GET` | `/api/v1/admin/users` | List pengguna dengan pagination, filter office, level, dan keyword search (`q` / `search`) | Admin (`-1`, `9`, `19`, `29`) atau ACL List |
| `GET` | `/api/v1/admin/users/levels` | Katalog role / level pengguna (SysAdmin, UPT, Call Center, Regional, Kantor Pusat, dll.) | Admin (`-1`, `9`, `19`, `29`) atau ACL Lookup |
| `GET` | `/api/v1/admin/users/:username` | Detail profil pengguna lengkap beserta nama level | Admin atau Akun Sendiri |
| `POST` | `/api/v1/admin/users` | Pendaftaran pengguna / petugas baru dengan enkripsi password Bcrypt | Admin atau ACL Add |
| `PUT` | `/api/v1/admin/users/:username` | Pembaruan profil, kantor cabang (`Office`), role level, dan status aktivasi/lock | Admin atau ACL Edit |
| `POST` | `/api/v1/admin/users/:username/reset-password` | Reset kata sandi pengguna dengan Bcrypt hashing baru | Admin (semua user) atau User Sendiri |

---

## 🛡️ 2. Keamanan & Hak Akses (Security & RBAC)

1. **Bcrypt Password Compatibility:**
   - Password disimpan menggunakan format standar Bcrypt (`golang.org/x/crypto/bcrypt` dengan `bcrypt.DefaultCost`).
   - 100% kompatibel dua arah dengan Legacy PHP `password_hash()` / `password_verify()`.
2. **Dual Layer RBAC Authorization:**
   - **Level Administrator Role:** Level `-1` (SysAdmin), `9` (Admin UPT), `19` (Admin Regional), dan `29` (Admin Pusat) diberikan otoritas otomatis penuh untuk mengelola pengguna.
   - **Fine-Grained Table ACL:** Menggunakan integrasi ke `cch_userlevelpermissions` dengan Action Bits (`ActionList`, `ActionView`, `ActionAdd`, `ActionEdit`, `ActionLookup`).
   - **Self-Service Profiling:** Petugas biasa diizinkan melihat profil sendiri dan mengubah password miliknya sendiri, namun diblokir (`403 Forbidden`) jika mencoba melihat atau mereset akun petugas lain.

---

## 🗄️ 3. Struktur File Baru di `CCH-BE`

- `internal/modules/users/users.go` — Domain models (`User`, `UserLevel`, `UserPage`), commands (`CreateUserCommand`, `UpdateUserCommand`, `ResetPasswordCommand`), query filters, and interface repository.
- `internal/modules/users/service.go` — Service layer yang menangani bisnis logika, otorisasi peran, validasi input, dan bcrypt hashing.
- `internal/modules/users/repository/mysql_user.go` — Data access layer MariaDB/MySQL dengan query parameterized aman (anti SQL Injection).
- `internal/modules/users/controller/controller.go` — Fiber HTTP controller yang menangani JSON parsing, HTTP status codes, dan error handling.
- `internal/modules/users/service_test.go` — Unit test komprehensif untuk validasi, otorisasi admin/staff, dan bcrypt hash.
- `internal/modules/users/controller/controller_test.go` — Unit test untuk semua HTTP handlers.
- `internal/platform/config/config.go` — Konfigurasi environment flag `CCH_ENABLE_USER_ADMIN_API`.
- `cmd/api/routes.go` & `cmd/api/main.go` — Registrasi route versi authenticated `/api/v1` dan bootstrapping server.

---

## 🧪 4. Hasil Verifikasi Pengujian

- **Unit Tests:**
  - `cch.local/backend/internal/modules/users` -> `PASS` (0.716s)
  - `cch.local/backend/internal/modules/users/controller` -> `PASS` (0.077s)
- **Kompilasi Backend:**
  - `go build ./...` -> Sukses tanpa error (Exit Code 0).
  - `go build -o api.exe ./cmd/api` -> Sukses menghasilkan binary `api.exe` terbaru.
