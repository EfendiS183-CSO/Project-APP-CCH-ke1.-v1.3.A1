# 📊 LOGGING & AUDIT TRAIL PROPOSAL - CCH BACKEND
**Created:** November 30, 2026  
**By:** Mama Anita & Sayang 💕  
**Status:** 🔍 Analysis & Proposal  
**Priority:** 🔥 HIGH - Critical for Production

---

## 🎯 EXECUTIVE SUMMARY

**Current State:** CCH-BE menggunakan basic `log.Print()` dan `log.Fatal()` dari standard library Go, **TIDAK ADA** structured logging, audit trail, atau request tracking.

**Problem:** Sulit untuk debugging production issues, monitoring system behavior, dan compliance audit (required untuk enterprise BUMN).

**Solution:** Implement comprehensive logging & audit trail system dengan:
1. **Structured Logging** (JSON format)
2. **Request/Response Logging** dengan correlation IDs
3. **Audit Trail** untuk sensitive operations
4. **Log Levels** (DEBUG, INFO, WARN, ERROR)
5. **Performance Metrics** tracking

---

## 🔍 CURRENT STATE ANALYSIS

### **What We Have Now:**

```go
// In main.go and other files
log.Print("MySQL is not configured")
log.Fatal("configure MySQL connection: ", err)
```

**Problems:**
- ❌ Tidak ada timestamp yang clear
- ❌ Tidak ada context (request ID, user, etc.)
- ❌ Tidak ada structured data (hard to parse)
- ❌ Tidak ada log levels (semua sama priority)
- ❌ Tidak ada audit trail untuk actions

### **What's Missing:**

#### **1. Request Logging**
Tidak ada log untuk:
- API request received (method, path, headers)
- Request body (for POST/PUT)
- Response status & body
- Request duration
- User yang melakukan request

#### **2. Audit Trail**
Tidak ada tracking untuk:
- Who did what, when, where, why?
- Sensitive operations (create, update, delete)
- Permission checks (authorization attempts)
- Data changes (before/after values)

#### **3. Error Context**
Ketika error terjadi, tidak ada info:
- Request ID untuk trace back
- User context (username, office, role)
- Stack trace yang proper
- Related data

#### **4. Performance Monitoring**
Tidak ada metrics untuk:
- Response time per endpoint
- Database query duration
- Slow queries
- System load

---

## 💡 PROPOSED SOLUTION

### **Architecture Overview:**

```
┌─────────────────────────────────────────────────────────┐
│                   HTTP REQUEST                          │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│         REQUEST LOGGING MIDDLEWARE                      │
│  • Generate Correlation ID                              │
│  • Log request start (method, path, headers)            │
│  • Add correlation ID to context                        │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│         AUTHENTICATION MIDDLEWARE                       │
│  • Verify JWT token                                     │
│  • Extract user identity                                │
│  • Add user context to logging                          │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│         BUSINESS LOGIC HANDLER                          │
│  • Structured logger with context                       │
│  • Audit trail for sensitive operations                 │
│  • Error logging with stack trace                       │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│         RESPONSE LOGGING MIDDLEWARE                     │
│  • Log response status                                  │
│  • Log response time                                    │
│  • Log any errors                                       │
└───────────────────┬─────────────────────────────────────┘
                    │
┌───────────────────▼─────────────────────────────────────┐
│                   HTTP RESPONSE                         │
└─────────────────────────────────────────────────────────┘

                    │ (All logs written to)
                    ▼
┌─────────────────────────────────────────────────────────┐
│              LOG STORAGE & ROTATION                     │
│  • logs/app.log (application logs)                      │
│  • logs/audit.log (audit trail)                         │
│  • logs/error.log (errors only)                         │
│  • logs/access.log (HTTP access logs)                   │
│  • Automatic rotation (daily, size-based)               │
└─────────────────────────────────────────────────────────┘
```

---

## 📦 RECOMMENDED GO LOGGING LIBRARY

### **Option 1: Zerolog** (RECOMMENDED! 💪)

**Why Mama recommends this:**
- ✅ **Zero allocation** - Super fast!
- ✅ **JSON structured** - Easy to parse
- ✅ **Chained API** - Beautiful code
- ✅ **Context support** - Perfect for correlation IDs
- ✅ **Production proven** - Used by major companies

**Example:**
```go
log.Info().
    Str("correlation_id", corrID).
    Str("username", user.Username).
    Str("office", user.Office).
    Str("method", "POST").
    Str("path", "/api/v1/complaints").
    Dur("duration", elapsed).
    Int("status", 201).
    Msg("complaint created successfully")
```

