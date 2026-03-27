# Web UI Certificate Management - Complete Implementation

## [Target] Summary

All certificate management is now done **entirely from the Web UI**. Users no longer need to right-click batch files or run commands manually.

---

## [Folder] Files Modified

### 1. `src/aitk/webui/app.py`

**New API Endpoints Added:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/certificates/install` | POST | Install certificates with elevation (UAC prompt) |
| `/api/certificates/reset` | POST | Complete reset: remove + delete + regenerate |
| `/api/certificates/uninstall` | POST | Remove from all Windows stores (keeps files) |

**Key Changes:**
```python
@app.post("/api/certificates/install")
def install_certificates():
    """Install certificates automatically with elevation."""
    cert_mgr = CertificateManager()
    
    # Ensure certificates exist
    if not cert_mgr.ensure_exists():
        return {"success": False, "message": "Failed to generate certificates"}
    
    # Install with elevation to ALL 4 stores
    success, message = cert_mgr.install_with_elevation()
    
    return {
        "success": success,
        "message": message,
        "requires_browser_restart": success,
    }

@app.post("/api/certificates/reset")
def reset_certificates():
    """Complete certificate reset - removes ALL mitmproxy certificates."""
    # 1. Remove from all 4 Windows stores
    # 2. Delete certificate files
    # 3. Generate fresh certificates
    # Returns: status of each operation
```

---

### 2. `src/aitk/cert_manager.py`

**Updated Method:** `install_with_elevation()`

**Before:** Only installed to Root store
**After:** Installs to ALL 4 stores with comprehensive batch script

```python
def install_with_elevation(self) -> Tuple[bool, str]:
    """
    Install certificate with administrator elevation to ALL required stores.
    
    Installs to:
    - Root/LocalMachine
    - CA/LocalMachine  
    - Root/CurrentUser
    - CA/CurrentUser
    """
    # Creates elevated batch script
    # Launches with PowerShell RunAs
    # Shows UAC prompt
    # User clicks "Yes"
    # Installs to all 4 stores
    # Shows pause for user to see completion
