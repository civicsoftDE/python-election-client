from PySide6.QtCore import Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QMenuBar, QMessageBox, QApplication

from config import WINDOW_TITLE, APP_VERSION, APP_DESCRIPTION, APP_SINCE, APP_AUTHOR


class MenuBar(QMenuBar):
    clear_data = Signal()
    reload_data = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.file_menu = self.addMenu("Datei")
        self.function_menu = self.addMenu("Funktionen")
        self.help_menu = self.addMenu("Hilfe")

        clear_data_action = QAction("Lokale Eingaben löschen", self)
        clear_data_action.setShortcut(QKeySequence("F3"))
        clear_data_action.triggered.connect(self.clear_data.emit)

        reload_data_action = QAction("Eingaben vom Server laden", self)
        reload_data_action.setShortcut(QKeySequence("F6"))
        reload_data_action.triggered.connect(self.reload_data.emit)

        self.function_menu.addAction(clear_data_action)
        self.function_menu.addAction(reload_data_action)

        exit_action = QAction("Beenden", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)  # Strg + Q (plattformunabhängig)
        exit_action.triggered.connect(self.on_exit)
        self.file_menu.addAction(exit_action)

        about_action = QAction("Über", self)
        about_action.triggered.connect(self.show_about_dialog)
        about_action.setShortcut(QKeySequence.StandardKey.HelpContents)
        self.help_menu.addAction(about_action)

    def on_exit(self):
        """Anwendung sicher beenden"""
        QApplication.quit()

    def show_about_dialog(self):
        QMessageBox.about(
            self,
            "Über dieses Programm",
            f"<b>{WINDOW_TITLE}</b><br>Version {APP_VERSION}<br><br>©{APP_SINCE} - {APP_AUTHOR}"
            f"{APP_DESCRIPTION}"
        )
