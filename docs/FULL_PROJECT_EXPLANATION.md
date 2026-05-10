# Secure Fingerprint — Full Project Explanation

This document summarizes the entire project: purpose, architecture, dataflow, file-by-file responsibilities, important functions, libraries used, how to run, demo screenshots to capture, known limitations, and next steps. Use this to prepare your oral defense.

----

## 1. Project goal (short)
Build a desktop fingerprint enrollment and authentication demo that:
- Accepts fingerprint images (from dataset or file),
- Preprocesses and extracts minutiae,
- Builds a non-invertible template (distance histogram / vector),
- Protects templates with encryption, stores them locally, and
- Performs identification/verification with a similarity score and threshold.

This project is educational: it demonstrates the full biometric pipeline and secure storage, not a production biometric system.

----

## 2. High-level dataflow and logic
1. User triggers enrollment (UI) with a `User ID` and selects up to 4 finger images.
2. For each image: preprocess (CLAHE → blur → threshold → skeletonize), extract minutiae (crossing-number), compute pairwise distances, quantize distances into a fixed-size histogram (the template), HMAC-protect bucket data and/or build vector.
3. Serialize template to JSON, encrypt it with a symmetric key (Fernet) and save to SQLite database (`fingerprint_templates`).
4. For authentication: user provides fingerprint image (and optionally finger selection); image is processed the same way to produce a probe template; compare probe histogram to stored histograms using cosine similarity; decision using threshold (MATCH_THRESHOLD ~ 0.72).

Key takeaways: the matching uses histogram cosine similarity (not raw minutiae graph matching). Encryption protects templates at rest.

----

## 3. Folder structure (what matters)
- `main.py` — app entrypoint. Launches the UI.
- `ui/main_window.py` — full PyQt6 GUI (enroll, login, dataset picker, panels). Primary demo UI.
- `preprocessor.py` — preprocessing pipeline (CLAHE, blur, Otsu thresholding, skeletonize).
- `minutiae.py` — Crossing Number minutiae extractor, visualization and helpers.
- `template_generator.py` — convert minutiae into pairwise-distance histogram and HMAC vector; compute cosine similarity.
- `matcher.py` — high-level enrollment, identify, verify logic; threshold constant (MATCH_THRESHOLD).
- `encryption.py` — TemplateEncryption using Fernet (symmetric); helpers to encrypt/decrypt JSON templates.
- `storage_manager.py` — SQLite storage of encrypted templates (CRUD). Table `fingerprint_templates` stores `user_id`, `encrypted_template`, `n_minutiae`, `kind_ratio`, timestamps and `metadata` JSON.
- `dataset/` — SOCOFing dataset tree (Real / Altered variants) used for demo images.
- `docs/` — documentation and the Overleaf LaTeX report created earlier.

----

## 4. Important files & functions (where to point examiners)
Reference these in your slides and point to the lines when asked for evidence.

- `preprocessor.py`
  - `apply_clahe(gray)` — local contrast enhancement using OpenCV CLAHE (see around line ~24).
  - `apply_skeleton(binary)` — skeletonize using `skimage.morphology.skeletonize` (line ~41).
  - `preprocess_image(...)` — full pipeline that saves skeleton image (lines ~49–58).

- `minutiae.py`
  - `crossing_number(skeleton, x, y)` — computes crossing number and classifies ridge ending / bifurcation (line ~26).
  - `extract_minutiae(skeleton)` — runs CN across skeleton to collect minutiae (lines ~49–74).
  - `draw_minutiae(image, minutiae)` — visualization helper (line ~104).

- `template_generator.py`
  - `build_distance_vector(pts, n_buckets)` — pairs distances and computes histogram (lines ~80–89).
  - HMAC per-bucket logic and vector creation (lines ~108–116).
  - `compare_histograms(t1, t2)` — cosine similarity on raw histograms (lines ~126–131).

- `matcher.py`
  - `MATCH_THRESHOLD = 0.72` (line ~20).
  - `enroll(user_id, template)` — persists template via storage manager (line ~65).
  - `identify(probe)` — 1-to-N identification loop and returns best match (line ~87).
  - `verify(user_id, probe)` — 1-to-1 check across user's templates (line ~139).

- `encryption.py`
  - `TemplateEncryption` — loads/generates Fernet key, encrypt_template, decrypt_template (class region lines ~33–64).
  - `encrypt_fingerprint_template` / `decrypt_fingerprint_template` convenience wrappers.

- `storage_manager.py`
  - Table creation: `CREATE TABLE IF NOT EXISTS fingerprint_templates (...)` (lines ~35–49). Note: `user_id` currently UNIQUE, which enforces one template per user.
  - `save_template(user_id, encrypted_template, ...)` inserts a new row (lines ~75–110) and raises ValueError on duplicate user.
  - `get_template`, `get_all_templates`, `delete_template`, `delete_all_templates`, and utility stats helpers.

