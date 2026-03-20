from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QDialog, QMessageBox

from gui.dialog.add_party_dialog import AddPartyDialog
from gui.election_meta import ElectionMeta
from gui.election_table_view import ElectionTableView
from gui.election_toolbar import ElectionToolbar
from gui.menu_bar import MenuBar
from gui.dialog.send_data_dialog import SendDataDialog
from gui.status_bar import StatusBar
from config import WINDOW_TITLE, ICON_PATH, WINDOW_ICON, get_rel_path, get_min_size, WINDOW_RATIO


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # Attribute
        self.election_meta = ElectionMeta()
        self.toolbar = ElectionToolbar()  # ← Instanz A
        self.toolbar.add_party_requested.connect(self.on_add_party_requested)
        self.toolbar.fast_alert_requested.connect(self.on_fast_alert_requested)
        self.table_view = ElectionTableView()
        self.hsm_combo = None
        self.menu_bar = MenuBar(self)
        self.statusbar = StatusBar(self)

        # Initiale Methoden
        self.setup_window()
        self.setup_menu_bar()
        self.setup_status_bar()
        self.setup_layout()

        # Events
        self.toolbar.smartcard_info.connect(self.election_meta.update_data)
        self.toolbar.table_data.connect(self.table_view.update_data)
        self.menu_bar.clear_data.connect(self.table_view.reset_data)
        self.menu_bar.reload_data.connect(self.toolbar.get_location_data_if_available)

    def setup_window(self):
        self.setWindowTitle(WINDOW_TITLE)
        self.setWindowIcon(QIcon(get_rel_path(ICON_PATH, WINDOW_ICON)))
        self.setMinimumSize(*get_min_size(WINDOW_RATIO))

    def setup_menu_bar(self):
        self.setMenuBar(self.menu_bar)

    def setup_status_bar(self):
        self.setStatusBar(self.statusbar)

    def setup_layout(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        central_layout = QVBoxLayout()
        central_widget.setLayout(central_layout)

        info_widget = QWidget()
        info_layout = QHBoxLayout()
        info_layout.setContentsMargins(10, 0, 5, 0)
        info_widget.setLayout(info_layout)

        top_widget = QWidget()
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_widget.setLayout(top_layout)
        top_layout.addWidget(self.toolbar)

        main_widget = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_widget.setLayout(main_layout)
        main_layout.addWidget(self.table_view)
        info_layout.addWidget(self.election_meta)

        # Optional: Platzhalter für weiteren Inhalt

        central_layout.addWidget(top_widget)
        central_layout.addWidget(info_widget)
        central_layout.addWidget(main_widget)
        central_layout.setContentsMargins(0, 0, 0, 0)

    def get_current_smartcard_id(self) -> int | None:
        """Gibt die Slot-ID des aktuell ausgewählten Eintrags zurück."""
        return self.toolbar.current_smartcard_id

    def on_add_party_requested(self):
        """Öffnet Dialog und fügt Ergebnis zur Tabelle hinzu."""
        # Aktuelle Parteien für Duplikatsprüfung sammeln
        existing = [self.table_view.model.item(row, 1).text()
                    for row in range(self.table_view.model.rowCount())]
        current_count = self.table_view.model.rowCount()
        dialog = AddPartyDialog(existing_parties=existing, next_number=current_count + 1, parent=self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            self.table_view.add_result(
                data["candidate"],
                data["party"],
                data["first_votes"],
                data["second_votes"]
            )
            self.statusbar.showMessage(
                f"Partei '{data['party']}' hinzugefügt ({data['first_votes']} Erststimmen, "
                f"{data['second_votes']} Zweitstimmen)",
                3000
            )

    def on_fast_alert_requested(self):
        if self.get_current_smartcard_id() is None:
            QMessageBox.warning(
                self,
                "Keine gültige SmartCard ausgewählt",
                "Bitte wählen Sie zunächst unten rechts eine gültige SmartCard aus, bevor Sie Wahlergebnisse erfassen können.",
                QMessageBox.StandardButton.Ok
            )
            return

        county = self.election_meta.land.text()
        wb_nr = self.election_meta.wb_nr.text()
        wk_nr = self.election_meta.wahlkreis_nr.text()
        wk_name = self.election_meta.wahlkreis_name.text()
        self.table_view.calculate_totals()
        d = self.table_view.get_count_d()
        f = self.table_view.get_count_f()

        dialog = SendDataDialog(self.get_current_smartcard_id(), county, wb_nr, wk_nr, wk_name, d, f,
                                self.table_view.model, parent=self)
        if dialog.exec() == QDialog.Accepted:
            pass
