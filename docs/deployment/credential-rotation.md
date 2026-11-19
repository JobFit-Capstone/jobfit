# Replace credentials that were included in shared environment files

Use this procedure if credentials were published or shared beyond authorized
recipients. The release review did not establish that this happened; credential
replacement is not a prerequisite for committing the reviewed code.

Rotation means issuing a replacement credential, changing every application
that uses it, and invalidating the old credential. Deleting a ZIP or excluding
`.env` from a Git commit does not invalidate a copied key. The November 19
release checks did not rotate provider keys or the database password.

Do not paste either old or new keys into chat, issues, screenshots or source.
Enter replacements directly in local `backend/.env` and the hosting provider's
secret settings. Keep copies out of future ZIPs and review service usage for
unexpected activity. No change to public frontend keys is needed merely because
the Supabase URL and anon key are visible; they are designed to be public.

| Credential | Replacement procedure | App setting |
| --- | --- | --- |
| Supabase database password | In the project's Database → Settings, reset the database password. Retrieve the updated connection string via Connect. This affects all database clients; update those clients and restart the backend. | `DATABASE_URL`; percent-encode a password containing URL-special characters rather than inserting it unescaped. Update other active env/hosting settings using that password. |
| Anthropic | Create a replacement API key in Claude Console → API keys. Update the backend, verify an editor request, then disable/delete the old key. | `ANTHROPIC_API_KEY` |
| Voyage | Create a new secret key in the Voyage dashboard's API keys section. Update the backend and verify embedding generation, then revoke the old key in that dashboard. | `VOYAGE_API_KEY` |
| JSearch / RapidAPI | Use the RapidAPI application's key rotation controls; update the backend, verify a search and retire the old application key. | `JSEARCH_API_KEY` |

The backend normally connects directly to PostgreSQL using `DATABASE_URL`; its
observed database role bypasses RLS. This is distinct from a Supabase service-role
API key. Service-role/secret API keys must also remain server-side; if one was
shared, replace/revoke it through Supabase key management. The release script
loads an admin key in memory through the authenticated CLI and does not write it
to source or the saved report. It is not a frontend environment variable.

After replacements, restart services and run `python -m scripts.check_database`
from `backend/`, a fresh upload/pasted analysis, an editor request, and an explicit
live search. Provider unit tests mock these calls and cannot verify replacements.
Verify the old credentials are rejected before marking rotation complete.

Official references:

- [Supabase database password reset](https://supabase.com/kb/troubleshooting/how-do-i-reset-my-supabase-database-password-oTs5sB)
- [Supabase connection strings](https://supabase.com/docs/guides/database/connecting-to-postgres)
- [Claude API key management](https://platform.claude.com/docs/en/manage-claude/authentication)
- [Voyage API keys](https://docs.voyageai.com/docs/api-key-and-installation)
- [RapidAPI key rotation](https://docs.rapidapi.com/v2.0/docs/keys-and-key-rotation)
