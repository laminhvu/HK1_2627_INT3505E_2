$BASE = if ($env:BASE) { $env:BASE } else { "http://127.0.0.1:5000" }


$tmp = Join-Path $env:TEMP "demo_bai2"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
Set-Content -Path "$tmp\login_ok.json"  -Value '{"username":"admin","password":"admin123"}' -Encoding ascii
Set-Content -Path "$tmp\login_bad.json" -Value '{"username":"admin","password":"sai"}' -Encoding ascii
Set-Content -Path "$tmp\missing.json"   -Value '{"name":"x"}' -Encoding ascii
Set-Content -Path "$tmp\badtype.json"   -Value '{"name":"x","price":"abc"}' -Encoding ascii

Write-Host "=== LOP 1a: khong token -> 401 ==="
curl.exe -s -o NUL -w 'HTTP %{http_code}\n' "$BASE/products"

Write-Host "`n=== LOP 1b: login lay token ==="
$TOKEN = (curl.exe -s -X POST "$BASE/login" -H "Content-Type: application/json" -d "@$tmp\login_ok.json" | ConvertFrom-Json).token
Write-Host ("token: " + $TOKEN.Substring(0, [Math]::Min(25, $TOKEN.Length)) + "...")

Write-Host "`n=== LOP 1c: co token -> 200 ==="
curl.exe -s -w '\nHTTP %{http_code}\n' -H "Authorization: Bearer $TOKEN" "$BASE/products"

Write-Host "`n=== LOP 2: security headers ==="
curl.exe -si "$BASE/healthz" | Select-String -Pattern "^(HTTP|x-content-type|x-frame|content-security|referrer)"

Write-Host "`n=== LOP 4a: thieu field -> 422 ==="
curl.exe -s -w '\nHTTP %{http_code}\n' -X POST "$BASE/products" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d "@$tmp\missing.json"

Write-Host "`n=== LOP 4b: sai kieu -> 422 ==="
curl.exe -s -w '\nHTTP %{http_code}\n' -X POST "$BASE/products" -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d "@$tmp\badtype.json"

Write-Host "`n=== LOP 3: spam /login 8 lan -> 429 ==="
1..8 | ForEach-Object {
    Write-Host -NoNewline "lan ${_}: "
    curl.exe -s -o NUL -w 'HTTP %{http_code}\n' -X POST "$BASE/login" -H "Content-Type: application/json" -d "@$tmp\login_bad.json"
}
