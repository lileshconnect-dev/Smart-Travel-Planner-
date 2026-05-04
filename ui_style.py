# ui_style.py
# Modern QSS styling for PyQt5 app. Import and apply via app.setStyleSheet(QSS)

QSS = """
/* Root window */
QWidget {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
               stop:0 #f7fafc, stop:1 #edf2f7);
    font-family: "Segoe UI", "Roboto", "Arial";
    font-size: 13px;
    color: #1f2937;
}

/* Main card containers */
QFrame.card {
    background: white;
    border-radius: 12px;
    padding: 12px;
    border: 1px solid rgba(31,41,55,0.06);
}

/* Headers */
QLabel#header {
    font-size: 18px;
    font-weight: 600;
    color: #0f172a;
}

/* Buttons - rounded, with hover effects */
QPushButton {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
               stop:0 #4f46e5, stop:1 #3b82f6);
    color: white;
    border: none;
    padding: 8px 12px;
    border-radius: 10px;
    min-height: 34px;
    font-weight: 600;
    margin: 4px;
}
QPushButton:hover {
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
               stop:0 #6366f1, stop:1 #60a5fa);
}
QPushButton:pressed {
    padding-top: 10px;
    padding-bottom: 6px;
}

/* Secondary buttons (outline) */
QPushButton.secondary {
    background: transparent;
    color: #0f172a;
    border: 1px solid rgba(15,23,42,0.08);
}
QPushButton.secondary:hover {
    background: rgba(99,102,241,0.06);
}

/* Line edits and text edits */
QLineEdit, QTextEdit, QDateEdit {
    background: white;
    border: 1px solid rgba(15,23,42,0.06);
    border-radius: 8px;
    padding: 6px 8px;
    min-height: 30px;
}
QLineEdit:focus, QTextEdit:focus {
    border: 1px solid #3b82f6;
    outline: none;
}

/* List widgets */
QListWidget {
    background: transparent;
    border: none;
    padding: 6px;
}
QListWidget::item {
    background: white;
    margin: 6px 0px;
    padding: 10px;
    border-radius: 8px;
    border: 1px solid rgba(15,23,42,0.04);
}
QListWidget::item:selected {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #eef2ff, stop:1 #e0f2fe);
    border: 1px solid #60a5fa;
}

/* Table view */
QTableView {
    background: white;
    border: 1px solid rgba(15,23,42,0.06);
    border-radius: 8px;
}

/* Labels for small meta text */
QLabel.small {
    color: rgba(15,23,42,0.6);
    font-size: 11px;
}

/* Tooltips */
QToolTip {
    background-color: #111827;
    color: white;
    border: none;
    padding: 6px;
    border-radius: 6px;
}

/* Scrollbars (simple) */
QScrollBar:vertical {
    background: transparent;
    width: 10px;
}
QScrollBar::handle:vertical {
    background: rgba(15,23,42,0.12);
    border-radius: 5px;
}
"""
