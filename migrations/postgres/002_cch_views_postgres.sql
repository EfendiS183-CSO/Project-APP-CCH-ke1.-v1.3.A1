-- =============================================================================
-- PT Pos Indonesia (Persero) — CCH v2.0 Enterprise (API v2 PostgreSQL Views)
-- Auto-generated from MariaDB `cch` (18 views) on 2026-12-11 16:52:38
-- =============================================================================

BEGIN;

-- View: cchfual
CREATE OR REPLACE VIEW cchfual AS
select cchfu.ID_Pengaduan AS ID_Pengaduan,cchfu.Kantor AS Kantor,cchfu.Status AS Status,cchfu.Tanggal_Rencana AS Tanggal_Rencana,cchfu.Petugas_Rencana AS Petugas_Rencana,cchfu.Catatan_Rencana AS Catatan_Rencana,cchfu.Tanggal_Realisasi AS Tanggal_Realisasi,cchfu.Petugas_Realisasi AS Petugas_Realisasi,cchfu.Keterangan AS Keterangan from cchfu;

-- View: cchfuhi
CREATE OR REPLACE VIEW cchfuhi AS
select cchfu.ID_Pengaduan AS ID_Pengaduan,cchfu.Kantor AS Kantor,cchfu.Status AS Status,cchfu.Tanggal_Rencana AS Tanggal_Rencana,cchfu.Petugas_Rencana AS Petugas_Rencana,cchfu.Catatan_Rencana AS Catatan_Rencana,cchfu.Tanggal_Realisasi AS Tanggal_Realisasi,cchfu.Petugas_Realisasi AS Petugas_Realisasi,cchfu.Keterangan AS Keterangan from cchfu where (cchfu.Tanggal_Rencana)::date = CURRENT_DATE and cchfu.Tanggal_Realisasi is null;

-- View: cchselesai
CREATE OR REPLACE VIEW cchselesai AS
select cchentri.ID_Pengaduan AS ID_Pengaduan,cchentri.ID_Histori AS ID_Histori,cchentri.ID_Pelanggan AS ID_Pelanggan,cchentri.Nama_Pelanggan AS Nama_Pelanggan,cchentri.Email_Pelanggan AS Email_Pelanggan,cchentri.Nomor_HP_Pelanggan AS Nomor_HP_Pelanggan,cchentri.Alamat_Pelanggan AS Alamat_Pelanggan,cchentri.Kantor_Asal AS Kantor_Asal,cchentri.Kantor_Tujuan AS Kantor_Tujuan,cchentri.Kantor_Tembusan AS Kantor_Tembusan,cchentri.Semua_Tujuan AS Semua_Tujuan,cchentri.Jenis_Pengaduan AS Jenis_Pengaduan,cchentri.Jenis_Kiriman AS Jenis_Kiriman,cchentri.Nomor_Kiriman AS Nomor_Kiriman,cchentri.Tanggal_Pengaduan AS Tanggal_Pengaduan,cchentri.Kantor_Asal_Kiriman AS Kantor_Asal_Kiriman,cchentri.Kantor_Tujuan_Kiriman AS Kantor_Tujuan_Kiriman,cchentri.Ringkasan_Pengaduan AS Ringkasan_Pengaduan,cchentri.Uraian_Pengaduan AS Uraian_Pengaduan,cchentri.Status_Akhir AS Status_Akhir,cchentri.Tanggal_Status AS Tanggal_Status,cchentri.Kantor_Status AS Kantor_Status,cchentri.Request_Status AS Request_Status,cchentri.Tanggal_Tambah AS Tanggal_Tambah,cchentri.Ditambah_Oleh AS Ditambah_Oleh,cchentri.Tanggal_Ubah AS Tanggal_Ubah,cchentri.Diubah_Oleh AS Diubah_Oleh from cchentri where cchentri.Status_Akhir = '109';

-- View: cchselesaidok
CREATE OR REPLACE VIEW cchselesaidok AS
select cchentridok.ID_Pengaduan AS ID_Pengaduan,cchentridok.ID_Histori AS ID_Histori,cchentridok.Jenis_Dokumen AS Jenis_Dokumen,cchentridok.Nama_File AS Nama_File,cchentridok.Tanggal_Tambah AS Tanggal_Tambah,cchentridok.Ditambah_Oleh AS Ditambah_Oleh,cchentridok.Tanggal_Ubah AS Tanggal_Ubah,cchentridok.Diubah_Oleh AS Diubah_Oleh from cchentridok;