- `ui/main_window.py`
  - `_FingerSelector` and `_FingerPanel` classes — UI building blocks for finger selection and dataset browsing (panels ~290–360 and ~1002–1086).
  - `_open_dataset_picker(key)` — shows dataset dialog filtered by selected finger (around line ~913).
  - `_enroll()` — main enroll action: collects templates from panels, pre-checks duplicates, calls `_matcher.enroll(user_id, template)` for the selected template(s) (around lines ~951–979).

----

## 5. Tools / Libraries used and why
- Python 3.10+ — language and runtime.
- NumPy — numeric arrays and distance computations.
- OpenCV (`cv2`) — CLAHE, Gaussian blur, Otsu thresholding, image I/O.
- scikit-image — skeletonize function (thinning to single-pixel ridges).
- cryptography (Fernet) — simple, secure symmetric encryption for template confidentiality.
- SQLite3 (stdlib) — local persistent storage for templates.
- PyQt6 — desktop UI framework used for a richer desktop demo.
- scipy (KDTree if used) — spatial indexing for filters in minutiae processing (if present).

Why these choices (short): OpenCV + scikit-image are standard for image processing; Fernet provides safe symmetric encryption with authenticated encryption; SQLite is lightweight and sufficient for a demo; PyQt6 provides a modern UI quickly.

----

## 6. How to run (commands)
Open a terminal in project root and run:

```powershell
python -m pip install -r requirements.txt
python main.py
```

If using a venv:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

Expected result: PyQt UI opens with an Overview / Enroll / Login flow. Use dataset mode and finger cards to load images from `dataset/SOCOFing`.

----

## 7. What to capture for the presentation (quick list)
(Short checklist matching the LaTeX report):
- Enrollment screen with finger selection and dataset mode.
- Dataset picker showing filtered filenames for a finger.
- Preprocessing example (original image and skeleton). Use the same subject for clarity.
- Minutiae overlay on skeleton.
- Template histogram/vector output.
- Successful match dialog with similarity score.
- DB row showing encrypted template (via sqlite3 command or DB browser).
- Terminal showing `python main.py` run without import errors.

----

## 8. Known limitations & talking points (what the teacher may ask)
- Template protection: project uses symmetric Fernet encryption for storage. Fernet protects confidentiality and integrity but is not a fuzzy-vault template-protection scheme. If asked, explain that fuzzy vault provides irreversible helper data enabling matching without revealing minutiae; implementing it requires extra math and testing.
- Multi-finger per user: current DB schema enforces `user_id` unique — so only one template per user is saved. UI displays up to 4 fingers but the persistence enforces one record per user. You can explain this tradeoff and that a quick DB migration would enable N templates per user.
- Matching method: histogram/cosine similarity is simpler and faster than graph-based minutiae matching; it's pedagogical and easier to evaluate (FAR/FRR metrics).
- No hardware sensor integration (pyfingerprint) and no transport TLS because project is local desktop.

----

## 9. Quick Q&A bullets (ready answers)
- Why Fernet and not AES-256 directly? Fernet is an authenticated-encryption API that yields safe AES-based encryption (with HMAC) and is simple to use securely; it hides pitfalls.
- Is the template reversible? No — templates are histograms over pairwise distances, not raw minutiae coordinates; encrypted at rest.
- How to improve security quickly? Add hybrid encryption (wrap the Fernet key using an EC key pair) and implement a fuzzy-vault helper-data protection.

----

## 10. Next steps you can deliver in 1 hour (prioritized)
1. Add a short README appendix clearly explaining cryptography choices and limitations (30 min).
2. Fix DB schema to allow multiple templates per user (45–90 min) — reversible migration script included.
3. Add small evaluation script to compute matching scores across a few SOCOFing pairs to show FAR/FRR numbers (60–120 min).

----

## 11. Contact pointers in the code (where to edit for common tasks)
- To change matching threshold: edit `MATCH_THRESHOLD` in `matcher.py`.
- To change encryption behavior (e.g., wrap with asymmetric keys): modify `encryption.py` and call helper after generating Fernet key.
- To allow multi-finger per user: modify `storage_manager.py` table SQL (remove UNIQUE on `user_id`, add `finger_label`), then update UI `ui/main_window.py` `_enroll()` to save each processed template.

----

## 12. Final motivational note
This project already demonstrates all core biometric steps and a secure storage demonstration. With a few small, focused changes (most importantly, clarifying the cryptography choices and optionally allowing multiple templates per user), you'll be well prepared to explain and defend it.

Good luck with your presentation — tell me which short change you want me to implement first and I will do it now.
