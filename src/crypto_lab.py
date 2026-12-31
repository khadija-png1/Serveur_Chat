import base64
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AES_KEY = bytes.fromhex(os.environ.get("LAB_AES_KEY", "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff"))
DES_KEY = bytes.fromhex(os.environ.get("LAB_DES_KEY", "0123456789abcdef"))

def encrypt_message(plaintext: str, suite: str = "AES-GCM") -> dict:
    data = plaintext.encode("utf-8")
    suite = (suite or "AES-GCM").upper()
    if suite == "DES-LAB":
        iv = os.urandom(8)
        padder = padding.PKCS7(64).padder()
        padded = padder.update(data) + padder.finalize()
        cipher = Cipher(algorithms.DES(DES_KEY), modes.CBC(iv))
        enc = cipher.encryptor()
        ct = enc.update(padded) + enc.finalize()
        return {"suite": "DES-LAB", "iv_b64": base64.b64encode(iv).decode(), "ct_b64": base64.b64encode(ct).decode(), "tag_b64": None}
    nonce = os.urandom(12)
    ct = AESGCM(AES_KEY).encrypt(nonce, data, None)
    return {"suite": "AES-GCM", "iv_b64": base64.b64encode(nonce).decode(), "ct_b64": base64.b64encode(ct).decode(), "tag_b64": "included-in-gcm"}

def decrypt_payload(payload: dict) -> tuple[bool, str]:
    suite = (payload.get("suite") or "AES-GCM").upper()
    iv = base64.b64decode(payload["iv_b64"])
    ct = base64.b64decode(payload["ct_b64"])
    if suite == "DES-LAB":
        try:
            cipher = Cipher(algorithms.DES(DES_KEY), modes.CBC(iv))
            dec = cipher.decryptor()
            padded = dec.update(ct) + dec.finalize()
            unpadder = padding.PKCS7(64).unpadder()
            plain = unpadder.update(padded) + unpadder.finalize()
            return True, plain.decode("utf-8", errors="replace")
        except Exception as exc:
            return False, f"Erreur DES-LAB: {exc}"
    try:
        plain = AESGCM(AES_KEY).decrypt(iv, ct, None)
        return True, plain.decode("utf-8", errors="replace")
    except InvalidTag:
        return False, "REJETÉ: échec d'authentification AES-GCM (InvalidTag)"

def flip_bit_test(plaintext: str, suite: str = "AES-GCM", byte_index: int = 0, bit_mask: int = 0x01) -> dict:
    pkg = encrypt_message(plaintext, suite)
    ct = bytearray(base64.b64decode(pkg["ct_b64"]))
    if not ct:
        return {"error": "Ciphertext vide"}
    idx = max(0, min(byte_index, len(ct) - 1))
    ct[idx] ^= (bit_mask & 0xFF)
    pkg["ct_b64"] = base64.b64encode(bytes(ct)).decode()
    ok, result = decrypt_payload(pkg)
    return {
        "suite": pkg["suite"],
        "flipped_byte_index": idx,
        "bit_mask": hex(bit_mask & 0xFF),
        "accepted_by_receiver": ok,
        "result": result,
    }
