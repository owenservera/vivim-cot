

# AITK WINDOWS — COMPLETE ARCHITECTURE BLUEPRINT

---

## SECTION 1: WHY WINDOWS IS A DIFFERENT ANIMAL

```
LINUX APPROACH:
  iptables -t nat REDIRECT → mitmproxy transparent → done
  
WINDOWS HAS NONE OF THAT.

Windows has no userspace packet redirect built into its firewall.
Windows Certificate Store is a completely different beast.
Windows services, permissions, paths — all different.
Windows apps have MORE ways to bypass proxies.

But the fundamental truth hasn't changed:

  ALL TEXT → LEAVES VIA TCP → OVER TLS → TO PORT 443

We just need different plumbing to intercept it.
```

---

## SECTION 2: THE WINDOWS INTERCEPTION STACK

```
On Linux we used:     iptables REDIRECT → mitmproxy transparent mode
On Windows we use:    WinDivert driver  → mitmproxy transparent mode

WinDivert is the Windows equivalent of iptables.
It's a signed kernel driver that intercepts packets at the 
network layer. Open source. Actively maintained. Used by 
Wireshark, GoodbyeDPI, Clumsy, and many security tools.

It gives us the EXACT same capability:
"Grab every outbound TCP packet to port 443, 
 redirect it to a local port where mitmproxy is listening."
```

### THE COMPLETE WINDOWS STACK

```

                         WINDOWS MACHINE                                
                                                                        
          
   Chrome      Edge        Python      VS Code / Cursor /     
   ChatGPT     Copilot     SDK         JetBrains / Any App    
          
                                                                     
                                                                     
     
                WINDOWS TCP/IP STACK (Winsock / AFD)                  
     
                                                                       
                                                                       
     
       LAYER 1: WinDivert DRIVER (kernel-mode packet intercept)      
                                                                      
       Filter: "outbound and tcp.DstPort == 443"                     
       Action: Redirect to 127.0.0.1:9876                           
       Exclusion: Packets from mitmproxy PID (prevent loops)         
                                                                      
       Also blocks: UDP 443 (QUIC) → forces TCP fallback             
     
                                                                       
                                                                       
     
       LAYER 2: mitmproxy (transparent mode, listening :9876)        
                                                                      
       Decrypts TLS using local CA cert                              
       Our Python addon classifies + extracts AI text                
       Re-encrypts and forwards to real destination                  
     
                                                                       
                                                                       
     
       LAYER 3: CLASSIFIER + WEB UI DETECTOR                        
                                                                      
       Identical Python code to Linux version                        
       API classifier + Web UI classifier                            
       Provider-agnostic structural detection                        
     
                                                                       
                                                                       
     
       LAYER 4: VAULT (SQLite, stored in %LOCALAPPDATA%\aitk\)      
                                                                      
       Same schema as Linux. Same FTS. Same queries.                 
     
                                                                        
     
       LAYER 5: WINDOWS SERVICE (runs everything at boot)            
       + WATCHDOG (tears down WinDivert if proxy dies)               
     
                                                                        
     
       LAYER 6: CLI + CHAT AGENT (aitk.exe / aitk chat)             
       + DIAGNOSTICS ENGINE                                          
     
                                                                        

                               
                               
                         
                          INTERNET  
                         
```

---

## SECTION 3: COMPONENT-BY-COMPONENT ARCHITECTURE

### COMPONENT A: THE REDIRECTOR (WinDivert Layer)

```
PURPOSE:
  Force ALL outbound HTTPS traffic through our proxy.
  No app can bypass this — it operates at kernel level.

TECHNOLOGY:
  WinDivert 2.x — signed kernel driver + user-mode library
  Python bindings: pydivert (pip installable)
  
WHAT IT DOES:
  1. Loads the WinDivert driver (requires Administrator)
  2. Opens a capture handle with filter:
     "outbound and tcp.DstPort == 443 and ip"
  3. For each captured packet:
     - Records the ORIGINAL destination IP and port
     - Rewrites destination to 127.0.0.1:9876 (proxy port)
     - Stores the original-dest mapping (needed for transparent proxy)
     - Re-injects the modified packet
  4. Also captures/drops UDP 443 (QUIC block)
  
  Separately, it must EXCLUDE packets originating from the 
  mitmproxy process itself to prevent infinite loops.
  
  WinDivert can filter by process ID, which is cleaner than
  Linux's UID-based iptables filtering.

LOOP PREVENTION STRATEGY:
  Option A: Filter by PID
    "outbound and tcp.DstPort == 443 and processId != <MITM_PID>"
    WinDivert 2.x supports process ID filtering natively.
    
  Option B: Filter by source port
    mitmproxy binds its outbound connections from a known port range.
    Exclude that range.
    
  Option A is preferred — cleaner and foolproof.

FAILSAFE:
  If the redirector process dies, the WinDivert driver handle 
  closes automatically, and ALL filtering stops. Traffic flows
  normally. This is the OPPOSITE of the Linux problem where
  iptables rules persist after proxy death.
  
  On Windows, WinDivert is inherently safe: driver unloads 
  when no handles are open. No "stuck firewall" scenario.

ALTERNATIVE FOR MVP:
  For a simpler MVP that doesn't need WinDivert:
  
  Use Windows system proxy settings + Windows Firewall enforcement:
  1. Set system proxy to 127.0.0.1:9876
  2. Add Windows Firewall rule: BLOCK all outbound TCP 443 
     EXCEPT from mitmproxy.exe
  3. mitmproxy runs in regular (non-transparent) proxy mode
  
  This is simpler but some apps ignore the system proxy.
  The MVP validates everything EXCEPT the interception layer,
  which can be upgraded to WinDivert later.
```

### COMPONENT B: CERTIFICATE INSTALLATION

