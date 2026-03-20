#!/bin/bash

# Konfiguration
SO_PIN="123456"
OUTPUT_FILE="hsm_tokens.txt"
TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")

# Bezirk-Labels (offizielle Abkürzungen)
LABELS=(
    "BerlinMitte"
    "BerlinPank"
    "BerlinRein"
    "BerlinSpan"
    "BerlinStZe"
    "BerlinChaWi"
    "BerlinTeSch"
    "BerlinNeuk"
    "BerlinFrKr"
    "BerlinTrKoe"
    "BerlinMaHe"
    "BerlinLicht"
)

# Header für die Ausgabedatei
cat > "$OUTPUT_FILE" << EOF
========================================
HSM Token Übersicht - Berlin Wahl
Erstellt am: $TIMESTAMP
========================================

EOF

echo "Starte Token-Erstellung für ${#LABELS[@]} Bezirke..."
echo ""

# Durch alle Labels iterieren
for LABEL in "${LABELS[@]}"; do
    # Zufällige 4-stellige PIN generieren
    PIN=$(shuf -i 1000-9999 -n 1)

    echo "Erstelle Token: $LABEL (PIN: $PIN)"

    # Token initialisieren und Ausgabe abfangen
    OUTPUT=$(softhsm2-util --init-token --free --label "$LABEL" --so-pin "$SO_PIN" --pin "$PIN" 2>&1)

    # Serial aus der Ausgabe extrahieren (suche nach "Serial:" oder "Token serial number")
    SERIAL=$(echo "$OUTPUT" | grep -oP 'Serial:\s*\K[0-9a-fA-F]+' | head -1)

    # Fallback: Wenn Serial nicht gefunden wurde, versuche anderes Format
    if [ -z "$SERIAL" ]; then
        SERIAL=$(echo "$OUTPUT" | grep -oP 'token\s*\K[0-9a-fA-F]+' | head -1)
    fi

    # In die Textdatei schreiben
    cat >> "$OUTPUT_FILE" << EOF
Bezirk: $LABEL
  PIN:    $PIN
  SO-PIN: $SO_PIN
  Serial: ${SERIAL:-N/A}
  Status: $(echo "$OUTPUT" | grep -q "Error" && echo "FEHLER" || echo "OK")

EOF

    # Nach der Token-Erstellung im Loop:
    KEY_LABEL="Wahl${LABEL:6}25"  # Extrahiert "Mitte" aus "BerlinMitte" und fügt Jahr hinzu

    pkcs11-tool --module /usr/lib/softhsm/libsofthsm2.so \
                --login --pin "$PIN" \
                --label "$KEY_LABEL" \
                --keypairgen --key-type rsa:2048 \
                --id 01 \
                --usage-sign \
                2>/dev/null

    echo "  Key:  $KEY_LABEL" >> "$OUTPUT_FILE"

    # Kurze Pause zwischen den Tokens
    sleep 0.5
done

echo ""
echo "========================================"
echo "Fertig! Alle Daten wurden in '$OUTPUT_FILE' gespeichert."
echo "========================================"

# Datei anzeigen
cat "$OUTPUT_FILE"