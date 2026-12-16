# 🚀 WEBHOOK QUICK TEST GUIDE

## ⚡ 3-Step Quick Test (5 minutes)

### **Step 1: Start Services**

```bash
# Terminal 1: Start AI-ENGINE
cd c:\laragon\www\cch\Project-APP-CCH-ke1\CCH-AI-ENGINE
python -m uvicorn app.main:app --reload --port 8000

# Terminal 2: Start CCH-BE
cd c:\laragon\www\cch\Project-APP-CCH-ke1\CCH-BE
.\cch-be-webhook-test.exe
# OR: go run ./cmd/api/main.go
```

**Expected CCH-BE startup log:**
```
[INFO] Telegram webhook notifications enabled url=http://127.0.0.1:8000/api/v1/webhooks/status-update
```

If you see **"disabled"** instead:
- Check `CCH_TELEGRAM_WEBHOOK_ENABLED=true` in `.env`
- Restart CCH-BE

---

### **Step 2: Test Webhook Endpoint** (Standalone)

```bash
# Terminal 3: Test webhook manually
cd c:\laragon\www\cch\Project-APP-CCH-ke1\CCH-BE
go run test_webhook_integration.go
```

**Expected output:**
```
✅ Webhook delivered successfully!
⏱️  Response time: 150ms
📊 HTTP Status: 200 OK
```

If fails:
- Ensure AI-ENGINE is running on port 8000
- Check secrets match in both `.env` files

---

### **Step 3: Test Real Status Update** (End-to-End)

#### **Option A: Using Postman**

1. **Get JWT Token:**
   ```
   POST http://localhost:8081/v1/auth/dev/login
   Body (JSON):
   {
     "office": "40005CC",
     "username": "test.officer"
   }
   ```

2. **Update Status:**
   ```
   POST http://localhost:8081/v1/call-center/complaints/status
   Headers:
   - Authorization: Bearer <YOUR_JWT_TOKEN>
   Body (JSON):
   {
     "idempotencyKey": "test-webhook-001",
     "complaintId": "CCH2024001",
     "expectedStatusCode": "101",
     "statusCode": "102",
     "description": "Testing webhook"
   }
   ```

3. **Check Results:**
   - CCH-BE log: `[INFO] Webhook notification sent successfully`
   - AI-ENGINE log: `INFO: Webhook received`
   - Telegram: Notification within <1 second! ⚡

---

#### **Option B: Using curl**

```bash
# 1. Login and get JWT
JWT=$(curl -s -X POST http://localhost:8081/v1/auth/dev/login \
  -H "Content-Type: application/json" \
  -d '{"office":"40005CC","username":"test.officer"}' \
  | jq -r '.token')

echo "JWT Token: $JWT"

# 2. Update status
curl -X POST http://localhost:8081/v1/call-center/complaints/status \
  -H "Authorization: Bearer $JWT" \
  -H "Content-Type: application/json" \
  -d '{
    "idempotencyKey": "test-'$(date +%s)'",
    "complaintId": "CCH2024001",
    "expectedStatusCode": "101",
    "statusCode": "102",
    "description": "Webhook test via curl"
  }'
```

---

## 🐛 Quick Troubleshooting

### ❌ "Webhook disabled"
**Solution:** Set `CCH_TELEGRAM_WEBHOOK_ENABLED=true` in `CCH-BE/.env`, restart

### ❌ "Connection refused"
**Solution:** Start AI-ENGINE first: `python -m uvicorn app.main:app --port 8000`

### ❌ "Invalid signature"
**Solution:** Ensure secrets match:
```bash
grep WEBHOOK_SECRET CCH-BE/.env
grep WEBHOOK_SECRET CCH-AI-ENGINE/.env
# Must be EXACTLY the same!
```

### ❌ "Complaint not found"
**Solution:** Use existing complaint ID from your database

---

## ✅ Success Indicators

1. **CCH-BE startup:** `Telegram webhook notifications enabled`
2. **Status update:** HTTP 200 response with `history_id`
3. **Webhook log:** `Webhook notification sent successfully duration_ms=<200`
4. **Telegram:** Notification received within <1 second

---

## 📊 Performance Target

- Webhook call: **<200ms**
- Telegram delivery: **<1 second total**
- Database consistency: **100%** (webhook never blocks updates)

**🎯 If you see these, WEBHOOK IS WORKING PERFECTLY!** ✨

---

Built with 💕 by Mama Anita & Sayang