```
PURPOSE:
  Install mitmproxy's CA certificate into every trust store
  on Windows so no application rejects the proxy.

WINDOWS CERTIFICATE STORES (there are fewer than Linux, but trickier):

  
    STORE                       USED BY                            
  
   Windows Certificate Store    Edge, Chrome, .NET, PowerShell,   
   (certlm.msc / certmgr)      WinHTTP, most Windows apps        
   Location: LocalMachine\Root                                     
  
   Firefox NSS Store            Firefox only                      
   (cert9.db in profile dir)    Firefox ignores Windows store!    
  
   Java cacerts keystore        JetBrains IDEs, Java apps         
   (JAVA_HOME\lib\security\)                                       
  
   Python certifi bundle        Python requests, httpx, aiohttp   
   (Lib\site-packages\certifi)  openai SDK, anthropic SDK         
  
   Node.js                      Node apps, Electron apps          
   (NODE_EXTRA_CA_CERTS env)    VS Code, Cursor, Slack            
  
   Git for Windows              git, GitHub CLI                   
   (GIT_SSL_CAINFO or config)                                      
  

INSTALLATION METHOD FOR EACH:

  1. WINDOWS CERTIFICATE STORE
     Command: certutil -addstore -f "Root" mitmproxy-ca-cert.cer
     This is the single most important one. Covers Chrome, Edge,
     all .NET apps, PowerShell, and anything using WinHTTP/SChannel.
     Requires Administrator.
     
  2. FIREFOX
     Must find all Firefox profiles and inject cert.
     Method A: Use certutil.exe from NSS tools (different from Windows certutil!)
       Download nss-tools, run:
       certutil -A -n "AITK" -t "TC,," -i ca-cert.pem -d "profile_dir"
     Method B: Set Firefox policy via registry or policies.json:
       Create: %ProgramFiles%\Mozilla Firefox\distribution\policies.json
       Content: {"policies":{"Certificates":{"ImportEnterpriseRoots":true}}}
       This makes Firefox trust the Windows certificate store.
       METHOD B IS STRONGLY PREFERRED — one file, covers all profiles.
     
  3. JAVA
     Find all Java installations, run:
       keytool -importcert -noprompt -trustcacerts 
         -alias aitk-ca -file ca-cert.pem 
         -keystore "JAVA_HOME\lib\security\cacerts" 
         -storepass changeit
     Search common locations:
       C:\Program Files\Java\*
       C:\Program Files\Eclipse Adoptium\*
       C:\Program Files\Microsoft\*  (MS builds of OpenJDK)
       %LOCALAPPDATA%\Programs\*
     
  4. PYTHON certifi
     Find all Python installations and their certifi bundles.
     Search: where python, py -0p
     For each: python -c "import certifi; print(certifi.where())"
     Append CA cert to each bundle.
     
     ALSO set environment variable as backup:
       REQUESTS_CA_BUNDLE=path\to\ca-cert.pem
       SSL_CERT_FILE=path\to\ca-cert.pem
     Set as System environment variables (persistent across reboots).
     
  5. NODE.JS
     Set System environment variable:
       NODE_EXTRA_CA_CERTS=path\to\ca-cert.pem
     This covers ALL Node.js apps including Electron-based apps
     (VS Code, Cursor, Slack, Discord, etc.)
     
     DO NOT set NODE_TLS_REJECT_UNAUTHORIZED=0 (security risk).
     
  6. GIT
     git config --system http.sslCAInfo "path\to\ca-cert.pem"
     Or set GIT_SSL_CAINFO environment variable.

AUTOMATION:
  All of the above can be done in a single PowerShell script
  running as Administrator. Zero user interaction needed.
```

### COMPONENT C: THE PROXY (mitmproxy)

```
PURPOSE:
  TLS interception, traffic inspection, addon hosting.
  Identical role to Linux version.

WINDOWS-SPECIFIC CONSIDERATIONS:

  1. INSTALLATION
     mitmproxy installs via pip on Windows: pip install mitmproxy
     Alternatively, download the standalone Windows binary from
     mitmproxy.org (single .exe, no Python needed).
     
     The standalone binary is preferred for the MVP because:
     - No Python dependency conflicts
     - Single file deployment
     - Known-good version
     
     However, our addon (classifier, vault) needs Python.
     So the architecture is:
     
     Option A: Install Python + pip install mitmproxy + our code
     Option B: Standalone mitmproxy binary + embedded Python for addon
     
     RECOMMENDATION: Option A for MVP. Package as single installer later.

  2. TRANSPARENT MODE ON WINDOWS
     mitmproxy supports --mode transparent on Windows BUT requires
     that the original destination is recoverable. With WinDivert
     doing the redirect, we need a way to tell mitmproxy where
     the packet was originally going.
     
     mitmproxy's Windows transparent mode uses the redirect 
     information from the Windows Filtering Platform. WinDivert
     operates at a lower level, so we need a bridge.
     
     RECOMMENDED APPROACH:
     Instead of transparent mode, use mitmproxy's "reverse proxy" 
     or "upstream" mode combined with our WinDivert redirector 
     that handles the destination rewriting at packet level.
     
     SIMPLEST APPROACH FOR MVP:
     Use --mode regular (standard proxy mode) and set it as 
     system proxy. Upgrade to WinDivert-based transparent later.
     
  3. ADDON LOADING
     Same as Linux: mitmdump -s proxy_addon.py
     Python path must include our classifier.py, vault.py, etc.
     Set PYTHONPATH to our install directory.

  4. STREAMING
     Same consideration as Linux. Use stream_large_bodies=0
     to buffer complete responses. No Windows-specific issues.

  5. PROCESS MANAGEMENT
     mitmproxy runs as a long-lived process.
     Managed by our Windows Service wrapper.
     Stdout/stderr redirected to log file.
```

### COMPONENT D: THE CLASSIFIER + VAULT

```
PURPOSE:
  Identical to Linux. 100% shared Python code.
  
WINDOWS-SPECIFIC:
  Only difference is file paths.
  
  VAULT LOCATION:   %LOCALAPPDATA%\aitk\vault.db
  CONFIG LOCATION:   %LOCALAPPDATA%\aitk\config.json
  LOG LOCATION:      %LOCALAPPDATA%\aitk\logs\
  CA CERT COPY:      %LOCALAPPDATA%\aitk\ca-cert.pem
  
  In Python:
    from pathlib import Path
    import os
    DATA_DIR = Path(os.environ['LOCALAPPDATA']) / 'aitk'
    
  SQLite works identically on Windows. No changes needed.
  FTS5 is included in Python's sqlite3 module on Windows.
  WAL mode works on Windows (NTFS supports the needed locking).
```

### COMPONENT E: WINDOWS SERVICE + WATCHDOG

