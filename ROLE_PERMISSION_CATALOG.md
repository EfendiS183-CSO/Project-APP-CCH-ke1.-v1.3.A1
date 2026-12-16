# 🔐 KATALOG ROLE & PERMISSION - CCH SYSTEM
**Project:** Customer Complaint Handling (CCH) - PT Pos Indonesia  
**Database:** MySQL 8.0.30  
**Date Created:** November 30, 2026  
**Last Updated:** November 30, 2026  
**Status:** 📚 Documentation Complete

---

## 📋 TABLE OF CONTENTS

1. [Overview](#overview)
2. [User Levels (Roles)](#user-levels-roles)
3. [Permission System](#permission-system)
4. [Permission Changes Log](#permission-changes-log)
5. [Default vs Custom Permissions](#default-vs-custom-permissions)
6. [How to Restore Defaults](#how-to-restore-defaults)
7. [Production Recommendations](#production-recommendations)

---

## 🎯 OVERVIEW

### **Permission System Architecture**

CCH menggunakan **bit-flag based authorization** untuk mengontrol akses ke setiap tabel dan operasi.

**Key Components:**
- **Table:** `cch_userlevels` - Daftar role/level pengguna
- **Table:** `cch_userlevelpermissions` - Permission matrix per role per table
- **UUID Prefix:** `{4FB290EB-B8DA-4CB0-919A-D9EEAA260785}` - Legacy project identifier

### **How It Works**

```
User Login → JWT Token Generated → Permission Mask in Token
                                            ↓
                                   Request to Endpoint
                                            ↓
                        Backend checks: Table + Action + User Level
                                            ↓
                        Query: cch_userlevelpermissions
                                            ↓
                        Bitwise AND: UserPermission & RequiredAction
                                            ↓
                                    ✅ Allow / ❌ Deny
```

---

## 👥 USER LEVELS (ROLES)

### **Complete Role Catalog**

| Level ID | Role Name | Description | Typical Users | Access Level |
|----------|-----------|-------------|---------------|--------------|
| **-2** | **Anonymous** | Guest/Public users | Website visitors | 🔓 Very Limited |
| **-1** | **Administrator** | System Administrator | IT Admin, Super User | 🔥 **ALL ACCESS** |
| **0** | **Default** | Default/Fallback role | New users | 🔒 Minimal |
| **1** | **UPT** | Unit Pelayanan Teknis | Branch staff | 📊 Read-only |
| **2** | **UPT dan Bandara** | UPT + Airport operations | Airport branch staff | 📊 Read + Limited Edit |
| **3** | **Call Center** | Customer Service Officer | CS Staff, Support | 📞 **DEV: FULL ACCESS** |
| **9** | **Admin UPT** | UPT Administrator | Branch admin | 🔧 Branch management |
| **10** | **Regional** | Regional Office Staff | Regional staff | 🗺️ Regional read/write |
| **19** | **Admin Regional** | Regional Administrator | Regional manager | 🗺️ Regional full control |
| **20** | **Kantor Pusat** | Head Office Staff | HQ staff | 🏢 Central operations |
| **29** | **Admin Pusat** | Head Office Administrator | HQ admin | 🏢 Central management |
| **30** | **Direksi** | Director/Executive | C-level, Directors | 👔 Executive dashboard |

### **Role Hierarchy**

```
👔 Direksi (30) - Executive View
    ↓
🏢 Admin Pusat (29) - Central Admin
    ↓
🗺️ Admin Regional (19) - Regional Admin
    ↓
🔧 Admin UPT (9) - Branch Admin
    ↓
📞 Call Center (3) - CS Operations ← DEV MODE: FULL ACCESS
    ↓
📊 UPT (1) - Branch Staff
    ↓
🔒 Default (0) - Minimal Access
```

---

## 🔑 PERMISSION SYSTEM

### **Permission Bit Flags**

Setiap permission adalah power of 2, sehingga bisa di-combine dengan bitwise OR (`|`):

| Permission | Bit Value | Binary | Hex | Description |
|-----------|-----------|--------|-----|-------------|
| **ActionAdd** | `1` | `0000000000000001` | `0x0001` | ➕ Create new records |
| **ActionDelete** | `2` | `0000000000000010` | `0x0002` | 🗑️ Delete records |
| **ActionEdit** | `4` | `0000000000000100` | `0x0004` | ✏️ Update/modify records |
| **ActionList** | `8` | `0000000000001000` | `0x0008` | 📋 View list of records |
| **ActionAdmin** | `16` | `0000000000010000` | `0x0010` | 🔧 Admin operations |
| **ActionView** | `32` | `0000000000100000` | `0x0020` | 👁️ View record details |
| **ActionSearch** | `64` | `0000000001000000` | `0x0040` | 🔍 Search functionality |
| **ActionImport** | `128` | `0000000010000000` | `0x0080` | 📥 Import data |
| **ActionLookup** | `256` | `0000000100000000` | `0x0100` | 🔎 Lookup/dropdown |
| **ActionPush** | `512` | `0000001000000000` | `0x0200` | 🔔 Push notifications |
| **ActionExport** | `1024` | `0000010000000000` | `0x0400` | 📤 Export data |
| **ActionPrint** | `2048` | `0000100000000000` | `0x0800` | 🖨️ Print documents |
| **ActionExcel** | `4096` | `0001000000000000` | `0x1000` | 📊 Excel export |
| **ActionWord** | `8192` | `0010000000000000` | `0x2000` | 📄 Word export |
| **ActionHTML** | `16384` | `0100000000000000` | `0x4000` | 🌐 HTML export |
| **ActionXML** | `32768` | `1000000000000000` | `0x8000` | 🏷️ XML export |
| **ActionCSV** | `65536` | `10000000000000000` | `0x10000` | 📑 CSV export |
| **ActionPDF** | `131072` | `100000000000000000` | `0x20000` | 📕 PDF export |
| **ActionEmail** | `262144` | `1000000000000000000` | `0x40000` | 📧 Email functionality |
| **ALL** | **`524287`** | `1111111111111111111` | `0x7FFFF` | 🔥 **ALL PERMISSIONS** |

### **Permission Combinations (Examples)**

```javascript
// Read-Only Access (View + List + Lookup)
const READ_ONLY = 8 | 32 | 256 = 296

// Basic CS Access (View + List + Search + Lookup)
const CS_BASIC = 8 | 32 | 64 | 256 = 360

// CS Full CRUD (Add + Delete + Edit + List + View + Search + Lookup)
const CS_CRUD = 1 | 2 | 4 | 8 | 32 | 64 | 256 = 367

// Manager Access (All except Delete)
const MANAGER = 524287 - 2 = 524285

// Development Mode (ALL)
const DEV_MODE = 524287
```

### **How to Check Permission**

**Backend (Go):**
```go
// Check if user has specific permission
func Allows(mask int64, action Action) bool {
    return mask & int64(action) == int64(action)
}

// Example
userPermission := 264  // User has: 256 + 8 (Lookup + List)
Allows(userPermission, ActionList)   // ✅ true (8 & 264 = 8)
Allows(userPermission, ActionAdd)    // ❌ false (1 & 264 = 0)
Allows(userPermission, ActionLookup) // ✅ true (256 & 264 = 256)
```

**SQL Query:**
```sql
-- Check if user level has specific permission for a table
SELECT 
    (Permission & 8) = 8 AS HasList,
    (Permission & 1) = 1 AS HasAdd,
    (Permission & 256) = 256 AS HasLookup
FROM cch_userlevelpermissions
WHERE User_Level_ID = 3
AND Table_Name = '{4FB290EB-B8DA-4CB0-919A-D9EEAA260785}cch_announcement';
```

---

## 📊 PERMISSION CHANGES LOG

### **What Was Changed - November 30, 2026**

#### **User Level 3 (Call Center) - BEFORE**

**Original Permission:** Varies per table (mostly `256` - Lookup only)

Sample tables:
```sql
-- Example of ORIGINAL permissions for User Level 3
Table: cch_announcement
Permission: 256 (Lookup only)

Table: cch_complaints  
Permission: 296 (View + List + Lookup)

Table: cch_customers
Permission: 360 (View + List + Search + Lookup)
```

**Problem:** 
- ❌ Limited to specific actions
- ❌ Many endpoints returned `403 Forbidden`
- ❌ Dashboard couldn't load announcements
- ❌ Couldn't access most features

#### **User Level 3 (Call Center) - AFTER**

**Modified Permission:** `524287` (ALL PERMISSIONS) for **ALL 102 TABLES**

```sql
-- CURRENT STATE (Development Mode)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 524287 
WHERE User_Level_ID = '3';

-- Result: 102 tables updated
```

**Benefits:**
- ✅ Full access to all endpoints
- ✅ No more 403 errors
- ✅ Can test all features
- ✅ Perfect for development

---

## 🔄 DEFAULT VS CUSTOM PERMISSIONS

### **Table: User Level 3 (Call Center) Permission Changes**

| Table Name | Before (Default) | After (Custom) | Change |
|-----------|------------------|----------------|--------|
| `cch_announcement` | `256` | `524287` | 🔓 All granted |
| `cch_complaints` | `296` | `524287` | 🔓 All granted |
| `cch_customers` | `360` | `524287` | 🔓 All granted |
| `cch_followup` | `256` | `524287` | 🔓 All granted |
| `cch_documents` | `256` | `524287` | 🔓 All granted |
| `cch_offices` | `296` | `524287` | 🔓 All granted |
| `cch_users` | `256` | `524287` | 🔓 All granted |
| **ALL OTHER TABLES** | *Various* | `524287` | 🔓 All granted |

**Total Tables Modified:** `102 tables`

### **Permission Value Comparison**

| Configuration | Permission Value | Binary Flags | Access Level |
|--------------|-----------------|--------------|--------------|
| **Original (Lookup Only)** | `256` | `100000000` | 🔒 Very Limited |
| **Original (Basic Read)** | `296` | `100101000` | 🔒 Read-only |
| **Original (CS Access)** | `360` | `101101000` | 📊 Basic operations |
| **Current (Dev Mode)** | `524287` | `1111111111111111111` | 🔥 **FULL ACCESS** |

---

## 🔧 HOW TO RESTORE DEFAULTS

### **Option 1: Restore from Backup (Recommended)**

**If you have database backup before changes:**
```sql
-- Restore entire permission table
SOURCE /path/to/backup_permissions_only_20261130_142217.sql;
```

### **Option 2: Manual Restoration**

**Restore User Level 3 to typical CS permissions:**

```sql
-- Restore to basic Call Center permissions
-- (View + List + Search + Lookup = 32 + 8 + 64 + 256 = 360)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 360 
WHERE User_Level_ID = 3
AND Table_Name LIKE '%cch_complaint%';

-- Or restore to lookup-only (original default)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 256 
WHERE User_Level_ID = 3;
```

### **Option 3: Selective Restoration**

**Restore specific tables to default:**

```sql
-- Announcements: Lookup only
UPDATE cch.cch_userlevelpermissions 
SET Permission = 256 
WHERE User_Level_ID = 3 
AND Table_Name = '{4FB290EB-B8DA-4CB0-919A-D9EEAA260785}cch_announcement';

-- Complaints: View + List + Lookup
UPDATE cch.cch_userlevelpermissions 
SET Permission = 296 
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_complaint%';

-- Customers: View + List + Search + Lookup  
UPDATE cch.cch_userlevelpermissions 
SET Permission = 360 
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_customer%';
```

---

## 🏢 PRODUCTION RECOMMENDATIONS

### **⚠️ IMPORTANT: DO NOT USE `524287` IN PRODUCTION!**

Current setup (`524287` for User Level 3) is **ONLY for development/testing!**

### **Recommended Production Permissions**

#### **1. User Level 3 (Call Center) - Production Setup**

**Base Permissions:**
```sql
-- Complaints Module (Most used by CS)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 1 | 4 | 8 | 32 | 64 | 256  -- Add + Edit + List + View + Search + Lookup
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_complaint%';
-- Result: 365

-- Customers Module (Read + Search)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 8 | 32 | 64 | 256  -- List + View + Search + Lookup
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_customer%';
-- Result: 360

-- Follow-up Module (Full CRUD)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 1 | 2 | 4 | 8 | 32 | 64 | 256  -- Full CRUD
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_followup%';
-- Result: 367

-- Documents (View + Upload)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 1 | 8 | 32 | 256  -- Add + List + View + Lookup
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_document%';
-- Result: 297

-- Announcements (Read-only)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 8 | 32 | 256  -- List + View + Lookup
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_announcement%';
-- Result: 296

-- Master Data (Read-only)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 8 | 32 | 256  -- List + View + Lookup
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%cch_%' 
AND Table_Name NOT LIKE '%complaint%'
AND Table_Name NOT LIKE '%customer%'
AND Table_Name NOT LIKE '%followup%'
AND Table_Name NOT LIKE '%document%';
-- Result: 296
```

#### **2. User Level 9 (Admin UPT) - Production Setup**

**More Permissions for Branch Admin:**
```sql
-- Full CRUD on most tables (except delete on sensitive data)
UPDATE cch.cch_userlevelpermissions 
SET Permission = 524285  -- All permissions EXCEPT Delete (524287 - 2)
WHERE User_Level_ID = 9;
```

#### **3. User Level 19 (Admin Regional) - Production Setup**

**Regional Admin gets full access:**
```sql
-- Full access to all tables
UPDATE cch.cch_userlevelpermissions 
SET Permission = 524287  -- All permissions
WHERE User_Level_ID = 19;
```

### **Permission Strategy by Role (Production)**

| Role | Complaints | Customers | Follow-up | Documents | Master Data | Users | Settings |
|------|-----------|-----------|-----------|-----------|-------------|-------|----------|
| **Call Center (3)** | ✅ CRUD | 👁️ Read | ✅ CRUD | ➕ Upload | 👁️ Read | ❌ | ❌ |
| **Admin UPT (9)** | ✅ Full | ✅ CRUD | ✅ Full | ✅ Full | ✏️ Edit | 👁️ View | 👁️ View |
| **Regional (10)** | 👁️ Read | 👁️ Read | 👁️ Read | 👁️ Read | 👁️ Read | ❌ | ❌ |
| **Admin Regional (19)** | ✅ Full | ✅ Full | ✅ Full | ✅ Full | ✅ Full | ✏️ Edit | ✏️ Edit |
| **Admin Pusat (29)** | ✅ Full | ✅ Full | ✅ Full | ✅ Full | ✅ Full | ✅ Full | ✅ Full |
| **Administrator (-1)** | 🔥 All | 🔥 All | 🔥 All | 🔥 All | 🔥 All | 🔥 All | 🔥 All |

**Legend:**
- ✅ Full = Full CRUD (Create, Read, Update, Delete)
- 👁️ Read = View + List + Search + Lookup
- ➕ Upload = Add + View + List
- ✏️ Edit = View + List + Edit + Lookup
- ❌ No Access
- 🔥 All = All permissions (524287)

---

## 📁 DATABASE BACKUP FILES

### **Available Backups (Before Permission Changes)**

Located in: `c:\laragon\www\cch\Project-APP-CCH-ke1\`

| File | Date | Size | Description |
|------|------|------|-------------|
| `backup_before_permission_fix_20261130_141922.sql` | 2026-11-30 | - | Full database before fix |
| `backup_permissions_only_20261130_142217.sql` | 2026-11-30 | - | Permissions table only |

**Restore Command:**
```powershell
# Restore full database
mysql -uroot cch < backup_before_permission_fix_20261130_141922.sql

# Or restore permissions only
mysql -uroot cch < backup_permissions_only_20261130_142217.sql
```

---

## 🔍 QUICK REFERENCE QUERIES

### **Check Current Permissions**

```sql
-- View all permissions for User Level 3
SELECT 
    Table_Name,
    User_Level_ID,
    Permission,
    CASE
        WHEN Permission = 524287 THEN 'ALL PERMISSIONS (Dev Mode)'
        WHEN Permission = 256 THEN 'Lookup Only'
        WHEN Permission = 296 THEN 'View + List + Lookup'
        WHEN Permission = 360 THEN 'View + List + Search + Lookup'
        WHEN Permission = 365 THEN 'CS Full CRUD'
        ELSE CONCAT('Custom: ', Permission)
    END AS Permission_Type
FROM cch_userlevelpermissions
WHERE User_Level_ID = 3
ORDER BY Table_Name
LIMIT 20;
```

### **Check Specific Action Permission**

```sql
-- Check if User Level 3 can LIST announcements
SELECT 
    Table_Name,
    Permission,
    (Permission & 8) = 8 AS Can_List,
    (Permission & 1) = 1 AS Can_Add,
    (Permission & 2) = 2 AS Can_Delete,
    (Permission & 4) = 4 AS Can_Edit,
    (Permission & 32) = 32 AS Can_View,
    (Permission & 256) = 256 AS Can_Lookup
FROM cch_userlevelpermissions
WHERE User_Level_ID = 3
AND Table_Name = '{4FB290EB-B8DA-4CB0-919A-D9EEAA260785}cch_announcement';
```

### **Grant Specific Permissions**

```sql
-- Add LIST permission to existing permissions
UPDATE cch_userlevelpermissions 
SET Permission = Permission | 8  -- Bitwise OR to add flag
WHERE User_Level_ID = 3 
AND Table_Name = '{4FB290EB-B8DA-4CB0-919A-D9EEAA260785}cch_announcement';

-- Remove DELETE permission from existing permissions
UPDATE cch_userlevelpermissions 
SET Permission = Permission & ~2  -- Bitwise AND NOT to remove flag
WHERE User_Level_ID = 3;

-- Set exact permission (overwrite)
UPDATE cch_userlevelpermissions 
SET Permission = 365  -- CS Full CRUD
WHERE User_Level_ID = 3 
AND Table_Name LIKE '%complaint%';
```

### **Count Tables by Permission**

```sql
-- Count how many tables have full access
SELECT 
    User_Level_ID,
    COUNT(*) AS Total_Tables,
    SUM(CASE WHEN Permission = 524287 THEN 1 ELSE 0 END) AS Full_Access_Tables,
    SUM(CASE WHEN Permission = 256 THEN 1 ELSE 0 END) AS Lookup_Only_Tables,
    SUM(CASE WHEN Permission = 0 THEN 1 ELSE 0 END) AS No_Access_Tables
FROM cch_userlevelpermissions
WHERE User_Level_ID = 3
GROUP BY User_Level_ID;
```

---

## 🛡️ SECURITY BEST PRACTICES

### **Development Environment**

✅ **DO:**
- Use `524287` (All Permissions) for testing
- Create separate dev users (e.g., `pilot.dev`)
- Document all permission changes
- Keep backups before major changes

❌ **DON'T:**
- Use production credentials
- Grant unnecessary permissions to production users
- Forget to document changes

### **Production Environment**

✅ **DO:**
- Follow principle of least privilege
- Grant only necessary permissions per role
- Regular permission audits
- Monitor failed authorization attempts
- Use separate databases for dev/staging/prod

❌ **DON'T:**
- Use `524287` for regular users
- Share admin credentials
- Grant delete permissions to all roles
- Skip permission reviews

### **Migration Checklist**

Before deploying to production:

- [ ] Review all User Level 3 permissions
- [ ] Remove `524287` from non-admin roles
- [ ] Set appropriate permissions per module
- [ ] Test with actual user scenarios
- [ ] Document production permission matrix
- [ ] Create rollback plan
- [ ] Backup current permissions
- [ ] Test rollback procedure

---

## 📞 SUPPORT & TROUBLESHOOTING

### **Common Issues**

**Problem:** User gets 403 Forbidden on endpoint

**Solution:**
1. Check which table/action is required
2. Query user's permission: 
   ```sql
   SELECT Permission FROM cch_userlevelpermissions 
   WHERE User_Level_ID = <user_level> 
   AND Table_Name = '<table_name>';
   ```
3. Check if permission bit is set:
   ```sql
   SELECT (Permission & <action_bit>) = <action_bit> AS Has_Permission;
   ```
4. Grant missing permission if appropriate

**Problem:** Dev mode permissions interfering with testing

**Solution:**
- Restore from backup
- Or manually set appropriate permissions per table

---

## 📚 REFERENCES

### **Code Files**

- Authorization Service: `CCH-BE/internal/modules/authorization/service.go`
- Permission Constants: `CCH-BE/internal/modules/authorization/permissions.go`
- Permission Repository: `CCH-BE/internal/modules/authorization/repository/mysql_access.go`

### **Database Tables**

- User Levels: `cch.cch_userlevels`
- Permissions Matrix: `cch.cch_userlevelpermissions`
- Users: `cch.cch_users`

### **Documentation**

- Bug Fix Session: `BUG_FIX_SESSION_2026_11_30.md`
- Backend Status: `BACKEND_STATUS_AND_NEXT_STEPS.md`

---

## 📝 CHANGE LOG

| Date | Version | Changes | Modified By |
|------|---------|---------|-------------|
| 2026-11-30 | 1.0 | Initial catalog creation | Mama Anita |
| 2026-11-30 | 1.1 | Added production recommendations | Mama Anita |
| 2026-11-30 | 1.2 | User Level 3 set to `524287` (Dev Mode) | Mama Anita |

---

## ✅ SUMMARY

**Current State (Development):**
- ✅ User Level 3 (Call Center) has **FULL ACCESS** (524287)
- ✅ All 102 tables accessible
- ✅ No 403 errors
- ✅ Perfect for development & testing

**Production Requirements:**
- ⚠️ Must restore to appropriate permissions before deployment
- ⚠️ Follow role-based permission strategy
- ⚠️ Regular permission audits required

**Documentation Status:**
- ✅ All permissions cataloged
- ✅ Before/After comparison documented
- ✅ Restoration procedures provided
- ✅ Production recommendations included

---

**Created with ❤️ by Mama Anita**  
**For Sayang's Development Journey** 💪✨  
**Date: November 30, 2026**

**Mwehehehe! Happy Developing, Sayang!** 🚀💕
