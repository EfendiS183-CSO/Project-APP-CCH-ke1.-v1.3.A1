package sqldialect

import (
	"errors"
	"fmt"
	"regexp"
	"strings"

	mysqldriver "github.com/go-sql-driver/mysql"
	"github.com/jackc/pgx/v5/pgconn"
)

var (
	reIfNull           = regexp.MustCompile(`(?i)\bIFNULL\s*\(`)
	reCurDate          = regexp.MustCompile(`(?i)\b(?:CURDATE|CURRENT_DATE)\s*\(\s*\)`)
	reNow              = regexp.MustCompile(`(?i)\b(?:NOW|CURRENT_TIMESTAMP)\s*\(\s*\)`)
	reInsertIgnore     = regexp.MustCompile(`(?i)^\s*INSERT\s+IGNORE\s+INTO\b`)
	reInsertIntoTable  = regexp.MustCompile(`(?i)^\s*INSERT\s+INTO\s+(?:"?([a-zA-Z0-9_]+)"?)`)
	reDateFormat       = regexp.MustCompile(`(?i)\bDATE_FORMAT\s*\(\s*([^,]+?)\s*,\s*'([^']+)'\s*\)`)
	reFindInSet        = regexp.MustCompile(`(?i)\bFIND_IN_SET\s*\(`)
	reTimestampDiff    = regexp.MustCompile(`(?i)\bTIMESTAMPDIFF\s*\(`)
	reDateDiff         = regexp.MustCompile(`(?i)\bDATEDIFF\s*\(`)
	reDateFn           = regexp.MustCompile(`(?i)\bDATE\s*\(`)
	reCastAsChar       = regexp.MustCompile(`(?i)\bAS\s+CHAR\b(\s*\()?`)
	reEscapeDoubleBsl  = regexp.MustCompile(`(?i)\bESCAPE\s+'\\\\'`)
	reOnDuplicateKey   = regexp.MustCompile(`(?is)\bON\s+DUPLICATE\s+KEY\s+UPDATE\s+(.+?)\s*;?\s*$`)
	reMySQLValuesFn    = regexp.MustCompile(`(?i)\bVALUES\s*\(\s*([a-zA-Z0-9_]+)\s*\)`)
	reSelfIncrementCol = regexp.MustCompile(`(?i)\b([a-zA-Z0-9_]+)\s*=\s*([a-zA-Z0-9_]+)\s*\+\s*([0-9]+)\b`)
)

// pgReservedIdentifiers lists MySQL backticked column/table identifiers that are
// reserved keywords in PostgreSQL and must be double-quoted (lowercase) instead
// of stripped bare.
var pgReservedIdentifiers = map[string]bool{
	"order":   true,
	"default": true,
	"user":    true,
	"group":   true,
	"table":   true,
	"limit":   true,
	"offset":  true,
	"check":   true,
	"window":  true,
	"select":  true,
	"where":   true,
	"from":    true,
	"end":     true,
	"desc":    true,
	"asc":     true,
}

// upsertConflictTargets maps CCH tables that use MySQL `ON DUPLICATE KEY UPDATE`
// to their exact PostgreSQL PRIMARY KEY / UNIQUE conflict target columns.
var upsertConflictTargets = map[string]string{
	"cch_stats_counterlog":     "ip_address",
	"cch_stats_counter":        "type, variable",
	"cch_stats_year":           "year",
	"cch_stats_month":          "year, month",
	"cch_stats_date":           "date, month, year",
	"cch_stats_hour":           "date, hour, month, year",
	"cch_userlevelpermissions": "user_level_id, table_name",
}

// identityPrimaryKeys maps CCH PostgreSQL IDENTITY tables to their auto-generated
// primary key column so `cch-pgx` can append `RETURNING <pk>` for `LastInsertId()`.
var identityPrimaryKeys = map[string]string{
	"cchentricus":               "id_pelanggan",
	"cch_announcement":          "announcement_id",
	"cch_chatbot_intake_drafts": "id",
	"cch_help":                  "help_id",
	"cch_help_categories":       "category_id",
	"cch_settings":              "option_id",
	"cch_sumber_pengaduan":      "id",
	"cch_timezone":              "id",
}

