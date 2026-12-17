param(
    [Parameter(Mandatory = $true)]
    [string]$Subject,

    [Parameter(Mandatory = $true)]
    [string]$PfxPath,

    [Parameter(Mandatory = $true)]
    [string]$Password
)

$securePassword = ConvertTo-SecureString -String $Password -Force -AsPlainText
$cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject $Subject -CertStoreLocation "Cert:\CurrentUser\My"
$pfxDir = Split-Path -Parent $PfxPath
if (-not (Test-Path $pfxDir)) {
    New-Item -ItemType Directory -Path $pfxDir -Force | Out-Null
}
Export-PfxCertificate -Cert $cert -FilePath $PfxPath -Password $securePassword | Out-Null
Export-Certificate -Cert $cert -FilePath ($PfxPath -replace '\.pfx$', '.cer') | Out-Null
Import-Certificate -FilePath ($PfxPath -replace '\.pfx$', '.cer') -CertStoreLocation "Cert:\CurrentUser\Root" | Out-Null
Import-Certificate -FilePath ($PfxPath -replace '\.pfx$', '.cer') -CertStoreLocation "Cert:\CurrentUser\TrustedPublisher" | Out-Null
Write-Output $cert.Thumbprint
