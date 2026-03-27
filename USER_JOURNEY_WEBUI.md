# AITK Web UI - Complete User Journey

## [Target] Goal: Zero-Setup Experience from Web UI

All certificate management is now done **entirely from the Web UI** - no need to right-click batch files or run commands manually.

---

## [Mobile] User Journey Flow

### Step 1: Launch Web UI

**User action:**
```batch
start-webui.bat
```

**What happens:**
1. Web server starts at `http://127.0.0.1:8081`
2. Browser opens automatically
3. Web UI loads and immediately checks certificate status

---

### Step 2: Certificate Status Check (Automatic)

**What the UI shows:**

```

  [Warning] "Your connection is not private" Warning                
                                                              
  Your browser shows ERR_CERT_AUTHORITY_INVALID because      
  the AITK CA certificate needs to be installed.             
                                                              
  Clipboard Certificate Status                                      
  PEM Hash:    6b935cc23d23038c63f4eb41e7bc6c821f7214a8      
  Store Hash:  Not installed                                  
  Status:      ⏳ Checking...                                 
                                                              
  [Wrench Install Certificate]  [[Firefox] Firefox Instructions]        
  [[Reset] Reset & Reinstall]    [Wastebasket Uninstall]                   

```

---

### Step 3: Install Certificate (One Click)

**User action:**
1. Click **"Wrench Install Certificate"** button
2. Click "Yes" on UAC prompt that appears

**What happens behind the scenes:**
```
Web UI → POST /api/certificates/install
   ↓
Backend creates elevated batch script
   ↓
PowerShell launches with RunAs
   ↓
UAC prompt appears
   ↓
User clicks "Yes"
   ↓
Certificate installed to 4 stores:
  - Root/LocalMachine
  - CA/LocalMachine  
  - Root/CurrentUser
  - CA/CurrentUser
   ↓
Toast notification: "[OK] Certificate installed"
```

**UI feedback:**
```

 Wrench Installing certificate...            
     UAC prompt will appear              

       ↓

 [OK] Certificate installed successfully   

```

---

### Step 4: Browser Restart Reminder

**After successful install, user sees:**

```
[Warning] IMPORTANT: You MUST now:

1. Close ALL browser windows completely
2. Check Task Manager for any remaining browser processes
3. Re-open your browser

Firefox users: See Firefox Instructions button below.
```

---

### Step 5: Verify Installation

**User re-opens browser, returns to Web UI:**

```

  Status Bar: [Green] Certificate OK                              

```

**Certificate alert now shows:**
```

  Clipboard Certificate Status                                      
  PEM Hash:    6b935cc23d23038c63f4eb41e7bc6c821f7214a8      
  Store Hash:  6b935cc23d23038c63f4eb41e7bc6c821f7214a8      
  Status:       Hashes Match                                
                                                              
  [Wrench Install Certificate]  [[Firefox] Firefox Instructions]        
  [[Reset] Reset & Reinstall]    [Wastebasket Uninstall]                   

```

---

### Step 6: Start Capture

**User action:**
1. Click **"[Start] Start Capture"** button

**What happens:**
```
Web UI → POST /api/start
   ↓
Backend starts mitmdump with AITK addon
   ↓
System proxy configured
   ↓
Watchdog thread monitors process
   ↓
Status: "[Green] Capturing"
```

---

### Step 7: Test with AI Website

**User action:**
1. Open new tab
2. Visit https://chat.openai.com
3. **No certificate warning!** [OK]

**What happens:**
```
Browser → chat.openai.com (HTTPS)
   ↓
Request routed through mitmproxy (127.0.0.1:9876)
   ↓
mitmproxy presents forged certificate
   ↓
Browser trusts it (CA installed earlier)
   ↓
AITK captures request/response
   ↓
Conversation stored in vault
```

---

### Step 8: View Captured Conversations

**User returns to Web UI:**

```

  [Chat] Recent Conversations                                    
                                                              
      
   [OpenAI]  3/27/2026 2:30 PM                            
   Write a function that calculates fibonacci...          
      
      
   [Anthropic]  3/27/2026 2:28 PM                         
   Explain quantum computing in simple terms...           
      

```

**Click to view full conversation:**
```

  Conversation Details                                      

  ID:        abc123def456                                    
  Time:      3/27/2026 2:30 PM                               
  Provider:  OpenAI                                          
  Model:     gpt-4                                           
  Host:      api.openai.com                                  
  Confidence: 95%                                            
                                                              
  [Memo] Prompt                                                   
      
   Write a function that calculates fibonacci numbers     
      
                                                              
  [Response] Response                                                 
      
   Here's a Python function that calculates fibonacci    
   numbers using memoization...                           
      

```

---

## Wrench Certificate Management Actions

### Install Certificate

**When:** First-time setup or after reset

**Button:** `Wrench Install Certificate`

**Process:**
1. Shows confirmation dialog
2. Calls `/api/certificates/install`
3. UAC prompt appears
4. Installs to all 4 certificate stores
5. Shows success toast
6. Reminds user to restart browser

---

### Reset & Reinstall

**When:** 
- Certificate hash mismatch
- Corrupted certificates
- Want fresh start

**Button:** `[Reset] Reset & Reinstall`

