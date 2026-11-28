import tkinter as tk
from tkinter import messagebox

from .controladores.controlador import ControladorPrincipal
from .modelo.errores import ErrorPersistencia
from .persistencia.repositorio_mysql import RepositorioMySQL
from .vista.aplicacion import AplicacionEscritorio


def main():
    root = tk.Tk()
    try:
        # Único lugar donde se elige la persistencia: aquí se conecta el controlador con MySQL.
        controlador = ControladorPrincipal(RepositorioMySQL())
    except ErrorPersistencia as e:
        root.withdraw()
        messagebox.showerror("SmartParking — Base de datos", str(e))
        root.destroy()
        return
    app = AplicacionEscritorio(root, controlador)
    root.mainloop()


if __name__ == "__main__":
    main()