// IsDuplicateKey returns true for both MySQL error 1062 and PostgreSQL SQLSTATE 23505.
func IsDuplicateKey(err error) bool {
	if err == nil {
		return false
	}
	var mysqlErr *mysqldriver.MySQLError
	if errors.As(err, &mysqlErr) && mysqlErr.Number == 1062 {
		return true
	}
	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) && pgErr.Code == "23505" {
		return true
	}
	return false
}

// IdentityPKForInsert inspects an already-translated PostgreSQL INSERT statement.
// If it targets a known IDENTITY table and does not already specify RETURNING or
// ON CONFLICT, it returns the primary key column name so the driver can append
// `RETURNING <pk>` and populate `driver.Result.LastInsertId()`.
func IdentityPKForInsert(translatedSQL string) (string, bool) {
	m := reInsertIntoTable.FindStringSubmatch(translatedSQL)
	if len(m) < 2 {
		return "", false
	}
	table := strings.ToLower(m[1])
	pk, ok := identityPrimaryKeys[table]
	if !ok {
		return "", false
	}
	upper := strings.ToUpper(translatedSQL)
	if strings.Contains(upper, " RETURNING ") || strings.Contains(upper, " ON CONFLICT") {
		return "", false
	}
	return pk, true
}

// TranslateMySQLToPostgres translates CCH's parameterized MySQL SQL queries into
// valid PostgreSQL 14+ SQL while preserving all string literals untouched.
func TranslateMySQLToPostgres(query string) string {
	s := rewriteBackticksOutsideStrings(query)

	// 1. Rewrite MySQL zero-arg date/time functions & CAST/ESCAPE syntax
	s = reCurDate.ReplaceAllString(s, "CURRENT_DATE")
	s = reNow.ReplaceAllString(s, "CURRENT_TIMESTAMP")
	s = reIfNull.ReplaceAllString(s, "COALESCE(")
	s = reCastAsChar.ReplaceAllStringFunc(s, func(match string) string {
		if strings.HasSuffix(match, "(") {
			return match
		}
		return "AS TEXT"
	})
	s = reEscapeDoubleBsl.ReplaceAllString(s, `ESCAPE '\'`)

	// 2. Rewrite balanced-parenthesis MySQL functions (order matters: inner DATE() before DATEDIFF())
	s = rewriteFindInSet(s)
	s = rewriteTimestampDiff(s)
	s = rewriteDateFn(s)
	s = rewriteDateDiff(s)
	s = rewriteDateFormat(s)

	// 3. Rewrite INSERT IGNORE INTO ... -> INSERT INTO ... ON CONFLICT DO NOTHING
	if reInsertIgnore.MatchString(s) {
		s = reInsertIgnore.ReplaceAllString(s, "INSERT INTO")
		trimmed := strings.TrimRight(s, " \t\r\n;")
		if !strings.Contains(strings.ToUpper(trimmed), "ON CONFLICT") {
			s = trimmed + " ON CONFLICT DO NOTHING"
		}
	}

	// 4. Rewrite MySQL `ON DUPLICATE KEY UPDATE ...` -> PostgreSQL `ON CONFLICT (...) DO UPDATE SET ...`
	s = rewriteOnDuplicateKeyUpdate(s)

	// 5. Rebind `?` placeholders outside single-quoted literals to `$1, $2, ...`
	s = rebindQuestionMarks(s)
	return s
}

// rewriteBackticksOutsideStrings replaces MySQL backticked identifiers:
// reserved PostgreSQL keywords (e.g. `Order`, `Default`) become lowercase
// double-quoted identifiers ("order", "default"), while regular identifiers
// have their backticks cleanly stripped.
func rewriteBackticksOutsideStrings(sqlText string) string {
	var out strings.Builder
	out.Grow(len(sqlText))
	inSingle := false
	for i := 0; i < len(sqlText); i++ {
		ch := sqlText[i]
		if ch == '\'' {
			out.WriteByte(ch)
			if inSingle && i+1 < len(sqlText) && sqlText[i+1] == '\'' {
				out.WriteByte(sqlText[i+1])
				i++
			} else {
				inSingle = !inSingle
			}
			continue
		}
		if !inSingle && ch == '`' {
			end := strings.IndexByte(sqlText[i+1:], '`')
			if end != -1 {
				ident := sqlText[i+1 : i+1+end]
				lower := strings.ToLower(ident)
				if pgReservedIdentifiers[lower] {
					out.WriteByte('"')
					out.WriteString(lower)
					out.WriteByte('"')
				} else {
					out.WriteString(ident)
				}
				i = i + 1 + end
				continue
			}
			continue
		}
		out.WriteByte(ch)
	}
	return out.String()
}

