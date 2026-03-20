import sys

from PySide6.QtGui import QPalette, QColor, Qt
from PySide6.QtWidgets import QApplication, QStyleFactory

from gui.main_window import MainWindow


def main():
    app = QApplication([])
    app.setStyle(QStyleFactory.create("Fusion"))
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2196F3"))
    app.setPalette(palette)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
