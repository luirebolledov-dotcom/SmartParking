# SmartParking — Operación Estacionamiento

Aplicación de escritorio para administrar espacios, clientes, vehículos, registros de estacionamiento y pagos de SmartParking.
El caso aplica abstracción, encapsulamiento, herencia y polimorfismo, con arquitectura MVC y persistencia en **MySQL** (XAMPP).

## Requisitos
- Python 3.12 o superior
- XAMPP con MySQL encendido
- PyMySQL: `python -m pip install pymysql`

## Base de datos
1. En el panel de XAMPP, presiona **Start** en MySQL.
2. Importa `database/smartparking.sql` en phpMyAdmin (pestaña *Importar*) o desde una terminal:

   ```bash
   C:\xampp\mysql\bin\mysql.exe -u root < database\smartparking.sql
   ```

El archivo crea la base `smartparking` con las tablas `clientes`, `vehiculos`, `espacios` y `registros`
(con claves foráneas) y carga los datos que estaban en `data/*.json`. Reimportarlo no borra datos existentes.

Para regenerar el `.sql` a partir de los JSON:

```bash
python -m src.smartparking.persistencia.json_a_sql
```

La conexión usa por defecto `root` sin contraseña en `localhost:3306`. Se puede cambiar con las variables de entorno
`SMARTPARKING_DB_HOST`, `SMARTPARKING_DB_PORT`, `SMARTPARKING_DB_USER`, `SMARTPARKING_DB_PASSWORD` y `SMARTPARKING_DB_NAME`.

## Ejecutar
Desde la carpeta del repositorio:

```bash
python -m src.smartparking
```

## Tests
```bash
python -m unittest discover -s tests
```

## Operaciones CRUD
En las pestañas **Clientes** y **Vehículos**:
- **Crear**: completar el formulario y presionar *Guardar*.
- **Listar**: la tabla muestra lo que hay en MySQL y se refresca después de cada operación.
- **Editar**: hacer clic en una fila, cambiar los datos y presionar *Guardar cambios* (`UPDATE ... WHERE rut = %s`).
- **Eliminar**: hacer clic en una fila y presionar *Eliminar*; se pide confirmación (`DELETE ... WHERE patente = %s`).

Cada `UPDATE`/`DELETE` verifica que afectó exactamente 1 fila; si no, hace rollback. No se puede eliminar un cliente
con vehículos ni un vehículo con historial de estacionamiento (claves foráneas `ON DELETE RESTRICT`).

## Persistencia
- `persistencia/conexion.py`: clase `ConexionBD`, único lugar que abre conexiones; cada operación abre una y la cierra
  en un bloque `finally`.
- `persistencia/config_bd.py`: datos de conexión (host, puerto, usuario, contraseña, base).
- `persistencia/repositorio.py`: clase abstracta `Repositorio` (contrato común).
- `persistencia/repositorio_mysql.py`: implementación en MySQL (la que usa la app). Todas las sentencias usan `%s`.
- `persistencia/repositorio_json.py`: implementación original en JSON (se mantiene como referencia).

El controlador recibe el repositorio desde `__main__.py` (`ControladorPrincipal(RepositorioMySQL())`), así que no
depende de MySQL: los tests usan el mismo controlador con un repositorio en memoria.

## Crear o actualizar la base sin phpMyAdmin
Con MySQL encendido, abre `instalar_bd.py` en VS Code y presiona ▷ (o `python instalar_bd.py`).
Ejecuta `database/smartparking.sql`; no borra datos, solo agrega lo que falta.
