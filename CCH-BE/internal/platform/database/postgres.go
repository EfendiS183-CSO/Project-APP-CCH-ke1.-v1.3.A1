package database

import (
	"context"
	"database/sql"
	"database/sql/driver"
	"errors"
	"fmt"
	"io"
	"net/url"
	"strconv"
	"strings"
	"sync"

	mysqldriver "github.com/go-sql-driver/mysql"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/stdlib"

	"cch.local/backend/internal/platform/config"
	"cch.local/backend/internal/platform/database/sqldialect"
)

const pgCompatDriverName = "cch-pgx"

var registerPGDriverOnce sync.Once

// OpenPostgres opens a PostgreSQL connection pool wrapped by the `cch-pgx`
// compatibility driver so all CCH-BE repositories (originally authored for MySQL)
// can serve `/api/v2` directly against PostgreSQL 14+ without duplicating SQL code.
func OpenPostgres(settings config.PostgresSettings) (*sql.DB, error) {
	if !settings.Configured() {
		return nil, fmt.Errorf("PostgreSQL settings are incomplete or disabled")
	}

	registerPGDriverOnce.Do(func() {
		sql.Register(pgCompatDriverName, &pgCompatDriver{base: stdlib.GetDefaultDriver()})
	})

	u := &url.URL{
		Scheme: "postgres",
		User:   url.UserPassword(settings.User, settings.Password),
		Host:   fmt.Sprintf("%s:%s", settings.Host, settings.Port),
		Path:   "/" + settings.Database,
	}
	q := u.Query()
	sslMode := settings.SSLMode
	if sslMode == "" {
		sslMode = "disable"
	}
	q.Set("sslmode", sslMode)
	q.Set("connect_timeout", "3")
	u.RawQuery = q.Encode()

	connection, err := sql.Open(pgCompatDriverName, u.String())
	if err != nil {
		return nil, fmt.Errorf("configure PostgreSQL connection: %w", err)
	}

	connection.SetMaxOpenConns(maxOpenConnections)
	connection.SetMaxIdleConns(maxIdleConnections)
	connection.SetConnMaxLifetime(connectionLifetime)

	return connection, nil
}

type pgCompatDriver struct {
	base driver.Driver
}

func (d *pgCompatDriver) Open(name string) (driver.Conn, error) {
	conn, err := d.base.Open(name)
	if err != nil {
		return nil, err
	}
	return &pgCompatConn{Conn: conn}, nil
}

type pgCompatConn struct {
	driver.Conn
}

func (c *pgCompatConn) Prepare(query string) (driver.Stmt, error) {
	translated := sqldialect.TranslateMySQLToPostgres(query)
	stmt, err := c.Conn.Prepare(translated)
	if err != nil {
		return nil, mapPGError(err)
	}
	return &pgCompatStmt{Stmt: stmt}, nil
}

func (c *pgCompatConn) PrepareContext(ctx context.Context, query string) (driver.Stmt, error) {
	translated := sqldialect.TranslateMySQLToPostgres(query)
	var (
		stmt driver.Stmt
		err  error
	)
	if pc, ok := c.Conn.(driver.ConnPrepareContext); ok {
		stmt, err = pc.PrepareContext(ctx, translated)
	} else {
		stmt, err = c.Conn.Prepare(translated)
	}
	if err != nil {
		return nil, mapPGError(err)
	}
	return &pgCompatStmt{Stmt: stmt}, nil
}

func (c *pgCompatConn) QueryContext(ctx context.Context, query string, args []driver.NamedValue) (driver.Rows, error) {
	translated := sqldialect.TranslateMySQLToPostgres(query)
	if qc, ok := c.Conn.(driver.QueryerContext); ok {
		rows, err := qc.QueryContext(ctx, translated, args)
		return rows, mapPGError(err)
	}
	return nil, driver.ErrSkip
}

func (c *pgCompatConn) ExecContext(ctx context.Context, query string, args []driver.NamedValue) (driver.Result, error) {
	translated := sqldialect.TranslateMySQLToPostgres(query)

	// Automatically support `result.LastInsertId()` on PostgreSQL IDENTITY tables
	// by rewriting single INSERT statements to `... RETURNING <pk>` and scanning
	// the generated primary key transparently.
	if pk, ok := sqldialect.IdentityPKForInsert(translated); ok {
		if qc, hasQuery := c.Conn.(driver.QueryerContext); hasQuery {
			returningSQL := strings.TrimRight(translated, " \t\r\n;") + " RETURNING " + pk
			rows, err := qc.QueryContext(ctx, returningSQL, args)
			if err != nil {
				return nil, mapPGError(err)
			}
			defer rows.Close()

			dest := make([]driver.Value, 1)
			if nextErr := rows.Next(dest); nextErr != nil {
				if errors.Is(nextErr, io.EOF) {
					return pgInsertResult{lastID: 0, rowsAffected: 0}, nil
				}
				return nil, mapPGError(nextErr)
			}
			return pgInsertResult{lastID: toInt64Value(dest[0]), rowsAffected: 1}, nil
		}
	}

	if ec, ok := c.Conn.(driver.ExecerContext); ok {
		res, err := ec.ExecContext(ctx, translated, args)
		return res, mapPGError(err)
	}
	return nil, driver.ErrSkip
}

