"""
AITK Web UI - Frontend with Certificate Instructions
"""

FRONTEND_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AITK Control Panel</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #1a1a2e;
            color: #eee;
            min-height: 100vh;
        }
        .header {
            background: #16213e;
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #0f3460;
        }
        .header h1 { font-size: 1.5rem; color: #e94560; }
        .status-bar { display: flex; gap: 1rem; align-items: center; }
        .status { display: flex; align-items: center; gap: 0.5rem; padding: 0.5rem 1rem; border-radius: 20px; background: #0f3460; }
        .status-dot { width: 10px; height: 10px; border-radius: 50%; }
        .status-dot.green { background: #4ade80; }
        .status-dot.red { background: #f87171; }
        .status-dot.yellow { background: #fbbf24; }
        .btn {
            padding: 0.5rem 1rem;
            border: none;
            border-radius: 6px;
            cursor: pointer;
            font-weight: 600;
            transition: all 0.2s;
        }
        .btn-green { background: #4ade80; color: #000; }
        .btn-green:hover { background: #22c55e; }
        .btn-red { background: #f87171; color: #000; }
        .btn-red:hover { background: #ef4444; }
        .btn-red:disabled { background: #666; cursor: not-allowed; }
        .btn-green:disabled { background: #666; cursor: not-allowed; }
        .btn-blue { background: #60a5fa; color: #000; }
        .btn-blue:hover { background: #3b82f6; }
        .btn-yellow { background: #fbbf24; color: #000; }
        .btn-yellow:hover { background: #f59e0b; }
        .container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
        .alert {
            background: linear-gradient(135deg, #78350f 0%, #92400e 100%);
            border-left: 4px solid #fbbf24;
            padding: 1rem 1.5rem;
            border-radius: 8px;
            margin-bottom: 1.5rem;
            display: flex;
            justify-content: space-between;
            align-items: start;
        }
        .alert h3 { color: #fbbf24; margin-bottom: 0.5rem; }
        .alert p { color: #fef3c7; font-size: 0.9rem; }
        .alert code { background: #0003; padding: 0.2rem 0.5rem; border-radius: 4px; font-family: monospace; }
        .alert ul { color: #fef3c7; font-size: 0.85rem; margin-top: 0.5rem; margin-left: 1.5rem; }
        .alert li { margin-bottom: 0.25rem; }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 1.5rem;
        }
        .stat-card {
            background: #16213e;
            padding: 1.5rem;
            border-radius: 12px;
            border: 1px solid #0f3460;
        }
        .stat-card .label { color: #94a3b8; font-size: 0.875rem; margin-bottom: 0.5rem; }
        .stat-card .value { font-size: 2rem; font-weight: bold; color: #e94560; }
        .controls {
            background: #16213e;
            padding: 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.5rem;
            display: flex;
            gap: 1rem;
            flex-wrap: wrap;
        }
        .section {
            background: #16213e;
            padding: 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.5rem;
        }
        .section h2 { margin-bottom: 1rem; color: #e94560; }
        .conversation-list { display: flex; flex-direction: column; gap: 0.5rem; }
        .conversation-item {
            background: #0f3460;
            padding: 1rem;
            border-radius: 8px;
            cursor: pointer;
            transition: background 0.2s;
        }
        .conversation-item:hover { background: #1e4976; }
        .conversation-item .meta { display: flex; gap: 0.5rem; margin-bottom: 0.5rem; }
        .conversation-item .badge {
            background: #e94560;
            color: #fff;
            padding: 0.2rem 0.5rem;
            border-radius: 4px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        .conversation-item .time { color: #94a3b8; font-size: 0.75rem; }
        .conversation-item .preview { color: #cbd5e1; font-size: 0.875rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .conversation-item .empty { color: #64748b; font-style: italic; }
        .modal-overlay {
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.8);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 1000;
        }
        .modal {
            background: #1a1a2e;
            border-radius: 12px;
            max-width: 900px;
            width: 90%;
            max-height: 90vh;
            overflow-y: auto;
            border: 1px solid #0f3460;
        }
        .modal-header {
            padding: 1.5rem;
            border-bottom: 1px solid #0f3460;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .modal-header h3 { color: #e94560; }
        .modal-close {
            background: none;
            border: none;
            color: #94a3b8;
            font-size: 1.5rem;
            cursor: pointer;
            padding: 0.5rem;
        }
        .modal-close:hover { color: #fff; }
        .modal-body { padding: 1.5rem; }
        .modal-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1rem;
            margin-bottom: 1.5rem;
        }
        .modal-field .label { color: #94a3b8; font-size: 0.75rem; margin-bottom: 0.25rem; }
        .modal-field .value { color: #e2e8f0; }
        .message-box {
            background: #0f3460;
            border-radius: 8px;
            padding: 1rem;
            margin-bottom: 1rem;
        }
        .message-box h4 { color: #94a3b8; font-size: 0.875rem; margin-bottom: 0.5rem; }
        .message-box .content {
            color: #e2e8f0;
            white-space: pre-wrap;
            word-break: break-word;
            max-height: 300px;
            overflow-y: auto;
        }
        .provider-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 0.75rem;
        }
        .provider-card {
            background: #0f3460;
            padding: 1rem;
            border-radius: 8px;
        }
        .provider-card .name { font-weight: 600; color: #e94560; margin-bottom: 0.5rem; }
        .provider-card .domains { color: #94a3b8; font-size: 0.875rem; }
        .provider-card .count { color: #60a5fa; font-size: 0.75rem; margin-top: 0.5rem; }
        .search-box {
            width: 100%;
            padding: 0.75rem 1rem;
            border: 1px solid #0f3460;
            border-radius: 8px;
            background: #0f3460;
            color: #fff;
            font-size: 1rem;
            margin-bottom: 1rem;
        }
        .search-box:focus { outline: 2px solid #e94560; }
        .loading { text-align: center; padding: 2rem; color: #64748b; }
        .hidden { display: none !important; }
        .cert-info {
            background: #1e4976;
            border: 1px solid #60a5fa;
            border-radius: 8px;
            padding: 1rem;
            margin-top: 1rem;
        }
        .cert-info h4 { color: #60a5fa; margin-bottom: 0.5rem; font-size: 0.9rem; }
        .cert-info p { color: #cbd5e1; font-size: 0.85rem; margin-bottom: 0.5rem; }
        .cert-info code { background: #0f3460; padding: 0.2rem 0.5rem; border-radius: 4px; font-family: monospace; font-size: 0.8rem; }
        .cert-info .hash { word-break: break-all; }
        .step-list { counter-reset: step; list-style: none; }
        .step-list li { position: relative; padding-left: 2rem; margin-bottom: 0.75rem; }
        .step-list li:before {
            counter-increment: step;
            content: counter(step);
            position: absolute;
            left: 0;
            top: 0;
            background: #e94560;
            color: #fff;
            width: 1.5rem;
            height: 1.5rem;
            border-radius: 50%;
            text-align: center;
            font-size: 0.75rem;
            line-height: 1.5rem;
            font-weight: bold;
        }
        .cert-actions {
            display: flex;
            gap: 0.5rem;
            margin-top: 1rem;
            flex-wrap: wrap;
        }
        .btn-sm {
            padding: 0.4rem 0.75rem;
            font-size: 0.8rem;
        }
        .btn-outline {
            background: transparent;
            border: 1px solid #60a5fa;
            color: #60a5fa;
        }
        .btn-outline:hover {
            background: #1e4976;
        }
        .btn-danger {
            background: #dc2626;
            color: #fff;
        }
        .btn-danger:hover {
            background: #b91c1c;
        }
        .toast {
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            background: #16213e;
            border: 1px solid #0f3460;
            border-radius: 8px;
            padding: 1rem 1.5rem;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
            z-index: 2000;
            animation: slideIn 0.3s ease-out;
        }
        .toast.success { border-left: 4px solid #4ade80; }
        .toast.error { border-left: 4px solid #f87171; }
        .toast.warning { border-left: 4px solid #fbbf24; }
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        .modal-actions {
            display: flex;
            gap: 1rem;
            margin-top: 1.5rem;
            padding-top: 1.5rem;
            border-top: 1px solid #0f3460;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1><span style="color:#e94560">[AITK]</span> AITK Control Panel</h1>
        <div class="status-bar">
            <div class="status" id="certStatus" title="Certificate Status">
                <div class="status-dot yellow"></div>
                <span>Certificate needed</span>
                <button class="btn btn-yellow" style="margin-left:0.5rem;padding:0.25rem 0.5rem;font-size:0.75rem" onclick="document.getElementById('certAlert').scrollIntoView({behavior:'smooth'})">Wrench Manage</button>
            </div>
            <div class="status" id="captureStatus">
                <div class="status-dot red"></div>
                <span>Stopped</span>
            </div>
        </div>
    </div>

    <div class="container">
        <!-- Certificate Alert -->
        <div class="alert" id="certAlert">
            <div style="flex:1">
                <h3>[Warning] "Your connection is not private" Warning</h3>
                <p>Your browser shows <code>ERR_CERT_AUTHORITY_INVALID</code> because the AITK CA certificate needs to be installed to ALL Windows certificate stores.</p>
                <ul class="step-list" style="margin-top:1rem">
                    <li><strong>Install Certificate:</strong> Click the "Wrench Install Certificate" button below. A UAC prompt will appear - click "Yes".</li>
                    <li><strong>Close ALL browser windows COMPLETELY:</strong> This includes background processes. Check Task Manager to ensure no browser processes are running.</li>
                    <li><strong>Re-open your browser</strong> and visit an AI site (e.g., chat.openai.com)</li>
                    <li><strong>Firefox users only:</strong> Firefox uses its own certificate store. See instructions below.</li>
                </ul>
                <div class="cert-info">
                    <h4>Clipboard Certificate Status</h4>
                    <p>Certificate Location: <code class="hash" id="certLocation">Checking...</code></p>
                    <p>PEM File Hash (SHA1): <code class="hash" id="pemHash">Checking...</code></p>
                    <p>Windows Store Hash: <code class="hash" id="storeHash">Checking...</code></p>
                    <p id="hashMatch" style="display:none"><span style="color:#4ade80;font-weight:bold"> Hashes Match</span> - Certificate properly installed</p>
                    <p id="hashMismatch" style="display:none"><span style="color:#f87171;font-weight:bold"> Hash Mismatch</span> - Click "Reset & Reinstall" below</p>
                    <p id="hashPending"><span style="color:#fbbf24">⏳ Checking certificate status...</span></p>
                </div>
                <div class="cert-actions">
                    <button class="btn btn-yellow btn-sm" onclick="installCert()">Wrench Install Certificate</button>
                    <button class="btn btn-outline btn-sm" onclick="showFirefoxInstructions()">[Firefox] Firefox Instructions</button>
                    <button class="btn btn-danger btn-sm" onclick="confirmReset()">[Reset] Reset & Reinstall</button>
                    <button class="btn btn-outline btn-sm" onclick="confirmUninstall()">Wastebasket Uninstall</button>
                </div>
            </div>
            <button class="btn" style="background:transparent;color:#fbbf24;border:1px solid #fbbf24" onclick="document.getElementById('certAlert').style.display='none'"></button>
        </div>

        <!-- Controls -->
        <div class="controls">
            <button class="btn btn-green" id="startBtn" onclick="startCapture()">[Start] Start Capture</button>
            <button class="btn btn-red" id="stopBtn" onclick="stopCapture()" disabled>[Stop] Stop Capture</button>
            <button class="btn btn-blue" onclick="refreshAll()">[Refresh] Refresh</button>
            <button class="btn btn-danger" onclick="confirmKillServer()">[X] Kill Server</button>
        </div>

        <!-- Stats -->
        <div class="stats-grid">
            <div class="stat-card">
                <div class="label">Conversations</div>
                <div class="value" id="statConversations">0</div>
            </div>
            <div class="stat-card">
                <div class="label">Providers</div>
                <div class="value" id="statProviders">0</div>
            </div>
            <div class="stat-card">
                <div class="label">Models</div>
                <div class="value" id="statModels">0</div>
            </div>
            <div class="stat-card">
                <div class="label">Domains</div>
                <div class="value" id="statDomains">0</div>
            </div>
        </div>

        <!-- Conversations -->
        <div class="section">
            <h2>[Chat] Recent Conversations</h2>
            <input type="text" class="search-box" placeholder="[Search] Search conversations..." id="searchBox" oninput="searchConversations()">
            <div class="conversation-list" id="conversationList">
                <div class="loading">Loading...</div>
            </div>
        </div>

        <!-- Providers -->
        <div class="section">
            <h2>[Providers] Known AI Providers</h2>
            <button class="btn btn-blue" style="margin-bottom:1rem" onclick="refreshProviders()">[Refresh] Refresh from LiteLLM</button>
            <div class="provider-grid" id="providerGrid">
                <div class="loading">Loading...</div>
            </div>
        </div>
    </div>

    <!-- Conversation Modal -->
    <div class="modal-overlay hidden" id="modalOverlay">
        <div class="modal">
            <div class="modal-header">
                <h3>Conversation Details</h3>
                <button class="modal-close" onclick="closeModal()"></button>
            </div>
            <div class="modal-body" id="modalBody">
                Loading...
            </div>
        </div>
    </div>

    <script>
        let refreshTimer = null;

        // Initialize
        document.addEventListener('DOMContentLoaded', () => {
            refreshAll();
            refreshTimer = setInterval(refreshStatus, 5000);
        });

        async function refreshAll() {
            await refreshStatus();
            await loadConversations();
            await loadProviders();
        }

        async function refreshStatus() {
            try {
                const res = await fetch('/api/status');
                const data = await res.json();

                // Update capture status
                const captureStatus = document.getElementById('captureStatus');
                const startBtn = document.getElementById('startBtn');
                const stopBtn = document.getElementById('stopBtn');

                if (data.capture_running) {
                    captureStatus.innerHTML = '<div class="status-dot green"></div><span>Capturing</span>';
                    startBtn.disabled = true;
                    stopBtn.disabled = false;
                } else {
                    captureStatus.innerHTML = '<div class="status-dot red"></div><span>Stopped</span>';
                    startBtn.disabled = false;
                    stopBtn.disabled = true;
                }

                // Update cert status
                const certStatus = document.getElementById('certStatus');
                const certAlert = document.getElementById('certAlert');
                if (data.certificate_installed) {
                    certStatus.innerHTML = '<div class="status-dot green"></div><span>Certificate OK</span>';
                    certAlert.style.display = 'none';
                } else {
                    certStatus.innerHTML = '<div class="status-dot yellow"></div><span>Certificate needed</span><button class="btn btn-yellow" style="margin-left:0.5rem;padding:0.25rem 0.5rem;font-size:0.75rem" onclick="installCert()">Manage</button>';
                    certAlert.style.display = 'flex';
                    checkCertificateDetails();
                }

                // Update stats
                document.getElementById('statConversations').textContent = data.stats.total_conversations || 0;
                document.getElementById('statProviders').textContent = data.stats.unique_providers || 0;
                document.getElementById('statModels').textContent = data.stats.unique_models || 0;
                document.getElementById('statDomains').textContent = data.stats.unique_domains || 0;
            } catch (e) {
                console.error('Status error:', e);
            }
        }

        async function checkCertificateDetails() {
            try {
                const res = await fetch('/api/certificates/check');
                const data = await res.json();

                document.getElementById('certLocation').textContent = data.cert_dir || 'Checking...';
                document.getElementById('pemHash').textContent = data.pem_hash || 'N/A';
                document.getElementById('storeHash').textContent = data.store_hash || 'Not installed';

                document.getElementById('hashPending').style.display = 'none';

                if (data.hashes_match) {
                    document.getElementById('hashMatch').style.display = 'block';
                    document.getElementById('hashMismatch').style.display = 'none';
                } else if (data.installed) {
                    document.getElementById('hashMatch').style.display = 'none';
                    document.getElementById('hashMismatch').style.display = 'block';
                } else {
                    document.getElementById('hashMatch').style.display = 'none';
                    document.getElementById('hashMismatch').style.display = 'none';
                }
            } catch (e) {
                console.error('Cert check error:', e);
            }
        }

        async function startCapture() {
            try {
                const res = await fetch('/api/start', { method: 'POST' });
                if (res.ok) {
                    alert('[OK] Capture started!');
                    refreshStatus();
                } else {
                    const err = await res.json();
                    alert('[Error] Failed: ' + (err.detail || 'Unknown error'));
                }
            } catch (e) {
                alert('[Error] Error: ' + e.message);
            }
        }

        async function stopCapture() {
            try {
                const res = await fetch('/api/stop', { method: 'POST' });
                if (res.ok) {
                    alert('[OK] Capture stopped!');
                    refreshStatus();
                } else {
                    const err = await res.json();
                    alert('[Error] Failed: ' + (err.detail || 'Unknown error'));
                }
            } catch (e) {
                alert('[Error] Error: ' + e.message);
            }
        }

        async function installCert() {
            if (!confirm('Install AITK certificate to Windows certificate stores?\\n\\nThis requires administrator privileges.\\n\\nAfter installation, you MUST close ALL browser windows completely.')) return;

            showToast('Installing certificate... UAC prompt will appear', 'warning');

            try {
                const res = await fetch('/api/certificates/install', { method: 'POST' });
                const result = await res.json();

                if (result.success) {
                    showToast(result.message, 'success');
                    setTimeout(() => {
                        alert('IMPORTANT: You MUST now:\\n\\n1. Close ALL browser windows completely\\n2. Check Task Manager for any remaining browser processes\\n3. Re-open your browser\\n\\nFirefox users: See Firefox Instructions button below.');
                        refreshStatus();
                    }, 1000);
                } else {
                    showToast(result.message, 'warning');
                }
            } catch (e) {
                showToast('Error: ' + e.message, 'error');
            }
        }

        async function resetCertificates() {
            if (!confirm('This will:\\n\\n1. Remove ALL mitmproxy certificates from Windows\\n2. Delete certificate files\\n3. Generate fresh certificates\\n\\nYou will need to reinstall certificates afterward.\\n\\nContinue?')) return;

            showToast('Resetting certificates...', 'warning');

            try {
                const res = await fetch('/api/certificates/reset', { method: 'POST' });
                const result = await res.json();

                if (result.success) {
                    showToast(result.message, 'success');
                    setTimeout(() => {
                        alert('Certificate reset complete!\\n\\nClick "Install Certificate" to install the new certificates.');
                        refreshStatus();
                    }, 1000);
                } else {
                    showToast(result.message, 'error');
                }
            } catch (e) {
                showToast('Error: ' + e.message, 'error');
            }
        }

        function confirmReset() {
            resetCertificates();
        }

        async function uninstallCertificates() {
            if (!confirm('This will remove certificates from all Windows stores.\\n\\nCertificate files will be preserved.\\n\\nContinue?')) return;

            showToast('Uninstalling certificates...', 'warning');

            try {
                const res = await fetch('/api/certificates/uninstall', { method: 'POST' });
                const result = await res.json();

                if (result.success) {
                    showToast(result.message, 'success');
                    setTimeout(() => {
                        alert('Certificate uninstalled.\\n\\nYou can now reinstall if needed.');
                        refreshStatus();
                    }, 1000);
                } else {
                    showToast(result.message, 'error');
                }
            } catch (e) {
                showToast('Error: ' + e.message, 'error');
            }
        }

        function confirmUninstall() {
            uninstallCertificates();
        }

        function showFirefoxInstructions() {
            const instructions = `
                <div style="text-align:left">
                    <h4 style="color:#e94560;margin-bottom:1rem">Firefox Certificate Import Instructions</h4>
                    <p style="margin-bottom:1rem">Firefox uses its own certificate store, separate from Windows. Follow these steps:</p>
                    <ol style="line-height:1.8;margin-left:1.5rem">
                        <li>Open Firefox</li>
                        <li>Click <strong>Menu</strong> -> <strong>Settings</strong></li>
                        <li>Click <strong>Privacy & Security</strong> in the left sidebar</li>
                        <li>Scroll down to <strong>Certificates</strong> section</li>
                        <li>Click <strong>View Certificates...</strong></li>
                        <li>Click the <strong>Authorities</strong> tab</li>
                        <li>Click <strong>Import...</strong></li>
                        <li>Navigate to:<br><code style="background:#0f3460;padding:0.5rem;display:block;margin:0.5rem 0">%USERPROFILE%\\.mitmproxy\\mitmproxy-ca-cert.cer</code></li>
                        <li><strong>Check this box:</strong><br>Trust this CA to identify websites</li>
                        <li>Click <strong>OK</strong></li>
                        <li><strong>Restart Firefox</strong></li>
                    </ol>
                    <p style="margin-top:1rem;color:#4ade80">After restarting, visit an AI site like chat.openai.com - the warning should be gone!</p>
                </div>
            `;

            document.getElementById('modalBody').innerHTML = instructions;
            document.getElementById('modalOverlay').classList.remove('hidden');
        }

        function showToast(message, type = 'info') {
            const existing = document.querySelector('.toast');
            if (existing) existing.remove();

            const toast = document.createElement('div');
            toast.className = 'toast ' + type;
            toast.textContent = message;
            document.body.appendChild(toast);

            setTimeout(() => toast.remove(), 5000);
        }

        async function loadConversations() {
            try {
                const res = await fetch('/api/conversations?limit=20');
                const data = await res.json();
                const list = document.getElementById('conversationList');

                if (!data.conversations || data.conversations.length === 0) {
                    list.innerHTML = '<div class="loading">No conversations captured yet. Start capture and visit an AI website.</div>';
                    return;
                }

                list.innerHTML = data.conversations.map(conv => `
                    <div class="conversation-item" onclick="viewConversation('${conv.id}')">
                        <div class="meta">
                            <span class="badge">${escapeHtml(conv.provider || 'Unknown')}</span>
                            <span class="time">${formatTime(conv.timestamp)}</span>
                        </div>
                        <div class="preview">${escapeHtml(conv.prompt_preview || 'No preview')}</div>
                    </div>
                `).join('');
            } catch (e) {
                console.error('Load error:', e);
                document.getElementById('conversationList').innerHTML = '<div class="loading">Error loading conversations</div>';
            }
        }

        async function searchConversations() {
            const query = document.getElementById('searchBox').value;
            if (!query) {
                loadConversations();
                return;
            }

            try {
                const res = await fetch('/api/search?q=' + encodeURIComponent(query));
                const data = await res.json();
                const list = document.getElementById('conversationList');

                if (!data.results || data.results.length === 0) {
                    list.innerHTML = '<div class="loading">No results found</div>';
                    return;
                }

                list.innerHTML = data.results.map(conv => `
                    <div class="conversation-item" onclick="viewConversation('${conv.id}')">
                        <div class="meta">
                            <span class="badge">${escapeHtml(conv.provider || 'Unknown')}</span>
                            <span class="time">${formatTime(conv.timestamp)}</span>
                        </div>
                        <div class="preview">${escapeHtml(conv.prompt_preview || conv.prompt_text || '').substring(0, 100)}</div>
                    </div>
                `).join('');
            } catch (e) {
                console.error('Search error:', e);
            }
        }

        async function viewConversation(id) {
            try {
                const res = await fetch('/api/conversations/' + id);
                const conv = await res.json();

                document.getElementById('modalBody').innerHTML = `
                    <div class="modal-grid">
                        <div class="modal-field"><div class="label">ID</div><div class="value">${conv.id}</div></div>
                        <div class="modal-field"><div class="label">Time</div><div class="value">${formatTime(conv.timestamp)}</div></div>
                        <div class="modal-field"><div class="label">Provider</div><div class="value">${conv.provider}</div></div>
                        <div class="modal-field"><div class="label">Model</div><div class="value">${conv.model}</div></div>
                        <div class="modal-field"><div class="label">Host</div><div class="value">${conv.request_host}</div></div>
                        <div class="modal-field"><div class="label">Confidence</div><div class="value">${(conv.confidence * 100).toFixed(0)}%</div></div>
                    </div>
                    <div class="message-box">
                        <h4>[Memo] Prompt</h4>
                        <div class="content">${escapeHtml(conv.prompt_text || '(empty)')}</div>
                    </div>
                    <div class="message-box">
                        <h4>[Response] Response</h4>
                        <div class="content">${escapeHtml(conv.response_text || '(empty)')}</div>
                    </div>
                `;

                document.getElementById('modalOverlay').classList.remove('hidden');
            } catch (e) {
                alert('Error loading conversation: ' + e.message);
            }
        }

        function closeModal() {
            document.getElementById('modalOverlay').classList.add('hidden');
        }

        async function loadProviders() {
            try {
                const res = await fetch('/api/providers');
                const data = await res.json();
                const grid = document.getElementById('providerGrid');

                if (!data.providers || data.providers.length === 0) {
                    grid.innerHTML = '<div class="loading">No providers loaded</div>';
                    return;
                }

                grid.innerHTML = data.providers.map(p => `
                    <div class="provider-card">
                        <div class="name">${escapeHtml(p.name)}</div>
                        <div class="domains">${escapeHtml(p.domains.slice(0, 2).join(', '))}${p.domains.length > 2 ? '...' : ''}</div>
                        <div class="count">${p.count} domain(s)</div>
                    </div>
                `).join('');
            } catch (e) {
                console.error('Providers error:', e);
            }
        }

        async function refreshProviders() {
            try {
                const res = await fetch('/api/providers/refresh', { method: 'POST' });
                const result = await res.json();
                alert('[OK] Added ' + result.added + ' new providers. Total: ' + result.total);
                loadProviders();
            } catch (e) {
                alert('[Error] Error: ' + e.message);
            }
        }

        async function killServer() {
            if (!confirm('[Confirm] Are you sure you want to stop the AITK web server?\n\nThis will close the web interface but will NOT stop the capture process if running.\n\nContinue?')) return;

            try {
                const res = await fetch('/api/kill', { method: 'POST' });
                const result = await res.json();
                if (result.success) {
                    alert('[OK] Server stopped. You can close this tab now.');
                } else {
                    alert('[Error] ' + (result.detail || 'Failed to stop server'));
                }
            } catch (e) {
                alert('[Error] ' + e.message);
            }
        }

        function confirmKillServer() {
            killServer();
        }

        function formatTime(isoString) {
            if (!isoString) return '';
            const d = new Date(isoString);
            return d.toLocaleString();
        }

        function escapeHtml(text) {
            if (!text) return '';
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        // Close modal on overlay click
        document.getElementById('modalOverlay').addEventListener('click', (e) => {
            if (e.target.id === 'modalOverlay') closeModal();
        });

        // Close modal on Escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') closeModal();
        });
    </script>
</body>
</html>
"""
