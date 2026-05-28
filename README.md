# 🔧 Motor Finder – Range Rover / Discovery 2.7 TDV6

Nástroj pro prohledávání inzertních serverů s autodíly. Zaměřen na motory Range Rover, Discovery a Land Rover s motorizací **2.7 TDV6 diesel (276DT)**.

## Prohledávané servery

| Server | Kategorie |
|--------|-----------|
| 🔴 **Bazoš.cz** | Auto sekce |
| 🔵 **Sauto.cz** | Autodíly |
| 🟡 **Tipcars.com** | Náhradní díly |
| 🟣 **Sbazar.cz** | Vše |
| 🟢 **Avizo.cz** | Autodíly |

## Spuštění

### Požadavky
- Python 3.8+
- pip

### Instalace a start

```bash
# Naklonovat repozitář
git clone <repo-url>
cd motor-finder

# Jednoduchý start (instalace + spuštění)
bash start.sh

# Nebo manuálně:
pip install -r requirements.txt
python server.py
```

Otevřít prohlížeč: **http://localhost:5000**

## Funkce

- 🔍 **Paralelní vyhledávání** na 5 serverech současně
- 🏷️ **Filtrování podle zdroje** – kliknutím na badge
- 💰 **Řazení podle ceny** (vzestupně / sestupně)
- 📎 **Přímé odkazy** – otevří hledání přímo na daném serveru
- 🖼️ **Náhledové fotky** z inzerátů
- ⚡ **Rychlé chipsové zkratky** pro časté dotazy:
  - Motor 2.7 TDV6
  - Discovery 2.7
  - 276DT motor
  - Hlava motoru
  - Turbodmychadlo
  - Převodovka

## Architektura

```
motor-finder/
├── index.html      # Frontend (vanilla JS, CSS)
├── server.py       # Flask backend + web scrapery
├── requirements.txt
├── start.sh        # Spouštěcí skript
└── README.md
```

### API Endpoints

| Endpoint | Popis |
|----------|-------|
| `GET /api/search?q=...` | Hlavní vyhledávání |
| `GET /api/sources` | Seznam zdrojů |
| `GET /api/quicklinks?q=...` | Přímé URL na servery |

## Klíčová slova

Motor, Range Rover, Discovery 3, Discovery 4, Land Rover, 2.7, TDV6, 276DT, diesel
