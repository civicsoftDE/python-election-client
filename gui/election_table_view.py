from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItemModel, QStandardItem
from PySide6.QtWidgets import QTableView, QHeaderView, QMessageBox, QAbstractItemView

from model.read_only_delegate import ReadOnlyDelegate
from model.status_delegate import StatusDelegate


class ElectionTableView(QTableView):
    """Spezialisierte Tabelle für Wahlergebnisse mit automatischer Nummerierung."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.count_d = 0
        self.count_f = 0
        self._setup_ui()
        self._setup_model()
        self.model.dataChanged.connect(self.calculate_totals)

    def _setup_ui(self):
        # Optik für Wahldaten
        self.setAlternatingRowColors(True)

        # Keine vertikale Header-Spalte (eigene "Nr."-Spalte nutzen)
        self.verticalHeader().setVisible(False)

        # Scrollbars
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        # Nach der Initialisierung Ihrer TableView:
        status_delegate = StatusDelegate(options=["", "ersetzt", "gestrichen", "zurückgezogen"])
        self.setItemDelegateForColumn(0, ReadOnlyDelegate(self))
        self.setItemDelegateForColumn(1, ReadOnlyDelegate(self))
        self.setItemDelegateForColumn(2, status_delegate)  # Spalte 2 = Status
        self.setItemDelegateForColumn(4, ReadOnlyDelegate(self))

        # Optional: Spalte zentrieren
        self.setColumnWidth(2, 100)


    def mousePressEvent(self, event):
        # 1. Nur linker Mausklick
        if event.button() != Qt.LeftButton:
            super().mousePressEvent(event)
            return

        # 2. Prüfen ob Doppelklick (Qt hat dafür ein eigenes Event,
        #    aber man kann es auch hier abfangen wenn man mouseDoubleClickEvent überschreibt)
        #    Besser: mouseDoubleClickEvent überschreiben!
        super().mousePressEvent(event)

    def _setup_model(self):
        self.model = QStandardItemModel(0, 6)
        self.model.setHorizontalHeaderLabels([
            "Listenplatz",
            "Direktkandidat",
            "Status",
            "Ersatzkandidat",
            "Partei",
            "Gültige Erststimmen",
            "Gültige Zweitstimmen"
        ])
        self.setModel(self.model)

        header = self.horizontalHeader()

        # Spalte 0: "Nr." – fest, zentriert
        self.setColumnWidth(0, 100)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)

        # Spalte 1: "europäische Partei" – dehnt sich AUS (Stretch!)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        # Spalte 2+3: Stimmen – fest, aber etwas breiter für Tausender-Trennung
        self.setColumnWidth(5, 180)
        self.model.setHeaderData(5, Qt.Orientation.Horizontal, Qt.AlignmentFlag.AlignRight,
                                 Qt.ItemDataRole.TextAlignmentRole)
        self.setColumnWidth(6, 180)
        self.model.setHeaderData(6, Qt.Orientation.Horizontal, Qt.AlignmentFlag.AlignRight,
                                 Qt.ItemDataRole.TextAlignmentRole)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)

    def add_result(self, candidate: str, party: str, first_votes: int, second_votes: int):
        """Fügt ein Wahlergebnis zur Tabelle hinzu."""
        row = self.model.rowCount()
        self.model.insertRow(row)

        # Automatische Nummerierung (1-basiert)
        self.model.setItem(row, 0, self._create_centered_item(str(row + 1)))
        self.model.setItem(row, 1, QStandardItem(candidate))
        self.model.setItem(row, 4, QStandardItem(party))
        self.model.setItem(row, 5, self._create_number_item(first_votes))
        self.model.setItem(row, 6, self._create_number_item(second_votes))

        # Scrollen zur neuen Zeile
        self.calculate_totals()
        self.scrollToBottom()

    def clear_results(self):
        """Leert die Tabelle."""
        self.model.setRowCount(0)

    def get_results(self) -> list[dict]:
        """Gibt alle Ergebnisse als Liste von Dictionaries zurück."""
        results = []
        for row in range(self.model.rowCount()):
            results.append({
                "nr": int(self.model.item(row, 0).text()),
                "candidate": self.model.item(row, 1).text(),
                "party": self.model.item(row, 4).text(),
                "first_votes": int(self.model.item(row, 5).text().replace(".", "")),
                "second_votes": int(self.model.item(row, 6).text().replace(".", ""))
            })
        return results

    def _create_centered_item(self, text: str) -> QStandardItem:
        item = QStandardItem(text)
        return item

    def _create_number_item(self, value: int) -> QStandardItem:
        # Deutsche Tausender-Trennung: 12345 → 12.345
        formatted = f"{value:,}".replace(",", ".")
        item = QStandardItem(formatted)
        item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return item

    def get_count_d(self) -> int:
        return self.count_d

    def get_count_f(self) -> int:
        return self.count_f

    def reset_data(self):
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Daten löschen")
        dialog.setText("Lokale Daten wirklich löschen?")
        dialog.setIcon(QMessageBox.Question)

        # Eigene Button-Labels definieren
        yes_button = dialog.addButton("Ja", QMessageBox.YesRole)
        no_button = dialog.addButton("Nein", QMessageBox.NoRole)

        # "Nein" als Standard (Sicherheit)
        dialog.setDefaultButton(no_button)

        # Dialog ausführen
        dialog.exec()

        # Prüfen, welcher Button geklickt wurde
        if dialog.clickedButton() == yes_button:
            self.model.clear()
            self._setup_model()

    def update_data(self, table_data: list):
        if not table_data:
            return

        self.model.clear()
        self._setup_model()
        for row_data in table_data:
            items = [
                QStandardItem(str(row_data['index'])),
                QStandardItem(row_data['candidate_name']),
                QStandardItem(row_data['status']),
                QStandardItem(row_data['replacement_name']),
                QStandardItem(row_data['party_name']),
                QStandardItem(str(row_data['direct_votes'])),
                QStandardItem(str(row_data['list_votes'])),
            ]

            items[5].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            items[6].setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.model.appendRow(items)

        self.calculate_totals()

    def calculate_totals(self):
        """Summiert die Stimmen aus dem TableModel."""
        self.count_d = 0
        self.count_f = 0
        if self.model:
            for row in range(self.model.rowCount()):
                # Erststimmen (Spalte 2)
                index_d = self.model.index(row, 5)

                value_d = self.model.data(index_d, Qt.DisplayRole)
                status = self.model.data(self.model.index(row, 2), Qt.DisplayRole) or ""
                if status in ("zurückgezogen", "gestrichen"):
                    pass

                if value_d:
                    self.count_d += int(str(value_d).replace(".", ""))

                # Zweitstimmen (Spalte 3)
                index_f = self.model.index(row, 6)
                value_f = self.model.data(index_f, Qt.DisplayRole)
                if value_f:
                    self.count_f += int(str(value_f).replace(".", ""))
