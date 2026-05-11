# Database Migration & Demo Changelog

## Beginner Timeline: What We Changed From The Old Code

This section explains, in simple language, what was modified since the initial project version.

### 1) Storage Migration: SQLite -> MariaDB
- Old code stored templates in one local SQLite file.
- New code uses MariaDB with two linked tables: `users` and `fingerprint_templates`.
- Why this is better:
  - easier to inspect for demo/validation,
  - cleaner schema,
  - better data integrity via foreign keys,
  - avoids committing a local `.db` file.

### 2) Schema Normalization and User Linking
- Old approach stored template rows tied directly to user text in a flat table.
- New approach maps usernames to numeric IDs in `users`, then links templates via `user_id`.
- Why this helps:
  - stronger structure,
  - one source of truth for user identity,
  - easier joins/queries,
  - safer for auditing.

### 3) Security Hardening
- Added/kept encrypted template storage and HMAC-protected template payload.
- Prevented accidental sensitive file leakage by ignoring:
  - `secure_fingerprint/.keys/`
  - `secure_fingerprint/database/*.db`
  - generated output images in `secure_fingerprint/outputs/`
- Removed old generated DB/artifacts from tracked files where applicable.

### 4) Matching Logic Safety Fix
- `matcher.py` was updated with a cross-user safety check in `verify(...)`.
- Behavior now:
  - if a probe fingerprint best matches a different enrolled user, access is denied.
- Why this matters:
  - blocks impersonation attempts,
  - avoids signing in as user B with user A's fingerprint.

### 5) UI Improvement for Finger-Aware Login Dataset Picker
- `ui/main_window.py` login picker now requires finger selection first.
- File dialog now filters dataset by selected finger.
- Why this matters:
  - cleaner test flow,
  - fewer wrong-image selections,
  - behavior aligned with register page.

### 6) Dependency Update
- Added `pymysql` in `requirements.txt`.
- Why this matters:
  - required for MariaDB connection from Python.

### 7) Documentation Added for Validation
- Added beginner-focused explanation files, including:
  - `STUDENT_GUIDE.md`
  - this changelog (`DB_CHANGELOG.md`)
- Goal:
  - help explain architecture, workflow, and modifications during teacher validation.

## Exact Files Modified (High Level)

- `storage_manager.py`
  - migrated backend from SQLite to MariaDB (`pymysql`),
  - added DB bootstrap,
  - created normalized `users` + `fingerprint_templates` schema,
  - updated CRUD paths for username <-> numeric user ID mapping.

- `matcher.py`
  - added cross-user mismatch rejection in verification flow.

- `ui/main_window.py`
  - login image picker now respects selected finger and dataset filter.

- `requirements.txt`
  - added `pymysql`.

- `.gitignore`
  - added sensitive/generated paths to reduce accidental exposure.

- `STUDENT_GUIDE.md`
  - complete beginner explanation of project goals, workflow, files, DB, and security.

## What Stayed The Same

- Core biometric pipeline concept remains the same:
  - preprocess image,
  - extract minutiae,
  - build template,
  - compare with cosine similarity using threshold.

- The project remains a teaching/demo project, but now with cleaner security and DB structure.

Summary
- Migrated storage from a local SQLite file to MariaDB (InnoDB) with normalized schema.
- Templates are linked to numeric `users.id` (foreign key) for clearer auditing and referential integrity.
- Encrypted templates remain stored as ciphertext; HMAC-protected histogram vectors are stored in the template payload.

Why this change
- Numeric IDs + foreign keys make the schema easier to inspect with tools (HeidiSQL) and clearer for auditors/teachers.
- Moving away from a local SQLite file prevents accidentally committing raw DB files with sensitive data.

Files changed / added
- `storage_manager.py` — converted to use `pymysql` / MariaDB and created tables `users` and `fingerprint_templates` with FK.
- `.gitignore` — updated to ignore private key, generated DB files and fingerprint images.
- `DB_CHANGELOG.md` — this file.
- `demo_scenarios.py` — scripted demo for enrollment/verification/duplicate checks.

How to inspect the DB for the demo
- Start MariaDB server (platform-dependent). Example used during development:
  - Initialize data dir: `mysql_install_db.exe --datadir="C:\ProgramData\MariaDB\data"`
  - Start server: `mysqld.exe --datadir=C:\ProgramData\MariaDB\data`
  - Client: `mariadb.exe -u root`

- Using HeidiSQL: connect to `localhost:3306`, user `root` (no password in demo), open database `secure_fingerprint` and inspect tables `users` and `fingerprint_templates`.

Security notes (must read before demo)
- The workspace previously contained a Fernet master key at `secure_fingerprint/.keys/master.key`. That file has been removed from the repository and is now ignored by `.gitignore`. If you need to run the app locally, create a new key with `python -c "from encryption import TemplateEncryption; TemplateEncryption().write_key(path='secure_fingerprint/.keys/master.key')"` and keep it outside version control.
- The environment variable `SECURE_PRINT_KEY` is used for HMAC protection. Do not use the default `dev-key-CHANGE-ME` for real evaluations.

Rollbacks and git history
- If the sensitive `master.key` was already committed to git history, use `git filter-repo` or `BFG` to scrub it from history and coordinate with your instructor before pushing rewritten history.

Demo checklist
1. Ensure `pymysql` is installed: `python -m pip install -r requirements.txt` (or `pip install pymysql`).
2. Start MariaDB and ensure app can connect.
3. Run `python demo_scenarios.py` to exercise enrollment, duplicate checks, and verification cases.

For questions or to include this in your demo script, ask me to run or adapt the demo to use specific sample images from `dataset/SOCOFing/`.
