from datetime import datetime

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout
)

from config import PRIMARY_BUTTON_STYLE


class ExistingDataDialog(QDialog):
    """
    Dialog zur Abfrage, ob vorhandene Wahldaten überschrieben werden sollen.
    """

    def __init__(self, timestamp: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Vorhandene Wahldaten")
        self.setModal(True)
        self.setFixedWidth(480)
        self.setFixedHeight(150)

        # Timestamp parsen für lesbare Anzeige
        self.timestamp = timestamp
        self.formatted_time = self._format_timestamp(timestamp)

        self._setup_ui()

    def _format_timestamp(self, timestamp: str) -> str:
        """ISO-8601 Timestamp in lesbares Format umwandeln."""
        try:
            # Parse ISO-8601 (mit/sans Mikrosekunden)
            if '.' in timestamp:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            else:
                dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
            return dt.strftime("%d.%m.%Y um %H:%M Uhr")
        except (ValueError, AttributeError):
            return timestamp  # Fallback bei Parse-Fehler

    def _setup_ui(self):
        """UI aufbauen."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        # --- Warn-Icon + Text ---
        info_layout = QHBoxLayout()

        # Text
        text_label = QLabel(
            f"Für diesen Wahlbezirk wurden bereits Daten am <b>{self.formatted_time}</b> übermittelt."
            f"<br><br>"
            f"Möchten Sie Ihre aktuellen Daten <b>beibehalten</b> oder <b>überschreiben</b>?"
        )
        text_label.setWordWrap(True)
        info_layout.addWidget(text_label)

        layout.addLayout(info_layout)

        # --- Buttons ---
        button_layout = QHBoxLayout()
        button_layout.addStretch()

        # Nein -> Daten behalten (Dialog abbrechen)
        self.btn_keep = QPushButton("Wahlschein laden")
        self.btn_keep.setMinimumWidth(120)
        self.btn_keep.clicked.connect(self.reject)  # reject() = False
        button_layout.addWidget(self.btn_keep)

        self.btn_structure= QPushButton("Wahlliste laden")
        self.btn_structure.setMinimumWidth(120)
        self.btn_structure.clicked.connect(self.accept)  # aber dann andere Methode

        # Ja -> Überschreiben (Dialog akzeptieren)
        self.btn_overwrite = QPushButton("Wahlergebnis laden")
        self.btn_overwrite.setMinimumWidth(120)
        self.btn_overwrite.clicked.connect(self.accept)  # accept() = True
        button_layout.addWidget(self.btn_overwrite)

        layout.addLayout(button_layout)

    def should_overwrite(self) -> bool:
        """
        Nach exec() aufrufen.
        :return: True = Überschreiben, False = Beibehalten
        """
        return self.result() == QDialog.DialogCode.Accepted
