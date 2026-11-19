"""Check browser configuration, build output and commit candidates without printing secrets."""

import base64
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlparse

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = {"VITE_API_BASE_URL", "VITE_SUPABASE_URL", "VITE_SUPABASE_ANON_KEY"}


def private_key(value):
    if value.startswith("sb_secret_"):
        return True
    try:
        payload = value.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
        return claims.get("role") == "service_role"
    except (ValueError, IndexError, UnicodeDecodeError):
        return False


def main():
    secrets, failures = {}, []
    for path in [ROOT / "backend/.env", ROOT / "backend/.env.docker", ROOT / ".env"]:
        template = dotenv_values(path.with_name(path.name + ".example"))
        for key, value in dotenv_values(path).items():
            if not value or value.lower().startswith(("your_", "replace_", "change_me")):
                continue
            if value == template.get(key):
                continue  # Already-public template defaults are not credentials.
            if key == "DATABASE_URL":
                if urlparse(value).hostname in {"localhost", "127.0.0.1", "db", "postgres"}:
                    continue  # Public local-development defaults are not secrets.
                password = unquote(urlparse(value).password or "")
                if len(password) >= 8:
                    secrets[f"{path.relative_to(ROOT)}:database password"] = password.encode()
            if any(term in key for term in ("SECRET", "PASSWORD", "API_KEY", "DATABASE_URL", "SERVICE_ROLE")) and len(value) >= 12:
                secrets[f"{path.relative_to(ROOT)}:{key}"] = value.encode()
    for path in (ROOT / "frontend").glob(".env*"):
        for key, value in dotenv_values(path).items():
            if key.startswith("VITE_") and (key not in ALLOWED or private_key(value or "")):
                failures.append(f"Unsafe browser configuration key: {path.relative_to(ROOT)}:{key}")
    names = subprocess.check_output(["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"], cwd=ROOT)
    paths = {ROOT / name.decode() for name in names.split(b"\0") if name}
    paths.update(path for path in (ROOT / "frontend/dist").rglob("*") if path.is_file())
    for path in sorted(paths):
        if not path.is_file():
            continue
        content = path.read_bytes()
        if path.is_relative_to(ROOT / "frontend"):
            encoded = content.decode("utf-8", errors="ignore")
            candidates = re.findall(r"eyJ[\w-]+\.[\w-]+\.[\w-]+|sb_secret_[A-Za-z0-9_-]{20,}", encoded)
            if any(private_key(value) for value in candidates):
                failures.append(f"Privileged Supabase key in browser file: {path.relative_to(ROOT)}")
        for label, value in secrets.items():
            if value in content:
                failures.append(f"Secret match ({label}) in {path.relative_to(ROOT)}")
    for failure in failures:
        print(failure)
    print(f"Scanned {len(paths)} commit/build files and frontend env keys; {len(failures)} findings. Secret values omitted.")
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
