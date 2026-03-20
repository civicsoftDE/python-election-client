"""
Einstellungen
"""
import os
import platform
import sys

from PySide6.QtGui import QPixmap, Qt, QPainter, QIcon
from PySide6.QtSvg import QSvgRenderer

WINDOW_TITLE = "CivicSoft - Wahlsoftware"
WINDOW_ICON = "chart2.ico"
WINDOW_RATIO = "16:9"
WINDOW_STYLE = "Fusion"

APP_AUTHOR = "Benjamin Wagner"
APP_SINCE = "2026"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = """
<p>Diese Anwendung erfasst schnell und sicher Wahlergebnisse zur Schnellmeldung an die übergeordneten Stellen.</p>
<p>Zur Verwendung benötigen Sie Ihre Smartcard und PIN.</p>
<p>Entwickelt mit Fokus auf Sicherheit, Transparenz 
und demokratische Integrität. Mit Dank an alle, die an der Verbesserung 
unserer Wahlkultur arbeiten.</p>
"""

"""
Systemvariablen
"""
# Ordner
PROJECT_ROOT = os.path.dirname(os.path.abspath(sys.argv[0]))
IMAGE_PATH = os.path.join(PROJECT_ROOT, "assets/images")
ICON_PATH = os.path.join(PROJECT_ROOT, "assets/icons")

os.makedirs(IMAGE_PATH, exist_ok=True)
os.makedirs(ICON_PATH, exist_ok=True)

system = platform.system()

if system == "Linux":
    os.environ['SOFTHSM2_CONF'] = os.path.expanduser('~/.config/softhsm2/softhsm2.conf')
    hsm_lib = '/usr/lib/softhsm/libsofthsm2.so'
elif system == "Windows":
    os.environ['SOFTHSM2_CONF'] = r'C:\SoftHSM2\etc\softhsm2.conf'
    hsm_lib = r'C:\SoftHSM2\lib\softhsm2-x64.dll'
else:
    raise OSError(f"Nicht unterstütztes Betriebssystem: {system}")

print(f"HSM Library: {hsm_lib}")

API_URL_GET_LOCATION = 'https://localhost:8000/v1/location'
API_URL_PUT_ELECTION = 'https://localhost:8000/v1/election'

# Mindestbreite der App
MIN_WIDTH = 1280

# Seitenverhältnisse
ratios_named = {
    "16:9": (16, 9),
    "4:3": (4, 3),
    "3:2": (3, 2),
    "1:1": (1, 1)
}

DB_CONFIG = {
    'host': 'localhost',
    'database': 'electdb',
    'user': 'root',
    'password': ''
}

DISABLED_LINE = "background-color: #dedede;"

# Primärer Button-Stil (Blau)
PRIMARY_BUTTON_STYLE = """
    QPushButton {
        background-color: #2196F3;
    }
    QPushButton:pressed {
        background-color: #0D47A1;
        color: white;
    }
    QPushButton:disabled {
        background-color: #BDBDBD;
        color: #757575;
    }
"""

def get_min_size(ratio: str = "16:9"):
    """Maße der Fenstermaße ermitteln"""
    min_sizes = {
        name: (MIN_WIDTH, int(MIN_WIDTH * h / w))
        for name, (w, h) in ratios_named.items()
    }
    return min_sizes.get(ratio, "16:9")


def get_rel_path(abs_path: str, file: str = None):
    """Relativen Pfad ermitteln"""
    path = os.path.relpath(abs_path, PROJECT_ROOT)
    if file is not None:
        path = os.path.join(path, file)
    return path


def svg_to_icon(icon, size=24):
    """Konvertiert eine SVG-Datei in einen QIcon"""
    renderer = QSvgRenderer(get_rel_path(ICON_PATH, f"{icon}.svg"))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)  # Transparenter Hintergrund
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.end()
    return QIcon(pixmap)
