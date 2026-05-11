# Simple Explanation: What We Added To The Old Code

This file is for quick understanding.
It explains what changed compared to the old version of the project.

## 1) Database changed (biggest update)
Old version:
- Used SQLite (local `.db` file).

New version:
- Uses MariaDB with `pymysql`.
- Added a cleaner structure with two tables:
  - `users`
  - `fingerprint_templates`
- Templates are linked to users by numeric `user_id` (foreign key).

Why this is better:
- More professional structure.
- Easier to inspect in tools like HeidiSQL.
- Better data integrity and clearer relationships.

## 2) Security improvements
- Templates are still encrypted before storage.
- Added ignore rules in `.gitignore` for sensitive/generated files:
  - key folder
  - local DB files
  - generated output images

Why this is better:
- Reduces risk of committing sensitive files to GitHub.

## 3) Authentication safety fix
- In `matcher.py`, verify flow now checks if the probe fingerprint matches a different enrolled user better.
- If yes, access is denied.

Why this is better:
- Prevents impersonation (using user A fingerprint to login as user B).

## 4) Login UI improvement
- In `ui/main_window.py`, login now requires finger selection first.
- File picker filters dataset files by the selected finger.

Why this is better:
- Fewer wrong image selections.
- Cleaner and more consistent login experience.

## 5) Dependency update
- Added `pymysql` to `requirements.txt`.

Why this is needed:
- Required for Python to connect to MariaDB.

## 6) Documentation added
- Added `STUDENT_GUIDE.md` (full beginner guide).
- Updated `DB_CHANGELOG.md` with migration and change history.
- Added this file (`PARTNER_SIMPLE_CHANGES.md`) for quick partner review.

## Quick one-line summary
We migrated from SQLite to MariaDB, improved security and auth safety, improved login dataset filtering, and added beginner-friendly documentation for validation/presentation.
