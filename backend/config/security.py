import base64
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# Import our application settings to get the secret key
from .config import settings

# --- Encryption Setup ---
# It's crucial that APP_SECRET_KEY is set and is sufficiently random.
# We need to derive a cryptographic key from our APP_SECRET_KEY.
# Fernet requires a 32-byte URL-safe base64-encoded key.

def _derive_key(secret_key: str) -> bytes:
    """
    Derives a Fernet-compatible key from the APP_SECRET_KEY.
    Uses PBKDF2HMAC for key derivation, which is a standard practice.
    """
    # A salt is used to add randomness. Ideally, store/generate this securely,
    # but for simplicity, we'll use a fixed (but ideally unique per deployment) salt.
    # In a real production system, consider generating/storing this salt securely.
    salt = b'some_fixed_salt_wizard' # CHANGE THIS IN PRODUCTION if possible
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000, # Number of iterations, higher is more secure but slower
    )
    # Derive the key from the application's main secret key
    key = base64.urlsafe_b64encode(kdf.derive(secret_key.encode()))
    return key

try:
    # Derive the key once when the module is loaded
    _encryption_key = _derive_key(settings.APP_SECRET_KEY)
    _fernet = Fernet(_encryption_key)
    print("✅ Security module initialized successfully.")
except Exception as e:
    print(f"❌ FATAL: Failed to initialize encryption key: {e}")
    print("Ensure APP_SECRET_KEY is set correctly in the .env file.")
    _fernet = None

# --- Encryption/Decryption Functions ---

def encrypt_token(token: str) -> bytes | None:
    """
    Encrypts a token using Fernet symmetric encryption.

    Args:
        token: The plaintext token string.

    Returns:
        The encrypted token as bytes, or None if encryption fails.
    """
    if not _fernet:
        print("❌ Encryption failed: Fernet not initialized.")
        return None
    try:
        return _fernet.encrypt(token.encode())
    except Exception as e:
        print(f"❌ Error encrypting token: {e}")
        return None

def decrypt_token(encrypted_token: bytes) -> str | None:
    """
    Decrypts a token using Fernet symmetric encryption.

    Args:
        encrypted_token: The encrypted token as bytes (retrieved from DB).

    Returns:
        The decrypted plaintext token string, or None if decryption fails.
    """
    if not _fernet:
        print("❌ Decryption failed: Fernet not initialized.")
        return None
    try:
        # Decrypt the bytes and decode back to a string
        return _fernet.decrypt(encrypted_token).decode()
    except Exception as e:
        # Includes InvalidToken errors if the key is wrong or data is corrupt
        print(f"❌ Error decrypting token: {e}")
        return None
