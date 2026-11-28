import tkinter as tk
from tkinter import ttk, messagebox

from .estilos import tarjeta, campo, tabla, llenar_tabla


class VistaClientes(ttk.Frame):
    """Pestaña Clientes: crear, listar, editar y eliminar clientes."""

    def __init__(self, parent, controlador):
        super().__init__(parent)
        self.controlador = controlador
        self.rut_editando = None  # RUT del cliente seleccionado para editar/eliminar

        f = tarjeta(self, "Clientes",
                    "Completa el formulario para registrar. Haz clic en un cliente de la tabla para editarlo o "
                    "eliminarlo. Los PREMIUM tienen 10% de descuento.")
        for col in range(5):
            f.columnconfigure(col, weight=1)
        self.ent_rut = campo(f, 2, 0, "RUT", ttk.Entry(f))
        self.ent_nombre = campo(f, 2, 1, "Nombre completo", ttk.Entry(f))
        self.ent_email = campo(f, 2, 2, "Email", ttk.Entry(f))
        self.ent_telefono = campo(f, 2, 3, "Teléfono", ttk.Entry(f))
        self.cb_tipo = campo(f, 2, 4, "Tipo", ttk.Combobox(f, values=["NORMAL", "PREMIUM"], state="readonly"))
        self.cb_tipo.current(0)

        botones = ttk.Frame(f, style="Tarjeta.TFrame")
        botones.grid(row=4, column=0, columnspan=5, sticky="w", pady=(14, 2))
        self.btn_guardar = ttk.Button(botones, text="Guardar cliente", style="Primario.TButton", command=self.guardar)
        self.btn_editar = ttk.Button(botones, text="Guardar cambios", style="Primario.TButton", command=self.editar)
        self.btn_eliminar = ttk.Button(botones, text="Eliminar", style="Peligro.TButton", command=self.eliminar)
        self.btn_limpiar = ttk.Button(botones, text="Limpiar", style="Secundario.TButton", command=self.limpiar)
        for i, boton in enumerate((self.btn_guardar, self.btn_editar, self.btn_eliminar, self.btn_limpiar)):
            boton.pack(side="left", padx=(0 if i == 0 else 8, 0))
        self.lbl_modo = ttk.Label(botones, text="", style="Ayuda.TLabel")
        self.lbl_modo.pack(side="left", padx=(14, 0))
        for entrada in (self.ent_rut, self.ent_nombre, self.ent_email, self.ent_telefono):
            entrada.bind("<Return>", lambda _e: self.editar() if self.rut_editando else self.guardar())

        self.tree = tabla(self, [
            ("rut", "RUT", 120, "w"), ("nombre", "Nombre", 200, "w"), ("email", "Email", 200, "w"),
            ("telefono", "Teléfono", 130, "w"), ("tipo", "Tipo", 100, "center"),
        ])
        self.tree.bind("<<TreeviewSelect>>", self._al_seleccionar)
        self._modo_edicion(None)
        self.actualizar()

    # ------------------------------------------------------------ formulario
    def _escribir(self, entrada, texto):
        entrada.state(["!readonly"])
        entrada.delete(0, tk.END)
        entrada.insert(0, texto)

    def _modo_edicion(self, rut):
        """rut=None: modo registrar. Con un RUT: modo editar/eliminar ese cliente."""
        self.rut_editando = rut
        editando = rut is not None
        self.ent_rut.state(["readonly"] if editando else ["!readonly"])
        self.btn_guardar.state(["disabled"] if editando else ["!disabled"])
        for boton in (self.btn_editar, self.btn_eliminar):
            boton.state(["!disabled"] if editando else ["disabled"])
        self.lbl_modo.config(text=f"Editando el cliente {rut}" if editando else "")

    def _al_seleccionar(self, _evento):
        seleccion = self.tree.selection()
        if not seleccion or seleccion[0] == self.rut_editando:
            return
        datos = self.controlador.get_cliente(seleccion[0])
        if not datos:
            return
        self._escribir(self.ent_rut, datos["rut"])
        self._escribir(self.ent_nombre, datos["nombre"])
        self._escribir(self.ent_email, datos["email"])
        self._escribir(self.ent_telefono, datos["telefono"])
        self.cb_tipo.set(datos["tipo"])
        self._modo_edicion(datos["rut"])

    def limpiar(self):
        for entrada in (self.ent_rut, self.ent_nombre, self.ent_email, self.ent_telefono):
            self._escribir(entrada, "")
        self.cb_tipo.current(0)
        self.tree.selection_remove(*self.tree.selection())
        self._modo_edicion(None)
        self.ent_rut.focus_set()

    # ------------------------------------------------------------ acciones
    def guardar(self):
        exito, msg = self.controlador.registrar_cliente(
            self.ent_nombre.get().strip(), self.ent_rut.get().strip(), self.ent_email.get().strip(),
            self.ent_telefono.get().strip(), self.cb_tipo.get())
        self._resultado(exito, msg)

    def editar(self):
        if not self.rut_editando:
            messagebox.showerror("Error", "Selecciona en la tabla el cliente que quieres editar."); return
        exito, msg = self.controlador.editar_cliente(
            self.rut_editando, self.ent_nombre.get().strip(), self.ent_email.get().strip(),
            self.ent_telefono.get().strip(), self.cb_tipo.get())
        self._resultado(exito, msg)

    def eliminar(self):
        if not self.rut_editando:
            messagebox.showerror("Error", "Selecciona en la tabla el cliente que quieres eliminar."); return
        nombre = self.ent_nombre.get().strip()
        if not messagebox.askyesno("Eliminar cliente",
                                   f"¿Eliminar al cliente {nombre} ({self.rut_editando})?\n\n"
                                   "Esta acción no se puede deshacer.", icon="warning"):
            return
        exito, msg = self.controlador.eliminar_cliente(self.rut_editando)
        self._resultado(exito, msg)

    def _resultado(self, exito, msg):
        if exito:
            messagebox.showinfo("Éxito", msg)
            self.limpiar()
            self.actualizar()
        else:
            messagebox.showerror("Error", msg)

    def actualizar(self):
        filas = [(c["rut"], c["nombre"], c["email"], c["telefono"], c["tipo"])
                 for c in self.controlador.get_clientes_lista()]
        llenar_tabla(self.tree, filas, lambda fila, _i: "PREMIUM" if fila[4] == "PREMIUM" else None,
                     clave=lambda fila: fila[0])
        if self.rut_editando and self.tree.exists(self.rut_editando):
            self.tree.selection_set(self.rut_editando)
        elif self.rut_editando:
            self.limpiar()