```
PURPOSE:
  Keep the proxy and redirector running at all times.
  Auto-start on boot. Restart on crash. Safe teardown.

ARCHITECTURE:

  
    WINDOWS SERVICE: "AITK Capture Service"                 
                                                             
    Manages two child processes:                             
                                                             
          
      mitmdump.exe            WinDivert Redirector       
      (proxy + addon)         (packet redirect)           
      Port 9876                Captures TCP 443           
          
                                                            
                                                            
      
      WATCHDOG LOOP (inside the service)                    
                                                            
      Every 3 seconds:                                      
        - Is mitmdump alive? If not → restart               
        - Is redirector alive? If not → restart             
        - If either fails 5x → stop both, log error        
        - Health: can we connect to proxy port?             
                                                            
      On service STOP:                                      
        - Kill redirector first (restores normal traffic)   
        - Kill proxy                                        
        - Clean exit                                        
      
  

IMPLEMENTATION OPTIONS:

  Option A: NSSM (Non-Sucking Service Manager)
    Third-party tool that wraps any .exe as a Windows Service.
    nssm install AITK "C:\aitk\start.bat"
    Pro: Dead simple, battle-tested, open source
    Con: Extra dependency
    
  Option B: Python win32serviceutil
    Use pywin32 library to create a native Windows Service in Python.
    Pro: No extra dependencies beyond pywin32
    Con: More code to write
    
  Option C: sc.exe + wrapper batch script
    Use Windows built-in sc.exe to register a service.
    Pro: No dependencies
    Con: Limited service management features
    
  RECOMMENDATION FOR MVP: 
    Option A (NSSM). It's 300KB, well-tested, and used by 
    thousands of production Windows deployments. Removes all
    complexity of Windows service management.
    
  RECOMMENDATION FOR PRODUCTION:
    Option B (pywin32). Proper Python service with full control.
    Package with PyInstaller into a single .exe.

SAFETY PROPERTY:
  On Windows with WinDivert, the safety story is BETTER than Linux:
  
  Linux:   iptables rules persist after proxy death → internet breaks
  Windows: WinDivert handles close when process dies → traffic restored
  
  WinDivert is inherently safe. When our redirector process 
  terminates (crash or intentional), the driver filter is 
  automatically removed. Traffic flows normally. No stuck state.
```

### COMPONENT F: QUIC / DNS / BYPASS PREVENTION

```
PURPOSE:
  Block all ways traffic can bypass the proxy on Windows.

QUIC BLOCKING:
  Windows Firewall (netsh):
    netsh advfirewall firewall add rule name="AITK Block QUIC" ^
      dir=out protocol=udp localport=any remoteport=443 ^
      action=block
  
  Or via WinDivert (same redirector process):
    Filter: "outbound and udp.DstPort == 443"
    Action: DROP
    
  This forces Chrome, Edge, and all browsers to fall back 
  to TCP, which goes through our proxy. Zero user impact.

DNS-OVER-HTTPS BLOCKING:
  Chrome/Edge: Registry policy
    HKLM\SOFTWARE\Policies\Google\Chrome
      DnsOverHttpsMode = "off"
      BuiltInDnsClientEnabled = 0 (DWORD)
    
    HKLM\SOFTWARE\Policies\Microsoft\Edge  
      DnsOverHttpsMode = "off"
      BuiltInDnsClientEnabled = 0 (DWORD)
  
  Firefox: policies.json (same file as cert import)
    "DNSOverHTTPS": {"Enabled": false}

  System-wide: Block known DoH IPs via Windows Firewall
    Same concept as Linux — block 1.1.1.1, 8.8.8.8 etc. on 443

WINDOWS DEFENDER / SMARTSCREEN:
  Our installer and binaries won't be signed initially.
  Windows will show SmartScreen warnings.
  
  For MVP: User right-clicks → "Run anyway" 
  For production: Sign with a code signing certificate.
  
  Can also add exclusions:
    Add-MpPreference -ExclusionPath "C:\aitk"
```

### COMPONENT G: CLI + CHAT AGENT

```
PURPOSE:
  User interface. Identical to Linux version.
  
WINDOWS-SPECIFIC:

  1. ENTRY POINT
     Create aitk.bat and/or aitk.exe wrapper that:
     - Adds Python to PATH
     - Sets PYTHONPATH to install dir
     - Launches the appropriate command
     
     For MVP: aitk.bat batch file
     For production: PyInstaller .exe with embedded Python
     
  2. TERMINAL
     Windows Terminal (modern) supports full ANSI colors.
     Legacy cmd.exe has partial support (Windows 10+).
     PowerShell supports ANSI.
     
     Our TerminalUI class already handles color detection 
     via sys.stdout.isatty(). No changes needed.
     
  3. READLINE
     Python's readline module doesn't exist on Windows.
     Use pyreadline3 (pip install pyreadline3) as drop-in.
     Or use prompt_toolkit for a richer experience.
     
     MVP: Basic input() with no history
     Production: prompt_toolkit with autocomplete
     
  4. ADMIN COMMANDS
     "aitk start" and "aitk stop" need Administrator.
     Check if running as admin, if not, re-launch elevated:
       import ctypes
       if not ctypes.windll.shell32.IsUserAnAdmin():
           # Re-launch with ShellExecuteW(..., "runas", ...)
     
  5. CHAT AGENT AI BACKEND
     Same as Linux. Uses environment variables:
       AITK_AI_URL, AITK_AI_KEY, AITK_AI_MODEL
     Falls back to:
       OPENAI_API_KEY, ANTHROPIC_API_KEY, DEEPSEEK_API_KEY
```

---

## SECTION 4: FILE AND DIRECTORY LAYOUT

```
C:\aitk\                              ← Install directory
 aitk.bat                          ← CLI entry point
 aitk.ps1                          ← PowerShell CLI entry point
 install.ps1                       ← Installer (PowerShell)
 uninstall.ps1                     ← Clean uninstaller

 bin\
    mitmdump.exe                  ← mitmproxy binary
    WinDivert.dll                 ← WinDivert library
    WinDivert64.sys               ← WinDivert kernel driver
    nssm.exe                      ← Service manager (MVP)

 python\                           ← Embedded Python (production)
    python.exe                    ← Or use system Python (MVP)

 src\
    proxy_addon.py                ← mitmproxy addon (shared with Linux)
    classifier.py                 ← AI traffic classifier (shared)
    classifier_webui.py           ← Web UI classifier (shared)
    vault.py                      ← SQLite storage (shared, path differs)
    diagnostics.py                ← Diagnostic engine (shared + Windows tests)
    chat_agent.py                 ← Chat interface (shared)
    redirector.py                 ← WinDivert packet redirector (Windows-only)
    service.py                    ← Windows Service wrapper (Windows-only)
    cert_installer.py             ← Certificate installer (Windows-only)

 certs\
    mitmproxy-ca-cert.pem         ← CA cert (PEM format)
    mitmproxy-ca-cert.cer         ← CA cert (DER format, for Windows)

 config\
     config.json                   ← User configuration

%LOCALAPPDATA%\aitk\                  ← User data directory
 vault.db                          ← Conversation database
 logs\
    proxy.log                     ← mitmproxy output
    redirector.log                ← WinDivert redirector output
    service.log                   ← Service wrapper output
    install.log                   ← Installation log
 chat_history                      ← CLI command history
 diagnostics\
     last_report.json              ← Last diagnostic run
```