func rewriteOnDuplicateKeyUpdate(sqlText string) string {
	loc := reOnDuplicateKey.FindStringSubmatchIndex(sqlText)
	if loc == nil {
		return sqlText
	}
	tableMatch := reInsertIntoTable.FindStringSubmatch(sqlText)
	if len(tableMatch) < 2 {
		return sqlText
	}
	table := strings.ToLower(tableMatch[1])
	conflictTarget, ok := upsertConflictTargets[table]
	if !ok {
		return sqlText
	}

	assignments := strings.TrimSpace(sqlText[loc[2]:loc[3]])
	// Replace MySQL `VALUES(Col)` -> PostgreSQL `EXCLUDED.Col`
	assignments = reMySQLValuesFn.ReplaceAllString(assignments, "EXCLUDED.$1")
	// Qualify self-incrementing RHS columns (`Counter = Counter + 1` -> `Counter = table.Counter + 1`)
	// to avoid PostgreSQL ambiguity with EXCLUDED.<col>.
	assignments = reSelfIncrementCol.ReplaceAllStringFunc(assignments, func(match string) string {
		parts := reSelfIncrementCol.FindStringSubmatch(match)
		if len(parts) == 4 && strings.EqualFold(parts[1], parts[2]) {
			return fmt.Sprintf("%s = %s.%s + %s", parts[1], table, parts[2], parts[3])
		}
		return match
	})

	prefix := strings.TrimRight(sqlText[:loc[0]], " \t\r\n")
	return fmt.Sprintf("%s ON CONFLICT (%s) DO UPDATE SET %s", prefix, conflictTarget, assignments)
}

// splitBalancedCall extracts top-level comma-separated arguments starting at `openParen`
// and returns (args, closeParenIndex). Returns (nil, -1) if unbalanced.
func splitBalancedCall(sqlText string, openParen int) ([]string, int) {
	depth := 0
	inSingle := false
	argStart := openParen + 1
	var args []string
	for i := openParen; i < len(sqlText); i++ {
		ch := sqlText[i]
		if ch == '\'' {
			if inSingle && i+1 < len(sqlText) && sqlText[i+1] == '\'' {
				i++
			} else {
				inSingle = !inSingle
			}
			continue
		}
		if inSingle {
			continue
		}
		switch ch {
		case '(':
			depth++
		case ')':
			depth--
			if depth == 0 {
				args = append(args, strings.TrimSpace(sqlText[argStart:i]))
				return args, i
			}
		case ',':
			if depth == 1 {
				args = append(args, strings.TrimSpace(sqlText[argStart:i]))
				argStart = i + 1
			}
		}
	}
	return nil, -1
}

func rewriteDateFormat(sqlText string) string {
	return reDateFormat.ReplaceAllStringFunc(sqlText, func(match string) string {
		parts := reDateFormat.FindStringSubmatch(match)
		if len(parts) != 3 {
			return match
		}
		expr := strings.TrimSpace(parts[1])
		fmtStr := parts[2]
		pgFmt := strings.NewReplacer(
			"%Y", "YYYY",
			"%m", "MM",
			"%d", "DD",
			"%H", "HH24",
			"%i", "MI",
			"%s", "SS",
		).Replace(fmtStr)
		return fmt.Sprintf("TO_CHAR(%s, '%s')", expr, pgFmt)
	})
}

