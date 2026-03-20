from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QLineEdit, QSpinBox, QDialogButtonBox, QMessageBox, QHBoxLayout, QGroupBox,
    QFormLayout
)


class AddPartyDialog(QDialog):
    """Dialog zur Eingabe einer neuen Partei mit Stimmen."""

    def __init__(self, existing_parties=None, next_number=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Wahlergebnis hinzufügen")
        self.next_number = next_number
        self.existing_parties = set(p.lower() for p in (existing_parties or []))
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        self.setFixedWidth(600)
        self.setFixedHeight(265)

        # Kandidat
        self.candidate_edit = QLineEdit()
        self.candidate_edit.setPlaceholderText("Name des Kandidaten")
        self.candidate_edit.setToolTip("Name des Kandidaten")

        # Parteiname
        self.party_edit = QLineEdit()
        self.party_edit.setPlaceholderText("Name der Partei")
        self.party_edit.setToolTip("Name der Partei - Kurzbezeichnung oder Kennwort des anderen Kreiswahlvorschlags laut Stimmzettel")
        self.party_edit.textChanged.connect(self._on_party_changed)

        # Erststimmen
        self.first_votes = QSpinBox()
        self.first_votes.setRange(0, 99999999)
        self.first_votes.setGroupSeparatorShown(True)
        self.first_votes.setValue(0)

        # Zweitstimmen
        self.second_votes = QSpinBox()
        self.second_votes.setRange(0, 99999999)
        self.second_votes.setGroupSeparatorShown(True)
        self.second_votes.setValue(0)

        candidate_group = QGroupBox()
        candidate_layout = QFormLayout(candidate_group)
        candidate_layout.addRow("", QLabel("Erststimmen"))
        candidate_layout.addRow("Kandidat", self.candidate_edit)
        candidate_layout.addRow(f"D{self.next_number}", self.first_votes)
        candidate_layout.addRow("", QLabel("Zweitstimmen"))
        candidate_layout.addRow("Partei", self.party_edit)
        candidate_layout.addRow(f"F{self.next_number}", self.second_votes)
        layout.addWidget(candidate_group)

        # Buttons
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self._validate_and_accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

        # Initialer Fokus
        self.candidate_edit.setFocus()

    def _on_party_changed(self, text: str):
        """Live-Validierung bei Tippfehlern."""
        pass

    def _validate_and_accept(self):
        candidate = self.candidate_edit.text().strip()
        party = self.party_edit.text().strip()

        # Validierung
        if not candidate:
            self._show_error("Name des Kandidaten darf nicht leer sein!")
            self.candidate_edit.setFocus()
            return

        if len(candidate) < 3:
            self._show_error("Name des Kandidaten muss mindestens 3 Zeichen haben!")
            self.candidate_edit.setFocus()
            return

        # if party.lower() in self.existing_parties:
        #     self._show_error(f"Partei '{party}' existiert bereits!")
        #     self.party_edit.setFocus()
        #     return

        if self.first_votes.value() < 0 and self.second_votes.value() < 0:
            self._show_error("Mindestens eine Stimmenart muss größer als 0 sein!")
            self.first_votes.setFocus()
            return

        self.accept()

    def _show_error(self, message: str):
        QMessageBox.warning(self, "Eingabefehler", message)

    def get_data(self) -> dict:
        """Gibt validierte Daten zurück."""
        return {
            "candidate": self.candidate_edit.text().strip(),
            "party": self.party_edit.text().strip(),
            "first_votes": self.first_votes.value(),
            "second_votes": self.second_votes.value()
        }
