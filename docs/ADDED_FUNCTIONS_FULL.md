# ADDED / MODIFIED FUNCTIONS — Full Code Snippets

This file contains the exact code snippets (copied verbatim) for functions and classes that were added or modified in `ui/main_window.py`. Use these in your slides or printed notes.

## `_dataset_filter_for_key`
```python
def _dataset_filter_for_key(key: str) -> str:
    hand, finger = key.split("_")
    label = f"*_{hand.title()}_{finger}_finger*.BMP"
    return f"Fingerprint images ({label});;BMP images (*.BMP *.bmp);;All files (*)"
```

## `_FingerSelector` class
```python
class _FingerSelector(QWidget):
    """4-button finger selector: L.Index / L.Thumb / R.Index / R.Thumb."""

    def __init__(self) -> None:
        super().__init__()
        self._selected: tuple | None = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self._btns: list[QPushButton] = []
        for hand, finger, label in FINGER_OPTIONS:
            b = QPushButton(label)
            b.setFixedHeight(38)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setCheckable(True)
            b.setProperty("hand", hand)
            b.setProperty("finger", finger)
            b.setStyleSheet(self._style(False))
            b.toggled.connect(lambda checked, btn=b: self._on_toggle(btn, checked))
            lay.addWidget(b)
            self._btns.append(b)

    def _style(self, active: bool) -> str:
        if active:
            return f"""
                QPushButton {{
                    background: {_ACCENT_DIM};
                    color: {_ACCENT};
                    border: 1px solid {_ACCENT};
                    border-radius: 6px;
                    font-size: 12px;
                    font-weight: 600;
                }}
            """
        return f"""
            QPushButton {{
                background: {_SURFACE2};
                color: {_TEXT2};
                border: 1px solid {_BORDER};
                border-radius: 6px;
                font-size: 12px;
            }}
            QPushButton:hover {{
                border-color: {_ACCENT2};
                color: {_TEXT};
            }}
        """

    def _on_toggle(self, btn: QPushButton, checked: bool) -> None:
        if checked:
            for b in self._btns:
                if b is not btn:
                    b.setChecked(False)
                    b.setStyleSheet(self._style(False))
            btn.setStyleSheet(self._style(True))
            self._selected = (btn.property("hand"), btn.property("finger"))
        else:
            btn.setStyleSheet(self._style(False))
            self._selected = None

    def selected(self) -> tuple | None:
        """Return (hand, finger) or None."""
        return self._selected

    def reset(self) -> None:
        for b in self._btns:
            b.setChecked(False)
            b.setStyleSheet(self._style(False))
        self._selected = None
```

## `_PipelineWorker` class
```python
class _PipelineWorker(QThread):
    """Run preprocessing → minutiae → template off the main thread."""

    done = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, image_path: str) -> None:
        super().__init__()
        self.image_path = image_path

    def run(self) -> None:
        try:
            skeleton = preprocess(self.image_path)
            minutiae = extract_minutiae(skeleton)
            minutiae = filter_minutiae_by_distance(minutiae)
            if len(minutiae) < 3:
                self.error.emit("Too few minutiae — use a clearer image.")
                return
            self.done.emit(create_template(minutiae))
        except Exception as exc:
            self.error.emit(str(exc))
```

## RegisterPage methods: `_set_dataset_mode`, `_open_dataset_picker`
```python
def _set_dataset_mode(self, mode: str) -> None:
    self._dataset_mode = mode
    self._dataset_path_lbl.setText(f"SOCOFing mode: {self._dataset_mode}")


def _open_dataset_picker(self, key: str) -> None:
    dataset_root = _DATASET_ROOTS[self._dataset_mode]
    if not dataset_root.exists():
        QMessageBox.warning(
            self,
            "Dataset not found",
            f"Could not find the dataset folder for '{self._dataset_mode}':\n{dataset_root}",
        )
        return

    path, _ = QFileDialog.getOpenFileName(
        self,
        f"Select {key.replace('_', ' ').title()} image",
        str(dataset_root),
        _dataset_filter_for_key(key),
    )
    if path:
        self._on_image_selected(key, path)
```

## RegisterPage pipeline callbacks
```python
def _on_image_selected(self, key: str, path: str) -> None:
    self._images[key] = path
    self._templates.pop(key, None)
    self._panels[key].set_state("processing")
    w = _PipelineWorker(path)
    w.done.connect(lambda t, k=key: self._on_template(k, t))
    w.error.connect(lambda e, k=key: self._on_pipeline_error(k, e))
    self._workers[key] = w
    w.start()


def _on_template(self, key: str, template) -> None:
    self._templates[key] = template
    self._panels[key].set_state("done")
    self._progress.setText(f"{len(self._templates)} / 4 fingers processed")


def _on_pipeline_error(self, key: str, msg: str) -> None:
    self._panels[key].set_state("error")
    self._images.pop(key, None)
```

## RegisterPage `_enroll` method
```python
def _enroll(self) -> None:
    user_id = self._uid.text().strip()
    if not user_id:
        self._set_status("Please enter a User ID.", error=True)
        return
    if not self._templates:
        self._set_status("Please enroll at least one finger.", error=True)
        return
    if _matcher.is_enrolled(user_id):
        self._set_status(f"User '{user_id}' already exists.", error=True)
        return

    # Use the first available template to enroll
    key, template = next(iter(self._templates.items()))
    duplicate = _matcher.identify(template)
    if duplicate.granted:
        self._set_status(
            f"This fingerprint already matches '{duplicate.user_id}'.",
            error=True,
        )
        return
    try:
        _matcher.enroll(user_id, template)
        self._set_status(f"✓ Account created for '{user_id}'.", error=False)
        QMessageBox.information(
            self,
            "Enrolled",
            f"Account created for '{user_id}'.\n"
            f"{len(self._templates)} finger(s) processed.\nYou can now sign in.",
        )
        self._reset()
        self.go_login.emit()
    except ValueError as exc:
        self._set_status(str(exc), error=True)
```
