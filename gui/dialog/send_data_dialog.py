import hashlib
import json
from datetime import datetime

import PyKCS11
import requests
from PySide6.QtGui import QRegularExpressionValidator, QStandardItemModel, Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QLineEdit, QDialogButtonBox, QMessageBox, QHBoxLayout, QGroupBox,
    QFormLayout, QPushButton
)

from config import DISABLED_LINE, hsm_lib, API_URL_GET_LOCATION, API_URL_PUT_ELECTION
from model import data_manager as dm


class SendDataDialog(QDialog):
    """Dialog zur Überprüfung aller Daten und Signieren und Senden."""

    def __init__(self, sc_serial, county, wb_nr, wk_nr, wk_name, count_d: int, count_f: int, model: QStandardItemModel,
                 parent=None):
        super().__init__(parent)
        self.sc_id = sc_serial
        self.count_d = count_d
        self.count_d_line = QLineEdit(str(self.count_d))
        self.count_d_line.setStyleSheet(DISABLED_LINE)
        self.count_d_line.setReadOnly(True)
        self.count_f = count_f
        self.count_f_line = QLineEdit(str(self.count_f))
        self.count_f_line.setStyleSheet(DISABLED_LINE)
        self.model = model
        self.count_f_line.setReadOnly(True)
        self.verify_button = QPushButton("Prüfen")
        self.verify_button.setFocusPolicy(Qt.NoFocus)
        self.verify_button.clicked.connect(self._on_pruefen_clicked)

        self.setWindowTitle("Schnellmeldung erstellen")
        self.county = QLineEdit(county)
        self.wahlkreis_label = QLineEdit(wk_name)
        self.wahlkreis_label.setStyleSheet(DISABLED_LINE)
        self.wahlkreis_label.setReadOnly(True)
        self.wahlkreis_nr_label = QLineEdit(wk_nr)
        self.wahlkreis_nr_label.setStyleSheet(DISABLED_LINE)
        self.wahlkreis_nr_label.setReadOnly(True)
        self.wahlbezirk_label = QLineEdit(wb_nr)
        self.wahlbezirk_label.setStyleSheet(DISABLED_LINE)
        self.wahlbezirk_label.setReadOnly(True)
        self.gemeinde_edit = QLineEdit()
        self.gemeinde_edit.returnPressed.connect(
            lambda: (self.wahlberechtigte.setFocus(), self.wahlberechtigte.clear()))
        self.gemeinde_edit.setPlaceholderText("Gemeinde / Verwaltungsgemeinschaft")

        self.wahlberechtigte = QLineEdit()
        self.wahlberechtigte.returnPressed.connect(lambda: (self.waehler.setFocus(), self.waehler.clear()))
        self.wahlberechtigte.setPlaceholderText("Wahlberechtigte")
        self.waehler = QLineEdit()
        self.waehler.returnPressed.connect(lambda: (self.invalid_first.setFocus(), self.invalid_first.clear()))
        self.waehler.setPlaceholderText("Wählende")

        self.invalid_first = QLineEdit()
        self.invalid_first.returnPressed.connect(lambda: (self.valid_first.setFocus(), self.valid_first.clear()))
        self.invalid_first.setPlaceholderText("Ungültige Erststimmen")
        self.valid_first = QLineEdit()
        self.valid_first.returnPressed.connect(lambda: (self.invalid_second.setFocus(), self.invalid_second.clear()))
        self.valid_first.setPlaceholderText("Gültige Erststimmen")
        self.valid_first_hbox = QHBoxLayout()
        self.valid_first_hbox.addWidget(self.valid_first)
        self.valid_first_hbox.addWidget(QLabel("/"))
        self.valid_first_hbox.addWidget(self.count_d_line)

        self.invalid_second = QLineEdit()
        self.invalid_second.returnPressed.connect(lambda: (self.valid_second.setFocus(), self.valid_second.clear()))
        self.invalid_second.setPlaceholderText("Ungültige Zweitstimmen")
        self.valid_second = QLineEdit()
        self.valid_second.returnPressed.connect(self._on_pruefen_clicked)
        self.valid_second.setPlaceholderText("Gültige Zweitstimmen")
        self.valid_second_hbox = QHBoxLayout()
        self.valid_second_hbox.addWidget(self.valid_second)
        self.valid_second_hbox.addWidget(QLabel("/"))
        self.valid_second_hbox.addWidget(self.count_f_line)

        self.check_pin_line = QLineEdit()
        self.check_pin_line.setStyleSheet(DISABLED_LINE)
        self.check_result = QLabel("Nicht geprüft")
        self.check_result.setFixedWidth(150)
        self.check_pin_line.setEchoMode(QLineEdit.EchoMode.Password)
        self.check_pin_line.setMaxLength(8)
        self.check_pin_line.setValidator(QRegularExpressionValidator(r"^\d{4,8}$"))
        self.check_pin_line.setEnabled(False)
        self.check_pin_button = QPushButton("Signieren und Senden")
        self.check_pin_button.clicked.connect(self.verify_pin_and_push_to_db)
        self.check_pin_button.setEnabled(False)
        self.validate_layout = QHBoxLayout()
        self.validate_layout.setSpacing(8)
        self.validate_layout.addWidget(self.check_pin_line)
        self.validate_layout.addWidget(self.check_pin_button)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        wahlkreis_group = QGroupBox("Wahlkreis-Informationen")
        wahlkreis_layout = QFormLayout(wahlkreis_group)
        wahlkreis_layout.addRow("Wahlkreis", self.wahlkreis_label)
        wahlkreis_layout.addRow("Wahlkreis-Nr.", self.wahlkreis_nr_label)
        wahlkreis_layout.addRow("Wahlbezirk-Nr.", self.wahlbezirk_label)
        wahlkreis_layout.addRow("Gemeinde", self.gemeinde_edit)

        basic_data_group = QGroupBox("Wahlstatistik")
        basic_data_layout = QFormLayout(basic_data_group)
        basic_data_layout.addRow("A1 + A2", self.wahlberechtigte)
        basic_data_layout.addRow("B", self.waehler)
        basic_data_layout.addRow("C", self.invalid_first)
        basic_data_layout.addRow("D", self.valid_first_hbox)
        basic_data_layout.addRow("E", self.invalid_second)
        basic_data_layout.addRow("F", self.valid_second_hbox)

        verify_group = QGroupBox()
        verify_layout = QFormLayout(verify_group)
        verify_layout.addRow("Datenintegrität", self.verify_button)
        verify_layout.addRow("SmartCard-PIN", self.validate_layout)
        verify_layout.addRow("Status", self.check_result)

        layout.addWidget(wahlkreis_group)
        layout.addWidget(basic_data_group)
        layout.addWidget(verify_group)
        self.setFixedWidth(600)
        self.setFixedHeight(570)

        # Buttons
        button_box = QDialogButtonBox()
        close_button = button_box.addButton("Schließen", QDialogButtonBox.RejectRole)
        close_button.clicked.connect(self.reject)
        button_box.accepted.connect(self._validate_and_accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _validate_and_accept(self):
        pass

    def _on_pruefen_clicked(self):
        """Prüft die Datenintegrität und aktiviert PIN-Eingabe bei Erfolg."""
        errors = self._validate_data()

        if errors:
            # Fehler anzeigen
            error_text = "\n".join(errors)
            QMessageBox.critical(
                self,
                "Datenintegritätsfehler",
                f"Folgende Fehler wurden gefunden:\n\n{error_text}"
            )
            self.check_pin_line.setEnabled(False)
            self.check_pin_button.setEnabled(False)
            return

        # Erfolg - PIN-Eingabe aktivieren
        self.check_pin_line.setEnabled(True)
        self.check_pin_button.setEnabled(True)
        self.check_pin_line.setStyleSheet("")
        self.check_pin_line.setFocus()

        QMessageBox.information(
            self,
            "Prüfung erfolgreich",
            "✅ Alle Daten sind konsistent.\n\nSie können nun die PIN eingeben und die Schnellmeldung veröffentlichen."
        )

        # Button visuell markieren
        self.verify_button.setStyleSheet("""
            QPushButton {
                background-color: #4caf50;
                color: white;
            }
        """)
        self.verify_button.setText("✓ Geprüft")
        self.verify_button.setEnabled(False)
        self.gemeinde_edit.setEnabled(False)
        self.wahlberechtigte.setEnabled(False)
        self.waehler.setEnabled(False)
        self.invalid_first.setEnabled(False)
        self.valid_first.setEnabled(False)
        self.invalid_second.setEnabled(False)
        self.valid_second.setEnabled(False)

    def _validate_data(self) -> list:
        """Prüft alle Daten auf Konsistenz."""
        errors = []

        # Hilfsfunktion für sichere int-Konvertierung
        def safe_int(line_edit):
            text = line_edit.text().strip()
            try:
                return int(text.replace(".", "")) if text else 0
            except ValueError:
                return 0

        A = safe_int(self.wahlberechtigte)
        B = safe_int(self.waehler)  # B: Wählende
        C = safe_int(self.invalid_first)  # C: Ungültige Erststimmen
        d1 = safe_int(self.valid_first)
        D = self.count_d  # D: Gültige Erststimmen (auto)
        E = safe_int(self.invalid_second)  # E: Ungültige Zweitstimmen
        f1 = safe_int(self.valid_second)
        F = self.count_f  # F: Gültige Zweitstimmen (auto)

        if self.wahlkreis_label.text() == "" \
                or self.wahlkreis_nr_label.text() == "" \
                or self.wahlbezirk_label.text() == "":
            errors.append("Keine gültige SmartCard ausgewählt")

        # Gemeinde
        if not self.gemeinde_edit.text().strip():
            errors.append("Gemeinde muss eingetragen sein")

        # Pflichtfelder
        if A == 0:
            errors.append("Wahlberechtigte (A1+A2) müssen eingetragen sein")

        if B == 0:
            errors.append("Wählende (B) müssen eingetragen sein")

        # Mathematische Konsistenz: B == C + D und B == E + F
        if B != C + d1:
            errors.append(f"Erststimmen inkonsistent: B ({B}) ≠ C + D ({C} + {d1} = {C + d1})")

        if B != E + f1:
            errors.append(f"Zweitstimmen inkonsistent: B ({B}) ≠ E + F ({E} + {f1} = {E + f1})")

        # Plausibilität
        if B > A > 0:
            errors.append(f"Mehr Wähler als Wahlberechtigte: B ({B}) > A ({A})")

        if C > B:
            errors.append(f"Mehr ungültige Erststimmen als Wähler: C ({C}) > B ({B})")

        if d1 != D:
            errors.append(f"Mehr gezählte als erfasste Erststimmen: D ({d1}) > D1:D50 ({D})")

        if E > B:
            errors.append(f"Mehr ungültige Zweitstimmen als Wähler: E ({E}) > B ({B})")

        if f1 != F:
            errors.append(f"Mehr gezählte als erfasste Zweitstimmen: F ({f1}) > F1:F50 ({F})")

        if self.count_d + self.count_f == 0:
            errors.append("Erfasstes Wahlergebnis nicht plausibel")

        return errors

    def verify_pin_and_push_to_db(self):
        pkcs11 = PyKCS11.PyKCS11Lib()
        pkcs11.load(hsm_lib)

        current_smartcard_id = self.sc_id

        # 🔒 Sicherheitscheck: Keine Smartcard ausgewählt?
        if current_smartcard_id is None:
            self.check_result.setText("⚠️ Keine Smartcard ausgewählt!")
            return

        pin = self.check_pin_line.text().strip()
        validator = self.check_pin_line.validator()

        if validator:
            state, _, _ = validator.validate(pin, 0)
            if state != validator.State.Acceptable:
                self.check_result.setText("⚠️ PIN muss 4–8 Ziffern enthalten!")
                self.check_pin_line.selectAll()
                self.check_pin_line.setFocus()
                return
        else:
            if not pin or not pin.isdigit() or not (4 <= len(pin) <= 8):
                self.check_result.setText("⚠️ PIN ungültig!")
                self.check_pin_line.selectAll()
                self.check_pin_line.setFocus()
                return

        try:
            # Session mit der AUSGEWÄHLTEN Slot-ID öffnen
            session = pkcs11.openSession(
                current_smartcard_id,
                PyKCS11.CKF_SERIAL_SESSION | PyKCS11.CKF_RW_SESSION
            )
            self.check_pin_line.clear()  # PIN sofort löschen – Sicherheit first!
            try:
                session.login(pin)
                self.check_result.setText("✅ Erfolg – PIN korrekt")
                json_data = self.export_to_json()
                json_string_raw = json.dumps(json_data, separators=(',', ':'), sort_keys=False, ensure_ascii=False)

                result = dm.find_one_by("user", {"serial": current_smartcard_id})
                if not result:
                    self.check_result.setText("❌ Fehler: Benutzer nicht gefunden")
                    return
                user_id = result[0]
                json_string = json_string_raw.encode('utf-8')
                signature_hex = self.sign_with_smartcard(session, json_string).hex()
                persist_data = {
                    "user_id": user_id,
                    "data": json_string,
                    "signature_hex": signature_hex
                }
                # insert into test db
                dm.persist("election_result", persist_data)

                # send data to api-endpoint
                payload = {
                    "serial": current_smartcard_id,
                    "content": json_data,
                    "signature": signature_hex
                }
                payload_json = json.dumps(payload, separators=(',', ':'), sort_keys=False, ensure_ascii=False)
                headers = {
                    "Content-Type": "application/json"
                }
                response = requests.put(
                    API_URL_PUT_ELECTION,
                    data=payload_json,
                    headers=headers,
                    verify=False
                )
                print(f"Status: {response.status_code}")
                print(f"Response: {response.json()}")

                if response.status_code == 202:
                    QMessageBox.information(
                        self,
                        "Ergebnisse erfolgreich übermittelt",
                        "Die Wahlergebnisse wurden erfolgreich signiert und an den Server übertragen.\n\n"
                        "Die Daten sind nun im System gespeichert.",
                        QMessageBox.StandardButton.Ok
                    )
                    self.close()
                else:
                    error_data = response.json()
                    QMessageBox.critical(
                        self,
                        "Übermittlung fehlgeschlagen",
                        f"Fehler {response.status_code}: {error_data.get('error', 'Unbekannter Fehler')}",
                        QMessageBox.StandardButton.Ok
                    )


            except PyKCS11.PyKCS11Error as e:
                # Differenzierte Fehlermeldungen für bessere UX
                if "CKR_PIN_INCORRECT" in str(e) or "CKR_PIN_INVALID" in str(e):
                    self.check_result.setText("❌ Falsche PIN!")
                elif "CKR_USER_ALREADY_LOGGED_IN" in str(e):
                    self.check_result.setText("ℹ️ Bereits eingeloggt")
                else:
                    self.check_result.setText(f"PIN-Fehler: {str(e)[:50]}")
                print(f"PIN-Fehler: {e}")
            finally:
                try:
                    session.logout()
                except PyKCS11.PyKCS11Error:
                    pass
                session.closeSession()

        except PyKCS11.PyKCS11Error as e:
            if "CKR_SLOT_ID_INVALID" in str(e):
                self.check_result.setText(f"❌ Smartcard nicht verfügbar (Slot {current_smartcard_id})")
            else:
                self.check_result.setText(f"Session-Fehler: {str(e)[:50]}")
            print(f"Session-Fehler für Slot {current_smartcard_id}: {e}")
        except Exception as e:
            self.check_result.setText(f"⚠️ Unerwarteter Fehler: {type(e).__name__}")
            print(f"Unerwarteter Fehler: {e}")

    def export_to_json(self) -> dict:
        """Exportiert alle UI-Felder nach JSON"""

        metadata = {
            "wahlkreis": self.wahlkreis_label.text(),
            "wahlkreis_nr": int(self.wahlkreis_nr_label.text() or 0),
            "wahlbezirk_nr": int(self.wahlbezirk_label.text() or 0),
            "gemeinde": self.gemeinde_edit.text(),
            "timestamp": datetime.now().isoformat() + "Z"
        }

        daten = {
            "A1_A2": int(self.wahlberechtigte.text() or 0),
            "B": int(self.waehler.text() or 0),
            "C": int(self.invalid_first.text() or 0),
            "D": int(self.count_d or 0),
            "E": int(self.invalid_second.text() or 0),
            "F": int(self.count_f or 0),
        }
        for row in range(self.model.rowCount()):
            i = row + 1
            kandidat_name = self.model.item(row, 1).text() if self.model.item(row, 1) else ""
            status_name = self.model.item(row, 2).text() if self.model.item(row, 2) else ""
            replacement_name = self.model.item(row, 3).text() if self.model.item(row, 3) else ""
            partei_name = self.model.item(row, 4).text() if self.model.item(row, 4) else ""
            d_value = int(self.model.item(row, 5).text() or 0) if self.model.item(row, 5) else 0
            f_value = int(self.model.item(row, 6).text() or 0) if self.model.item(row, 6) else 0

            if partei_name == "":
                continue

            if status_name  == "ersetzt" and not replacement_name:
                replacement_name = "unbekannt"

            metadata[f"K{i}"] = kandidat_name
            metadata[f"K{i}_status"] = status_name
            metadata[f"K{i}_replacement"] = replacement_name
            metadata[f"P{i}"] = partei_name
            daten[f"D{i}"] = d_value
            daten[f"F{i}"] = f_value

        return {
            "metadata": metadata,
            "data": daten
        }

    def sign_with_smartcard(self, session, payload_bytes) -> bytes:
        """
        Findet automatisch den ersten privaten Schlüssel mit Signier-Recht.
        """

        digest = hashlib.sha256(payload_bytes).digest()
        prefix = b'\x30\x31\x30\x0d\x06\x09\x60\x86\x48\x01\x65\x03\x04\x02\x01\x05\x00\x04\x20'
        to_sign = prefix + digest
        private_keys = session.findObjects([
            (PyKCS11.CKA_CLASS, PyKCS11.CKO_PRIVATE_KEY),
            (PyKCS11.CKA_SIGN, True)
        ])
        if not private_keys:
            raise ValueError("Kein privater Signaturschlüssel auf der Karte gefunden")

        priv_key = private_keys[0]
        sig_raw = session.sign(priv_key, to_sign, PyKCS11.Mechanism(PyKCS11.CKM_RSA_PKCS, None))
        signature = bytes(bytearray(sig_raw)).rjust(256, b'\x00')
        return signature
