"""Dialog for uploading student notes, PDFs, and question banks."""

from __future__ import annotations

from pathlib import Path
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)


class UploadMaterialDialog(QDialog):
    """Allows uploading PDF/TXT/MD notes or question banks for GUTS to teach."""

    material_uploaded = Signal(str, str, str)  # title, file_path, material_type

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Upload Notes or Question Bank")
        self.setMinimumSize(500, 340)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title = QLabel("Upload Study Material")
        title.setObjectName("Title")
        layout.addWidget(title)

        card = QFrame()
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)

        self.type_combo = QComboBox()
        self.type_combo.addItems(["notes", "question_bank", "pdf"])
        c_lay.addWidget(QLabel("Material Type:"))
        c_lay.addWidget(self.type_combo)

        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("e.g., Computer Networks - Unit 2 Notes")
        c_lay.addWidget(QLabel("Title:"))
        c_lay.addWidget(self.title_edit)

        file_row = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Select a .pdf, .txt, or .md file...")
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        file_row.addWidget(self.path_edit)
        file_row.addWidget(browse_btn)
        c_lay.addWidget(QLabel("File:"))
        c_lay.addLayout(file_row)

        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("File preview will appear here...")
        self.preview.setMaximumHeight(110)
        c_lay.addWidget(self.preview)

        layout.addWidget(card)

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        upload_btn = QPushButton("Import and prepare notes")
        upload_btn.setObjectName("PrimaryBtn")
        upload_btn.clicked.connect(self._submit)
        btns.addWidget(cancel_btn)
        btns.addWidget(upload_btn)
        layout.addLayout(btns)

    def _browse(self) -> None:
        picker = QFileDialog(self, "Select study material")
        picker.setFileMode(QFileDialog.ExistingFile)
        picker.setNameFilter("Study files (*.pdf *.txt *.md)")
        picker.fileSelected.connect(self._preview_path)
        picker.finished.connect(picker.deleteLater)
        picker.open()

    def _preview_path(self, path):
        if not path:
            return
        self.path_edit.setText(path)
        p = Path(path)
        if not self.title_edit.text().strip():
            self.title_edit.setText(p.stem.replace("_", " ").title())
        if p.suffix.lower() == ".pdf":
            self.type_combo.setCurrentText("pdf")
            self.preview.setPlainText(f"PDF selected: {p.name} ({p.stat().st_size // 1024} KB)")
        else:
            try:
                with p.open(encoding="utf-8", errors="replace") as source:
                    text = source.read(600)
                self.preview.setPlainText(text)
            except OSError as exc:
                self.preview.setPlainText(f"Could not preview file: {exc}")

    def _submit(self) -> None:
        path = self.path_edit.text().strip()
        if not path or not Path(path).is_file():
            self.preview.setPlainText("Please select a valid file first.")
            return
        title = self.title_edit.text().strip() or Path(path).stem
        mat_type = self.type_combo.currentText()
        self.accept()
        self.material_uploaded.emit(title, path, mat_type)