---

## SECTION 5: INSTALLATION FLOW

```
WHAT THE USER DOES:
  1. Downloads install.ps1 (or .bat that launches it)
  2. Right-clicks → "Run as Administrator"
  
THAT'S IT. EVERYTHING BELOW IS AUTOMATED.


                    INSTALLATION SEQUENCE                          
                                                                  
  STEP 1: PREFLIGHT CHECKS                                       
   Verify running as Administrator                             
   Verify Windows version (10+ required for ANSI, WinDivert)  
   Verify disk space (need ~500MB)                             
   Check if Python installed (install if not)                  
   Check if any antivirus will interfere (warn user)           
                                                                  
  STEP 2: CREATE DIRECTORY STRUCTURE                              
   Create C:\aitk\ and subdirectories                         
   Create %LOCALAPPDATA%\aitk\ for user data                  
   Set permissions (admin read/write, user read for data)      
                                                                  
  STEP 3: INSTALL PYTHON (if needed)                              
   Download Python 3.11+ embeddable package (no MSI needed)    
     URL: python.org/ftp/python/3.x.x/python-3.x.x-embed-amd64.zip
   Extract to C:\aitk\python\                                 
   Download get-pip.py, install pip                            
   pip install mitmproxy pydivert pyreadline3                  
      (pydivert = Python bindings for WinDivert)                  
                                                                  
  STEP 4: INSTALL WINDIVERT                                       
   Download WinDivert 2.x from reqrypt.org/windivert.html     
   Extract WinDivert.dll + WinDivert64.sys to C:\aitk\bin\    
   Driver is loaded on-demand (no separate install step)       
   First load requires Admin (we're already Admin)             
                                                                  
  STEP 5: GENERATE CA CERTIFICATE                                 
   Run mitmdump briefly to generate CA cert                    
     mitmdump --set confdir=C:\aitk\certs -p 0                  
     (exits after generating, takes <1 second)                   
   Convert PEM to DER for Windows cert store                   
                                                                  
  STEP 6: INSTALL CA CERTIFICATE (ALL STORES)                     
   Windows Certificate Store:                                  
     certutil -addstore -f "Root" C:\aitk\certs\ca-cert.cer    
                                                                 
   Firefox (policy-based, no profile hunting):                 
     Create policies.json in Firefox install directory           
     {"policies":{                                               
       "Certificates":{"ImportEnterpriseRoots":true},            
       "DNSOverHTTPS":{"Enabled":false}                          
     }}                                                          
                                                                 
   Python certifi:                                             
     For each Python installation found:                         
       Append CA to certifi's cacert.pem                         
                                                                 
   Java (if found):                                            
     For each JAVA_HOME:                                         
       keytool -importcert ... into cacerts                      
                                                                 
   Environment Variables (System-level, persistent):           
     SSL_CERT_FILE = C:\aitk\certs\mitmproxy-ca-cert.pem       
     REQUESTS_CA_BUNDLE = (same)                                 
     NODE_EXTRA_CA_CERTS = (same)                                
     CURL_CA_BUNDLE = (same)                                     
     PIP_CERT = (same)                                           
     GIT_SSL_CAINFO = (same)                                     
                                                                 
   Git for Windows (if found):                                 
      git config --system http.sslCAInfo "path\to\ca.pem"        
                                                                  
  STEP 7: CONFIGURE BROWSER POLICIES                              
   Chrome: Registry                                            
     HKLM\SOFTWARE\Policies\Google\Chrome                       
       DnsOverHttpsMode = "off"                                  
       BuiltInDnsClientEnabled = 0                               
       QuicAllowed = 0    ← Chrome-specific QUIC disable!        
                                                                 
   Edge: Registry                                              
     HKLM\SOFTWARE\Policies\Microsoft\Edge                      
       (same keys as Chrome)                                     
                                                                 
   Brave, Vivaldi, etc.: Same Chromium policy keys             
      (different registry paths)                                  
                                                                  
  STEP 8: BLOCK QUIC (UDP 443)                                   
   Windows Firewall rule:                                      
     netsh advfirewall firewall add rule                         
       name="AITK Block QUIC"                                    
       dir=out protocol=udp remoteport=443 action=block          
                                                                 
   ALSO set Chrome policy QuicAllowed=0 (belt and suspenders)  
                                                                  
  STEP 9: INSTALL PYTHON SOURCE FILES                             
   Copy all .py files to C:\aitk\src\                         
   Verify imports work                                         
                                                                  
  STEP 10: INSTALL WINDOWS SERVICE                                
   Download NSSM to C:\aitk\bin\                              
   nssm install AITK C:\aitk\python\python.exe               
       C:\aitk\src\service.py                                    
   nssm set AITK AppDirectory C:\aitk                         
   nssm set AITK Start SERVICE_AUTO_START                     
   nssm set AITK AppStdout C:\aitk\logs\service.log          
   nssm set AITK AppStderr C:\aitk\logs\service.log          
   nssm set AITK AppExit Default Restart                      
                                                                  
  STEP 11: CREATE CLI ENTRY POINT                                
   Create aitk.bat in C:\aitk\ (calls Python with args)       
   Add C:\aitk\ to System PATH                                
   Verify: open new cmd, type "aitk status"                   
                                                                  
  STEP 12: START SERVICE                                          
   nssm start AITK                                             
   Wait 3 seconds                                              
   Verify proxy is listening on port 9876                      
   Verify redirector/proxy settings are active                 
   Run quick diagnostic                                        
                                                                  
  STEP 13: VERIFY END-TO-END                                     
   Send test HTTPS request through the proxy                   
   Verify it was captured in vault.db                          
   Report success                                              
                                                                  
  TOTAL USER ACTIONS: 1 (right-click → Run as Administrator)     
  TOTAL TIME: ~2-3 minutes                                        
  REBOOTS REQUIRED: 0                                             

```

---