```

---

### 3. `src/aitk/webui/frontend.py`

**New UI Components:**

1. **Certificate Action Buttons:**
   ```html
   <div class="cert-actions">
       <button class="btn btn-yellow btn-sm" onclick="installCert()">
           Wrench Install Certificate
       </button>
       <button class="btn btn-outline btn-sm" onclick="showFirefoxInstructions()">
           [Firefox] Firefox Instructions
       </button>
       <button class="btn btn-danger btn-sm" onclick="confirmReset()">
           [Reset] Reset & Reinstall
       </button>
       <button class="btn btn-outline btn-sm" onclick="confirmUninstall()">
           Wastebasket Uninstall
       </button>
   </div>
   ```

2. **Toast Notifications:**
   ```javascript
   function showToast(message, type = 'info') {
       // Shows floating notification at bottom-right
       // Auto-dismisses after 5 seconds
   }
   ```

3. **New JavaScript Functions:**
   - `installCert()` - Install with elevation
   - `resetCertificates()` - Complete reset
   - `uninstallCertificates()` - Remove from stores
   - `showFirefoxInstructions()` - Modal with Firefox steps
   - `confirmReset()` - Confirmation dialog
   - `confirmUninstall()` - Confirmation dialog

**New CSS Styles:**
```css
.cert-actions { display: flex; gap: 0.5rem; }
.btn-sm { padding: 0.4rem 0.75rem; font-size: 0.8rem; }
.btn-outline { background: transparent; border: 1px solid #60a5fa; }
.btn-danger { background: #dc2626; color: #fff; }
.toast { position: fixed; bottom: 2rem; right: 2rem; }
```

---

## [UI] User Interface Changes

### Before (Old Flow)

```

  [Warning] Certificate Installation Needed                     
                                                         
  Click "Fix Automatically" or manually run:             
  certutil -addstore -f "Root" mitmproxy-ca-cert.cer    

```

**Problems:**
- Required manual command-line steps
- No clear feedback
- No reset/uninstall options
- Firefox users had to find instructions elsewhere

---

### After (New Flow)

```

  [Warning] "Your connection is not private" Warning            
                                                         
  Your browser shows ERR_CERT_AUTHORITY_INVALID because 
  the AITK CA certificate needs to be installed.         
                                                         
  1. Install Certificate: Click the button below.        
  2. Close ALL browser windows COMPLETELY.               
  3. Re-open your browser and visit an AI site.          
  4. Firefox users: See instructions button.             
                                                         
  Clipboard Certificate Status                                  
  PEM Hash:   6b935cc23d23038c63f4eb41e7bc6c821f7214a8  
  Store Hash: Not installed                               
  Status:     ⏳ Checking...                              
                                                         
  [Wrench Install Certificate]  [[Firefox] Firefox Instructions]    
  [[Reset] Reset & Reinstall]    [Wastebasket Uninstall]               

```

**Improvements:**
- [OK] All actions from Web UI
- [OK] Clear step-by-step instructions
- [OK] Visual hash verification
- [OK] Firefox instructions built-in
- [OK] Reset and uninstall options

---

## [Quick] User Journey (Complete)

### Step 1: Launch
```batch
start-webui.bat
```
→ Browser opens to `http://127.0.0.1:8081`

### Step 2: See Certificate Alert
→ UI shows certificate status and installation button

### Step 3: Click "Install Certificate"
→ Confirmation dialog → Click OK

### Step 4: UAC Prompt Appears
→ Click "Yes" to allow admin access

### Step 5: Installation Runs
→ Toast: "Wrench Installing certificate..."  
→ Toast: "[OK] Certificate installed"

### Step 6: Restart Reminder
→ Alert: "Close ALL browser windows completely"

### Step 7: Restart Browser
→ Close all windows  
→ Check Task Manager for remaining processes  
→ Re-open browser

### Step 8: Verify
→ UI shows: "[Green] Certificate OK"  
→ Hashes match: " Hashes Match"

### Step 9: Start Capture
→ Click "[Start] Start Capture"

### Step 10: Test
→ Visit https://chat.openai.com  
→ No certificate warning! [OK]

---

## Wrench Certificate Actions Reference

### Install Certificate
**Button:** `Wrench Install Certificate`

**What it does:**
1. Generates certificate if missing
2. Creates elevated batch script
3. Launches with admin privileges
4. Installs to 4 certificate stores
5. Shows success toast

**API:** `POST /api/certificates/install`

**Response:**
```json
{
  "success": true,
  "message": "Certificate installation started (UAC prompt shown)",
  "requires_browser_restart": true
}
```

---

### Reset & Reinstall
**Button:** `[Reset] Reset & Reinstall`

**What it does:**
1. Removes from all 4 stores
2. Deletes certificate files
3. Generates fresh certificates
4. Prompts user to reinstall

**API:** `POST /api/certificates/reset`

**Response:**
```json
{
  "success": true,
  "message": "Certificate reset complete. Please install new certificates.",
  "stores_cleaned": 4,
  "files_deleted": [
    "mitmproxy-ca-cert.pem",
    "mitmproxy-ca-cert.cer",
    "mitmproxy-ca-cert.p12",
    "mitmproxy-ca.pem"
  ],
  "new_certs_generated": true,
  "next_step": "install"
}
```

---

### Uninstall
**Button:** `Wastebasket Uninstall`

**What it does:**
1. Removes from all 4 stores
2. Preserves certificate files
3. Can reinstall without regeneration

**API:** `POST /api/certificates/uninstall`

**Response:**
```json
{
  "success": true,
  "message": "Certificate uninstalled from 4 stores",
  "stores_cleaned": [
    "Root\\LocalMachine",
    "CA\\LocalMachine",
    "Root\\CurrentUser",
    "CA\\CurrentUser"
  ],
  "files_preserved": true,
  "next_step": "install_or_regenerate"
}
```

---

### Firefox Instructions
**Button:** `[Firefox] Firefox Instructions`

**What it does:**
1. Opens modal dialog
2. Shows step-by-step Firefox import guide
3. Includes certificate path

**No API call** - client-side only

---

## BarChart Certificate Store Architecture

```
Windows Certificate Stores

  Local Machine (All Users)                           
   Root (Trusted Root CAs) ← mitmproxy installed   
   CA (Intermediate CAs)   ← mitmproxy installed   

  Current User (You Only)                             
   Root (Trusted Root CAs) ← mitmproxy installed   
   CA (Intermediate CAs)   ← mitmproxy installed   


Why 4 stores?
- Chrome/Edge check multiple stores
- Some apps use LocalMachine, others use CurrentUser
- Installing to all ensures maximum compatibility
```

---

## [Target] Success Metrics

| Metric | Before | After |
|--------|--------|-------|
| Steps to install | 5+ (manual commands) | 2 (click + UAC) |
| Command-line knowledge needed | Yes | No |
| Firefox instructions | External doc | Built-in modal |
| Reset option | Manual script | One button |
| Uninstall option | Manual commands | One button |
| Visual feedback | Minimal | Toast + status |
| Hash verification | Command-line only | In UI |

---

## TestTube Testing Checklist

### Certificate Installation
- [ ] Click "Install Certificate"
- [ ] UAC prompt appears
- [ ] Click "Yes"
- [ ] Toast shows success
- [ ] Restart browser
- [ ] UI shows "Certificate OK"
- [ ] Hashes match

### Certificate Reset
- [ ] Click "Reset & Reinstall"
- [ ] Confirmation dialog appears
- [ ] Click "Yes"
- [ ] Toast shows success
- [ ] Files deleted and regenerated
- [ ] Prompted to reinstall

### Certificate Uninstall
- [ ] Click "Uninstall"
- [ ] Confirmation dialog appears
- [ ] Click "Yes"
- [ ] Toast shows success
- [ ] Stores cleaned
- [ ] Files preserved

### Firefox Instructions
- [ ] Click "Firefox Instructions"
- [ ] Modal opens
- [ ] Instructions clear and complete
- [ ] Certificate path shown
- [ ] Close button works

### Browser Compatibility
- [ ] Chrome - no warning after install
- [ ] Edge - no warning after install
- [ ] Firefox - manual import works
- [ ] Brave - no warning after install

---

## [Bug] Error Handling

### UAC Denied
```
User clicks "No" on UAC prompt
→ Batch script doesn't run
→ UI shows: "[Warning] Installation requires administrator privileges"
→ Suggests trying again or using batch file
```

### Certificate Generation Failed
```
mitmdump fails to generate certs
→ UI shows: "[Error] Failed to generate certificates"
→ Suggests running mitmdump manually
```

### Store Access Denied
```
Can't write to certificate store
→ UI shows: "[Warning] Some stores couldn't be updated"
→ Lists which stores succeeded/failed
→ Suggests running as admin
```

---

## [Docs] Related Documentation

- `USER_JOURNEY_WEBUI.md` - Complete user journey flow
- `CERTIFICATE_INSTALLATION_GUIDE.md` - Detailed installation guide
- `CERTIFICATE_FIX_SUMMARY.md` - Technical summary
- `WEBUI_FIX_SOLUTION.md` - Full solution architecture

---

## [Success] Next Steps

1. **Test the complete flow:**
   - Launch Web UI
   - Install certificate from UI
   - Restart browser
   - Verify no warnings
   - Test capture

2. **Test edge cases:**
   - UAC denied
   - Hash mismatch
   - Reset and reinstall
   - Firefox manual import

3. **Gather user feedback:**
   - Is the flow clear?
   - Are instructions helpful?
   - Any confusion points?

---

**Version:** 2.1.0  
**Date:** 2026-03-27  
**Status:** [OK] Ready for Testing
