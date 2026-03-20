#!/usr/bin/env python3
import PyKCS11
import os
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

os.environ['SOFTHSM2_CONF'] = os.path.expanduser('~/.config/softhsm2/softhsm2.conf')
LIB_PATH = '/usr/lib/softhsm/libsofthsm2.so'

pkcs11 = PyKCS11.PyKCS11Lib()
pkcs11.load(LIB_PATH)

slots = pkcs11.getSlotList(tokenPresent=True)
target_slot = next((s for s in slots if pkcs11.getTokenInfo(s).label.strip() == "BerlinChaWi"), None)

if target_slot is None:
    print(f"❌ Slot 'Wahlsektor-Test' nicht gefunden. Verfügbar: {[pkcs11.getTokenInfo(s).label.strip() for s in slots]}")
    exit(1)

# --- TOKEN INFOS AUSLESEN ---
token_info = pkcs11.getTokenInfo(target_slot)
token_label = token_info.label.strip()
token_serial = token_info.serialNumber.strip()
serial = getattr(token_info, 'serialNumber', '').strip()

print(f"✅ Token gefunden: {token_label}")
print(f"🔢 Token Serial: {serial}")

session = pkcs11.openSession(target_slot, PyKCS11.CKF_SERIAL_SESSION)

# --- FEHLERSUCHE ANFANG ---
objs = session.findObjects([(PyKCS11.CKA_CLASS, PyKCS11.CKO_PUBLIC_KEY)])
labels = [session.getAttributeValue(o, [PyKCS11.CKA_LABEL])[0] for o in objs]
print(f"Gefundene Public Keys auf dem Token: {labels}")

pub_objs = session.findObjects([(PyKCS11.CKA_CLASS, PyKCS11.CKO_PUBLIC_KEY), (PyKCS11.CKA_LABEL, "BerlinChaWi26")])

if not pub_objs:
    print("❌ Fehler: Kein Public Key mit dem Label 'WahlKey' gefunden.")
    print("💡 Nutze pkcs11-tool um den Key zu erstellen (siehe Befehl unten).")
    exit(1)
# --- FEHLERSUCHE ENDE ---

pub_obj = pub_objs[0]
attr = session.getAttributeValue(pub_obj, [PyKCS11.CKA_MODULUS, PyKCS11.CKA_PUBLIC_EXPONENT])

pub_key_obj = rsa.RSAPublicNumbers(
    int.from_bytes(bytes(attr[1]), 'big'),
    int.from_bytes(bytes(attr[0]), 'big')
).public_key()

with open('wahlsektor_pubkey.pem', 'wb') as f:
    f.write(pub_key_obj.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

session.closeSession()
print("✅ wahlsektor_pubkey.pem wurde erfolgreich erstellt.")