"""Pone la raíz del proyecto en sys.path.

Los módulos viven en la raíz y se importan como `import solar`, no como
paquete. Sin esto, pytest solo encontraría el directorio `tests/`.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
