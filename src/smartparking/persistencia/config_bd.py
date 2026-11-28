"""Datos de conexión a MySQL.

Los valores por defecto corresponden a una instalación estándar de XAMPP
(usuario root sin contraseña). Para cambiarlos sin tocar el código, define
variables de entorno, por ejemplo en PowerShell:

    $env:SMARTPARKING_DB_PASSWORD = "mi_clave"
"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigBD:
    host: str = "localhost"
    puerto: int = 3306
    usuario: str = "root"
    password: str = ""
    base_datos: str = "smartparking"

    @classmethod
    def desde_entorno(cls) -> "ConfigBD":
        return cls(
            host=os.getenv("SMARTPARKING_DB_HOST", cls.host),
            puerto=int(os.getenv("SMARTPARKING_DB_PORT", cls.puerto)),
            usuario=os.getenv("SMARTPARKING_DB_USER", cls.usuario),
            password=os.getenv("SMARTPARKING_DB_PASSWORD", cls.password),
            base_datos=os.getenv("SMARTPARKING_DB_NAME", cls.base_datos),
        )
