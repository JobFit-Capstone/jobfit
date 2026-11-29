"""Hosted two-account acceptance check, with backup before the bucket correction.

Requires authenticated Supabase CLI access. Keys/tokens stay in memory. Creates
only temporary Auth accounts and test objects, and removes them in finally.
Writes private backups and a credential-free report under --output-dir.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
from urllib.parse import urlparse
from uuid import uuid4

import httpx
import pymupdf
from sqlalchemy import text

from config.settings import settings
from database.session import sync_engine

BUCKET = "resume-pdfs"
VERSION = "20261119000000"


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + "\n")
    path.chmod(0o600)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-ref", required=True)
    parser.add_argument("--api-base-url", required=True, help="Deployed JobFit backend URL")
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--apply-bucket-settings", action="store_true")
    args = parser.parse_args()
    if urlparse(settings.supabase_url).hostname != f"{args.project_ref}.supabase.co":
        raise SystemExit("Project reference does not match configured Supabase URL.")
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    output.chmod(0o700)
    result = {"checks": [], "cleanup": [], "migration_applied": False}
    accounts, paths = [], set()

    def check(name, passed, **details):
        result["checks"].append({"name": name, "passed": bool(passed), **details})
        print(f"{'PASS' if passed else 'FAIL'} {name}", flush=True)
        if not passed:
            raise AssertionError(name)

    # Never echo CLI stdout: it contains the admin credential.
    cli = subprocess.run(["supabase", "projects", "api-keys", "--project-ref", args.project_ref,
                          "--output", "json", "--reveal"], capture_output=True, text=True, timeout=120)
    if cli.returncode:
        raise SystemExit("Could not load API keys using authenticated Supabase CLI.")
    keys = json.loads(cli.stdout)
    admin = next(row["api_key"] for row in keys if row.get("name") == "service_role")
    anon = next(row["api_key"] for row in keys if row.get("name") == "anon")
    base = settings.supabase_url.rstrip("/")
    with httpx.Client(base_url=base, timeout=60) as client:
        def headers(token=admin):
            return {"apikey": admin if token == admin else anon, "Authorization": f"Bearer {token}"}

        def request(method, path, *, token=admin, **kwargs):
            return client.request(method, path, headers={**headers(token), **kwargs.pop("headers", {})}, **kwargs)

        def api_request(method, path, token, **kwargs):
            return httpx.request(method, args.api_base_url.rstrip("/") + path,
                                 headers={"Authorization": f"Bearer {token}"}, timeout=60, **kwargs)

        def download(path, token=admin):
            return request("GET", f"/storage/v1/object/authenticated/{BUCKET}/{path}", token=token,
                           params={"release_check": uuid4().hex}, headers={"Cache-Control": "no-cache"})

        def upload(path, data, token, mime="application/pdf"):
            paths.add(path)
            return request("POST", f"/storage/v1/object/{BUCKET}/{path}", token=token,
                           headers={"Content-Type": mime}, content=data)

        def list_files(prefix=""):
            found, offset = [], 0
            while True:
                response = request("POST", f"/storage/v1/object/list/{BUCKET}",
                                   json={"prefix": prefix, "limit": 1000, "offset": offset})
                response.raise_for_status()
                page = response.json()
                for entry in page:
                    path = f"{prefix}/{entry['name']}".lstrip("/")
                    if entry.get("id") is None:
                        found.extend(list_files(path))
                    else:
                        found.append({**entry, "path": path})
                if len(page) < 1000:
                    return found
                offset += 1000

        try:
            # Back up bucket metadata, policy definitions, and every existing PDF
            # before making the hosted change. No names/contents enter the report.
            with sync_engine.connect() as db:
                db.execute(text("SET TRANSACTION READ ONLY"))
                before = dict(db.execute(text("SELECT * FROM storage.buckets WHERE id=:id"), {"id": BUCKET}).mappings().one())
                policies = [dict(row) for row in db.execute(text("""
                    SELECT * FROM pg_policies WHERE schemaname='storage' AND tablename='objects'
                    ORDER BY policyname
                """)).mappings()]
            files = list_files()
            backup = output / "bucket-backup"
            backup.mkdir(mode=0o700, exist_ok=True)
            for index, entry in enumerate(files):
                data = download(entry["path"])
                data.raise_for_status()
                saved = backup / f"object-{index}.bin"
                saved.write_bytes(data.content)
                saved.chmod(0o600)
                entry.update(backup_file=saved.name, sha256=hashlib.sha256(data.content).hexdigest(), bytes=len(data.content))
            write_json(backup / "manifest.json", {"bucket": before, "policies": policies, "objects": files})
            check("bucket backup completed before migration", True, objects=len(files), bytes=sum(row["bytes"] for row in files))
            if args.apply_bucket_settings:
                sql = (Path(__file__).resolve().parents[2] / "supabase/migrations" /
                       f"{VERSION}_resume_pdf_bucket_settings.sql").read_text()
                with sync_engine.begin() as db:
                    db.execute(text(sql))
                    if db.scalar(text("SELECT to_regclass('supabase_migrations.schema_migrations')")):
                        db.execute(text("""
                            INSERT INTO supabase_migrations.schema_migrations (version, name, statements)
                            VALUES (:version, 'resume_pdf_bucket_settings', :statements)
                            ON CONFLICT (version) DO NOTHING
                        """), {"version": VERSION, "statements": [sql]})
                result["migration_applied"] = True
            with sync_engine.connect() as db:
                after = dict(db.execute(text("""
                    SELECT public, file_size_limit, allowed_mime_types FROM storage.buckets WHERE id=:id
                """), {"id": BUCKET}).mappings().one())
                after_policies = [dict(row) for row in db.execute(text("""
                    SELECT * FROM pg_policies WHERE schemaname='storage' AND tablename='objects'
                    ORDER BY policyname
                """)).mappings()]
            check("hosted bucket private with 5 MiB/PDF limits", after == {
                "public": False, "file_size_limit": 5242880, "allowed_mime_types": ["application/pdf"]})
            check("hosted policies preserved", policies == after_policies, count=len(after_policies))
            result["bucket_settings"] = after

            tokens = []
            for label in ("a", "b"):
                email = f"jobfit-release-{uuid4().hex}-{label}@example.invalid"
                password = secrets.token_urlsafe(32)
                response = request("POST", "/auth/v1/admin/users", json={
                    "email": email, "password": password, "email_confirm": True,
                    "user_metadata": {"full_name": "Temporary release check"}})
                response.raise_for_status()
                account = response.json()["id"]
                accounts.append(account)
                login = client.post("/auth/v1/token?grant_type=password", headers={"apikey": anon},
                                    json={"email": email, "password": password})
                login.raise_for_status()
                check(f"real account {label.upper()} authenticated", login.json()["user"]["id"] == account)
                tokens.append(login.json()["access_token"])
            a, b = tokens
            with pymupdf.open() as pdf:
                pdf.new_page().insert_text((72, 72), "Temporary JobFit storage acceptance PDF")
                contents = pdf.tobytes()
            parsed = api_request("POST", "/api/resumes/upload", a,
                                 files={"file": ("synthetic.pdf", contents, "application/pdf")})
            check("A creates a resume through the backend", parsed.is_success)
            resume_id = parsed.json()["resume_id"]
            own = f"{accounts[0]}/{resume_id}.pdf"
            check("A cannot upload directly to Storage", not upload(own, contents, a).is_success)
            stored = api_request("POST", f"/api/resumes/{resume_id}/pdf", a,
                                 files={"file": ("synthetic.pdf", contents, "application/pdf")})
            check("A stores the original through the backend", stored.status_code == 204)
            check("A reads own PDF", download(own, a).content == contents)
            read = download(own, b)
            check("B cannot read A object", not read.is_success, status=read.status_code)
            listed = request("POST", f"/storage/v1/object/list/{BUCKET}", token=b,
                             json={"prefix": f"{accounts[0]}/", "limit": 1000})
            check("B cannot list A folder", listed.is_success and listed.json() == [], status=listed.status_code)
            deleted = request("DELETE", f"/storage/v1/object/{BUCKET}", token=b, json={"prefixes": [own]})
            check("B cannot delete A object", (not deleted.is_success or deleted.json() == [])
                  and download(own, a).content == contents, status=deleted.status_code)
            intrusion = upload(f"{accounts[0]}/{uuid4()}.pdf", contents, b)
            check("B cannot upload into A folder", not intrusion.is_success, status=intrusion.status_code)
            public = client.get(f"/storage/v1/object/public/{BUCKET}/{own}")
            check("anonymous public URL cannot read private PDF", not public.is_success, status=public.status_code)
            non_pdf = upload(f"{accounts[0]}/release-{uuid4().hex}.txt", b"not a PDF", admin, "text/plain")
            mime_error = non_pdf.json()
            mime_reason = str(mime_error).lower()
            check("Storage rejects non-PDF MIME", not non_pdf.is_success and
                  (str(mime_error.get("statusCode")) == "415" or "mime" in mime_reason),
                  status=non_pdf.status_code, storage_status=mime_error.get("statusCode"))
            oversized = upload(f"{accounts[0]}/release-big-{uuid4().hex}.pdf", contents + b"0" * 5242881, admin)
            size_error = oversized.json()
            size_reason = str(size_error).lower()
            check("Storage rejects PDF above 5 MiB", not oversized.is_success and
                  (str(size_error.get("statusCode")) == "413" or "maximum allowed size" in size_reason),
                  status=oversized.status_code, storage_status=size_error.get("statusCode"))
            check("A PDF unchanged after negative tests", download(own, a).content == contents)
            deleted = api_request("DELETE", f"/api/resumes/{resume_id}", a)
            after_delete = download(own, a)
            check("A deletes own PDF", deleted.is_success and not after_delete.is_success,
                  delete_status=deleted.status_code, returned_count=None,
                  fresh_read_status=after_delete.status_code)
            late = api_request("POST", f"/api/resumes/{resume_id}/pdf", a,
                               files={"file": ("synthetic.pdf", contents, "application/pdf")})
            check("delayed upload cannot recreate a deleted PDF", late.status_code == 404
                  and not download(own, a).is_success)
            late_provider = upload(own, contents, admin)
            check("Storage metadata guard rejects late privileged upload", not late_provider.is_success
                  and not download(own, a).is_success)
        except Exception as exc:
            # Do not emit request headers, tokens, API keys or provider responses.
            result["error_type"] = type(exc).__name__
            print(f"Check stopped: {type(exc).__name__}", flush=True)
        finally:
            if paths:
                cleanup = request("DELETE", f"/storage/v1/object/{BUCKET}", json={"prefixes": sorted(paths)})
                result["cleanup"].append({"test_objects_removed": cleanup.is_success})
            for account in accounts:
                cleanup = request("DELETE", f"/auth/v1/admin/users/{account}")
                result["cleanup"].append({"test_account_removed": cleanup.is_success})
            write_json(output / "storage-report.json", result)
    return 0 if not result.get("error_type") and all(all(row.values()) for row in result["cleanup"]) else 1


if __name__ == "__main__":
    os.umask(0o077)
    raise SystemExit(main())