## SECTION 6: MVP DEFINITION

```
The MVP has ONE goal:
  Prove the full pipeline works on Windows with minimal complexity.

MVP SCOPE:
  [OK] Included                          [Error] Deferred
               
  System proxy mode                    WinDivert transparent mode
  mitmproxy regular mode               Kernel-level interception
  Windows cert store install           Firefox/Java/certifi auto-install
  API traffic classifier               Web UI classifier (chatgpt.com etc.)
  SQLite vault storage                 Full diagnostic engine
  Basic CLI (recent/show/search)       Chat agent with AI backend
  Manual start/stop                    Windows Service auto-start
  PowerShell installer                 MSI/EXE package
  Windows Firewall QUIC block          WinDivert QUIC block
  Chrome/Edge DoH policy               All browser policies
  Environment variables for CA         pip upgrade watcher
```

### MVP ARCHITECTURE (Simplified)

```

                    MVP ARCHITECTURE                             
                                                                
                          
   Chrome      Python      Any app                      
   (ChatGPT)   (SDK)       (curl)                       
                          
                                                             
           System proxy setting: 127.0.0.1:9876               
                                                             
                                                             
       
    mitmproxy (regular proxy mode, port 9876)                
    + proxy_addon.py (classifier + vault)                    
       
                                                               
                                                               
       
    Windows Firewall: BLOCK outbound 443 except proxy        
    (ensures apps that ignore proxy can't bypass)            
       
                                                                
  %LOCALAPPDATA%\aitk\vault.db  ← All captured data            
                                                                


WHY THIS WORKS FOR MVP:
  - Chrome/Edge respect system proxy settings
  - Python requests respects HTTP_PROXY/HTTPS_PROXY env vars
  - curl respects proxy env vars
  - Windows Firewall blocks any app that tries to bypass
  
WHY WE UPGRADE LATER:
  - Some Electron apps ignore system proxy
  - UWP/Windows Store apps may not respect proxy
  - WinDivert catches EVERYTHING at kernel level
```

### MVP TEST PLAN

```
TEST 1: INSTALLATION
  Action:  Run install.ps1 as Administrator
  Verify:  
     No errors in output
     C:\aitk\ directory exists with all files
     %LOCALAPPDATA%\aitk\ exists
     CA cert in Windows cert store (certutil -store Root | findstr AITK)
     System proxy set to 127.0.0.1:9876
     Environment variables set (echo %SSL_CERT_FILE%)
     Chrome policy in registry
     QUIC firewall rule exists

TEST 2: PROXY RUNNING
  Action:  aitk status
  Verify:
     Reports proxy as active
     Port 9876 is listening (Test-NetConnection 127.0.0.1 -Port 9876)

TEST 3: BASIC HTTPS WORKS
  Action:  Open Chrome, browse to https://www.google.com
  Verify:
     Page loads normally
     Certificate shows mitmproxy CA in chain (click padlock → cert)

TEST 4: OPENAI API CAPTURE
  Action:  Run this in Python:
           import openai
           client = openai.OpenAI(api_key="sk-test-...")
           client.chat.completions.create(
             model="gpt-4o-mini",
             messages=[{"role":"user","content":"MVP test message"}]
           )
  Verify:
     API call succeeds (or gets auth error — either is fine)
     aitk recent shows the captured conversation
     Prompt text contains "MVP test message"

TEST 5: CHATGPT WEB CAPTURE
  Action:  Open chatgpt.com in Chrome, send a message
  Verify:
     Message sends and response appears normally
     aitk recent shows the conversation
     Prompt text matches what was typed

TEST 6: SEARCH
  Action:  aitk search "MVP test"
  Verify:
     Returns the test conversation from Test 4 or 5

TEST 7: CLAUDE API CAPTURE
  Action:  Use Anthropic Python SDK to send a message
  Verify:
     Captured in vault with provider=Anthropic

TEST 8: MULTIPLE PROVIDERS
  Action:  Send messages to OpenAI, Anthropic, and DeepSeek
  Verify:
     aitk providers shows all three
     Each has correct provider label

TEST 9: FIREWALL ENFORCEMENT
  Action:  Set proxy to nothing (remove system proxy)
           Try curl https://api.openai.com
  Verify:
     Connection fails (blocked by Windows Firewall)
     Re-enable proxy → works again

TEST 10: SHUTDOWN CLEAN
  Action:  aitk stop
  Verify:
     Proxy stops
     System proxy removed (or set to direct)
     Firewall rules removed
     Normal internet restored
```

---

## SECTION 7: WINDOWS-SPECIFIC DIAGNOSTIC TESTS

```
In addition to all diagnostic tests from the Linux version,
the Windows version needs these platform-specific tests:

WINDOWS DIAGNOSTIC TESTS:

  W1: SYSTEM PROXY CONFIGURED
      Check: Registry HKCU\Software\Microsoft\Windows\CurrentVersion
             \Internet Settings → ProxyServer, ProxyEnable
      Pass:  ProxyServer = "127.0.0.1:9876" AND ProxyEnable = 1
      
  W2: WINDOWS FIREWALL RULES
      Check: netsh advfirewall firewall show rule name="AITK*"
      Pass:  QUIC block rule exists, bypass-block rule exists
      
  W3: WINDOWS CERT STORE
      Check: certutil -store Root | find "AITK" or "mitmproxy"
      Pass:  CA cert present in Trusted Root store
      
  W4: CHROME POLICIES
      Check: Registry HKLM\SOFTWARE\Policies\Google\Chrome
      Pass:  DnsOverHttpsMode = "off", QuicAllowed = 0
      
  W5: EDGE POLICIES
      Check: Registry HKLM\SOFTWARE\Policies\Microsoft\Edge
      Pass:  Same as Chrome
      
  W6: FIREFOX POLICY
      Check: policies.json exists in Firefox install directory
      Pass:  ImportEnterpriseRoots = true
      
  W7: PROXY BYPASS LIST
      Check: Registry ProxyOverride
      Pass:  Should only contain local addresses, not AI domains
      
  W8: UWP/STORE APP PROXY
      Check: UWP apps use a separate proxy setting
      Method: CheckNetIsolation.exe 
      Note:  UWP apps may need loopback exemption to reach 
             localhost proxy. Run:
             CheckNetIsolation LoopbackExempt -a -n="*"
      
  W9: WINDIVERT DRIVER (when upgraded from MVP)
      Check: sc query WinDivert
      Pass:  Service exists and is running
      
  W10: ANTIVIRUS INTERFERENCE
       Check: Is mitmproxy being quarantined?
       Method: Check Windows Security exclusions
       Note:  Some AV flags mitmproxy as a "hacking tool"
       Fix:   Add exclusion for C:\aitk\
       
  W11: WINDOWS DEFENDER SMARTSCREEN
       Check: Was installer blocked?
       Note:  Informational only
       
  W12: PYTHON IN PATH
       Check: where python / where mitmdump
       Pass:  Both found and correct versions
       
  W13: SERVICE STATUS
       Check: sc query AITK
       Pass:  Running, Start type = Auto
```

