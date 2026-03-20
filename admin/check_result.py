import hashlib
import json

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, utils
from cryptography.hazmat.primitives.serialization import load_pem_public_key


def signature_is_valid(payload: dict, pem_public_key: str, signature_hex: str) -> bool:
    public_key = load_pem_public_key(pem_public_key.encode('utf-8'))
    payload_json = json.dumps(payload, sort_keys=False, separators=(',', ':'), ensure_ascii=False)
    payload_bytes = payload_json.encode('utf-8')
    signature = bytes.fromhex(signature_hex.strip())
    try:
        digest = hashlib.sha256(payload_bytes).digest()
        public_key.verify(
            signature,
            digest,
            padding.PKCS1v15(),
            utils.Prehashed(hashes.SHA256())
        )
        return True
    except InvalidSignature:
        return False
