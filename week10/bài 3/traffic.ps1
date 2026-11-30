# Sinh traffic trong 3 phut: co request thanh cong, cham, 404 va 500
# Chay: powershell -ExecutionPolicy Bypass -File traffic.ps1
param([int]$Minutes = 3, [string]$Base = "http://localhost:5000")

$end = (Get-Date).AddMinutes($Minutes)
Write-Host "Dang gui traffic den $Base trong $Minutes phut... (Ctrl+C de dung)"
while ((Get-Date) -lt $end) {
    1..5 | ForEach-Object { curl.exe -s -o NUL "$Base/products" }
    curl.exe -s -o NUL "$Base/slow"
    curl.exe -s -o NUL "$Base/khong-co"    # 404
    curl.exe -s -o NUL "$Base/error"       # 500
    Start-Sleep -Milliseconds 300
}
Write-Host "Xong."