---

## SECTION 8: UPGRADE PATH FROM MVP TO FULL

```
MVP → FULL is a sequence of incremental upgrades.
Each upgrade is independent and can be applied separately.

UPGRADE 1: WinDivert Transparent Interception

  Replace: System proxy + firewall enforcement
  With:    WinDivert kernel-level packet redirect
  Benefit: Catches ALL apps including those that ignore proxy
  Effort:  Write redirector.py (~200 lines using pydivert)
  Test:    Run app that ignores system proxy, verify capture

UPGRADE 2: Web UI Classifier

  Add:     classifier_webui.py (already designed)
  Benefit: Capture ChatGPT, Claude, Gemini web conversations
  Effort:  Integrate into proxy_addon.py
  Test:    Use chatgpt.com in browser, verify capture

UPGRADE 3: Windows Service

  Replace: Manual start/stop
  With:    Auto-start Windows Service via NSSM or pywin32
  Benefit: Survives reboots, auto-restarts on crash
  Effort:  NSSM config (5 minutes) or pywin32 service (2 hours)
  Test:    Reboot machine, verify capture resumes

UPGRADE 4: Chat Agent with AI Backend

  Add:     Full chat_agent.py with debug session support
  Benefit: Natural language queries, AI-powered debugging
  Effort:  Port from Linux (99% shared code)
  Test:    "aitk chat" → ask natural language questions

UPGRADE 5: Full Diagnostic Engine

  Add:     diagnostics.py with Windows-specific tests
  Benefit: Automatic problem detection and guided fixes
  Effort:  Add W1-W13 tests to existing engine
  Test:    Intentionally break something, verify detection

UPGRADE 6: Certificate Auto-Repair

  Add:     Background task that monitors cert stores
  Benefit: Auto-reinstalls CA if pip upgrade removes it
  Effort:  Scheduled task that runs cert check daily
  Test:    pip install --upgrade certifi → verify auto-fix

UPGRADE 7: Single-File Installer (.exe)

  Replace: PowerShell script
  With:    PyInstaller-packaged .exe with embedded Python
  Benefit: Download one file, double-click, done
  Effort:  PyInstaller config + NSIS or Inno Setup wrapper
  Test:    Fresh Windows install → double-click → working

UPGRADE 8: System Tray Icon

  Add:     System tray icon with status indicator
  With:    pystray library (lightweight, pure Python)
  Benefit: Visual indicator that capture is active
  Features:
    - Green icon: capturing
    - Red icon: stopped  
    - Yellow icon: error
    - Right-click menu: Start/Stop/Status/Open CLI/Quit
  Effort:  ~150 lines with pystray
  Test:    Visual verification
```

---

## SECTION 9: SHARED CODE STRATEGY

```
GOAL: Maximum code sharing between Linux and Windows.
      Only platform-specific plumbing is different.


                    CODE SHARING MAP                             
                                                                
  FULLY SHARED (zero changes):        ~85% of codebase         
                                  
  classifier.py            ← AI traffic detection              
  classifier_webui.py      ← Web UI detection                  
  vault.py                 ← Data storage (path abstraction)   
  proxy_addon.py           ← mitmproxy addon                   
  chat_agent.py            ← Chat interface                    
  diagnostics.py           ← Diagnostic tests (core)           
                                                                
  PLATFORM-ABSTRACTED (thin adapter):  ~10% of codebase        
                              
  platform.py              ← Detects OS, provides paths        
    .data_dir()            → %LOCALAPPDATA%\aitk\ or ~/.aitk/  
    .install_dir()         → C:\aitk\ or /opt/aitk/            
    .ca_cert_path()        → Platform-specific cert location   
    .is_admin()            → IsUserAnAdmin() or os.geteuid()==0
    .elevate()             → UAC prompt or sudo                
                                                                
  WINDOWS-ONLY:                        ~5% of codebase          
                              
  redirector_windivert.py  ← WinDivert packet redirect         
  cert_installer_win.py    ← Windows cert store + policies     
  service_win.py           ← Windows Service wrapper           
  proxy_settings_win.py    ← System proxy get/set              
  firewall_win.py          ← Windows Firewall rules            
  diagnostics_win.py       ← Windows-specific diagnostic tests 
                                                                
  LINUX-ONLY:                                                   
                              
  funnel.sh / aitk-ctl.sh  ← iptables + service management    
  cert_installer_linux.sh  ← Linux cert stores                 
  diagnostics_linux.py     ← Linux-specific diagnostic tests   
                                                                


PLATFORM ABSTRACTION LAYER:

  # platform.py — thin abstraction
  
  class Platform:
      # Detection
      is_windows: bool
      is_linux: bool
      is_macos: bool
      
      # Paths
      data_dir: Path          # Where vault.db lives
      install_dir: Path       # Where code lives
      ca_cert_path: Path      # Where CA cert is
      log_dir: Path           # Where logs go
      
      # Capabilities
      def is_admin() → bool
      def elevate(command) → subprocess result
      def install_ca_cert(cert_path) → bool
      def set_system_proxy(host, port) → bool
      def clear_system_proxy() → bool
      def add_firewall_rule(name, spec) → bool
      def remove_firewall_rule(name) → bool
      def install_service(name, command) → bool
      def start_service(name) → bool
      def stop_service(name) → bool
      
  # Each platform implements these differently.
  # All shared code uses Platform.xxx() and never touches
  # OS-specific APIs directly.
```

---

## SECTION 10: RISKS AND MITIGATIONS

