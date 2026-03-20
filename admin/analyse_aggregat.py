import matplotlib.pyplot as plt
import requests
from matplotlib import rcParams

from admin.check_result import signature_is_valid

# Deutsche Schriftart
rcParams['font.family'] = 'DejaVu Sans'
rcParams['axes.unicode_minus'] = False

# API-Endpoint
ELECTION_ID = 85
URL = f"https://localhost:8000/v1/election/{ELECTION_ID}"

# Parteifarben
PARTY_COLORS = {
    'SPD': '#E3000F',
    'CDU': '#1A1A1A',
    'GRÜNE': '#46962B',
    'Die Linke': '#BE3075',
    'AfD': '#009EE0',
    'FDP': '#FFED00',
    'BSW': '#8B008B',
    'FREIE WÄHLER': '#FF8C00',
    'Volt': '#502274',
    'Die PARTEI': '#8B0000',
    'Tierschutzpartei': '#228B22',
    'MLPD': '#DC143C',
    'BüSo': '#FFD700',
    'SGP': '#8B4513',
    'BÜNDNIS DEUTSCHLAND': '#000080',
    'MERA25': '#FF1493',
    'PdF': '#4169E1',
    'Team Todenhöfer': '#4682B4',
    'Sonstige': '#D3D3D3',
}

try:
    response = requests.get(URL, verify=False, timeout=30)
    response.raise_for_status()
    data = response.json()
except Exception as e:
    print(f"❌ Fehler: {e}")
    exit(1)

# ALLE Wahlbezirke aggregieren
all_bezirke = list(data.keys())
print(f"📊 Aggregiere {len(all_bezirke)} Wahlbezirk(e): {', '.join(all_bezirke)}")

# Gesamtstimmen für jede Partei summieren
party_total_votes = {}  # {"F1": 123, "F2": 456, ...}
first_metadata = {}

for bezirk_id in all_bezirke:
    bezirk = data[bezirk_id]
    result = bezirk['result']
    signature = bezirk['signature']
    public_key = bezirk['public_key']

    # Wenn Prüfung ungültig, überspringen
    if not signature_is_valid(result, public_key, signature):
        print(f"❌ Signatur für Bezirk {bezirk_id} ist ungültig!")
        continue
    print(f"✅ Signatur für Bezirk {bezirk_id} ist gültig!")

    metadata = result['metadata']
    votes = result['data']

    if not first_metadata:
        first_metadata = metadata

    # Zweitstimmen (F1, F2, ...) summieren
    for key, value in votes.items():
        if key.startswith('F') and key[1:].isdigit():  # F1, F2, ... F18
            party_total_votes[key] = party_total_votes.get(key, 0) + value

# Partei-Codes und aggregierte Stimmen extrahieren
party_data = []

p_keys = sorted(
    [k for k in first_metadata.keys() if k.startswith('P') and k[1:].isdigit()],
    key=lambda x: int(x[1:])
)

for p_key in p_keys:
    idx = p_key[1:]  # "1", "2", ...
    party_name = first_metadata.get(p_key, '').strip()
    vote_value = party_total_votes.get(f'F{idx}', 0)  # Aggregierte Zweitstimme

    if party_name and vote_value > 0:
        party_data.append((party_name, vote_value))

# Gesamtstimmen berechnen
total_votes = sum(v for _, v in party_data)

# Prozente berechnen + 5%-Filter
parties_above_5 = []
votes_above_5 = []
sonstige_percent = 0.0

for name, vote_count in party_data:
    percent = (vote_count / total_votes) * 100 if total_votes > 0 else 0

    if percent >= 5.0:
        parties_above_5.append(name)
        votes_above_5.append(percent)
    else:
        sonstige_percent += percent

if sonstige_percent > 0:
    parties_above_5.append('Sonstige')
    votes_above_5.append(round(sonstige_percent, 1))

# Farben zuweisen
bar_colors = []
for name in parties_above_5:
    color = PARTY_COLORS.get(name)
    if not color:
        for key, value in PARTY_COLORS.items():
            if key.lower() in name.lower() or name.lower() in key.lower():
                color = value
                break
    bar_colors.append(color if color else '#808080')

# Vertikales Balkendiagramm erstellen
plt.figure(figsize=(12, 7))
bars = plt.bar(parties_above_5, votes_above_5, color=bar_colors,
               edgecolor='black', linewidth=0.8)

# Beschriftung
wahlkreis_name = first_metadata['wahlkreis'] if first_metadata else f"Wahlkreis {ELECTION_ID}"
gemeinde = first_metadata['gemeinde'] if first_metadata else ""

plt.ylabel('Zweitstimmen in Prozent', fontsize=11)
plt.title(
    f'WAHLKREIS {ELECTION_ID} – {gemeinde}\n{wahlkreis_name}\n({len(all_bezirke)} Wahlbezirke, {total_votes:,} gültige Stimmen)',
    fontsize=14, fontweight='bold', pad=20)

plt.xticks(rotation=45, ha='right', fontsize=9)

# JEDER Balken bekommt eine Prozentangabe
for bar, percent in zip(bars, votes_above_5):
    height = bar.get_height()

    plt.text(bar.get_x() + bar.get_width() / 2, height + 0.5,
             f'{percent:.1f}%',
             ha='center', va='bottom',
             fontsize=10, fontweight='bold', color='black',
             bbox=dict(boxstyle='round,pad=0.3', facecolor='white',
                       alpha=0.9, edgecolor='none'))

# 5%-Linie
plt.axhline(y=5.0, color='red', linestyle='--', linewidth=0.8,
            alpha=0.6, label='5%-Hürde')

plt.ylim(0, max(votes_above_5) + 3 if votes_above_5 else 10)
plt.grid(axis='y', linestyle='--', alpha=0.4)
plt.legend(fontsize=9, loc='upper right')
plt.tight_layout()

plt.show()

# Console-Ausgabe zur Kontrolle
print(f"\n📊 WAHLKREIS {ELECTION_ID} – Zweitstimmen (aggregiert)")
print(f"Gesamt: {total_votes:,} gültige Stimmen aus {len(all_bezirke)} Bezirk(en)")
print("-" * 50)
for name, vote_count in party_data:
    pct = (vote_count / total_votes) * 100 if total_votes > 0 else 0
    marker = "✓" if pct >= 5.0 else "✗"
    print(f"{marker} {name:25} {vote_count:6,} Stimmen  {pct:5.1f}%")
