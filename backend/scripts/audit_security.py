"""Read-only security metadata inventory; never prints credentials or user data.

Run from backend: python -m scripts.audit_security
This inventories configured database state; it is not an end-to-end RLS test.
"""

import json

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.session import sync_engine


QUERIES = {
    "connection_role": """
        SELECT rolsuper AS superuser, rolbypassrls AS bypass_rls
        FROM pg_roles WHERE rolname = current_user
    """,
    "public_table_rls": """
        SELECT c.relname AS table_name, c.relrowsecurity AS rls_enabled
        FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relkind IN ('r', 'p')
        ORDER BY c.relname
    """,
    "policies": """
        SELECT schemaname, tablename, policyname, roles, cmd, qual, with_check
        FROM pg_policies
        WHERE schemaname = 'public'
           OR (schemaname = 'storage' AND tablename = 'objects')
        ORDER BY schemaname, tablename, policyname
    """,
    "resume_pdf_bucket": """
        SELECT id, public, file_size_limit, allowed_mime_types
        FROM storage.buckets WHERE id = 'resume-pdfs'
    """,
    "public_security_definers": """
        SELECT p.proname AS function_name, p.proconfig AS settings,
               has_function_privilege('anon', p.oid, 'EXECUTE') AS anon_execute,
               has_function_privilege('authenticated', p.oid, 'EXECUTE') AS authenticated_execute
        FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'public' AND p.prosecdef
        ORDER BY p.proname
    """,
}


def main() -> int:
    try:
        with sync_engine.connect() as connection:
            connection.execute(text("SET TRANSACTION READ ONLY"))
            report = {
                name: [dict(row) for row in connection.execute(text(sql)).mappings()]
                for name, sql in QUERIES.items()
            }
    except SQLAlchemyError:
        print("Security inventory failed. Check database connectivity and metadata permissions.")
        return 1
    print(json.dumps(report, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