-- View: cchselesaimas
CREATE OR REPLACE VIEW cchselesaimas AS
select cchentrimas.ID_Pengaduan AS ID_Pengaduan,cchentrimas.ID_Histori AS ID_Histori,cchentrimas.Status_Update AS Status_Update,cchentrimas.Kantor_Asal_Update AS Kantor_Asal_Update,cchentrimas.Kantor_Tujuan_Update AS Kantor_Tujuan_Update,cchentrimas.Tanggal_Update AS Tanggal_Update,cchentrimas.Deskripsi_Update AS Deskripsi_Update,cchentrimas.Petugas_Update AS Petugas_Update,cchentrimas.Durasi_Antar_Status AS Durasi_Antar_Status from cchentrimas;

-- View: cch_cs_officer
CREATE OR REPLACE VIEW cch_cs_officer AS
select cch_users.Report_To AS Regional,cch_users.Office AS Kantor,cch_users.Username AS Username,concat(cch_users.First_Name,' ',COALESCE(cch_users.Last_Name,'')) AS Nama_Lengkap,cch_users.Current_Status AS Status_Sekarang,cch_users.Email AS Email,cch_users.Phone AS Phone,cch_users.Last_Login AS Login_Terakhir,cch_users.Last_Logout AS Logout_Terakhir from cch_users where cch_users.Display_In_CS_List = 'Y';

-- View: cch_kelola_pengguna
CREATE OR REPLACE VIEW cch_kelola_pengguna AS
select 1 AS Username,1 AS Password,1 AS First_Name,1 AS Last_Name,1 AS Email,1 AS Phone,1 AS User_Level,1 AS Report_To,1 AS Office,1 AS Activated,1 AS Locked,1 AS Profile,1 AS Photo,1 AS Last_Login,1 AS Last_Logout,1 AS Date_Added,1 AS Added_By,1 AS Date_Updated,1 AS Updated_By,1 AS Display_In_CS_List,1 AS Current_Status;

-- View: cch_pengguna
CREATE OR REPLACE VIEW cch_pengguna AS
select 1 AS Username,1 AS First_Name,1 AS Last_Name,1 AS User_Level,1 AS Report_To,1 AS Office,1 AS Activated,1 AS Locked;

-- View: cch_profil_pengguna
CREATE OR REPLACE VIEW cch_profil_pengguna AS
select 1 AS Username,1 AS Password,1 AS First_Name,1 AS Last_Name,1 AS Email,1 AS User_Level,1 AS Report_To,1 AS Activated,1 AS Locked,1 AS Profile,1 AS Photo,1 AS Phone,1 AS Office,1 AS Last_Login,1 AS Last_Logout;

-- View: cch_regional
CREATE OR REPLACE VIEW cch_regional AS
select cch_kantor.Kode_Kantor AS Kode_Kantor,cch_kantor.Nama_Kantor AS Nama_Kantor,cch_kantor.Singkatan AS Singkatan,cch_kantor.Jenis AS Jenis,cch_kantor.Regional AS Regional,cch_kantor.Apakah_Aktif AS Apakah_Aktif from cch_kantor where cch_kantor.Jenis in ('Divre','KP','KF','CC') order by cch_kantor.Singkatan;

-- View: cch_status_belum_respon_kirim
CREATE OR REPLACE VIEW cch_status_belum_respon_kirim AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_belum_respon_terima
CREATE OR REPLACE VIEW cch_status_belum_respon_terima AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Kantor_Tujuan_Update,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_masih_terbuka_kirim
CREATE OR REPLACE VIEW cch_status_masih_terbuka_kirim AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_masih_terbuka_terima
CREATE OR REPLACE VIEW cch_status_masih_terbuka_terima AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Kantor_Tujuan_Update,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_sudah_respon_kirim
CREATE OR REPLACE VIEW cch_status_sudah_respon_kirim AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_sudah_respon_terima
CREATE OR REPLACE VIEW cch_status_sudah_respon_terima AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Kantor_Tujuan_Update,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_sudah_selesai_kirim
CREATE OR REPLACE VIEW cch_status_sudah_selesai_kirim AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

-- View: cch_status_sudah_selesai_terima
CREATE OR REPLACE VIEW cch_status_sudah_selesai_terima AS
select 1 AS ID_Pengaduan,1 AS Kantor_Asal,1 AS Kantor_Tujuan,1 AS Kantor_Tembusan,1 AS Jenis_Pengaduan,1 AS Jenis_Kiriman,1 AS Nomor_Kiriman,1 AS Status_Akhir,1 AS Tanggal_Status,1 AS Kantor_Status,1 AS Kantor_Tujuan_Update,1 AS Ringkasan_Pengaduan,1 AS Tanggal_Tambah;

COMMIT;
