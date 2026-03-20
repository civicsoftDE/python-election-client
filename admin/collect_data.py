#!/usr/bin/env python3
import PyKCS11
import os, json, sys, hashlib
from datetime import datetime, timezone

os.environ['SOFTHSM2_CONF'] = os.path.expanduser('~/.config/softhsm2/softhsm2.conf')
LIB_PATH = '/usr/lib/softhsm/libsofthsm2.so'

# 1. Daten & Payload (DATEI-INPUT statt JSON-Eingabe)
PEM_FILE = "wahlsektor_pubkey.pem"

if not os.path.exists(PEM_FILE):
    print(f"❌ Datei '{PEM_FILE}' nicht gefunden.")
    sys.exit(1)

with open(PEM_FILE, 'rb') as f:
    payload_bytes = f.read()

print(f"📄 Datei '{PEM_FILE}' geladen ({len(payload_bytes)} Bytes)")

# 2. Hashing & DigestInfo (Das "Rezept" für die Signatur)
digest = hashlib.sha256(payload_bytes).digest()
# SHA-256 DigestInfo Prefix (ASN.1)
prefix = b'\x30\x31\x30\x0d\x06\x09\x60\x86\x48\x01\x65\x03\x04\x02\x01\x05\x00\x04\x20'
to_sign = prefix + digest

# 3. HSM Signatur
pin = "1234" # Dein PIN
pkcs11 = PyKCS11.PyKCS11Lib()
pkcs11.load(LIB_PATH)
slots = pkcs11.getSlotList(tokenPresent=True)
target_slot = next((s for s in slots if pkcs11.getTokenInfo(s).label.strip() == "WahlToken"), None)
session = pkcs11.openSession(target_slot, PyKCS11.CKF_SERIAL_SESSION | PyKCS11.CKF_RW_SESSION)

session.login(pin)
priv_key = session.findObjects([(PyKCS11.CKA_CLASS, PyKCS11.CKO_PRIVATE_KEY), (PyKCS11.CKA_LABEL, "myKey")])[0]
sig_raw = session.sign(priv_key, to_sign, PyKCS11.Mechanism(PyKCS11.CKM_RSA_PKCS, None))
signature = bytes(bytearray(sig_raw)).rjust(256, b'\x00')
session.logout()
session.closeSession()

# 4. Speichern
# with open("test.json", "w") as f: f.write(payload_json)
with open("wahlsektor_pubkey.pem.sig", "w") as f: f.write(signature.hex())
print("✅ Signatur erstellt.")