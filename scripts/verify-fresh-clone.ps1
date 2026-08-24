param(
    [Parameter(Mandatory=$true)][string]$RepoUrl
)
$ErrorActionPreference = "Stop"
$verifyRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("lenny-fresh-" + [guid]::NewGuid().ToString("N"))
try {
    git clone --depth 1 $RepoUrl $verifyRoot
    Set-Location $verifyRoot
    Copy-Item ".env.example" ".env"
    docker compose up -d postgres ollama
    docker compose exec ollama ollama pull all-minilm
    docker compose exec ollama ollama pull qwen2.5:3b
    docker compose up -d --build backend frontend
    $healthy=$false
    foreach($attempt in 1..30){
        try {
            $health=Invoke-RestMethod "http://localhost:8000/api/health"
            if($health.components.postgres -eq "healthy"){$healthy=$true;break}
        } catch {}
        Start-Sleep -Seconds 2
    }
    if(-not $healthy){throw "Fresh-clone health check did not become ready."}
    docker compose run --rm backend pytest -q backend/tests
    Write-Host "Fresh-clone verification passed." -ForegroundColor Green
} finally {
    if(Test-Path $verifyRoot){
        Set-Location ([System.IO.Path]::GetTempPath())
        docker compose -f (Join-Path $verifyRoot "docker-compose.yml") down -v 2>$null
        Remove-Item $verifyRoot -Recurse -Force
    }
}