```

 RISK                      IMPACT                        MITIGATION               

 Antivirus quarantines     mitmproxy or WinDivert        Auto-add exclusion for   
 our files                 deleted → capture fails       C:\aitk\ during install  
                                                         using PowerShell          
                                                         Add-MpPreference         

 Windows Update resets     Firewall rules or proxy       Service checks and       
 settings                  settings may be reset         re-applies on start.     
                                                         Runs at boot anyway.     

 SmartScreen blocks        User can't run installer      Instructions to bypass.  
 unsigned installer                                      Sign binary for prod.    

 UWP apps can't reach      Microsoft Store apps like     Run CheckNetIsolation    
 localhost proxy            Edge (UWP), Mail, etc.       LoopbackExempt during    
                           can't use 127.0.0.1 proxy    install. Well-documented 
                                                         Windows limitation.      

 Corporate managed PCs     Group Policy may override     Detect managed state,    
 with Group Policy         our registry changes          warn user, offer         
                                                         alternative approaches   

 VPN software              VPN may route traffic         WinDivert catches at     
                           outside our proxy             kernel level, before VPN 
                                                         MVP: warn user           

 Multiple user accounts    System proxy is per-user      Use system-wide proxy    
                                                         via netsh or WinDivert   
                                                         (kernel = all users)     

 Python version conflicts  User may have Python 3.8      Use embedded Python in   
                           which is too old for          C:\aitk\python\ — fully  
                           mitmproxy                     isolated from system     

 Disk full                 vault.db can't write          Monitor disk space in    
                                                         watchdog. Alert at 1GB.  
                                                         Option to purge raw body 
                                                         data keeping only text.  

 Port 9876 already in use  Proxy can't start             Auto-detect free port.   
                                                         Check during install.    
                                                         Store in config.json.    

```

---

## SECTION 11: IMPLEMENTATION SEQUENCE FOR THE BUILDING AI

```
This section tells the implementing AI exactly what to build
and in what order, with clear acceptance criteria.


PHASE 1: SKELETON (Day 1)
  Build the Windows platform abstraction and verify
  the shared codebase runs on Windows at all.


  TASK 1.1: Create platform.py
    - Detect Windows vs Linux
    - Return correct paths for each
    - Implement is_admin() for Windows (ctypes IsUserAnAdmin)
    - All shared modules import paths from platform.py
    
  TASK 1.2: Verify vault.py on Windows
    - Create vault in %LOCALAPPDATA%\aitk\
    - Run all CRUD operations
    - Verify FTS works
    - Verify WAL mode works on NTFS
    
  TASK 1.3: Verify classifier.py on Windows
    - Unit test: pass it known AI request JSON, verify detection
    - Unit test: pass it non-AI JSON, verify rejection
    - No OS dependencies — should work unchanged
    
  ACCEPTANCE: All three tasks pass. Python runs, vault stores,
  classifier classifies. No proxy yet.


PHASE 2: PROXY + SYSTEM PROXY (Day 2)
  Get mitmproxy running with our addon on Windows, with
  traffic flowing through it via system proxy settings.


  TASK 2.1: Install mitmproxy on Windows
    - pip install mitmproxy in a venv or embedded Python
    - Verify mitmdump runs: mitmdump -p 9876
    - Verify it generates CA cert
    
  TASK 2.2: Load our addon
    - mitmdump -s proxy_addon.py -p 9876
    - Verify addon loads without errors
    - Set PYTHONPATH so imports resolve
    
  TASK 2.3: System proxy configuration
    - Write proxy_settings_win.py
    - Set system proxy: 127.0.0.1:9876
    - Set proxy environment variables: HTTP_PROXY, HTTPS_PROXY
    - Write functions: set_proxy(), clear_proxy(), get_proxy()
    
  TASK 2.4: CA cert in Windows store
    - Write cert_installer_win.py
    - Run: certutil -addstore -f "Root" ca-cert.cer
    - Verify: Chrome shows mitmproxy cert for HTTPS sites
    
  TASK 2.5: End-to-end test
    - System proxy set → open Chrome → browse HTTPS site
    - Verify mitmproxy logs show the traffic
    - Send a curl/Python request to api.openai.com
    - Verify proxy_addon.py classified it as AI
    - Verify it's in vault.db
    
  ACCEPTANCE: Manual flow works. Traffic goes through proxy,
  AI requests are detected and stored.


PHASE 3: CLI (Day 3)
  User-facing command-line interface.


  TASK 3.1: Create aitk.bat entry point
    - Calls Python with correct paths
    - Routes to cli.py or subcommands
    
  TASK 3.2: Implement CLI commands
    - aitk start  → start proxy, set system proxy, add FW rules
    - aitk stop   → stop proxy, clear system proxy, remove FW rules
    - aitk status → check proxy running, show vault stats
    - aitk recent → show recent conversations from vault
    - aitk show <id> → show full conversation
    - aitk search <query> → FTS search
    - aitk providers → provider summary
    - aitk export → export to file
    
  TASK 3.3: Admin elevation
    - aitk start/stop need admin
    - Auto-detect if not admin, prompt UAC elevation
    
  ACCEPTANCE: User can start/stop capture and query data
  from command line.


PHASE 4: HARDENING (Day 4)
  Block bypass paths. Make capture reliable.


  TASK 4.1: Write firewall_win.py
    - Block outbound TCP 443 except from mitmproxy
    - Block outbound UDP 443 (QUIC)
    - Functions: apply_rules(), remove_rules()
    
  TASK 4.2: Browser policies
    - Chrome: disable DoH, disable QUIC via registry
    - Edge: same
    - Firefox: policies.json for cert trust + DoH disable
    
  TASK 4.3: Environment variables
    - Set all CA env vars as System variables (persist reboot)
    - SSL_CERT_FILE, REQUESTS_CA_BUNDLE, NODE_EXTRA_CA_CERTS, etc.
    
  TASK 4.4: UWP loopback exemption
    - Run CheckNetIsolation to allow UWP apps to reach 127.0.0.1
    
  ACCEPTANCE: Apps that try to bypass proxy are blocked.
  QUIC is disabled. DoH is disabled. All cert stores trust CA.


PHASE 5: INSTALLER (Day 5)
  Single-file automated installation.


  TASK 5.1: Write install.ps1
    - Orchestrates everything from Phases 1-4
    - Downloads dependencies (Python, mitmproxy, WinDivert)
    - Installs certs, sets policies, creates directories
    - Creates CLI entry point
    - Starts capture
    - Zero interaction after "Run as Administrator"
    
  TASK 5.2: Write uninstall.ps1
    - Removes everything cleanly
    - Removes CA from cert store
    - Removes firewall rules
    - Removes registry policies
    - Removes environment variables
    - Removes service
    - Optionally preserves vault.db (user's data)
    
  TASK 5.3: Fresh machine test
    - Start with clean Windows 10/11 VM
    - Run install.ps1
    - Verify everything works
    - Use ChatGPT, Claude, DeepSeek in browser
    - Verify all captured
    - Run uninstall.ps1
    - Verify clean removal
    
  ACCEPTANCE: Fresh Windows → one script → full capture working.


PHASE 6: SERVICE + WATCHDOG (Day 6)
  Survive reboots. Self-heal.


  TASK 6.1: Service installation
    - Download NSSM, register Windows Service
    - Set to auto-start
    - Service starts proxy + applies proxy settings + FW rules
    
  TASK 6.2: Watchdog
    - Inside service: monitor proxy health
    - If proxy dies: restart (up to 5 times)
    - If permanent failure: remove proxy settings, log error
    
  TASK 6.3: Boot test
    - Reboot Windows
    - Verify service starts automatically
    - Verify capture is working
    - Verify no user interaction needed
    
  ACCEPTANCE: System survives reboot with full capture intact.


PHASE 7: CHAT AGENT + DIAGNOSTICS (Day 7-8)
  Full interactive experience with gap detection.


  TASK 7.1: Port chat_agent.py
    - Replace readline with pyreadline3 or basic input
    - Verify all commands work on Windows
    
  TASK 7.2: Port diagnostics.py
    - Add Windows-specific tests (W1-W13)
    - Verify each test works
    
  TASK 7.3: Debug session with AI backend
    - Configure using user's API keys
    - Test: break something, run debug, verify AI guides fix
    
  ACCEPTANCE: "aitk chat" works. "when was my last chatgpt 
  message" returns correct answer or enters debug session.


PHASE 8: WINDIVERT UPGRADE (Day 9-10)
  Replace system proxy with kernel-level interception.


  TASK 8.1: Write redirector.py using pydivert
    - Open WinDivert handle with filter for TCP 443
    - Redirect packets to proxy port
    - Exclude proxy PID from capture
    - Handle both IPv4 and IPv6
    
  TASK 8.2: Integrate with service
    - Service starts redirector as child process
    - Watchdog monitors redirector too
    
  TASK 8.3: Remove system proxy dependency
    - WinDivert replaces system proxy
    - Remove proxy settings logic
    - Update diagnostics
    
  TASK 8.4: Test with proxy-ignoring apps
    - Find an app that ignores system proxy
    - Verify WinDivert still captures its traffic
    
  ACCEPTANCE: Full kernel-level interception. Nothing bypasses.
```