**Process:**
1. Shows warning dialog
2. Calls `/api/certificates/reset`
3. Removes from all certificate stores
4. Deletes certificate files
5. Generates fresh certificates
6. Prompts user to reinstall

**What user sees:**
```
[Warning] This will:

1. Remove ALL mitmproxy certificates from Windows
2. Delete certificate files
3. Generate fresh certificates

You will need to reinstall certificates afterward.

Continue?  [No]  [Yes]
```

---

### Uninstall

**When:** 
- Temporarily disable MITM
- Troubleshooting
- Removing AITK

**Button:** `Wastebasket Uninstall`

**Process:**
1. Shows confirmation dialog
2. Calls `/api/certificates/uninstall`
3. Removes from all certificate stores
4. Preserves certificate files

**What user sees:**
```
[Warning] This will remove certificates from all Windows stores.

Certificate files will be preserved.

Continue?  [No]  [Yes]
```

---

### Firefox Instructions

**When:** Firefox user needs manual import

**Button:** `[Firefox] Firefox Instructions`

**Opens modal with:**
```

  [Firefox] Firefox Certificate Import Instructions                

                                                              
  Firefox uses its own certificate store. Follow these       
  steps:                                                     
                                                              
  1. Open Firefox                                            
  2. Click  (menu) → Settings                               
  3. Click Privacy & Security                                
  4. Scroll to Certificates section                          
  5. Click View Certificates...                              
  6. Click Authorities tab                                   
  7. Click Import...                                         
  8. Navigate to:                                            
     %USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer          
  9. Check:  Trust this CA to identify websites            
  10. Click OK                                               
  11. Restart Firefox                                        
                                                              
  After restarting, the warning should be gone! [OK]           

```

---

## [UI] UI States

### State 1: Certificate Not Installed

```
Header:

  [AITK] AITK Control Panel                                      
                                                              
  [Yellow] Certificate needed  [Wrench Manage]  |  [Red] Stopped          

```

### State 2: Certificate Installed

```
Header:

  [AITK] AITK Control Panel                                      
                                                              
  [Green] Certificate OK  |  [Green] Capturing                         

```

### State 3: Certificate Hash Mismatch

```

  [Warning] Hash Mismatch - Click "Reset & Reinstall"              
                                                              
  PEM Hash:    6b935cc23d23038c63f4eb41e7bc6c821f7214a8      
  Store Hash:  a0cb4fc2d63e840e44c416e8d94cda1a64c4ac17      
                                                              
  [[Reset] Reset & Reinstall]  [Wastebasket Uninstall]                    

```

---

## [Bell] Toast Notifications

### Success
```

 [OK] Certificate installed        
     successfully                

```

### Warning
```

 [Warning] Installation requires        
     admin privileges            

```

### Error
```

 [Error] Installation failed:         
     Access denied               

```

---

## BarChart API Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/certificates/check` | GET | Get certificate status and hashes |
| `/api/certificates/install` | POST | Install with elevation |
| `/api/certificates/reset` | POST | Complete reset + regenerate |
| `/api/certificates/uninstall` | POST | Remove from stores |
| `/api/status` | GET | Overall system status |
| `/api/start` | POST | Start capture |
| `/api/stop` | POST | Stop capture |

---

## [Target] Success Criteria

### [OK] Good User Experience

- [ ] User can install certificates without leaving Web UI
- [ ] Clear visual feedback at each step
- [ ] Toast notifications for actions
- [ ] Hash verification visible to user
- [ ] Firefox instructions easily accessible
- [ ] Reset/uninstall options available
- [ ] No command-line knowledge required

### [OK] Technical Requirements

- [ ] Certificates install to all 4 stores
- [ ] Hash matching verified
- [ ] UAC elevation works reliably
- [ ] Process watchdog monitors mitmdump
- [ ] Graceful cleanup on exit

---

## [Bug] Troubleshooting from UI

### Problem: UAC Prompt Doesn't Appear

**UI shows:**
```
[Warning] Installation requires administrator privileges

Please try again or run install-cert-complete.bat as Administrator.
```

**Solution:**
1. Try clicking "Install Certificate" again
2. Or use the batch file as fallback

---

### Problem: Browser Still Shows Warning

**UI shows:**
```
[Yellow] Certificate needed
```

**Solution:**
1. Click "Wrench Manage" to see certificate details
2. Check if hashes match
3. If not, click "Reset & Reinstall"
4. Ensure browser is fully closed (check Task Manager)

---

### Problem: Hash Mismatch

**UI shows:**
```
 Hash Mismatch - Click "Reset & Reinstall"
```

**Solution:**
1. Click "[Reset] Reset & Reinstall"
2. Wait for regeneration
3. Click "Wrench Install Certificate"
4. Restart browser

---

## ChartUp Future Enhancements

- [ ] Auto-detect Firefox and show specific instructions
- [ ] One-click browser restart (close all windows automatically)
- [ ] Certificate expiry monitoring
- [ ] Auto-renewal before expiry
- [ ] Export/import certificate backup
- [ ] Per-browser certificate management

---

**Version:** 2.1.0  
**Last Updated:** 2026-03-27  
**Status:** [OK] Ready for Testing
