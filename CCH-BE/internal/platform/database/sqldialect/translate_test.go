package sqldialect

import (
	"testing"

	mysqldriver "github.com/go-sql-driver/mysql"
	"github.com/jackc/pgx/v5/pgconn"
)

func TestTranslateMySQLToPostgresFindInSetAndPlaceholders(t *testing.T) {
	input := "SELECT Status_Akhir FROM `cchentri` WHERE ID_Pengaduan = ? AND Status_Akhir <> '109' AND (Kantor_Asal = ? OR FIND_IN_SET(?, REPLACE(COALESCE(Semua_Tujuan, ''), ' ', '')) > 0) LIMIT ? OFFSET ?"
	got := TranslateMySQLToPostgres(input)
	want := "SELECT Status_Akhir FROM cchentri WHERE ID_Pengaduan = $1 AND Status_Akhir <> '109' AND (Kantor_Asal = $2 OR ($3 = ANY(string_to_array(COALESCE(REPLACE(COALESCE(Semua_Tujuan, ''), ' ', ''), ''), ',')))) LIMIT $4 OFFSET $5"
	if got != want {
		t.Fatalf("unexpected translation:\ngot:  %s\nwant: %s", got, want)
	}
}

func TestTranslatePreservesQuestionMarkInStringLiteral(t *testing.T) {
	input := "SELECT ID_Pengaduan FROM cchentri WHERE Ringkasan_Pengaduan = 'Kenapa paket belum sampai?' AND Kantor_Asal = ?"
	got := TranslateMySQLToPostgres(input)
	want := "SELECT ID_Pengaduan FROM cchentri WHERE Ringkasan_Pengaduan = 'Kenapa paket belum sampai?' AND Kantor_Asal = $1"
	if got != want {
		t.Fatalf("unexpected translation:\ngot:  %s\nwant: %s", got, want)
	}
}

func TestTranslateInsertIgnoreAndDateFormat(t *testing.T) {
	input := "INSERT IGNORE INTO cch_stats_date (Year, Month, Date, Hits) VALUES (?, ?, DATE_FORMAT(NOW(), '%Y-%m-%d'), IFNULL(?, 1))"
	got := TranslateMySQLToPostgres(input)
	want := "INSERT INTO cch_stats_date (Year, Month, Date, Hits) VALUES ($1, $2, TO_CHAR(CURRENT_TIMESTAMP, 'YYYY-MM-DD'), COALESCE($3, 1)) ON CONFLICT DO NOTHING"
	if got != want {
		t.Fatalf("unexpected translation:\ngot:  %s\nwant: %s", got, want)
	}
}

func TestTranslateCurrentDateTimestampDiffAndDateDiff(t *testing.T) {
	q1 := "SELECT COUNT(*) FROM cchfual WHERE Kantor = ? AND Tanggal_Realisasi IS NULL AND Tanggal_Rencana < CURRENT_DATE()"
	got1 := TranslateMySQLToPostgres(q1)
	want1 := "SELECT COUNT(*) FROM cchfual WHERE Kantor = $1 AND Tanggal_Realisasi IS NULL AND Tanggal_Rencana < CURRENT_DATE"
	if got1 != want1 {
		t.Fatalf("CURRENT_DATE() mismatch:\ngot:  %s\nwant: %s", got1, want1)
	}

	q2 := "SELECT GREATEST(TIMESTAMPDIFF(SECOND, c.Tanggal_Tambah, CURRENT_TIMESTAMP), 0), DATEDIFF(CURRENT_DATE, DATE(c.Tanggal_Tambah)) FROM cchentri c WHERE c.ID_Pengaduan = ?"
	got2 := TranslateMySQLToPostgres(q2)
	want2 := "SELECT GREATEST(FLOOR(EXTRACT(EPOCH FROM ((CURRENT_TIMESTAMP) - (c.Tanggal_Tambah))) / 1)::BIGINT, 0), (((CURRENT_DATE)::date) - ((((c.Tanggal_Tambah)::date))::date)) FROM cchentri c WHERE c.ID_Pengaduan = $1"
	if got2 != want2 {
		t.Fatalf("TIMESTAMPDIFF/DATEDIFF mismatch:\ngot:  %s\nwant: %s", got2, want2)
	}
}