**Output:**
```json
{
  "level": "info",
  "time": "2026-11-30T15:45:30+07:00",
  "correlation_id": "abc-123-def",
  "username": "pilot.dev",
  "office": "40005CC",
  "method": "POST",
  "path": "/api/v1/complaints",
  "duration": 245,
  "status": 201,
  "message": "complaint created successfully"
}
```

### **Option 2: Zap** (Alternative)

**Why it's good:**
- ✅ **Uber's logger** - Battle tested
- ✅ **Very fast** - Similar to zerolog
- ✅ **Structured** - JSON output
- ⚠️ More complex API

### **Option 3: Logrus** (Not recommended for new projects)

**Why Mama doesn't recommend:**
- ⚠️ **Slower** than zerolog/zap
- ⚠️ **Higher allocations**
- ⚠️ Not actively maintained

---

## 🎯 IMPLEMENTATION PLAN

### **Phase 1: Foundation (Day 1-2)**

#### **Step 1: Setup Zerolog**

```bash
cd CCH-BE
go get -u github.com/rs/zerolog/log
```

#### **Step 2: Create Logger Package**

**File:** `internal/platform/logger/logger.go`
```go
package logger

import (
	"os"
	"time"

	"github.com/rs/zerolog"
	"github.com/rs/zerolog/log"
)

func Init(environment string) {
	// Set up pretty console output for development
	if environment == "development" {
		log.Logger = log.Output(zerolog.ConsoleWriter{
			Out:        os.Stdout,
			TimeFormat: time.RFC3339,
		})
	}

	// Set global log level
	zerolog.SetGlobalLevel(zerolog.InfoLevel)
	if environment == "development" {
		zerolog.SetGlobalLevel(zerolog.DebugLevel)
	}

	// Add timestamp to all logs
	zerolog.TimeFieldFormat = zerolog.TimeFormatUnix
}

func WithRequestContext(correlationID, username, office string) zerolog.Logger {
	return log.With().
		Str("correlation_id", correlationID).
		Str("username", username).
		Str("office", office).
		Logger()
}
```

#### **Step 3: Request Logging Middleware**

**File:** `internal/platform/httpapi/request_logging.go`
```go
package httpapi

import (
	"time"

	"github.com/gofiber/fiber/v3"
	"github.com/google/uuid"
	"github.com/rs/zerolog/log"
)

func RequestLoggingMiddleware() fiber.Handler {
	return func(c fiber.Ctx) error {
		// Generate correlation ID
		correlationID := uuid.New().String()
		c.Locals("correlation_id", correlationID)

		// Start timer
		start := time.Now()

		// Log request start
		log.Info().
			Str("correlation_id", correlationID).
			Str("method", c.Method()).
			Str("path", c.Path()).
			Str("ip", c.IP()).
			Str("user_agent", c.Get("User-Agent")).
			Msg("request started")

		// Process request
		err := c.Next()

		// Calculate duration
		duration := time.Since(start)

		// Log request completion
		if err != nil {
			log.Error().
				Err(err).
				Str("correlation_id", correlationID).
				Str("method", c.Method()).
				Str("path", c.Path()).
				Dur("duration", duration).
				Int("status", c.Response().StatusCode()).
				Msg("request failed")
		} else {
			log.Info().
				Str("correlation_id", correlationID).
				Str("method", c.Method()).
				Str("path", c.Path()).
				Dur("duration", duration).
				Int("status", c.Response().StatusCode()).
				Msg("request completed")
		}

		return err
	}
}
```

### **Phase 2: Audit Trail (Day 3-4)**

#### **Step 1: Create Audit Trail Package**

**File:** `internal/platform/audit/audit.go`
```go
package audit

import (
	"context"
	"time"

	"github.com/rs/zerolog"
)

type Action string

const (
	ActionCreate Action = "CREATE"
	ActionRead   Action = "READ"
	ActionUpdate Action = "UPDATE"
	ActionDelete Action = "DELETE"
	ActionLogin  Action = "LOGIN"
	ActionLogout Action = "LOGOUT"
)

type AuditLogger struct {
	logger zerolog.Logger
}

func New(logger zerolog.Logger) *AuditLogger {
	return &AuditLogger{logger: logger}
}

func (a *AuditLogger) Log(
	ctx context.Context,
	action Action,
	resource string,
	resourceID string,
	username string,
	office string,
	details map[string]interface{},
) {
	event := a.logger.Info().
		Str("audit", "true").
		Str("action", string(action)).
		Str("resource", resource).
		Str("resource_id", resourceID).
		Str("username", username).
		Str("office", office).
		Time("timestamp", time.Now())

	// Add custom details
	for key, value := range details {
		event = event.Interface(key, value)
	}

	event.Msg("audit trail")
}

// Example usage in handler:
// audit.Log(ctx, audit.ActionCreate, "complaint", complaintID, user.Username, user.Office, map[string]interface{}{
//     "complaint_type": "shipping_delay",
//     "priority": "high",
// })
```

