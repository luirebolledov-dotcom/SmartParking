"""Crea o actualiza la base 'smartparking' en MySQL (XAMPP) con database/smartparking.sql.

Úsalo con el botón ▷ (Run) de VS Code, con MySQL encendido en el panel de XAMPP.
No borra datos: solo crea lo que falta (tablas, espacios, clientes, etc.).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.smartparking.persistencia.importar_sql import main

if __name__ == "__main__":
    main()
