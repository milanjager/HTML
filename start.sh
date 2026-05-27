#!/usr/bin/env bash
# Motor Finder – spouštěcí skript

echo "🔧 Motor Finder – Range Rover / Discovery 2.7 TDV6"
echo "═══════════════════════════════════════════════════"

# Zkontrolovat Python
if ! command -v python3 &>/dev/null; then
  echo "❌ Python3 nenalezen!"
  exit 1
fi

# Nainstalovat závislosti pokud chybí
if ! python3 -c "import flask" 2>/dev/null; then
  echo "📦 Instalace závislostí..."
  pip3 install -r requirements.txt -q
fi

echo "✅ Závislosti OK"
echo "🌐 Spouštím server na http://localhost:5000"
echo "   Ukončení: Ctrl+C"
echo ""

python3 server.py