func TestTranslateReservedIdentifiersCastAndEscape(t *testing.T) {
	q1 := "SELECT ID, Timezone, `Default` FROM cch_timezone WHERE `Default` = 'N'"
	got1 := TranslateMySQLToPostgres(q1)
	want1 := `SELECT ID, Timezone, "default" FROM cch_timezone WHERE "default" = 'N'`
	if got1 != want1 {
		t.Fatalf("reserved `Default` mismatch:\ngot:  %s\nwant: %s", got1, want1)
	}

	q2 := "INSERT INTO cch_help (Topic, `Order`) VALUES (?, ?)"
	got2 := TranslateMySQLToPostgres(q2)
	want2 := `INSERT INTO cch_help (Topic, "order") VALUES ($1, $2)`
	if got2 != want2 {
		t.Fatalf("reserved `Order` mismatch:\ngot:  %s\nwant: %s", got2, want2)
	}

	q3 := `SELECT ID_Pelanggan FROM cchentricus WHERE CAST(ID_Pelanggan AS CHAR) = ? OR Nama_Lengkap LIKE ? ESCAPE '\\'`
	got3 := TranslateMySQLToPostgres(q3)
	want3 := `SELECT ID_Pelanggan FROM cchentricus WHERE CAST(ID_Pelanggan AS TEXT) = $1 OR Nama_Lengkap LIKE $2 ESCAPE '\'`
	if got3 != want3 {
		t.Fatalf("CAST AS CHAR / ESCAPE mismatch:\ngot:  %s\nwant: %s", got3, want3)
	}
}

func TestTranslateOnDuplicateKeyUpdate(t *testing.T) {
	q1 := "INSERT INTO cch_stats_counterlog (IP_Address, Hostname, First_Visit, Last_Visit, Counter) VALUES (?, ?, NOW(), NOW(), 1) ON DUPLICATE KEY UPDATE Last_Visit = NOW(), Counter = Counter + 1"
	got1 := TranslateMySQLToPostgres(q1)
	want1 := "INSERT INTO cch_stats_counterlog (IP_Address, Hostname, First_Visit, Last_Visit, Counter) VALUES ($1, $2, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1) ON CONFLICT (ip_address) DO UPDATE SET Last_Visit = CURRENT_TIMESTAMP, Counter = cch_stats_counterlog.Counter + 1"
	if got1 != want1 {
		t.Fatalf("stats counterlog upsert mismatch:\ngot:  %s\nwant: %s", got1, want1)
	}

	q2 := "INSERT INTO cch_userlevelpermissions (User_Level_ID, Table_Name, Permission) VALUES (?, ?, ?) ON DUPLICATE KEY UPDATE Permission = VALUES(Permission)"
	got2 := TranslateMySQLToPostgres(q2)
	want2 := "INSERT INTO cch_userlevelpermissions (User_Level_ID, Table_Name, Permission) VALUES ($1, $2, $3) ON CONFLICT (user_level_id, table_name) DO UPDATE SET Permission = EXCLUDED.Permission"
	if got2 != want2 {
		t.Fatalf("userlevelpermissions upsert mismatch:\ngot:  %s\nwant: %s", got2, want2)
	}
}

func TestIdentityPKForInsert(t *testing.T) {
	pk, ok := IdentityPKForInsert("INSERT INTO cchentricus (Nama_Lengkap) VALUES ($1)")
	if !ok || pk != "id_pelanggan" {
		t.Fatalf("expected id_pelanggan, got (%q, %v)", pk, ok)
	}
	if _, ok := IdentityPKForInsert("INSERT INTO cchentri (ID_Pengaduan) VALUES ($1)"); ok {
		t.Fatal("did not expect non-identity table cchentri to return true")
	}
	if _, ok := IdentityPKForInsert("INSERT INTO cch_chatbot_intake_drafts (conversation_id) VALUES ($1) ON CONFLICT DO NOTHING"); ok {
		t.Fatal("did not expect ON CONFLICT insert to append RETURNING")
	}
}

func TestIsDuplicateKeyDetectsMySQLAndPostgres(t *testing.T) {
	if !IsDuplicateKey(&mysqldriver.MySQLError{Number: 1062}) {
		t.Fatal("expected MySQL 1062 to be detected as duplicate key")
	}
	if !IsDuplicateKey(&pgconn.PgError{Code: "23505"}) {
		t.Fatal("expected PostgreSQL 23505 to be detected as duplicate key")
	}
	if IsDuplicateKey(&pgconn.PgError{Code: "22P02"}) {
		t.Fatal("did not expect PostgreSQL 22P02 to be treated as duplicate key")
	}
}
