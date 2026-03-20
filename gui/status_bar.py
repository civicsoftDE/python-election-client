from PySide6.QtGui import QShortcut, QKeySequence
from PySide6.QtWidgets import QStatusBar


class StatusBar(QStatusBar):
    def __init__(self, parent=None):
        QStatusBar.__init__(self, parent)

        # Initiale Methoden
        self.setup()

    def setup(self):
        pass