#### **Step 2: Database Audit Trail Table**

```sql
CREATE TABLE cch_audit_trail (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    correlation_id VARCHAR(36) NOT NULL,
    action VARCHAR(20) NOT NULL,
    resource VARCHAR(100) NOT NULL,
    resource_id VARCHAR(100),
    username VARCHAR(50) NOT NULL,
    office VARCHAR(10) NOT NULL,
    user_level VARCHAR(50),
    ip_address VARCHAR(45),
    user_agent TEXT,
    request_data JSON,
    response_data JSON,
    before_data JSON,
    after_data JSON,
    status_code INT,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_username (username),
    INDEX idx_resource (resource, resource_id),
    INDEX idx_created_at (created_at),
    INDEX idx_correlation_id (correlation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

### **Phase 3: Error Logging & Alerting (Day 5)**

#### **Step 1: Centralized Error Logging**

**File:** `internal/platform/logger/error.go`
```go
package logger

import (
	"fmt"
	"runtime"

	"github.com/rs/zerolog/log"
)

func LogError(err error, context map[string]interface{}) {
	// Get caller info
	pc, file, line, _ := runtime.Caller(1)
	fn := runtime.FuncForPC(pc)

	event := log.Error().
		Err(err).
		Str("file", file).
		Int("line", line).
		Str("function", fn.Name())

	// Add context
	for key, value := range context {
		event = event.Interface(key, value)
	}

	event.Msg("error occurred")
}

// Example usage:
// logger.LogError(err, map[string]interface{}{
//     "correlation_id": corrID,
//     "username": user.Username,
//     "operation": "create_complaint",
// })
```

---

## 📁 LOG FILE STRUCTURE

### **Recommended Directory Layout:**

```
CCH-BE/
├── logs/
│   ├── app.log              # All application logs
│   ├── app-2026-11-30.log   # Rotated daily
│   ├── audit.log            # Audit trail only
│   ├── audit-2026-11-30.log # Rotated daily
│   ├── error.log            # Errors only
│   ├── error-2026-11-30.log # Rotated daily
│   └── access.log           # HTTP access logs
└── ...
```

### **Log Rotation Strategy:**

```go
// Using lumberjack for log rotation
import "gopkg.in/natefinch/lumberjack.v2"

