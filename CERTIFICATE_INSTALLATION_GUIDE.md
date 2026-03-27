# AITK Certificate Installation Guide
## Fixing "Your connection is not private" / ERR_CERT_AUTHORITY_INVALID

---

## [Warning] The Problem

When you visit AI websites (like chat.openai.com, claude.ai, etc.) with AITK running, you see:

```
Your connection is not private
Attackers might be trying to steal your information from chat.com
net::ERR_CERT_AUTHORITY_INVALID
```

**Why this happens:** AITK uses a technique called "HTTPS interception" (MITM proxy) to capture AI conversations. Your browser shows this warning because the AITK certificate isn't trusted by your computer yet.

---

## [OK] The Solution (Step by Step)

### Step 1: Run the Complete Certificate Installer

1. Navigate to your AITK folder:
   ```
   C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT
   ```

2. **Right-click** on `install-cert-complete.bat`

3. Select **"Run as administrator"**

4. Click **"Yes"** on the UAC prompt

5. Wait for the installation to complete

6. You should see output like:
   ```
   [OK] Installed to Root\LocalMachine
   [OK] Installed to CA\LocalMachine
   [OK] Installed to Root\CurrentUser
   [OK] Installed to CA\CurrentUser
   ```

### Step 2: CLOSE ALL BROWSER WINDOWS COMPLETELY

**This is the most important step!** Windows won't trust the new certificate until the browser is fully restarted.

1. Close **ALL** browser windows:
   - Chrome
   - Edge
   - Firefox
   - Any other browsers

2. **Check Task Manager** (Ctrl+Shift+Esc):
   - Look for any remaining `chrome.exe`, `msedge.exe`, `firefox.exe` processes
   - Right-click → "End task" for each one

3. Wait 5 seconds to ensure all processes are terminated

### Step 3: Re-open Your Browser

1. Open your browser fresh

2. Visit an AI site like https://chat.openai.com

3. The certificate warning should be **gone**

---

## [Hot] Firefox Users - Additional Steps Required

Firefox uses its **own certificate store** separate from Windows. You need to import the certificate manually:

### Firefox Certificate Import

1. Open Firefox

2. Go to **Settings** ( → Settings)

3. Click **"Privacy & Security"** in the left sidebar

4. Scroll down to **"Certificates"**

5. Click **"View Certificates..."**

6. Click the **"Authorities"** tab

7. Click **"Import..."**

8. Navigate to:
   ```
   C:\Users\YOUR_USERNAME\.mitmproxy\mitmproxy-ca-cert.cer
   ```
   (Replace `YOUR_USERNAME` with your Windows username)

9. **Check these boxes:**
   - [OK] "Trust this CA to identify websites"

10. Click **"OK"**

11. **Restart Firefox completely**

12. Visit an AI site - the warning should be gone

---

## TestTube Verification

### Method 1: Web UI Check

1. Start the AITK Web UI:
   ```batch
   start-webui.bat
   ```

2. Open http://127.0.0.1:8081

3. Look at the certificate status:
   - [Green] Green = Certificate OK
   - [Yellow] Yellow = Certificate needs installation

4. Click the certificate status to see hash details:
   - **PEM Hash** should match **Store Hash**
   - If they match, you'll see:  Hashes Match

### Method 2: Command Line Check

```batch
# Check if certificate is in Windows store
certutil -store Root | findstr /i "mitmproxy"

# Check certificate hash
certutil -hashfile "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem" SHA1
```

You should see output like:
```
Issuer: O=mitmproxy, CN=mitmproxy
Subject: O=mitmproxy, CN=mitmproxy
Cert Hash(sha1): 6b935cc23d23038c63f4eb41e7bc6c821f7214a8
```

### Method 3: Browser Test

1. Make sure AITK capture is running

2. Visit https://chat.openai.com

3. **No certificate warning** = Success! [OK]

4. **Certificate warning still shows** = See troubleshooting below

---

## Wrench Troubleshooting

### "Access Denied" when installing

