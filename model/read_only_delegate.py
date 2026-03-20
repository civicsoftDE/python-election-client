from PySide6.QtWidgets import QItemDelegate


class ReadOnlyDelegate(QItemDelegate):
    """Verhindert Bearbeitung von Zellen in dieser Spalte"""
    def createEditor(self, parent, option, index):
        return None  # Kein Editor = nicht editierbar