"""Atajo para abrir SmartParking con el botón ▷ (Run) de VS Code.

Equivale a ejecutar desde la carpeta del repositorio:  python -m src.smartparking
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.smartparking.__main__ import main

if __name__ == "__main__":
    main()
