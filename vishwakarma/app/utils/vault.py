import os
import base64
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class SecretVault:
    def __init__(self, storage_path: str):
        self.storage_path = storage_path
        self.vault_file = os.path.join(storage_path, "secrets.vkt") # .vkt = Vishwakarma Token
        self.key_file = os.path.join(storage_path, ".vk_master")
        self._key = self._get_or_create_key()
        self._cipher = Fernet(self._key)

    def _get_or_create_key(self) -> bytes:
        if os.path.exists(self.key_file):
            with open(self.key_file, "rb") as f:
                return f.read()
        
        # Generate a key based on PBKDF2 with a salt and a machine-semi-unique seed
        # For MVP, we'll just generate a random Fernet key and save it securely
        key = Fernet.generate_key()
        os.makedirs(os.path.dirname(self.key_file), exist_ok=True)
        with open(self.key_file, "wb") as f:
            f.write(key)
        # Apply restricted permissions if on Unix
        try:
            os.chmod(self.key_file, 0o600)
        except:
            pass
        return key

    def save_secret(self, key: str, value: str):
        secrets = self._load_all_secrets()
        secrets[key] = value
        self._save_all_secrets(secrets)

    def get_secret(self, key: str, default: str = None) -> str:
        secrets = self._load_all_secrets()
        return secrets.get(key, default)

    def _load_all_secrets(self) -> dict:
        if not os.path.exists(self.vault_file):
            return {}
        
        try:
            with open(self.vault_file, "rb") as f:
                encrypted_data = f.read()
            if not encrypted_data:
                return {}
            decrypted_data = self._cipher.decrypt(encrypted_data)
            import json
            return json.loads(decrypted_data.decode())
        except Exception as e:
            print(f"Vault error: {e}")
            return {}

    def _save_all_secrets(self, secrets: dict):
        import json
        data = json.dumps(secrets).encode()
        encrypted_data = self._cipher.encrypt(data)
        with open(self.vault_file, "wb") as f:
            f.write(encrypted_data)

    @staticmethod
    def hash_id(data: str) -> str:
        """Utility for SHA-256 hashing if needed for ID indexing"""
        return hashlib.sha256(data.encode()).hexdigest()