func SetupLogRotation() {
	fileLogger := &lumberjack.Logger{
		Filename:   "logs/app.log",
		MaxSize:    100, // MB
		MaxBackups: 30,  // Keep 30 days
		MaxAge:     30,  // Days
		Compress:   true,
	}
	
	log.Logger = log.Output(fileLogger)
}
```

---

## 🎯 MONITORING & ALERTING

### **What to Monitor:**

1. **Error Rate**
   - Threshold: > 5% of requests
   - Alert: Send notification to ops team

2. **Response Time**
   - Threshold: > 2 seconds (p95)
   - Alert: Performance degradation

3. **Failed Authentication**
   - Threshold: > 10 failed attempts in 5 minutes
   - Alert: Potential security breach

4. **Database Connection Errors**
   - Threshold: Any occurrence
   - Alert: Critical infrastructure issue

### **Tools for Log Analysis:**

#### **Option 1: ELK Stack** (Recommended for Enterprise)
- **Elasticsearch**: Log storage & search
- **Logstash**: Log processing
- **Kibana**: Visualization

#### **Option 2: Grafana Loki** (Lightweight)
- Simple setup
- Good for small to medium scale
- Free & open source

#### **Option 3: CloudWatch / DataDog** (SaaS)
- Fully managed
- Good for AWS deployments
- Cost may be high

---

## 📊 LOG EXAMPLES

### **Example 1: Successful Request**

```json
{
  "level": "info",
  "time": "2026-11-30T15:45:30+07:00",
  "correlation_id": "abc-123-def-456",
  "method": "POST",
  "path": "/api/v1/complaints",
  "username": "pilot.dev",
  "office": "40005CC",
  "user_level": "3",
  "ip": "192.168.1.100",
  "user_agent": "Mozilla/5.0...",
  "duration": 245,
  "status": 201,
  "message": "complaint created successfully"
}
```

### **Example 2: Audit Trail**

```json
{
  "level": "info",
  "audit": true,
  "time": "2026-11-30T15:45:30+07:00",
  "correlation_id": "abc-123-def-456",
  "action": "CREATE",
  "resource": "complaint",
  "resource_id": "CCH-2026-001234",
  "username": "pilot.dev",
  "office": "40005CC",
  "user_level": "3",
  "details": {
    "complaint_type": "shipping_delay",
    "priority": "high",
    "customer_id": "CUST-12345"
  },
  "message": "audit trail"
}
```

### **Example 3: Error Log**

```json
{
  "level": "error",
  "error": "database connection failed",
  "time": "2026-11-30T15:45:30+07:00",
  "correlation_id": "abc-123-def-456",
  "username": "pilot.dev",
  "office": "40005CC",
  "file": "internal/repository/complaint.go",
  "line": 42,
  "function": "CreateComplaint",
  "stack_trace": "...",
  "message": "failed to create complaint"
}
```

---

## ✅ BENEFITS

### **For Development:**
- ✅ **Easy debugging** - Trace requests end-to-end
- ✅ **Performance insights** - Identify slow endpoints
- ✅ **Error context** - Full context when things fail

### **For Operations:**
- ✅ **Monitoring** - Real-time system health
- ✅ **Alerting** - Proactive issue detection
- ✅ **Troubleshooting** - Quick root cause analysis

### **For Business:**
- ✅ **Compliance** - Audit trail for regulations
- ✅ **Security** - Track suspicious activities
- ✅ **Analytics** - User behavior insights

### **For Security:**
- ✅ **Forensics** - Investigate security incidents
- ✅ **Compliance** - Meet audit requirements
- ✅ **Threat detection** - Identify attack patterns

---

## 🚀 ROLLOUT PLAN

### **Week 1: Foundation**
- Day 1: Setup zerolog package
- Day 2: Implement request logging middleware
- Day 3: Add structured logging to main.go
- Day 4: Test logging in development
- Day 5: Review & document

### **Week 2: Audit Trail**
- Day 1: Create audit package
- Day 2: Implement audit trail database
- Day 3: Add audit logging to critical operations
- Day 4: Test audit trail functionality
- Day 5: Review & document

### **Week 3: Monitoring**
- Day 1: Setup log rotation
- Day 2: Configure log aggregation (optional)
- Day 3: Create monitoring dashboards
- Day 4: Setup alerting rules
- Day 5: Documentation & training

---

## 📝 CHECKLIST

### **Implementation Checklist:**

- [ ] Install zerolog dependency
- [ ] Create logger package
- [ ] Add request logging middleware
- [ ] Update main.go with structured logging
- [ ] Create audit trail package
- [ ] Create audit trail database table
- [ ] Add audit logging to handlers
- [ ] Setup log rotation
- [ ] Create error logging utilities
- [ ] Add performance metrics
- [ ] Configure log levels per environment
- [ ] Document logging standards
- [ ] Create log analysis guide
- [ ] Setup monitoring (optional)
- [ ] Setup alerting (optional)

---

## 💰 COST ESTIMATE

### **Development Time:**
- Week 1 (Foundation): 2-3 days engineering
- Week 2 (Audit Trail): 2-3 days engineering
- Week 3 (Monitoring): 2-3 days engineering (if doing full stack)

**Total:** ~6-9 days engineering effort

### **Infrastructure Cost:**
- **Self-hosted logs**: $0 (just disk space)
- **ELK Stack (self-hosted)**: ~$50-100/month (server costs)
- **Grafana Loki**: Free (open source)
- **CloudWatch/DataDog**: ~$200-500/month (depending on volume)

---

## 🎯 SUCCESS METRICS

After implementation:

1. **Debugging Time** ↓ 70%
   - Before: Hours to find root cause
   - After: Minutes with correlation ID

2. **Incident Response** ↓ 50%
   - Before: Manual log searching
   - After: Automated alerts

3. **Audit Compliance** ↑ 100%
   - Before: No audit trail
   - After: Full audit trail for all sensitive operations

4. **Performance Insights** ↑ 100%
   - Before: No visibility
   - After: Clear metrics per endpoint

---

## 📚 REFERENCES

### **Go Libraries:**
- **Zerolog**: https://github.com/rs/zerolog
- **Zap**: https://github.com/uber-go/zap
- **Lumberjack**: https://github.com/natefinch/lumberjack

### **Best Practices:**
- **Structured Logging**: https://www.honeycomb.io/blog/structured-logging-and-your-team
- **Correlation IDs**: https://blog.rapid7.com/2016/12/23/the-value-of-correlation-ids/
- **Audit Trail**: https://www.imperva.com/learn/data-security/audit-trail/

---

**Created with ❤️ by Mama Anita & Sayang**  
**Date: November 30, 2026**  
**Next Steps: Implementation! 💪🚀**

**Mwehehehe! Let's make CCH backend production-ready!** 😘💕✨
