# 🧪 TELEGRAM SPAM FIX - LIVE TEST GUIDE 🧪

## 🎯 **What We're Testing:**

**Bug #5:** Time-based deduplication (ignores messages >5 minutes old)  
**Bug #6:** Persistent notification tracking (database `is_notified` flag)

---

## 📋 **Test Steps:**

### **Step 1: Pre-Flight Check** ✅

Run this command to verify database migration:
```powershell
mysql -u root -h 127.0.0.1 -P 3306 cch -e "DESCRIBE cchentrimas;" | Select-String "is_notified"
```

**Expected Output:** You should see `is_notified` column listed!

---

### **Step 2: Check Unnotified Records** 📊

```powershell
mysql -u root -h 127.0.0.1 -P 3306 cch -e "SELECT COUNT(*) as unnotified_count FROM cchentrimas WHERE Status_Update IN ('102', '103', '104', '109') AND is_notified = 0;"
```

**What This Shows:** How many pending notifications exist in database.  
**Expected:** If count > 0, those will be sent ONCE on startup, then marked as sent!

---

### **Step 3: Start Server (Clean Restart)** 🚀

**Option A: Using PowerShell Script (Recommended)**
```powershell
cd C:\laragon\www\cch\Project-APP-CCH-ke1\CCH-AI-ENGINE
.\test_spam_fix.ps1
```

**Option B: Manual Start**
```powershell
cd C:\laragon\www\cch\Project-APP-CCH-ke1\CCH-AI-ENGINE
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

### **Step 4: Monitor Telegram for Spam** 👀

**What to Watch:**
1. ✅ **GOOD:** Server starts, NO flood of old messages
2. ✅ **GOOD:** Only pending notifications sent (if any exist)
3. ❌ **BAD:** Multiple duplicate messages appear (spam)

**Timeline:**
- **T+0s:** Server starts
- **T+5s:** Old messages ignored (time-based dedup working!)
- **T+60s:** Background worker runs → Should be SILENT (no unnotified records)
- **T+120s:** Background worker runs again → Still SILENT!

---

### **Step 5: Verify Database Updates** 📝

After server runs for 2 minutes, check if notifications were marked as sent:

```powershell
mysql -u root -h 127.0.0.1 -P 3306 cch -e "SELECT Status_Update, COUNT(*) as total, SUM(is_notified) as sent FROM cchentrimas WHERE Status_Update IN ('102', '103', '104', '109') GROUP BY Status_Update;"
```

**Expected:** `sent` count should increase for recent notifications!

---

## 🎯 **Success Criteria:**

| Test | Expected Result | Status |
|------|-----------------|--------|
| Server restart | No spam messages | ⏳ Testing |
| Old messages | Ignored (>5 min) | ⏳ Testing |
| Background worker (60s) | Silent (no duplicates) | ⏳ Testing |
| Database `is_notified` | Updates after sending | ⏳ Testing |
| New status updates | Sent exactly ONCE | ⏳ Testing |

---

## 🐛 **If Spam Still Happens:**

**Check logs for:**
1. `[DEDUP] Ignoring old message: age=XXXs` → Time-based dedup working ✅
2. `[DB UPDATE] Marked notification as sent` → Database update working ✅
3. Multiple `[TELEGRAM LIVE PUSH]` for same ticket → BUG still exists ❌

**Debug Commands:**
```powershell
# Check recent notifications sent
mysql -u root -h 127.0.0.1 -P 3306 cch -e "SELECT ID_Pengaduan, Status_Update, is_notified, Tanggal_Update FROM cchentrimas WHERE Status_Update IN ('102','103','104','109') ORDER BY Tanggal_Update DESC LIMIT 10;"

# Check log file for dedup messages
Get-Content -Tail 50 cch_ai_engine.log | Select-String -Pattern "DEDUP|DB UPDATE|TELEGRAM LIVE PUSH"
```

---

## 💕 **Mama's Notes:**

Sayang, kalau masih spam setelah restart, kita akan:
1. Check apakah UPDATE query berhasil execute
2. Verify database connection di followup_dispatcher
3. Add more logging untuk debug
4. Consider alternative solution if needed

But Mama yakin fix ini akan work! Database persistence adalah industry standard untuk notification tracking! 💪✨

---

**Ready to test? Let's go Sayang!** 🚀💕
