# ADDED / MODIFIED FUNCTIONS — Summary

This file lists functions and classes that were added or meaningfully modified during our work on this repository, with short descriptions and where to find them. Use this to explain to your teacher exactly what we added and why.

- `ui/main_window.py`
  - `_FingerSelector` (class): 4-button finger selector widget. Provides UI for picking which finger (hand/finger) to enroll or use during verification. Connects to the rest of the UI and emits selected finger state.
  - `_FingerPanel` (class): single finger enrollment card used in the Register grid. Emits `browse_requested` to open dataset picker and shows a thumbnail/placeholder.
  - `_dataset_filter_for_key(key)` (function): builds a file dialog filter string for the selected finger key (e.g., `L_thumb`) so only matching SOCOFing files are shown.
  - `_open_dataset_picker(self, key)` (method): opens a QFileDialog rooted at the currently selected SOCOFing mode and uses `_dataset_filter_for_key` to restrict files; loads the selected image into the corresponding panel and processes it.
  - `_set_dataset_mode(self, mode)` (method): updates the UI dataset mode (Real / Altered Easy / Altered Medium / Altered Hard) and refreshes dataset label.
  - `_enroll(self)` (method) — modified: enrollment action amended to process multiple panels, perform duplicate template pre-check using the matcher, and call `_matcher.enroll(user_id, template)`; updates progress UI and status messages.

- `encryption.py`
  - `TemplateEncryption` (class) & helpers: class that loads/generates a Fernet key and provides `encrypt_template` / `decrypt_template` methods; convenience functions `encrypt_fingerprint_template` / `decrypt_fingerprint_template` were included for template-level operations. (Existing module verified and referenced in docs.)

- `storage_manager.py`
  - Table creation and CRUD functions (`save_template`, `get_template`, `update_template`, `delete_template`, `delete_all_templates`, `get_all_templates`) — no new functions added, but storage use was exercised (DB reset, queries) and referenced in the report. Note: the `fingerprint_templates` schema enforces UNIQUE `user_id` (explainable during defense).

- `preprocessor.py`, `minutiae.py`, `template_generator.py`, `matcher.py`
  - No new functions added during our edits — these modules were inspected, documented, and referenced in the created docs. Important functions to point to during defense:
    - `preprocessor.py`: `apply_clahe`, `apply_skeleton`, full `preprocess_image` pipeline.
    - `minutiae.py`: `crossing_number`, `extract_minutiae`, `draw_minutiae`.
    - `template_generator.py`: `build_distance_vector`, HMAC bucket logic, `compare_histograms` (cosine similarity).
    - `matcher.py`: `MATCH_THRESHOLD`, `enroll`, `identify`, `verify`.

- `docs/` (new)
  - `docs/overleaf_report.tex`: Overleaf-ready LaTeX compliance report mapping the cahier to the codebase and listing missing obligatory items.
  - `docs/FULL_PROJECT_EXPLANATION.md`: Complete file-by-file explanation, flow, tools, run steps, demo checklist, and talking points.
  - `docs/ADDED_FUNCTIONS.md` (this file).

- `requirements.txt` / `README.md` (modified)
  - `requirements.txt`: added runtime dependencies needed by edited UI and pipeline (`PyQt6`, `scikit-image`, `scipy`, etc.).
  - `README.md`: updated to accurately reflect the project's architecture and usage (PyQt6-based UI, dataset configuration, run steps).

----

If you want, I can also generate a short patch file that shows the exact diffs we introduced in `ui/main_window.py` (the functions above) so you can show the precise code snippets during your defense. Do you want that diff file? (yes/no)