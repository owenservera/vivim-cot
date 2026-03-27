# AITK Certificate Complete Installation Script
# Installs mitmproxy CA certificate to all required Windows stores

$ErrorActionPreference = "Stop"

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  AITK Certificate Installation - PowerShell" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Get certificate path
$CertPath = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.cer"
$PemPath = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem"

Write-Host "Certificate path: $CertPath" -ForegroundColor Gray

# Check if certificate exists
if (-not (Test-Path $CertPath)) {
    Write-Host "Certificate file not found! Generating new certificate..." -ForegroundColor Yellow
    
    # Generate certificate using mitmdump
    Write-Host "Starting mitmdump to generate certificates..." -ForegroundColor Gray
    $mitmProcess = Start-Process "mitmdump" -ArgumentList "-p", "0", "-q" -PassThru -NoNewWindow
    Start-Sleep -Seconds 3
    
    # Stop mitmdump
    Write-Host "Stopping mitmdump..." -ForegroundColor Gray
    Stop-Process -Name "mitmdump" -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
    
    if (-not (Test-Path $CertPath)) {
        Write-Host "ERROR: Failed to generate certificate!" -ForegroundColor Red
        Write-Host "Please run: mitmdump -p 0 -q" -ForegroundColor Yellow
        exit 1
    }
    Write-Host "Certificate generated successfully!" -ForegroundColor Green
}

# Load certificate
try {
    $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($CertPath)
    Write-Host "Certificate loaded:" -ForegroundColor Green
    Write-Host "  Subject: $($cert.Subject)" -ForegroundColor Gray
    Write-Host "  Issuer: $($cert.Issuer)" -ForegroundColor Gray
    Write-Host "  Thumbprint: $($cert.Thumbprint)" -ForegroundColor Gray
    Write-Host "  Valid: $($cert.NotBefore) to $($cert.NotAfter)" -ForegroundColor Gray
} catch {
    Write-Host "ERROR: Failed to load certificate: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Step 1: Removing old certificates..." -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Function to remove certificates from a store
function Remove-CertFromStore {
    param($StoreName, $StoreLocation)
    
    try {
        $store = New-Object System.Security.Cryptography.X509Certificates.X509Store($StoreName, $StoreLocation)
        $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
        
        $certs = $store.Certificates | Where-Object { $_.Subject -like "*mitmproxy*" }
        foreach ($c in $certs) {
            Write-Host "  Removing from $StoreName\$StoreLocation: $($c.Thumbprint)" -ForegroundColor Gray
            $store.Remove($c)
        }
        
        $store.Close()
        $store.Dispose()
    } catch {
        Write-Host "  Warning: Could not remove from $StoreName - $_" -ForegroundColor Yellow
    }
}

# Remove from all stores
Remove-CertFromStore "Root" "LocalMachine"
Remove-CertFromStore "CA" "LocalMachine"
Remove-CertFromStore "Root" "CurrentUser"
Remove-CertFromStore "CA" "CurrentUser"

Write-Host "Old certificates removed." -ForegroundColor Green
Write-Host ""

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Step 2: Installing to Certificate Stores..." -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# Function to install certificate to a store
function Install-CertToStore {
    param($StoreName, $StoreLocation, $CertPath)
    
    try {
        $store = New-Object System.Security.Cryptography.X509Certificates.X509Store($StoreName, $StoreLocation)
        $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
        
        $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($CertPath)
        $store.Add($cert)
        
        $store.Close()
        $store.Dispose()
        
        Write-Host "  [OK] Installed to $StoreName\$StoreLocation" -ForegroundColor Green
        return $true
    } catch {
        Write-Host "  [FAIL] $StoreName\$StoreLocation - $_" -ForegroundColor Red
        return $false
    }
}

# Track installation results
$results = @{
    "Root\LocalMachine" = $false
    "CA\LocalMachine" = $false
    "Root\CurrentUser" = $false
    "CA\CurrentUser" = $false
}

# Install to all required stores
Write-Host ""
Write-Host "Installing to Local Machine stores (requires admin)..." -ForegroundColor Yellow
$results["Root\LocalMachine"] = Install-CertToStore "Root" "LocalMachine" $CertPath
$results["CA\LocalMachine"] = Install-CertToStore "CA" "LocalMachine" $CertPath

Write-Host ""
Write-Host "Installing to Current User stores..." -ForegroundColor Yellow
$results["Root\CurrentUser"] = Install-CertToStore "Root" "CurrentUser" $CertPath
$results["CA\CurrentUser"] = Install-CertToStore "CA" "CurrentUser" $CertPath

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Installation Summary" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

$successCount = 0
foreach ($store in $results.Keys) {
    $status = if ($results[$store]) { "[OK]" } else { "[FAIL]" }
    $color = if ($results[$store]) { "Green" } else { "Yellow" }
    Write-Host "  $status $store" -ForegroundColor $color
    if ($results[$store]) { $successCount++ }
}

Write-Host ""
Write-Host "Successfully installed to $successCount of 4 stores." -ForegroundColor White

# Verify installation
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Verification" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

try {
    # Check Root\LocalMachine
    $store = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", "LocalMachine")
    $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadOnly)
    $foundCerts = $store.Certificates | Where-Object { $_.Subject -like "*mitmproxy*" }
    Write-Host "  Root\LocalMachine: $($foundCerts.Count) certificate(s) found" -ForegroundColor Gray
    $store.Close()
    $store.Dispose()
    
    # Check Root\CurrentUser
    $store = New-Object System.Security.Cryptography.X509Certificates.X509Store("Root", "CurrentUser")
    $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadOnly)
    $foundCerts = $store.Certificates | Where-Object { $_.Subject -like "*mitmproxy*" }
    Write-Host "  Root\CurrentUser: $($foundCerts.Count) certificate(s) found" -ForegroundColor Gray
    $store.Close()
    $store.Dispose()
} catch {
    Write-Host "  Verification failed: $_" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  IMPORTANT: Next Steps" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  1. CLOSE ALL BROWSER WINDOWS COMPLETELY" -ForegroundColor Yellow
Write-Host "     - Chrome/Edge: Close all windows, check Task Manager" -ForegroundColor Gray
Write-Host "     - Firefox: Close completely (has separate certificate store)" -ForegroundColor Gray
Write-Host ""
Write-Host "  2. For Firefox users:" -ForegroundColor Yellow
Write-Host "     Firefox uses its own certificate store." -ForegroundColor Gray
Write-Host "     Go to: Settings > Privacy & Security > View Certificates" -ForegroundColor Gray
Write-Host "     Import: $CertPath" -ForegroundColor Gray
Write-Host "     Check: 'Trust this CA to identify websites'" -ForegroundColor Gray
Write-Host ""
Write-Host "  3. Restart your browser and test" -ForegroundColor Yellow
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
