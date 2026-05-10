# SecurePrint

SecurePrint is a fingerprint authentication demo with a polished PyQt6 interface. It takes a fingerprint image, preprocesses it, extracts minutiae, generates a compact template, encrypts that template, and stores it in SQLite. The app is split into a clean landing page plus the existing enrollment and sign-in flow.

The important point: raw fingerprint images are not stored in the database. The code keeps the matching pipeline simple and the data flow easy to explain in a live demo.

## What It Does

- Loads a fingerprint image from disk
- Preprocesses it with OpenCV and scikit-image
- Extracts ridge endings and bifurcations
- Builds a template from the minutiae pattern
- Encrypts the template with Fernet
- Stores and retrieves records from SQLite
- Lets you enroll a user and authenticate them later

---

## Core Files

| File | Role |
|---|---|
| [preprocessor.py](preprocessor.py) | Normalization, CLAHE, thresholding, skeletonization |
| [minutiae.py](minutiae.py) | Crossing-number minutiae extraction and filtering |
| [template_generator.py](template_generator.py) | Template creation and comparison |
| [encryption.py](encryption.py) | Fernet encryption and decryption helpers |
| [storage_manager.py](storage_manager.py) | SQLite CRUD for encrypted templates |
| [matcher.py](matcher.py) | Enrollment, verify, and identify logic |
| [ui/main_window.py](ui/main_window.py) | PyQt6 app with landing, login, and register screens |

---

## Flow

```
Fingerprint image
    ↓
Preprocessing
    ↓
Minutiae extraction
    ↓
Template generation
    ↓
Encryption
    ↓
SQLite storage
    ↓
Authentication / identification
```

---

## Project Structure

```
secure_fingerprint_final/
├── dataset/                  # SOCOFing sample data
├── secure_fingerprint/
│   ├── database/             # SQLite database
│   ├── outputs/              # Generated skeletons and artifacts
│   └── .keys/                # Fernet key material
├── ui/
│   └── main_window.py        # PyQt6 UI
├── main.py                   # Entry point
├── preprocessor.py           # Image preprocessing
├── minutiae.py               # Minutiae extraction
├── template_generator.py     # Template creation
├── encryption.py             # Encryption helpers
├── storage_manager.py        # SQLite storage layer
├── matcher.py                # Match / verify / enroll logic
├── requirements.txt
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

Place your fingerprint images anywhere on disk and load them from the app.

SOCOFing labels in this project:

- `Real`: original fingerprint captures (clean baseline samples).
- `Altered-Easy` / `Altered-Medium` / `Altered-Hard`: intentionally modified versions of real prints.
    Common suffixes are `Obl`, `CR`, and `Zcut` and represent different alteration styles.

In the app, you can now switch dataset mode directly in the Create Account screen, and finger cards will open the matching folder automatically.

---

## Usage

### Launch the app

```bash
python main.py
```

### Basic usage

```python
from preprocessor import run
from minutiae import extract_minutiae, filter_minutiae_by_distance
from template_generator import create_template
from encryption import TemplateEncryption

skeleton = run("fingerprint.bmp")
minutiae = extract_minutiae(skeleton)
minutiae = filter_minutiae_by_distance(minutiae)
template = create_template(minutiae)
encrypted = TemplateEncryption().encrypt_dict_template(template.__dict__)
```

### Matching

```python
from matcher import FingerprintMatcher

matcher = FingerprintMatcher()
# result = matcher.identify(template)
```

---

## Security Notes

| Principle | Implementation |
|---|---|
| **Data minimization** | Only derived templates are persisted |
| **Encryption at rest** | Fernet encrypts the template before database storage |
| **Key separation** | The key lives in `secure_fingerprint/.keys/` |
| **Simple matching** | The matcher compares template similarity directly |

> Note: this is an educational demo, not a production biometric system.

---

## Tech Stack

| Component | Technology | Reason |
|---|---|---|
| Language | Python 3.9+ | Rich library ecosystem |
| Image processing | OpenCV, scikit-image | CLAHE, thresholding, skeletonization |
| Numerics | NumPy, SciPy | Distance math and KD-tree filtering |
| Encryption | cryptography (Fernet) | Symmetric template protection |
| Database | SQLite3 | Local encrypted storage |
| Interface | PyQt6 | Modern desktop GUI |

---

## Roadmap

- [x] Fingerprint preprocessing pipeline
- [x] Minutiae extraction and filtering
- [x] Template creation and comparison
- [x] Encrypted SQLite storage
- [x] PyQt6 landing, register, and sign-in screens
- [ ] Dashboard after authentication
- [ ] Export / import of enrolled templates
- [ ] Liveness detection and sensor integration
- [ ] Stronger revocation / recovery flow

---

## References

- Juels, A. & Sudan, M. (2002). *A Fuzzy Vault Scheme*. IEEE ISIT.
- Maurya et al. (2025). *Enhancing fingerprint template security using elliptic curve cryptography*.
- Maltoni, D. et al. *Handbook of Fingerprint Recognition*. Springer.
- FVC2002 Fingerprint Verification Competition — University of Bologna.

---



