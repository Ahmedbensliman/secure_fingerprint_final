# 🔐 SecurePrint — Biometric Authentication with Encrypted Template Protection

<div align="center">

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![Cryptography](https://img.shields.io/badge/AES--256-Fernet-FF6B6B?style=for-the-badge)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![GDPR](https://img.shields.io/badge/GDPR-Compliant-00875A?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**A secure fingerprint identification system that protects biometric templates using AES-256 encryption combined with the Fuzzy Vault scheme — ensuring that even if the database is compromised, the original fingerprint data cannot be reconstructed or reversed.**

[Features](#features) · [Architecture](#architecture) · [Installation](#installation) · [Usage](#usage) · [Security](#security--gdpr-compliance) · [Roadmap](#roadmap)

</div>

---

## Overview

SecurePrint implements a full biometric authentication pipeline following **Privacy by Design** principles (GDPR / ISO 27001). The system never stores raw fingerprint images — only non-invertible mathematical templates, encrypted at rest with AES-256.

The project is inspired by foundational research:
- **Juels & Sudan (2002)** — *A Fuzzy Vault Scheme* — binding a cryptographic key to noisy biometric data
- **Maurya et al. (2025)** — Combining minutiae transformation with ECC for revocable, non-invertible templates (EER of 0.0% on FVC2002 DB1)

---

## Features

| Module | Description |
|---|---|
| `preprocessor.py` | Image normalization, binarization, skeletonization |
| `minutiae.py` | Ridge ending & bifurcation detection via Crossing Number algorithm |
| `template.py` | Non-invertible feature vector generation (GDPR-compliant) |
| `encryption.py` | AES-256 / Fernet symmetric encryption of templates |
| `matcher.py` | Euclidean distance matching with configurable threshold |
| `ui/main_window.py` | Tkinter interface for enrollment and verification |

---

## Architecture

```
Input Image
    │
    ▼
┌─────────────────────┐
│  1. Preprocessing   │  ← Normalization, binarization, thinning (OpenCV)
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  2. Minutiae        │  ← Ridge endings + bifurcations (CrossNumber)
│     Extraction      │
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  3. Template        │  ← Non-invertible feature vector (distances, angles)
│     Generation      │
└────────┬────────────┘
         │
    ┌────┴─────┐
    │          │
    ▼          ▼
┌────────┐  ┌──────────────────┐
│ Fuzzy  │  │  AES-256         │
│ Vault  │  │  Encryption      │  ← Template encrypted before storage
│(opt.)  │  │  (Fernet)        │
└────────┘  └────────┬─────────┘
                     │
                     ▼
            ┌─────────────────┐
            │  SQLite DB      │  ← Stores: id_user, encrypted_template, IV, salt
            │  (encrypted     │
            │   BLOB only)    │
            └────────┬────────┘
                     │
                     ▼
            ┌─────────────────┐
            │  Authenticator  │  ← Decrypt → Extract → Compare → Accept/Reject
            └─────────────────┘
```

---

## Project Structure

```
secure_fingerprint/
├── data/
│   └── sample/                # Sample images from FVC2002 / SOCOFing
├── database/                  # SQLite file (gitignored)
├── modules/
│   ├── preprocessor.py        # Phase 2 — image preprocessing
│   ├── minutiae.py            # Phase 3 — feature extraction
│   ├── template.py            # Phase 4 — template generation
│   ├── encryption.py          # Phase 5 — AES-256 encryption (CORE)
│   └── matcher.py             # Phase 6 — authentication matching
├── ui/
│   └── main_window.py         # Phase 7 — Tkinter enrollment/verification UI
├── notebooks/
│   └── demo.ipynb             # Visual pipeline walkthrough
├── main.py                    # Entry point
├── requirements.txt
├── .gitignore
├── SECURITY.md
└── README.md
```

---

## Installation

### Prerequisites
- Python 3.9+
- pip

### Setup

```bash
# Clone the repository
git clone https://github.com/Ahmedbensliman/secure_fingerprint.git
cd secure_fingerprint

# Create and activate virtual environment
python -m venv myenv
source myenv/bin/activate        # Linux / macOS
myenv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt
```

### Dataset

No physical fingerprint scanner needed. Use one of these public datasets:

| Dataset | Source | Notes |
|---|---|---|
| **SOCOFing** | [Kaggle](https://www.kaggle.com/datasets/ruizgara/socofing) | 600 subjects, variations included |
| **FVC2002** | [biometrics.csr.unibo.it](http://biometrics.csr.unibo.it/fvc2002/) | Benchmark reference dataset |

Place images in `data/sample/` before running.

---

## Usage

### Launch the GUI

```bash
python main.py
```

### Enroll a fingerprint

```python
from modules.preprocessor import preprocess
from modules.minutiae import extract_minutiae
from modules.template import generate_template
from modules.encryption import encrypt_template

image = preprocess("data/sample/finger_01.bmp")
minutiae = extract_minutiae(image)
template = generate_template(minutiae)
encrypted = encrypt_template(template)
# → stored in SQLite as encrypted BLOB
```

### Authenticate

```python
from modules.matcher import authenticate

result = authenticate(query_image_path="data/sample/finger_01_query.bmp")
# → True / False based on Euclidean distance threshold
```

---

## Security & GDPR Compliance

| Principle | Implementation |
|---|---|
| **Data minimization** | Raw fingerprint images are never stored — only the mathematical template |
| **Non-invertibility** | Minutiae transformed into distance vectors; original fingerprint cannot be reconstructed |
| **Encryption at rest** | AES-256 via `cryptography.fernet` before any SQLite write |
| **Right to erasure** | `DELETE FROM templates WHERE id_user = ?` — full GDPR Article 17 compliance |
| **Key separation** | (Optional) Encryption keys stored separately from encrypted data |
| **Fuzzy Vault** | Chaff points added to the vault — template indistinguishable without matching biometric |

> ⚠️ **Note**: This project is for educational purposes. For production biometric systems, additional protections (HSM key storage, secure enclaves, liveness detection) are required.

---

## Tech Stack

| Component | Technology | Reason |
|---|---|---|
| Language | Python 3.9+ | Rich library ecosystem |
| Image processing | OpenCV, scikit-image | Ready-made binarization, thinning |
| Numerics | NumPy | Matrix and vector operations |
| Machine learning | scikit-learn | Normalization, distance computation |
| Encryption | `cryptography` (Fernet) | AES-256 with simple API |
| Database | SQLite3 | No server required, single file |
| Interface | Tkinter / CustomTkinter | Lightweight enrollment UI |

---

## Roadmap

- [x] Image preprocessing pipeline
- [x] Minutiae extraction (Crossing Number)
- [x] Non-invertible template generation
- [x] AES-256 encrypted template storage
- [x] Euclidean distance matcher
- [x] Tkinter enrollment / verification UI
- [ ] Full Fuzzy Vault with Lagrange interpolation
- [ ] Revocable biometrics with user salt
- [ ] ECC-based template protection (Maurya et al. 2025)
- [ ] Hardware integration (Raspberry Pi + R503 sensor)
- [ ] Anti-spoofing / liveness detection

---

## References

- Juels, A. & Sudan, M. (2002). *A Fuzzy Vault Scheme*. IEEE ISIT.
- Maurya et al. (2025). *Enhancing fingerprint template security using elliptic curve cryptography*.
- Maltoni, D. et al. *Handbook of Fingerprint Recognition*. Springer.
- FVC2002 Fingerprint Verification Competition — University of Bologna.

---

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
Made with focus on security and privacy · Ahmed Ben Sliman
</div>
