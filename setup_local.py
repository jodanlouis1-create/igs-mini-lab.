import getpass
import hashlib
import secrets
from pathlib import Path

if __name__ == "__main__":
    password = getpass.getpass("Choose a lab password (at least 10 characters): ")
    if len(password) < 10:
        raise SystemExit("Use at least 10 characters.")
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    with Path(__file__).with_name(".env").open("x") as config:
        config.write(f"JWT_SECRET_KEY={secrets.token_hex(32)}\nADMIN_SALT={salt}\nADMIN_HASH={digest}\n")
    print("Login username: admin")
