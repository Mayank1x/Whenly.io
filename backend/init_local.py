from pathlib import Path
import secrets

env = Path(__file__).resolve().parents[1] / ".env"
password = secrets.token_hex(24)
with env.open("x") as f:
    f.write(
        f"POSTGRES_PASSWORD={password}\nDATABASE_URL=postgresql+psycopg://whenly:{password}@127.0.0.1:55432/whenly\nSEED={secrets.token_hex(32)}\nAPP_URL=http://localhost:3217\nPRODUCTION=0\n"
    )
