from PySide6.QtWidgets import QWidget, QSizePolicy


def spacer() -> QWidget:
    element = QWidget()
    element.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
    element.setMinimumSize(0, 0)
    return element


def padding(size: int = 5) -> QWidget:
    element = QWidget()
    element.setFixedWidth(size)
    return element
