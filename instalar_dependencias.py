"""Instala las librerías que necesita SmartParking (PyMySQL) en el Python con que se ejecuta.

Úsalo con el botón ▷ (Run) de VS Code, o:  python instalar_dependencias.py
"""
import subprocess
import sys

DEPENDENCIAS = ["PyMySQL>=1.1"]

if __name__ == "__main__":
    print("Python:", sys.executable)
    subprocess.check_call([sys.executable, "-m", "pip", "install", *DEPENDENCIAS])
    from importlib.metadata import version
    print(f"\nListo: PyMySQL {version('PyMySQL')} instalado.")
