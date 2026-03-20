#!/usr/bin/env python3
import json, hashlib
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, utils
from cryptography.hazmat.primitives.serialization import load_pem_public_key

with open('PubKey.pem', 'rb') as f:
    public_key = load_pem_public_key(f.read())

with open('wahlsektor_pubkey.pem', 'rb') as f:
    payload_bytes = f.read()

with open('wahlsektor_pubkey.pem.sig', 'r') as f:
    signature = bytes.fromhex(f.read().strip())

try:
    # Da wir in collect_data manuell gehasht haben, nutzen wir Prehashed
    digest = hashlib.sha256(payload_bytes).digest()
    public_key.verify(
        signature,
        digest,
        padding.PKCS1v15(),
        utils.Prehashed(hashes.SHA256())
    )
    print(f"✅ SIGNATUR GÜLTIG!: {digest}")
except Exception as e:
    print(f"❌ UNGÜLTIG: {e}")