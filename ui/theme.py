"""Dark obsidian & gold UI theme for GUTS EDU."""

PALETTE = {
    "bg_primary": "#0B0E14",
    "bg_secondary": "#131822",
    "bg_card": "#19202D",
    "bg_elevated": "#212A3A",
    "gold": "#F5B942",
    "gold_hover": "#FFD166",
    "gold_dim": "#A67C2E",
    "text_primary": "#F3F5F9",
    "text_secondary": "#9BA6B8",
    "border": "#2A3447",
    "success": "#2ECC71",
    "warning": "#F39C12",
    "danger": "#E74C3C",
    "accent_blue": "#4EA8DE",
}


GLOBAL_QSS = f"""
QWidget {{
    background-color: {PALETTE['bg_primary']};
    color: {PALETTE['text_primary']};
    font-family: 'Segoe UI', 'Inter', sans-serif;
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background-color: {PALETTE['bg_primary']};
}}

QFrame#Card, QGroupBox {{
    background-color: {PALETTE['bg_card']};
    border: 1px solid {PALETTE['border']};
    border-radius: 12px;
    padding: 12px;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {PALETTE['gold']};
    font-weight: 600;
}}

QLabel#Title {{
    font-size: 22px;
    font-weight: 700;
    color: {PALETTE['gold']};
}}

QLabel#Subtitle {{
    font-size: 13px;
    color: {PALETTE['text_secondary']};
}}

QPushButton {{
    background-color: {PALETTE['bg_elevated']};
    color: {PALETTE['text_primary']};
    border: 1px solid {PALETTE['border']};
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}}

QPushButton:hover {{
    border-color: {PALETTE['gold']};
    background-color: #273246;
}}

QPushButton#PrimaryBtn {{
    background-color: {PALETTE['gold']};
    color: #0B0E14;
    border: none;
}}

QPushButton#PrimaryBtn:hover {{
    background-color: {PALETTE['gold_hover']};
}}

QPushButton#DangerBtn {{
    background-color: {PALETTE['danger']};
    color: #FFFFFF;
    border: none;
}}

QPushButton#PillBtn {{
    border-radius: 16px;
    padding: 6px 14px;
}}

QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
    background-color: {PALETTE['bg_secondary']};
    color: {PALETTE['text_primary']};
    border: 1px solid {PALETTE['border']};
    border-radius: 8px;
    padding: 7px 10px;
}}

QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{
    border-color: {PALETTE['gold']};
}}

QTabWidget::pane {{
    border: 1px solid {PALETTE['border']};
    border-radius: 10px;
    background-color: {PALETTE['bg_secondary']};
}}

QTabBar::tab {{
    background-color: {PALETTE['bg_card']};
    color: {PALETTE['text_secondary']};
    padding: 8px 16px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
}}

QTabBar::tab:selected {{
    background-color: {PALETTE['bg_elevated']};
    color: {PALETTE['gold']};
    border-bottom: 2px solid {PALETTE['gold']};
}}

QCheckBox {{
    spacing: 8px;
}}

QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid {PALETTE['border']};
    background-color: {PALETTE['bg_secondary']};
}}

QCheckBox::indicator:checked {{
    background-color: {PALETTE['gold']};
    border-color: {PALETTE['gold']};
}}

QProgressBar {{
    background-color: {PALETTE['bg_secondary']};
    border: 1px solid {PALETTE['border']};
    border-radius: 6px;
    text-align: center;
    height: 16px;
}}

QProgressBar::chunk {{
    background-color: {PALETTE['gold']};
    border-radius: 5px;
}}
"""
