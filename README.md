# Bot de trading simulado (en la nube, gratis)
Corre solo cada hora en GitHub Actions. Tu compu puede estar apagada.

## Montaje (5 minutos)
1. Creá cuenta en github.com → **New repository** (público, ej. `trading-bot`).
2. **Add file → Upload files**: subí TODO el contenido de esta carpeta (incluida `.github/workflows/bot.yml`) → Commit.
3. **Settings → Pages** → Source: *GitHub Actions* (el workflow del bot publica el panel tras cada ejecución).
4. **Actions → bot → Run workflow** (la primera vez, para no esperar la hora).
5. Tu panel: https://drgonzo95.github.io/claude-trading-bot/

## Estrategia
Datos: Kraken (BTC, ETH, SOL, velas 1h). Compra si hay tendencia alcista (EMA50>EMA200) y suman ≥2 puntos de: momentum (EMA12/26), RSI<30, ruptura de máximo 20 velas.
Gestión: riesgo 1% del capital por operación, stop trailing 2×ATR, máx 30% por activo, comisión 0,26%. Capital ficticio: $10.000.
Editá las constantes al inicio de `bot.py` para ajustar.