---

## SECTION 12: QUICK REFERENCE — THE BUILDING AI'S CHECKLIST

```
EVERYTHING THE IMPLEMENTING AI NEEDS TO KNOW:

PYTHON VERSION:  3.11+ (use embedded for no-conflict)
KEY PACKAGES:    mitmproxy, pydivert, pyreadline3, pywin32 (optional)
DRIVER:          WinDivert 2.x (reqrypt.org/windivert.html)
SERVICE MGR:     NSSM (nssm.cc) — 300KB, battle-tested
PROXY PORT:      9876 (configurable in config.json)
DATA DIR:        %LOCALAPPDATA%\aitk\
INSTALL DIR:     C:\aitk\
CA CERT FORMAT:  Both .pem (Python/Node) and .cer (Windows certutil)

CRITICAL COMMANDS THE INSTALLER MUST RUN:

  # CA cert into Windows trust store
  certutil -addstore -f "Root" "C:\aitk\certs\ca-cert.cer"
  
  # System proxy (MVP)
  reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v ProxyEnable /t REG_DWORD /d 1 /f
  reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v ProxyServer /t REG_SZ /d "127.0.0.1:9876" /f
  
  # QUIC block
  netsh advfirewall firewall add rule name="AITK Block QUIC" dir=out protocol=udp remoteport=443 action=block
  
  # Chrome policies
  reg add "HKLM\SOFTWARE\Policies\Google\Chrome" /v QuicAllowed /t REG_DWORD /d 0 /f
  reg add "HKLM\SOFTWARE\Policies\Google\Chrome" /v DnsOverHttpsMode /t REG_SZ /d "off" /f
  
  # Edge policies
  reg add "HKLM\SOFTWARE\Policies\Microsoft\Edge" /v QuicAllowed /t REG_DWORD /d 0 /f
  reg add "HKLM\SOFTWARE\Policies\Microsoft\Edge" /v DnsOverHttpsMode /t REG_SZ /d "off" /f
  
  # Environment variables (system-wide, persist reboot)
  setx /M SSL_CERT_FILE "C:\aitk\certs\mitmproxy-ca-cert.pem"
  setx /M REQUESTS_CA_BUNDLE "C:\aitk\certs\mitmproxy-ca-cert.pem"
  setx /M NODE_EXTRA_CA_CERTS "C:\aitk\certs\mitmproxy-ca-cert.pem"
  setx /M CURL_CA_BUNDLE "C:\aitk\certs\mitmproxy-ca-cert.pem"
  setx /M PIP_CERT "C:\aitk\certs\mitmproxy-ca-cert.pem"
  
  # UWP loopback exemption
  CheckNetIsolation LoopbackExempt -a -n="Microsoft.MicrosoftEdge_8wekyb3d8bbwe"
  
  # Add to PATH
  setx /M PATH "%PATH%;C:\aitk"
  
  # Antivirus exclusion
  powershell Add-MpPreference -ExclusionPath "C:\aitk"
  
  # Firefox policy (file-based)
  # Create: %ProgramFiles%\Mozilla Firefox\distribution\policies.json
  # Content: {"policies":{"Certificates":{"ImportEnterpriseRoots":true},"DNSOverHTTPS":{"Enabled":false}}}
  
  # Service installation (NSSM)
  nssm install AITK "C:\aitk\python\python.exe" "C:\aitk\src\service.py"
  nssm set AITK Start SERVICE_AUTO_START
  nssm set AITK AppDirectory "C:\aitk"
  nssm start AITK

SHARED CODE FILES (copy from Linux, change only paths):
  classifier.py
  classifier_webui.py  
  vault.py (change DATA_DIR default)
  proxy_addon.py
  chat_agent.py
  diagnostics.py (add Windows tests)

WINDOWS-ONLY FILES TO CREATE:
  install.ps1
  uninstall.ps1
  platform.py
  redirector.py (pydivert — Phase 8)
  cert_installer_win.py
  proxy_settings_win.py
  firewall_win.py
  service.py
  aitk.bat
```