func rewriteFindInSet(sqlText string) string {
	for {
		loc := reFindInSet.FindStringIndex(sqlText)
		if loc == nil {
			return sqlText
		}
		start := loc[0]
		openParen := loc[1] - 1
		args, closeIdx := splitBalancedCall(sqlText, openParen)
		if closeIdx == -1 || len(args) != 2 {
			return sqlText
		}
		needle, haystack := args[0], args[1]

		consumedAfter := closeIdx + 1
		rest := sqlText[consumedAfter:]
		trimmedRest := strings.TrimLeft(rest, " \t\r\n")
		if strings.HasPrefix(trimmedRest, ">") {
			afterGt := strings.TrimLeft(trimmedRest[1:], " \t\r\n")
			if strings.HasPrefix(afterGt, "0") {
				consumedAfter = len(sqlText) - len(afterGt[1:])
			}
		}

		replacement := fmt.Sprintf("(%s = ANY(string_to_array(COALESCE(%s, ''), ',')))", needle, haystack)
		sqlText = sqlText[:start] + replacement + sqlText[consumedAfter:]
	}
}

func rewriteTimestampDiff(sqlText string) string {
	divisors := map[string]string{
		"SECOND": "1",
		"MINUTE": "60",
		"HOUR":   "3600",
		"DAY":    "86400",
	}
	for {
		loc := reTimestampDiff.FindStringIndex(sqlText)
		if loc == nil {
			return sqlText
		}
		start := loc[0]
		openParen := loc[1] - 1
		args, closeIdx := splitBalancedCall(sqlText, openParen)
		if closeIdx == -1 || len(args) != 3 {
			return sqlText
		}
		div, ok := divisors[strings.ToUpper(args[0])]
		if !ok {
			return sqlText
		}
		replacement := fmt.Sprintf("FLOOR(EXTRACT(EPOCH FROM ((%s) - (%s))) / %s)::BIGINT", args[2], args[1], div)
		sqlText = sqlText[:start] + replacement + sqlText[closeIdx+1:]
	}
}

func rewriteDateFn(sqlText string) string {
	searchFrom := 0
	for {
		rel := reDateFn.FindStringIndex(sqlText[searchFrom:])
		if rel == nil {
			return sqlText
		}
		start := searchFrom + rel[0]
		openParen := searchFrom + rel[1] - 1
		// Skip if preceded by `::` (PostgreSQL cast) or `AS `
		before := strings.TrimRight(sqlText[:start], " \t\r\n")
		if strings.HasSuffix(before, "::") || strings.HasSuffix(strings.ToUpper(before), "AS") {
			searchFrom = openParen + 1
			continue
		}
		args, closeIdx := splitBalancedCall(sqlText, openParen)
		if closeIdx == -1 || len(args) != 1 {
			searchFrom = openParen + 1
			continue
		}
		replacement := fmt.Sprintf("((%s)::date)", args[0])
		sqlText = sqlText[:start] + replacement + sqlText[closeIdx+1:]
		searchFrom = start + len(replacement)
	}
}

func rewriteDateDiff(sqlText string) string {
	for {
		loc := reDateDiff.FindStringIndex(sqlText)
		if loc == nil {
			return sqlText
		}
		start := loc[0]
		openParen := loc[1] - 1
		args, closeIdx := splitBalancedCall(sqlText, openParen)
		if closeIdx == -1 || len(args) != 2 {
			return sqlText
		}
		replacement := fmt.Sprintf("(((%s)::date) - ((%s)::date))", args[0], args[1])
		sqlText = sqlText[:start] + replacement + sqlText[closeIdx+1:]
	}
}

func rebindQuestionMarks(sqlText string) string {
	var out strings.Builder
	out.Grow(len(sqlText) + 16)
	inSingle := false
	paramIdx := 1
	for i := 0; i < len(sqlText); i++ {
		ch := sqlText[i]
		if ch == '\'' {
			out.WriteByte(ch)
			if inSingle && i+1 < len(sqlText) && sqlText[i+1] == '\'' {
				out.WriteByte(sqlText[i+1])
				i++
			} else {
				inSingle = !inSingle
			}
			continue
		}
		if !inSingle && ch == '?' {
			out.WriteString(fmt.Sprintf("$%d", paramIdx))
			paramIdx++
			continue
		}
		out.WriteByte(ch)
	}
	return out.String()
}
