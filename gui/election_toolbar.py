import json
import logging

import qtawesome as qta
import requests
from PySide6.QtCore import Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QVBoxLayout, QLabel, QComboBox, QMessageBox
from requests import RequestException

from config import hsm_lib, API_URL_GET_LOCATION
from gui.dialog.existing_data_dialog import ExistingDataDialog

try:
    import PyKCS11

    PYKCS11_AVAILABLE = True
except ImportError:
    PYKCS11_AVAILABLE = False
    logging.warning("PyKCS11 nicht installiert – HSM-Unterstützung deaktiviert. "
                    "Installiere mit: pip install PyKCS11")


class ElectionToolbar(QWidget):
    add_party_requested = Signal()
    add_line_requested = Signal()
    fast_alert_requested = Signal()
    smartcard_info = Signal(str, str, int, int)
    table_data = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.hsm_combo = QComboBox()
        self.hsm_combo.currentIndexChanged.connect(self._on_smart_card_changed)
        shortcut_f4 = QShortcut(QKeySequence("F4"), self)
        shortcut_f4.activated.connect(self.focus_hsm_combo)
        self.current_smartcard_id = None
        self.current_smartcard_county = None
        self.current_smartcard_location = None
        self.current_smartcard_location_number = None
        self.current_smartcard_district = None
        self.current_smartcard_district_number = None

        self.add_line_btn = QPushButton(qta.icon('ri.add-fill'), "")
        self.add_line_btn.clicked.connect(self.add_line_requested.emit)

        self.add_party_button = QPushButton(qta.icon('ri.add-fill'), "Wahlergebnis (F5)")
        self.add_party_button.setShortcut(QKeySequence("F5"))
        self.add_party_button.clicked.connect(self.add_entry)
        self.verify_data_button = QPushButton(qta.icon('ri.external-link-fill'), "Schnellmeldung (F12)")
        self.verify_data_button.setShortcut(QKeySequence("F12"))
        self.verify_data_button.clicked.connect(self.verify_data)
        self.load_hsm_slots()
        self.setup_ui()

    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(5, 5, 5, 0)
        main_layout.setSpacing(8)

        layout = QHBoxLayout()
        layout.setSpacing(4)
        self.add_party_button.setToolTip("Fügt eine neue Partei mit Stimmen hinzu")

        # layout.addWidget(QPushButton("Wahllokal einrichten"))

        layout.addWidget(QLabel("SmartCard (F4)"))
        layout.addWidget(self.hsm_combo)
        layout.addStretch(1)
        layout.addWidget(self.verify_data_button)
        main_layout.addLayout(layout)

    def load_hsm_slots(self):
        """
        Lädt NUR initialisierte HSM/SoftHSM-Slots und befüllt die ComboBox.
        Nicht-initialisierte Slots (ohne Token) werden ignoriert.
        """
        if not PYKCS11_AVAILABLE:
            self.hsm_combo.addItem("⚠️ PyKCS11 nicht installiert")
            self.hsm_combo.setEnabled(False)
            return

        else:
            self.hsm_combo.insertItem(0, "Keine SmartCard", userData=None)
            self.hsm_combo.setCurrentIndex(0)

        try:
            pkcs11 = PyKCS11.PyKCS11Lib()
            pkcs11.load(hsm_lib)
            slots = pkcs11.getSlotList(tokenPresent=True)
            initialized_count = 0

            for slot_id in slots:
                try:
                    token_info = pkcs11.getTokenInfo(slot_id)
                    label = getattr(token_info, 'label', '').strip()
                    if not label:
                        continue
                    serial = getattr(token_info, 'serialNumber', '').strip()
                    display_text = label

                    self.hsm_combo.addItem(display_text, userData=slot_id)
                    initialized_count += 1

                except PyKCS11.PyKCS11Error:
                    continue

            # Fallback bei keinen initialisierten Tokens
            if initialized_count == 0:
                self.hsm_combo.addItem("⚠️ Keine initialisierten Tokens gefunden")
                self.hsm_combo.setEnabled(False)
                if hasattr(self, 'statusbar'):
                    self.statusbar.showMessage("Hinweis: Keine initialisierten HSM-Tokens verfügbar", 8000)
            else:
                self.hsm_combo.setCurrentIndex(0)
                if hasattr(self, 'statusbar'):
                    self.statusbar.showMessage(f"{initialized_count} initialisierte Token(s) gefunden", 3000)

        except Exception as e:
            error_msg = f"⚠️ HSM-Fehler: {str(e)}"
            self.hsm_combo.addItem(error_msg)
            self.hsm_combo.setEnabled(False)
            logging.error(f"HSM-Lade-Fehler: {e}")
            if hasattr(self, 'statusbar'):
                self.statusbar.showMessage(error_msg, 8000)

    def _on_smart_card_changed(self):
        # self.showMessage(f"✅ {self.hsm_combo.currentText()} gewählt", 3000)
        self.current_smartcard_id = self.hsm_combo.currentData()
        self.get_location_data(self.current_smartcard_id)

    def get_location_data_if_available(self):
        if self.current_smartcard_id is not None:
            self.get_location_data(self.current_smartcard_id)
        else:
            QMessageBox.warning(
                self,
                "Keine gespeicherten Wahlergebnisse vorhanden",
                "Für die gewählte SmartCard sind keine gespeicherten Wahlergebnisse verfügbar.",
                QMessageBox.StandardButton.Ok
            )

    def get_location_data(self, serial):
        payload = {
            "serial": serial,
        }
        payload_json = json.dumps(payload, separators=(',', ':'), sort_keys=True, ensure_ascii=False)
        headers = {
            "Content-Type": "application/json"
        }
        try:
            response = requests.post(
                API_URL_GET_LOCATION,
                data=payload_json,
                headers=headers,
                verify=False
            )
        except RequestException as e:
            QMessageBox.warning(self, "Verbindungsfehler", "Es konnte keine Verbindung zum Server hergestellt werden.")
            return False

        if response.status_code != 200:
            print(f"⚠️ Keine Location-Daten für Serial '{serial}' gefunden.")
            self.smartcard_info.emit(None, None, 0, 0)
            self.current_smartcard_id = None
            # self.showMessage("⚠️ Keine autorisierte SmartCard erkannt", 3000)
            return False

        table_rows = []
        response_data = response.json()
        if response_data.get('county_label'):
            self.current_smartcard_county = response_data.get('county_label')
        if response_data.get('wk_label'):
            self.current_smartcard_location = response_data.get('wk_label')
        if response_data.get('wk_nr'):
            self.current_smartcard_location_number = response_data.get('wk_nr')
        if response_data.get('wb_nr'):
            self.current_smartcard_district_number = response_data.get('wb_nr')

        preset_data = None
        if response_data.get('preset_data'):
            preset_data = response_data.get('preset_data')
            print("Vorlage vorhanden")
            table_rows = []
            # Alle P-Keys finden und sortieren (P1, P2, P3...)
            party_keys = sorted([k for k in preset_data.keys() if k.startswith('P')],
                                key=lambda x: int(x[1:]))

            for p_key in party_keys:
                # Index extrahieren: P1 → "1", P2 → "2", etc.
                index_str = p_key[1:]
                index = int(index_str)

                table_rows.append({
                    'index': index,
                    'candidate_name': preset_data.get(f'K{index_str}', ''),  # K1 → "Peter"
                    'status': preset_data.get(f'K{index_str}_status', ''),  # K1_status → "ersetzt"
                    'replacement_name': preset_data.get(f'K{index_str}_replacement', ''),  # K1_replacement → "Anna"
                    'party_name': preset_data.get(p_key, ''),  # P1 → "Spaßpartü"
                    'direct_votes': preset_data.get(f'D{index_str}', ''),  # D1 → 1
                    'list_votes': preset_data.get(f'F{index_str}', ''),  # F1 → 1
                })
            table_rows.sort(key=lambda x: x['index'])

        if response_data.get('election_data'):
            table_rows = []
            draft = response_data['election_data']
            print("Wahldaten bereits vorhanden")
            data = draft.get('data', {})
            metadata = draft.get('metadata', {})
            index = 1
            # Durch alle Metadata-Keys iterieren und P[i] finden
            p_keys = [
                key for key in metadata.keys()
                if key.startswith('P') and key[1:].isdigit()
            ]
            # Sortieren basierend auf dem numerischen Teil (int(key[1:]))
            p_keys.sort(key=lambda x: int(x[1:]))

            for key in p_keys:
                value = metadata[key]
                party_num = key[1:]  # "1" aus "P1"
                # Zugehörige D[i] und F[i] aus data holen
                direct_votes = data.get(f'D{party_num}', 0)
                list_votes = data.get(f'F{party_num}', 0)
                candidate = metadata.get(f'K{party_num}', '')
                status = metadata.get(f'K{party_num}_status', '')
                replacement = metadata.get(f'K{party_num}_replacement', '')

                table_rows.append({
                    'index': index,
                    'candidate_name': candidate,  # K1 → "Peter"
                    'status': status,  # K1 → "Peter"
                    'replacement_name': replacement,  # K1 → "Peter"
                    'party_name': value,  # P1 → "Spaßpartü"
                    'direct_votes': direct_votes,  # D1 → 1
                    'list_votes': list_votes,  # F1 → 1
                })
                index += 1
            dialog = ExistingDataDialog(
                timestamp=metadata['timestamp'],
                parent=self
            )
            if not dialog.exec():
                table_rows = []
                # Alle P-Keys finden und sortieren (P1, P2, P3...)
                party_keys = sorted([k for k in preset_data.keys() if k.startswith('P')],
                                    key=lambda x: int(x[1:]))

                for p_key in party_keys:
                    # Index extrahieren: P1 → "1", P2 → "2", etc.
                    index_str = p_key[1:]
                    index = int(index_str)

                    table_rows.append({
                        'index': index,
                        'candidate_name': preset_data.get(f'K{index_str}', ''),  # K1 → "Peter"
                        'status': preset_data.get(f'K{index_str}_status', ''),  # K1_status → "ersetzt"
                        'replacement_name': preset_data.get(f'K{index_str}_replacement', ''),  # K1_replacement → "Anna"
                        'party_name': preset_data.get(p_key, ''),  # P1 → "Spaßpartü"
                        'direct_votes': preset_data.get(f'D{index_str}', ''),  # D1 → 1
                        'list_votes': preset_data.get(f'F{index_str}', ''),  # F1 → 1
                    })
                table_rows.sort(key=lambda x: x['index'])

        self.table_data.emit(table_rows)
        print(f"✅ Smartcard zugeordnet: {self.current_smartcard_county} - {self.current_smartcard_location}")
        self.smartcard_info.emit(self.current_smartcard_county, self.current_smartcard_location,
                                 self.current_smartcard_location_number, self.current_smartcard_district_number)
        return True

    def focus_hsm_combo(self):
        """Fokus auf SmartCard-ComboBox setzen und Dropdown öffnen"""
        self.hsm_combo.setFocus()
        self.hsm_combo.showPopup()

    def add_entry(self):
        print("Teilergebnis erfassen")
        self.add_party_requested.emit()

    def verify_data(self):
        print("Schnellmeldung erfassen")
        self.fast_alert_requested.emit()