func (c *pgCompatConn) BeginTx(ctx context.Context, opts driver.TxOptions) (driver.Tx, error) {
	if bt, ok := c.Conn.(driver.ConnBeginTx); ok {
		return bt.BeginTx(ctx, opts)
	}
	return c.Conn.Begin()
}

func (c *pgCompatConn) Ping(ctx context.Context) error {
	if p, ok := c.Conn.(driver.Pinger); ok {
		return p.Ping(ctx)
	}
	return nil
}

func (c *pgCompatConn) ResetSession(ctx context.Context) error {
	if rs, ok := c.Conn.(driver.SessionResetter); ok {
		return rs.ResetSession(ctx)
	}
	return nil
}

func (c *pgCompatConn) IsValid() bool {
	if v, ok := c.Conn.(driver.Validator); ok {
		return v.IsValid()
	}
	return true
}

type pgCompatStmt struct {
	driver.Stmt
}

func (s *pgCompatStmt) ExecContext(ctx context.Context, args []driver.NamedValue) (driver.Result, error) {
	if ec, ok := s.Stmt.(driver.StmtExecContext); ok {
		res, err := ec.ExecContext(ctx, args)
		return res, mapPGError(err)
	}
	vals := make([]driver.Value, len(args))
	for i, a := range args {
		vals[i] = a.Value
	}
	res, err := s.Stmt.Exec(vals)
	return res, mapPGError(err)
}

func (s *pgCompatStmt) QueryContext(ctx context.Context, args []driver.NamedValue) (driver.Rows, error) {
	if qc, ok := s.Stmt.(driver.StmtQueryContext); ok {
		rows, err := qc.QueryContext(ctx, args)
		return rows, mapPGError(err)
	}
	vals := make([]driver.Value, len(args))
	for i, a := range args {
		vals[i] = a.Value
	}
	rows, err := s.Stmt.Query(vals)
	return rows, mapPGError(err)
}

type pgInsertResult struct {
	lastID       int64
	rowsAffected int64
}

func (r pgInsertResult) LastInsertId() (int64, error) { return r.lastID, nil }
func (r pgInsertResult) RowsAffected() (int64, error) { return r.rowsAffected, nil }

func toInt64Value(v driver.Value) int64 {
	switch val := v.(type) {
	case int64:
		return val
	case int32:
		return int64(val)
	case int:
		return int64(val)
	case uint64:
		return int64(val)
	case []byte:
		n, _ := strconv.ParseInt(string(val), 10, 64)
		return n
	case string:
		n, _ := strconv.ParseInt(val, 10, 64)
		return n
	default:
		return 0
	}
}

// pgCompatError preserves the original PostgreSQL *pgconn.PgError while also
// unwrapping to a compatible *mysqldriver.MySQLError (e.g. 23505 -> 1062) so
// all existing repository duplicate-key / FK-violation checks work identically
// on both MariaDB (/api/v1) and PostgreSQL (/api/v2).
type pgCompatError struct {
	pgErr    error
	mysqlErr *mysqldriver.MySQLError
}

func (e *pgCompatError) Error() string   { return e.pgErr.Error() }
func (e *pgCompatError) Unwrap() []error { return []error{e.pgErr, e.mysqlErr} }

func mapPGError(err error) error {
	if err == nil {
		return nil
	}
	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) {
		switch pgErr.Code {
		case "23505": // unique_violation -> MySQL 1062 ER_DUP_ENTRY
			return &pgCompatError{
				pgErr:    err,
				mysqlErr: &mysqldriver.MySQLError{Number: 1062, Message: pgErr.Message},
			}
		case "23503": // foreign_key_violation -> MySQL 1451/1452
			return &pgCompatError{
				pgErr:    err,
				mysqlErr: &mysqldriver.MySQLError{Number: 1451, Message: pgErr.Message},
			}
		}
	}
	return err
}
