# Orbi Pilot

Aplicacion de escritorio para Windows que guarda tus proyectos locales y los lanza con un doble click: abre una ventana de PowerShell en la carpeta del proyecto y ejecuta el comando que hayas configurado.

![Orbi Pilot en modo oscuro](docs/screenshot-dark.png)

<details><summary>Modo claro</summary>

![Orbi Pilot en modo claro](docs/screenshot-light.png)

</details>

## Tecnologias

- Python 3 y Tkinter (interfaz)
- SQLite (persistencia de proyectos y preferencias)
- PyInstaller (genera el `.exe`)
- Inno Setup (genera el instalador de Windows)
- PowerShell (lanzamiento de comandos y firma de binarios)

## Caracteristicas

- Alta, edicion y borrado de proyectos con `nombre`, `path` y `comando de lanzamiento` opcional.
- El comando puede ser de una o varias lineas para encadenar pasos.
- Buscador en vivo por nombre, path o comando.
- Modo claro/oscuro; la preferencia se guarda en SQLite.
- Selector de terminal IA con las mas populares, en modo normal o acceso completo: Claude Code, Codex CLI, Gemini CLI, GitHub Copilot CLI, Aider, Qwen Code y Antigravity (o un comando personalizado). La terminal IA es opcional: con "Ninguna (solo terminal)" se abre solo PowerShell en la carpeta del proyecto.
- Si un proyecto no define comando, usa la terminal IA predeterminada (Claude Code en modo normal hasta que elijas otra con la casilla "Usar esta terminal IA como predeterminada").

## Descarga

Descarga el instalador para Windows desde la [ultima release](https://github.com/FerFranky/orbi-pilot/releases/latest).

**El instalador no esta firmado con un certificado comercial.** Esta firmado con un certificado de desarrollo autofirmado, asi que Windows SmartScreen puede mostrar "Windows protegio su PC" o "editor desconocido". Para continuar pulsa "Mas informacion" y luego "Ejecutar de todos modos". Si prefieres no confiar en un binario sin firma, puedes revisar el codigo fuente de este repositorio y compilarlo tu mismo (ver "Compilar el instalador").

Para comprobar que el archivo descargado es el publicado, compara su huella SHA-256 (esta tambien en las notas de cada release):

```powershell
Get-FileHash .\Orbi-Pilot-1.1.0-Setup.exe -Algorithm SHA256
```

SHA-256 de la version 1.1.0: `cb32af869c634cc1174c1f73f6dd2a46cc5f71fd1b07dd31be5df42d2eb565c1`

## Ejecutar desde el codigo

Requiere Python 3.10 o superior (Tkinter viene incluido en el instalador oficial de Python para Windows).

```powershell
python app.py
```

Uso:

1. Agrega un proyecto con su ruta local escrita a mano o con el boton `Carpeta...`.
2. Elige una terminal IA y su modo, o escribe un comando propio. Puedes encadenar varios con varias lineas o usando `;`, `&&` o `|`.
3. Si lo dejas vacio, se usara la terminal IA predeterminada.
4. Haz doble click o pulsa `Lanzar`.

## Datos

En Windows, la base de datos se guarda en:

```text
%APPDATA%\Orbi Pilot\projects.db
```

Esto evita problemas de permisos cuando la app esta instalada. Esquema:

```sql
CREATE TABLE projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    path TEXT NOT NULL,
    launch_command TEXT
);
```

## Compilar el instalador

Requisitos: `pip install pyinstaller`, [Inno Setup 6](https://jrsoftware.org/isinfo.php) y PowerShell 7 (`pwsh`).

El build firma el `.exe` y el instalador con un certificado de desarrollo autofirmado que se crea la primera vez. Define antes la contrasena del certificado (la que prefieras) como variable de entorno:

```powershell
$env:ORBI_CERT_PASSWORD = "tu-contrasena"
python build.py
```

El instalador queda en `releases\Orbi-Pilot-Setup.exe`. La carpeta `certs/` y los instaladores generados no se versionan.

## Licencia

Ver [LICENSE](LICENSE).