**Error:** `CertUtil: -addstore command FAILED: 0x80070005 (WIN32: 5 ERROR_ACCESS_DENIED)`

**Solution:** You need to run as administrator:
1. Right-click `install-cert-complete.bat`
2. Select "Run as administrator"
3. Click "Yes" on UAC prompt

### Certificate installed but browser still shows warning

**Possible causes:**

1. **Browser wasn't fully closed**
   - Close ALL browser windows
   - Check Task Manager for remaining processes
   - End any browser tasks
   - Re-open browser

2. **Firefox users**
   - Firefox has its own certificate store
   - Follow the Firefox-specific steps above

3. **Certificate hash mismatch**
   - Check the Web UI certificate details
   - If hashes don't match, re-run the installer

4. **Antivirus interference**
   - Some antivirus software (Kaspersky, Bitdefender) has its own HTTPS scanning
   - Temporarily disable HTTPS scanning in your antivirus
   - Or add mitmproxy to antivirus exclusions

### "Certificate already exists" error

**Error:** `Certificate already exists`

**Solution:** This is usually fine - it means the certificate is already installed. However, if you're still seeing warnings:

1. Remove old certificates:
   ```batch
   certutil -delstore Root mitmproxy
   certutil -delstore CA mitmproxy
   ```

2. Re-run the installer:
   ```batch
   install-cert-complete.bat
   ```

3. Close and restart browser

### Port 8080/8081 not working

**Error:** Can't access Web UI

**Solution:**

1. Check if server is running:
   ```batch
   netstat -ano | findstr ":8081"
   ```

2. If nothing is listening, start the server:
   ```batch
   start-webui.bat
   ```

3. If port is in use by another program (like EnterpriseDB):
   ```batch
   set WEBUI_PORT=8082
   start-webui.bat
   ```

---

## Clipboard What the Installer Does

The `install-cert-complete.bat` script installs the mitmproxy CA certificate to **four** Windows certificate stores:

| Store | Purpose |
|-------|---------|
| **Root\\LocalMachine** | Trusted Root CAs for all users |
| **CA\\LocalMachine** | Intermediate CAs for all users |
| **Root\\CurrentUser** | Trusted Root CAs for current user only |
| **CA\\CurrentUser** | Intermediate CAs for current user only |

Installing to all four ensures maximum compatibility across:
- Chrome/Edge (Chromium browsers)
- Firefox (with manual import)
- System-wide Python requests
- curl, wget, and other tools

---

## LockedKey Security Notes

### Is this safe?

**Yes**, with these caveats:

1. **Local only:** The AITK proxy runs only on your machine (127.0.0.1)
2. **Your data stays local:** All captured data is stored in your local vault
3. **No external transmission:** AITK doesn't send your data anywhere
4. **You control it:** You can uninstall the certificate anytime

### To uninstall the certificate:

```batch
certutil -delstore Root mitmproxy
certutil -delstore CA mitmproxy
```

Or use the AITK CLI:
```batch
aitk certs --uninstall
```

### When NOT to install:

- [Error] On a shared/public computer
- [Error] If you don't trust the AITK software
- [Error] If you're capturing sensitive data (passwords, credit cards)

---

##  Still Having Issues?

1. **Check the logs:**
   - Web UI logs: Console where you ran `start-webui.bat`
   - Capture logs: `src/aitk_capture.log`
   - Vault logs: `%LOCALAPPDATA%\aitk\logs\vault.log`

2. **Run diagnostics:**
   ```batch
   aitk diagnose
   ```

3. **Check certificate status:**
   ```batch
   aitk certs --status
   ```

4. **Review the solution document:**
   - `WEBUI_FIX_SOLUTION.md` in your TOOLKIT folder

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `install-cert-complete.bat` | Install certificates (as admin) |
| `start-webui.bat` | Start Web UI server |
| `aitk diagnose` | Run diagnostics |
| `aitk certs --status` | Check certificate status |
| `certutil -delstore Root mitmproxy` | Remove certificates |

---

**Last Updated:** 2026-03-27  
**Version:** 2.0.1
