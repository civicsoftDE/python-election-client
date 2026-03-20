from PySide6.QtWidgets import QStyledItemDelegate, QComboBox
from PySide6.QtCore import Qt


class StatusDelegate(QStyledItemDelegate):
    def __init__(self, parent=None, options=None):
        super().__init__(parent)
        self.options = options or ["", "ersetzt", "gestrichen", "zurückgezogen"]

    def createEditor(self, parent, option, index):
        # Erstelle ComboBox als Editor
        editor = QComboBox(parent)
        editor.addItems(self.options)
        editor.setFrame(False)  # Rahmen entfernen für besseren Look
        return editor

    def setEditorData(self, editor, index):
        # Wert aus dem Modell in die ComboBox laden
        value = index.data(Qt.DisplayRole) or ""
        idx = editor.findText(value)
        editor.setCurrentIndex(idx if idx >= 0 else 0)

    def setModelData(self, editor, model, index):
        # Wert aus der ComboBox zurück ins Modell speichern
        model.setData(index, editor.currentText(), Qt.DisplayRole)

    def updateEditorGeometry(self, editor, option, index):
        editor.setGeometry(option.rect)