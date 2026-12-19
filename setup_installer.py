"""Standalone Windows Setup Wizard for GUTS EDU (bundles GUTS EDU.exe without personal keys)."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


def _resource(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def _create_shortcut(target: Path, link_path: Path, work_dir: Path) -> None:
    try:
        import subprocess
        ps = (
            f'$ws = New-Object -ComObject WScript.Shell; '
            f'$s = $ws.CreateShortcut("{link_path}"); '
            f'$s.TargetPath = "{target}"; '
            f'$s.WorkingDirectory = "{work_dir}"; '
            f'$s.Description = "GUTS EDU AI Tutor"; '
            f'$s.Save()'
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
            check=False,
            creationflags=0x08000000,
        )
    except Exception:
        pass


class SetupWizard(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("GUTS EDU — Setup Installer")
        self.setMinimumWidth(540)
        self.setStyleSheet(
            "QWidget{background:#0B0E14;color:#F3F5F9;font-family:'Segoe UI';font-size:13px}"
            "QFrame#Card{background:#19202D;border:1px solid #2A3447;border-radius:10px;padding:12px}"
            "QLineEdit{background:#131822;border:1px solid #2A3447;border-radius:6px;padding:6px;color:#F3F5F9}"
            "QPushButton{background:#212A3A;border:1px solid #2A3447;border-radius:8px;padding:8px 14px;font-weight:600}"
            "QPushButton:hover{border-color:#F5B942}"
            "QPushButton#Primary{background:#F5B942;color:#0B0E14;border:none}"
        )

        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(22, 20, 22, 20)

        hdr = QLabel("GUTS EDU — Setup Wizard")
        hdr.setStyleSheet("font-size:20px;font-weight:700;color:#F5B942")
        sub = QLabel("Install GUTS EDU AI Tutor on your Windows PC. Your personal API keys stay local.")
        sub.setStyleSheet("color:#9BA6B8")
        sub.setWordWrap(True)
        root.addWidget(hdr)
        root.addWidget(sub)

        card = QFrame()
        card.setObjectName("Card")
        form = QFormLayout(card)
        form.setSpacing(10)

        default_dir = str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "GUTS_EDU_App")
        self.dir_edit = QLineEdit(default_dir)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        dir_row = QHBoxLayout()
        dir_row.addWidget(self.dir_edit, 1)
        dir_row.addWidget(browse_btn)

        self.nvidia_edit = QLineEdit()
        self.nvidia_edit.setPlaceholderText("Optional: nvapi-... (for fast cloud Smart Notes)")
        self.gemini_edit = QLineEdit()
        self.gemini_edit.setPlaceholderText("Optional: AIza... / AQ... (for Gemini Live voice)")
        self.ollama_edit = QLineEdit("qwen3.5:4b")

        form.addRow("Install Folder:", dir_row)
        form.addRow("NVIDIA API Key:", self.nvidia_edit)
        form.addRow("Gemini API Key:", self.gemini_edit)
        form.addRow("Local Ollama Model:", self.ollama_edit)
        root.addWidget(card)

        self.desktop_chk = QCheckBox("Create Desktop Shortcut (GUTS EDU)")
        self.desktop_chk.setChecked(True)
        self.start_chk = QCheckBox("Create Start Menu Shortcut")
        self.start_chk.setChecked(True)
        self.launch_chk = QCheckBox("Launch GUTS EDU after installation")
        self.launch_chk.setChecked(True)
        root.addWidget(self.desktop_chk)
        root.addWidget(self.start_chk)
        root.addWidget(self.launch_chk)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        root.addWidget(self.progress)

        self.status = QLabel("Ready to install.")
        self.status.setStyleSheet("color:#9BA6B8")
        root.addWidget(self.status)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.install_btn = QPushButton("Install GUTS EDU")
        self.install_btn.setObjectName("Primary")
        self.install_btn.clicked.connect(self._install)
        btn_row.addWidget(self.install_btn)
        root.addLayout(btn_row)

    def _browse(self) -> None:
        chosen = QFileDialog.getExistingDirectory(self, "Choose Install Folder", self.dir_edit.text())
        if chosen:
            self.dir_edit.setText(str(Path(chosen) / "GUTS_EDU_App"))

    def _install(self) -> None:
        dest = Path(self.dir_edit.text().strip())
        if not dest:
            QMessageBox.warning(self, "GUTS EDU Setup", "Please choose a valid install folder.")
            return

        self.install_btn.setEnabled(False)
        self.status.setText("Copying GUTS EDU files...")
        self.progress.setValue(25)
        QApplication.processEvents()

        try:
            dest.mkdir(parents=True, exist_ok=True)
            src_exe = _resource("GUTS_EDU.exe")
            if not src_exe.exists():
                src_exe = Path(__file__).resolve().parent / "dist" / "GUTS_EDU.exe"
            target_exe = dest / "GUTS EDU.exe"
            shutil.copy2(src_exe, target_exe)
            self.progress.setValue(65)
            QApplication.processEvents()

            env_lines = []
            example = _resource(".env.example")
            if example.exists():
                env_lines = example.read_text(encoding="utf-8").splitlines()
            nvidia_key = self.nvidia_edit.text().strip()
            gemini_key = self.gemini_edit.text().strip()
            ollama_model = self.ollama_edit.text().strip() or "qwen3.5:4b"

            env_map = {}
            for ln in env_lines:
                if "=" in ln and not ln.strip().startswith("#"):
                    k, v = ln.split("=", 1)
                    env_map[k.strip()] = v.strip()
            if nvidia_key:
                env_map["NVIDIA_API_KEY"] = nvidia_key
                env_map.setdefault("NVIDIA_TEXT_MODEL", "nvidia/nemotron-3.5-bolt-e4b")
            if gemini_key:
                env_map["GEMINI_API_KEY"] = gemini_key
            env_map["GUTS_LOCAL_MODEL"] = ollama_model

            env_file = dest / ".env"
            if not env_file.exists() or nvidia_key or gemini_key:
                env_file.write_text("\n".join(f"{k}={v}" for k, v in env_map.items()) + "\n", encoding="utf-8")

            self.progress.setValue(85)
            QApplication.processEvents()

            if self.desktop_chk.isChecked():
                desktop = Path.home() / "OneDrive" / "Desktop"
                if not desktop.exists():
                    desktop = Path.home() / "Desktop"
                _create_shortcut(target_exe, desktop / "GUTS EDU.lnk", dest)

            if self.start_chk.isChecked():
                start_menu = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
                if start_menu.exists():
                    _create_shortcut(target_exe, start_menu / "GUTS EDU.lnk", dest)

            self.progress.setValue(100)
            self.status.setText(f"Installed successfully to {dest}")
            QMessageBox.information(
                self,
                "GUTS EDU Setup Complete",
                f"GUTS EDU has been installed to:\n{dest}\n\nYou can launch it anytime from your Desktop or Start Menu.",
            )
            if self.launch_chk.isChecked():
                os.startfile(str(target_exe))
            self.close()
        except Exception as exc:
            self.install_btn.setEnabled(True)
            self.status.setText("Installation failed.")
            QMessageBox.critical(self, "GUTS EDU Setup Error", str(exc))


def main() -> int:
    app = QApplication(sys.argv)
    w = SetupWizard()
    w.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
