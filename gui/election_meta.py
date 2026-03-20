from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QLineEdit


class ElectionMeta(QWidget):
    def __init__(self, parent=None):
        super(ElectionMeta, self).__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.land = QLineEdit()
        self.land.setFixedWidth(250)
        self.land.setReadOnly(True)
        self.wb_nr = QLineEdit()
        self.wb_nr.setReadOnly(True)
        self.wahlkreis_nr = QLineEdit()
        self.wahlkreis_nr.setReadOnly(True)
        self.wahlkreis_name = QLineEdit()
        self.wahlkreis_name.setFixedWidth(500)
        self.wahlkreis_name.setReadOnly(True)
        self.update_data(None, None, 0, 0)

        layout.addWidget(QLabel("Bundesland"))
        layout.addWidget(self.land)
        layout.addStretch(1000)
        layout.addWidget(QLabel("Wahlbezirk-Nr."))
        layout.addWidget(self.wb_nr)
        layout.addWidget(QLabel("Wahlkreis-Nr."))
        layout.addWidget(self.wahlkreis_nr)
        layout.addWidget(QLabel("Wahlkreis"))
        layout.addWidget(self.wahlkreis_name)
        layout.addStretch(1)

    def update_data(self, county, location, location_id, district_id):
        if location_id == 0:
            self.land.setEnabled(False)
            self.land.clear()
            self.wb_nr.setEnabled(False)
            self.wb_nr.clear()
            self.wahlkreis_name.setEnabled(False)
            self.wahlkreis_name.clear()
            self.wahlkreis_nr.setEnabled(False)
            self.wahlkreis_nr.clear()
            self.land.setStyleSheet("background-color: #ededed;")
            self.wb_nr.setStyleSheet("background-color: #ededed;")
            self.wahlkreis_name.setStyleSheet("background-color: #ededed;")
            self.wahlkreis_nr.setStyleSheet("background-color: #ededed;")
        else:
            self.land.setEnabled(True)
            self.wb_nr.setEnabled(True)
            self.wahlkreis_name.setEnabled(True)
            self.wahlkreis_nr.setEnabled(True)
            self.land.setText(county)
            self.wahlkreis_name.setText(location)
            self.wahlkreis_nr.setText(str(location_id))
            self.wb_nr.setText(str(district_id))
            self.land.setStyleSheet("")
            self.wb_nr.setStyleSheet("")
            self.wahlkreis_name.setStyleSheet("")
            self.wahlkreis_nr.setStyleSheet("")

