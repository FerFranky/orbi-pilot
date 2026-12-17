import math
import sqlite3
import subprocess
import tkinter as tk
from dataclasses import dataclass
import os
from pathlib import Path
import sys
from tkinter import filedialog, messagebox, ttk


APP_NAME = "Orbi Pilot"
APP_VERSION = "1.0.0"
AI_TERMINALS = {
    "Claude Code": ("claude", "claude --dangerously-skip-permissions"),
    "Codex CLI": ("codex", "codex -a never -s danger-full-access"),
    "Gemini CLI": ("gemini", "gemini --yolo"),
    "GitHub Copilot CLI": ("copilot", "copilot --allow-all-tools"),
    "Aider": ("aider", "aider --yes-always"),
    "Qwen Code": ("qwen", "qwen --yolo"),
    "Antigravity": ("agy", "agy --dangerously-skip-permissions"),
}
MODE_NORMAL = "Normal"
MODE_FULL = "Acceso completo"
DEFAULT_AI = "Claude Code"
USE_DEFAULT = "Predeterminada"
NONE = "Ninguna (solo terminal)"
CUSTOM = "Personalizado"


def ai_command(tool: str, mode: str) -> str | None:
    commands = AI_TERMINALS.get(tool)
    if not commands:
        return None
    return commands[1] if mode == MODE_FULL else commands[0]
LIGHT_THEME = {
    "window_bg": "#e7eaf1",
    "card_bg": "#f7f8fb",
    "panel_bg": "#f7f8fb",
    "panel_alt_bg": "#eceff6",
    "hero_bg": "#dfe4f0",
    "hero_border": "#cfd5e4",
    "text": "#101528",
    "muted": "#5b6480",
    "accent": "#3341e0",
    "accent_active": "#2733c4",
    "accent_pressed": "#1f29a3",
    "accent_soft": "#dde1fb",
    "entry_bg": "#ffffff",
    "entry_border": "#cfd5e4",
    "tree_heading_bg": "#dfe4f0",
    "tree_selected_bg": "#e3e7fb",
    "tree_selected_fg": "#101528",
    "tree_row_alt": "#eef0f8",
    "logo_top": "#3341e0",
    "logo_bottom": "#3341e0",
    "logo_mark": "#ffffff",
    "separator": "#dde1ec",
    "danger": "#c2342b",
    "beacon": "#f2a20c",
    "orbit": "#cdd3ff",
}
DARK_THEME = {
    "window_bg": "#0a0d18",
    "card_bg": "#11152a",
    "panel_bg": "#11152a",
    "panel_alt_bg": "#1a2040",
    "hero_bg": "#1e2548",
    "hero_border": "#283057",
    "text": "#eceffb",
    "muted": "#8d96b8",
    "accent": "#8fa0ff",
    "accent_active": "#a9b6ff",
    "accent_pressed": "#7384f0",
    "accent_soft": "#1f274f",
    "entry_bg": "#0d1124",
    "entry_border": "#283057",
    "tree_heading_bg": "#1e2548",
    "tree_selected_bg": "#1b2350",
    "tree_selected_fg": "#f4f6ff",
    "tree_row_alt": "#151a35",
    "logo_top": "#3341e0",
    "logo_bottom": "#3341e0",
    "logo_mark": "#ffffff",
    "separator": "#1f2644",
    "danger": "#ff8a7a",
    "beacon": "#ffb938",
    "orbit": "#cdd3ff",
}

# Geometria del logo (viewBox 256): una orbita inclinada, un chevron de terminal
# y un satelite ambar. assets/logo.svg usa exactamente los mismos valores.
LOGO_CENTER = 128
LOGO_RX, LOGO_RY, LOGO_PHI = 98, 40, math.radians(-28)
LOGO_CHEVRON = [(104, 96), (140, 128), (104, 160)]


def orbit_point(cx: float, cy: float, rx: float, ry: float, phi: float, t: float) -> tuple[float, float]:
    return (
        cx + rx * math.cos(t) * math.cos(phi) - ry * math.sin(t) * math.sin(phi),
        cy + rx * math.cos(t) * math.sin(phi) + ry * math.sin(t) * math.cos(phi),
    )


def orbit_line(cx, cy, rx, ry, phi, steps: int = 72) -> list[float]:
    coords: list[float] = []
    for i in range(steps + 1):
        coords.extend(orbit_point(cx, cy, rx, ry, phi, 2 * math.pi * i / steps))
    return coords


def rounded_rect(canvas: tk.Canvas, x0, y0, x1, y1, radius, **kwargs) -> int:
    pts = [
        x0 + radius, y0, x1 - radius, y0, x1, y0, x1, y0 + radius,
        x1, y1 - radius, x1, y1, x1 - radius, y1, x0 + radius, y1,
        x0, y1, x0, y1 - radius, x0, y0 + radius, x0, y0,
    ]
    return canvas.create_polygon(pts, smooth=True, **kwargs)


def resource_path(*parts: str) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_path.joinpath(*parts)


def app_data_dir() -> Path:
    base = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA")
    if base:
        target = Path(base) / APP_NAME
    else:
        target = Path.home() / f".{APP_NAME.lower().replace(' ', '-')}"
    target.mkdir(parents=True, exist_ok=True)
    return target


DB_PATH = app_data_dir() / "projects.db"
ICON_PATH = resource_path("assets", "logo.png")


@dataclass
class Project:
    project_id: int
    name: str
    path: str
    launch_command: str | None


class ProjectRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    path TEXT NOT NULL,
                    launch_command TEXT
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )

    def list_projects(self) -> list[Project]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, name, path, launch_command
                FROM projects
                ORDER BY name COLLATE NOCASE
                """
            ).fetchall()
        return [
            Project(
                project_id=row["id"],
                name=row["name"],
                path=row["path"],
                launch_command=row["launch_command"],
            )
            for row in rows
        ]

    def add_project(self, name: str, path: str, launch_command: str | None) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO projects (name, path, launch_command)
                VALUES (?, ?, ?)
                """,
                (name, path, launch_command),
            )

    def update_project(
        self, project_id: int, name: str, path: str, launch_command: str | None
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE projects
                SET name = ?, path = ?, launch_command = ?
                WHERE id = ?
                """,
                (name, path, launch_command, project_id),
            )

    def delete_project(self, project_id: int) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def get_setting(self, key: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT value FROM app_settings WHERE key = ?",
                (key,),
            ).fetchone()
        return row["value"] if row else None

    def set_setting(self, key: str, value: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO app_settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )


class FlatSelect(tk.Frame):
    """Select plano: campo con chevron que abre un menu con los colores del tema."""

    def __init__(self, master, theme, values, variable, command=None):
        super().__init__(
            master, bg=theme["entry_bg"], highlightthickness=1,
            highlightbackground=theme["entry_border"], highlightcolor=theme["accent"],
            cursor="hand2",
        )
        self.theme, self.values, self.variable, self.command = theme, values, variable, command
        self.label = tk.Label(
            self, textvariable=variable, bg=theme["entry_bg"], fg=theme["text"],
            font=("Segoe UI", 10), anchor="w", padx=10, pady=7,
        )
        self.label.pack(side="left", fill="x", expand=True)
        self.chevron = tk.Label(
            self, text="\u25be", bg=theme["entry_bg"], fg=theme["muted"],
            font=("Segoe UI", 10), padx=10,
        )
        self.chevron.pack(side="right")
        for widget in (self, self.label, self.chevron):
            widget.bind("<Button-1>", self._open)

    def _open(self, _event=None):
        theme = self.theme
        menu = tk.Menu(
            self, tearoff=0, bg=theme["entry_bg"], fg=theme["text"],
            activebackground=theme["accent"], activeforeground=theme["panel_bg"],
            bd=0, relief="flat", font=("Segoe UI", 10),
        )
        for value in self.values:
            menu.add_command(label=value, command=lambda v=value: self._choose(v))
        menu.tk_popup(self.winfo_rootx(), self.winfo_rooty() + self.winfo_height())

    def _choose(self, value):
        self.variable.set(value)
        if self.command:
            self.command()


class FlatSegment(tk.Frame):
    """Selector segmentado de dos o tres opciones excluyentes."""

    def __init__(self, master, theme, values, variable, command=None):
        super().__init__(master, bg=theme["entry_border"], padx=1, pady=1)
        self.theme, self.variable, self.command = theme, variable, command
        self.labels = {}
        for value in values:
            label = tk.Label(
                self, text=value, font=("Segoe UI", 10), padx=12, pady=6, cursor="hand2",
            )
            label.pack(side="left")
            label.bind("<Button-1>", lambda _e, v=value: self._choose(v))
            self.labels[value] = label
        self.refresh()

    def _choose(self, value):
        self.variable.set(value)
        self.refresh()
        if self.command:
            self.command()

    def refresh(self):
        theme = self.theme
        for value, label in self.labels.items():
            if value == self.variable.get():
                label.configure(bg=theme["accent"], fg=theme["panel_bg"])
            else:
                label.configure(bg=theme["entry_bg"], fg=theme["text"])


class FlatCheck(tk.Frame):
    """Casilla plana con caja del color de acento."""

    def __init__(self, master, theme, text, variable):
        super().__init__(master, bg=theme["card_bg"], cursor="hand2")
        self.theme, self.variable = theme, variable
        self.box = tk.Label(
            self, width=2, font=("Segoe UI", 9), bd=0, highlightthickness=1,
            highlightbackground=theme["entry_border"],
        )
        self.box.pack(side="left")
        self.text = tk.Label(
            self, text=text, bg=theme["card_bg"], fg=theme["text"],
            font=("Segoe UI", 10), padx=8,
        )
        self.text.pack(side="left")
        for widget in (self, self.box, self.text):
            widget.bind("<Button-1>", self._toggle)
        self.refresh()

    def _toggle(self, _event=None):
        self.variable.set(not self.variable.get())
        self.refresh()

    def refresh(self):
        theme = self.theme
        if self.variable.get():
            self.box.configure(
                text="\u2713", bg=theme["accent"], fg=theme["panel_bg"],
                highlightbackground=theme["accent"],
            )
        else:
            self.box.configure(
                text="", bg=theme["entry_bg"], highlightbackground=theme["entry_border"],
            )


class FlatEntry(tk.Frame):
    """Campo de texto plano; el borde toma el color de acento al enfocarse."""

    def __init__(self, master, theme, variable, font=None, width=30):
        super().__init__(
            master, bg=theme["entry_bg"], highlightthickness=1,
            highlightbackground=theme["entry_border"], highlightcolor=theme["accent"],
        )
        self.theme = theme
        self.entry = tk.Entry(
            self, textvariable=variable, relief="flat", bd=0, width=width,
            bg=theme["entry_bg"], fg=theme["text"], insertbackground=theme["text"],
            selectbackground=theme["accent"], selectforeground=theme["panel_bg"],
            font=font or ("Segoe UI", 10),
        )
        self.entry.pack(fill="x", expand=True, padx=10, pady=8)
        self.entry.bind("<FocusIn>", lambda _e: self.configure(highlightbackground=theme["accent"]))
        self.entry.bind("<FocusOut>", lambda _e: self.configure(highlightbackground=theme["entry_border"]))


class ProjectDialog(tk.Toplevel):
    def __init__(
        self,
        master: tk.Misc,
        theme: dict[str, str],
        project: Project | None = None,
        default_command: str = "",
        default_label: str = "",
    ) -> None:
        super().__init__(master)
        self.theme = theme
        self.title("Proyecto")
        self.resizable(False, False)
        self.result: dict[str, str | None] | None = None

        self.name_var = tk.StringVar(value=project.name if project else "")
        self.path_var = tk.StringVar(value=project.path if project else "")
        initial_command = project.launch_command if project and project.launch_command else ""
        self.default_command = default_command
        self.default_label = default_label

        initial_tool, initial_mode = USE_DEFAULT, MODE_NORMAL
        if project and project.launch_command == "":
            initial_tool = NONE
        elif initial_command:
            initial_tool = CUSTOM
            for tool_name, (normal, full) in AI_TERMINALS.items():
                if initial_command.strip() == full:
                    initial_tool, initial_mode = tool_name, MODE_FULL
                elif initial_command.strip() == normal:
                    initial_tool, initial_mode = tool_name, MODE_NORMAL
        self.tool_var = tk.StringVar(value=initial_tool)
        self.mode_var = tk.StringVar(value=initial_mode)
        self.make_default_var = tk.BooleanVar(value=False)

        theme = self.theme
        self.title("Editar proyecto" if project else "Nuevo proyecto")
        self.configure(bg=theme["panel_bg"])
        icon = getattr(master, "_icon_image", None)
        if icon is not None:
            self.iconphoto(False, icon)

        body = tk.Frame(self, bg=theme["panel_bg"])
        body.pack(fill="both", expand=True, padx=30, pady=(26, 20))
        body.columnconfigure(0, weight=1)

        tk.Label(
            body, text="Editar proyecto" if project else "Nuevo proyecto",
            bg=theme["panel_bg"], fg=theme["text"], font=("Segoe UI Semibold", 16), anchor="w",
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            body, text="Elige la carpeta y con que terminal se abre.",
            bg=theme["panel_bg"], fg=theme["muted"], font=("Segoe UI", 10), anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 20))

        def field_label(row: int, text: str) -> None:
            tk.Label(
                body, text=text, bg=theme["panel_bg"], fg=theme["muted"],
                font=("Segoe UI Semibold", 9), anchor="w",
            ).grid(row=row, column=0, sticky="w", pady=(0, 5))

        field_label(2, "Nombre")
        self.name_entry = FlatEntry(body, theme, self.name_var, width=56)
        self.name_entry.grid(row=3, column=0, sticky="ew", pady=(0, 16))

        field_label(4, "Carpeta")
        path_frame = tk.Frame(body, bg=theme["panel_bg"])
        path_frame.grid(row=5, column=0, sticky="ew", pady=(0, 16))
        path_frame.columnconfigure(0, weight=1)
        FlatEntry(path_frame, theme, self.path_var, font=("Consolas", 10)).grid(
            row=0, column=0, sticky="ew"
        )
        FlatButton(
            path_frame, "Elegir...", self._browse_folder, bg=theme["accent_soft"],
            fg=theme["text"], hover_bg=theme["hero_bg"], font=("Segoe UI", 10), padx=14, pady=8,
        ).grid(row=0, column=1, padx=(8, 0), sticky="ns")

        field_label(6, "Terminal IA")
        ai_frame = tk.Frame(body, bg=theme["panel_bg"])
        ai_frame.grid(row=7, column=0, sticky="ew", pady=(0, 16))
        ai_frame.columnconfigure(0, weight=1)
        self.tool_select = FlatSelect(
            ai_frame, self.theme, [USE_DEFAULT, NONE, *AI_TERMINALS, CUSTOM],
            self.tool_var, self._on_tool_change,
        )
        self.tool_select.grid(row=0, column=0, sticky="ew")
        self.mode_segment = FlatSegment(
            ai_frame, self.theme, [MODE_NORMAL, MODE_FULL], self.mode_var, self._apply_preset
        )
        self.mode_segment.grid(row=0, column=1, padx=(8, 0))
        self._sync_mode_visibility()

        field_label(8, "Comando")
        self.command_text = tk.Text(
            body, width=56, height=4, wrap="word", relief="flat", padx=10, pady=8,
            font=("Consolas", 10),
        )
        self.command_text.grid(row=9, column=0, sticky="ew")
        self.command_text.insert("1.0", initial_command)
        self._style_text_widget()
        self.command_text.bind("<Return>", self._newline_in_command)

        tk.Label(
            body,
            text=f"Predeterminada actual: {default_label or default_command}. "
            "Encadena comandos en varias lineas o con ';', '&&' y '|'.",
            bg=theme["panel_bg"], fg=theme["muted"], font=("Segoe UI", 9),
            justify="left", wraplength=500, anchor="w",
        ).grid(row=10, column=0, sticky="w", pady=(6, 14))

        FlatCheck(
            body, self.theme, "Usar como predeterminada para proyectos sin terminal",
            self.make_default_var,
        ).grid(row=11, column=0, sticky="w")

        footer = tk.Frame(self, bg=theme["panel_alt_bg"])
        footer.pack(fill="x", side="bottom")
        tk.Frame(footer, bg=theme["separator"], height=1).pack(fill="x")
        buttons = tk.Frame(footer, bg=theme["panel_alt_bg"])
        buttons.pack(fill="x", padx=30, pady=14)
        FlatButton(
            buttons, "Guardar", self._save, bg=theme["accent"], fg=theme["panel_bg"],
            hover_bg=theme["accent_active"], font=("Segoe UI Semibold", 10), padx=20, pady=8,
        ).pack(side="right")
        FlatButton(
            buttons, "Cancelar", self.destroy, bg=theme["panel_alt_bg"], fg=theme["text"],
            hover_bg=theme["hero_bg"], font=("Segoe UI", 10), padx=16, pady=8,
        ).pack(side="right", padx=(0, 8))

        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_reqwidth()) // 2
        y = master.winfo_rooty() + max((master.winfo_height() - self.winfo_reqheight()) // 3, 20)
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

        self.transient(master)
        self.grab_set()
        self.name_entry.entry.focus_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Return>", lambda _event: self._save())
        self.bind("<Escape>", lambda _event: self.destroy())

    def _newline_in_command(self, _event) -> str:
        self.command_text.insert("insert", "\n")
        return "break"

    def _sync_mode_visibility(self) -> None:
        if self.tool_var.get() in AI_TERMINALS:
            self.mode_segment.grid()
        else:
            self.mode_segment.grid_remove()

    def _on_tool_change(self) -> None:
        self._sync_mode_visibility()
        self._apply_preset()

    def _apply_preset(self) -> None:
        tool = self.tool_var.get()
        if tool in (USE_DEFAULT, NONE):
            command = ""
        elif tool == CUSTOM:
            return
        else:
            command = ai_command(tool, self.mode_var.get()) or ""
        self.command_text.delete("1.0", "end")
        self.command_text.insert("1.0", command)

    def _style_text_widget(self) -> None:
        self.command_text.configure(
            bg=self.theme["entry_bg"],
            fg=self.theme["text"],
            insertbackground=self.theme["text"],
            selectbackground=self.theme["accent"],
            selectforeground=self.theme["panel_bg"],
            highlightthickness=1,
            highlightbackground=self.theme["entry_border"],
            highlightcolor=self.theme["accent"],
        )

    def _browse_folder(self) -> None:
        selected = filedialog.askdirectory(
            parent=self,
            title="Selecciona la carpeta del proyecto",
            initialdir=self.path_var.get().strip() or str(Path.home()),
        )
        if selected:
            self.path_var.set(selected)

    def _save(self) -> None:
        name = self.name_var.get().strip()
        path = self.path_var.get().strip()
        command = self.command_text.get("1.0", "end").strip() or None
        if command is None and self.tool_var.get() == NONE:
            command = ""

        if not name:
            messagebox.showerror("Dato faltante", "El nombre es obligatorio.", parent=self)
            return

        if not path:
            messagebox.showerror("Dato faltante", "El path es obligatorio.", parent=self)
            return

        tool = self.tool_var.get()
        make_default = self.make_default_var.get() and (tool in AI_TERMINALS or tool == NONE)
        self.result = {
            "name": name,
            "path": path,
            "launch_command": command,
            "default_tool": tool if make_default else None,
            "default_mode": self.mode_var.get() if make_default and tool in AI_TERMINALS else MODE_NORMAL if make_default else None,
        }
        self.destroy()


class FlatButton(tk.Label):
    """Boton plano con hover, hecho con Label para controlar el estilo por completo."""

    def __init__(self, master, text, command, bg, fg, hover_bg, hover_fg=None,
                 font=None, padx=14, pady=7):
        super().__init__(master, text=text, bg=bg, fg=fg, font=font, padx=padx,
                         pady=pady, cursor="hand2")
        self._colors = (bg, fg, hover_bg, hover_fg or fg)
        self._command = command
        self.bind("<Enter>", lambda _e: self.configure(bg=self._colors[2], fg=self._colors[3]))
        self.bind("<Leave>", lambda _e: self.configure(bg=self._colors[0], fg=self._colors[1]))
        self.bind("<Button-1>", lambda _e: "break")
        self.bind("<ButtonRelease-1>", self._fire)

    def _fire(self, event) -> str:
        if 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self._command()
        return "break"


class App(tk.Tk):
    FONT = "Segoe UI"
    FONT_SEMI = "Segoe UI Semibold"
    MONO = "Consolas"

    def __init__(self, repository: ProjectRepository) -> None:
        super().__init__()
        self.repository = repository
        self.projects: list[Project] = []
        self.filtered_projects: list[Project] = []
        self.search_var = tk.StringVar()
        self.theme_name = self._load_theme_preference()
        self.theme = LIGHT_THEME.copy()
        self.hint_text = "Doble click o Enter para lanzar"
        self.status_var = tk.StringVar(value=self.hint_text)
        self.count_var = tk.StringVar()
        self.selected_id: int | None = None
        self.rows: dict[int, dict] = {}

        self.title(APP_NAME)
        self.geometry("1120x700")
        self.minsize(820, 480)

        self._configure_styles()
        self.apply_theme()
        self._set_window_icon()
        self.bind("<Control-k>", lambda _e: self._focus_search())
        self.bind("<Control-K>", lambda _e: self._focus_search())
        self.bind("<Return>", lambda _e: self.launch_selected(silent=True))
        self.bind("<Up>", lambda _e: self._move_selection(-1))
        self.bind("<Down>", lambda _e: self._move_selection(1))
        self.bind("<Escape>", lambda _e: self._escape())
        self.refresh_projects()

    def _load_theme_preference(self) -> str:
        saved_theme = self.repository.get_setting("theme")
        if saved_theme in {"light", "dark"}:
            return saved_theme
        return "light"

    def _configure_styles(self) -> None:
        self.option_add("*Font", "{Segoe UI} 10")
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.style = style

    # ------------------------------------------------------------------ layout
    def _build_layout(self) -> None:
        theme = self.theme
        for child in self.winfo_children():
            if not isinstance(child, tk.Toplevel):
                child.destroy()
        self.rows = {}

        container = tk.Frame(self, bg=theme["window_bg"])
        container.pack(fill="both", expand=True, padx=40, pady=(28, 16))
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        # Cabecera: marca a la izquierda, acciones a la derecha
        top = tk.Frame(container, bg=theme["window_bg"])
        top.grid(row=0, column=0, sticky="ew", pady=(0, 20))
        top.columnconfigure(1, weight=1)

        self.logo_canvas = tk.Canvas(
            top, width=46, height=46, highlightthickness=0, bd=0, bg=theme["window_bg"]
        )
        self.logo_canvas.grid(row=0, column=0, padx=(0, 14))
        self._draw_logo()
        tk.Label(
            top, text=APP_NAME, bg=theme["window_bg"], fg=theme["text"],
            font=(self.FONT_SEMI, 20),
        ).grid(row=0, column=1, sticky="w")

        FlatButton(
            top, "\u263E" if self.theme_name == "light" else "\u2600", self.toggle_theme,
            bg=theme["panel_alt_bg"], fg=theme["text"], hover_bg=theme["hero_bg"],
            font=("Segoe UI Symbol", 12), padx=12, pady=7,
        ).grid(row=0, column=2, padx=(0, 10))
        FlatButton(
            top, "Nuevo proyecto", self.add_project,
            bg=theme["accent"], fg=theme["panel_bg"], hover_bg=theme["accent_active"],
            font=(self.FONT_SEMI, 10), padx=20, pady=9,
        ).grid(row=0, column=3)

        # Buscador a todo el ancho
        search_wrap = tk.Frame(
            container, bg=theme["entry_bg"], highlightthickness=1,
            highlightbackground=theme["entry_border"], highlightcolor=theme["accent"],
        )
        search_wrap.grid(row=1, column=0, sticky="ew", pady=(0, 18))
        tk.Label(
            search_wrap, text="\u2315", bg=theme["entry_bg"], fg=theme["muted"],
            font=("Segoe UI Symbol", 14),
        ).pack(side="left", padx=(14, 0))
        field = tk.Frame(search_wrap, bg=theme["entry_bg"])
        field.pack(side="left", fill="both", expand=True)
        self.search_entry = tk.Entry(
            field, textvariable=self.search_var, relief="flat", bd=0,
            bg=theme["entry_bg"], fg=theme["text"], insertbackground=theme["text"],
            font=(self.FONT, 11),
        )
        self.search_entry.pack(side="left", fill="both", expand=True, padx=(10, 4), pady=11)
        self.placeholder = tk.Label(
            field, text="Buscar por nombre, ruta o comando", bg=theme["entry_bg"],
            fg=theme["muted"], font=(self.FONT, 11), cursor="xterm",
        )
        self.placeholder.bind("<Button-1>", lambda _e: self.search_entry.focus_set())
        self.search_hint = tk.Label(
            search_wrap, text="Ctrl K", bg=theme["panel_alt_bg"], fg=theme["muted"],
            font=(self.MONO, 8), padx=7, pady=2,
        )
        self.search_hint.pack(side="right", padx=12)
        self.search_entry.bind("<KeyRelease>", lambda _e: self.apply_filter())
        self.search_entry.bind("<FocusIn>", lambda _e: self._sync_placeholder())
        self.search_entry.bind("<FocusOut>", lambda _e: self._sync_placeholder())
        self._sync_placeholder()

        # Lista de proyectos
        list_card = tk.Frame(
            container, bg=theme["panel_bg"], highlightthickness=1,
            highlightbackground=theme["separator"],
        )
        list_card.grid(row=2, column=0, sticky="nsew")
        list_card.columnconfigure(0, weight=1)
        list_card.rowconfigure(0, weight=1)

        self.list_canvas = tk.Canvas(
            list_card, bg=theme["panel_bg"], highlightthickness=0, bd=0
        )
        self.list_canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar = ttk.Scrollbar(
            list_card, orient="vertical", command=self.list_canvas.yview
        )
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.list_canvas.configure(yscrollcommand=self._on_scroll_set)
        self.list_frame = tk.Frame(self.list_canvas, bg=theme["panel_bg"])
        self._list_window = self.list_canvas.create_window(
            (0, 0), window=self.list_frame, anchor="nw"
        )
        self.list_frame.columnconfigure(0, weight=1)
        self.list_frame.bind(
            "<Configure>",
            lambda _e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")),
        )
        self.list_canvas.bind(
            "<Configure>",
            lambda e: self.list_canvas.itemconfigure(self._list_window, width=e.width),
        )
        self.list_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Barra inferior
        bottom = tk.Frame(container, bg=theme["window_bg"])
        bottom.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        bottom.columnconfigure(1, weight=1)
        tk.Label(
            bottom, textvariable=self.count_var, bg=theme["window_bg"], fg=theme["muted"],
            font=(self.FONT, 9),
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            bottom, textvariable=self.status_var, bg=theme["window_bg"], fg=theme["muted"],
            font=(self.FONT, 9), anchor="e",
        ).grid(row=0, column=1, sticky="e")

    def _on_scroll_set(self, first: str, last: str) -> None:
        self.scrollbar.set(first, last)
        if float(first) <= 0.0 and float(last) >= 1.0:
            self.scrollbar.grid_remove()
        else:
            self.scrollbar.grid()

    def _on_mousewheel(self, event) -> None:
        if not hasattr(self, "list_canvas") or not self.list_canvas.winfo_exists():
            return
        if self.scrollbar.winfo_ismapped():
            self.list_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _sync_placeholder(self) -> None:
        if self.search_var.get():
            self.placeholder.place_forget()
        else:
            self.placeholder.place(x=8, rely=0.5, anchor="w")

    def _focus_search(self) -> str:
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")
        return "break"

    def _escape(self) -> None:
        if self.search_var.get():
            self.clear_search()
        self.focus_set()

    # ------------------------------------------------------------------- theme
    def apply_theme(self) -> None:
        self.theme = LIGHT_THEME.copy() if self.theme_name == "light" else DARK_THEME.copy()
        theme = self.theme
        self.configure(bg=theme["window_bg"])

        # Estilos ttk: los usa el dialogo de proyecto y la barra de scroll
        self.style.configure("Card.TFrame", background=theme["card_bg"], relief="flat")
        self.style.configure("Hint.TLabel", background=theme["card_bg"], foreground=theme["muted"])
        self.style.configure("TLabel", background=theme["card_bg"], foreground=theme["text"])
        self.style.configure(
            "Accent.TButton", background=theme["accent"], foreground=theme["panel_bg"],
            borderwidth=0, padding=(14, 8),
        )
        self.style.map(
            "Accent.TButton",
            background=[("active", theme["accent_active"]), ("pressed", theme["accent_pressed"])],
            foreground=[("disabled", theme["muted"])],
        )
        self.style.configure(
            "Secondary.TButton", background=theme["panel_alt_bg"], foreground=theme["text"],
            bordercolor=theme["separator"], lightcolor=theme["panel_alt_bg"],
            darkcolor=theme["panel_alt_bg"], padding=(12, 8),
        )
        self.style.map(
            "Secondary.TButton",
            background=[("active", theme["hero_bg"]), ("pressed", theme["panel_bg"])],
        )
        self.style.configure(
            "Search.TEntry", fieldbackground=theme["entry_bg"], foreground=theme["text"],
            bordercolor=theme["entry_border"], lightcolor=theme["entry_border"],
            darkcolor=theme["entry_border"], insertcolor=theme["text"], padding=8,
        )
        self.style.configure(
            "Vertical.TScrollbar", background=theme["separator"], troughcolor=theme["panel_bg"],
            bordercolor=theme["panel_bg"], arrowcolor=theme["muted"], lightcolor=theme["separator"],
            darkcolor=theme["separator"],
        )
        self._refresh_dialog_theme_defaults()
        self._build_layout()

    def _set_window_icon(self) -> None:
        try:
            icon = tk.PhotoImage(file=str(ICON_PATH))
        except tk.TclError:
            return
        self._icon_image = icon
        self.iconphoto(True, self._icon_image)

    def _refresh_dialog_theme_defaults(self) -> None:
        self.option_add("*TCombobox*Listbox*Background", self.theme["entry_bg"])
        self.option_add("*TCombobox*Listbox*Foreground", self.theme["text"])

    def _draw_logo(self) -> None:
        theme = self.theme
        canvas = self.logo_canvas
        size = int(canvas.cget("width"))
        k = size / 256
        canvas.delete("all")
        rounded_rect(canvas, 1, 1, size - 1, size - 1, 58 * k, fill=theme["logo_top"], outline="")
        c = LOGO_CENTER
        canvas.create_line(
            *[v * k for v in orbit_line(c, c, LOGO_RX, LOGO_RY, LOGO_PHI)],
            fill=theme["orbit"], width=max(2, round(9 * k)), smooth=True,
        )
        canvas.create_line(
            *[v * k for pt in LOGO_CHEVRON for v in pt],
            fill=theme["logo_mark"], width=round(20 * k), capstyle=tk.ROUND, joinstyle=tk.ROUND,
        )
        sx, sy = orbit_point(c, c, LOGO_RX, LOGO_RY, LOGO_PHI, math.radians(-62))
        for radius, color in ((25, theme["logo_top"]), (19, theme["beacon"])):
            r = radius * k
            canvas.create_oval(sx * k - r, sy * k - r, sx * k + r, sy * k + r, fill=color, outline="")

    def toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.repository.set_setting("theme", self.theme_name)
        self.apply_theme()
        self.apply_filter()

    # -------------------------------------------------------------------- rows
    @staticmethod
    def _initials(name: str) -> str:
        words = [w for w in name.replace("_", " ").replace("-", " ").split() if w]
        if len(words) >= 2:
            return (words[0][0] + words[1][0]).upper()
        return (name.strip()[:2] or "?").upper()

    @staticmethod
    def _short_path(path: str, limit: int = 52) -> str:
        if len(path) <= limit:
            return path
        return path[:10] + "\u2026" + path[-(limit - 11):]

    def _command_label(self, project: Project) -> tuple[str, bool]:
        """Texto de la etiqueta de comando y si es heredado de la predeterminada."""
        inherited = project.launch_command is None
        command = self._effective_command(project).strip()
        if not command:
            return ("solo terminal", inherited)
        for tool_name, (normal, full) in AI_TERMINALS.items():
            if command == full:
                return (f"{tool_name} \u00b7 {MODE_FULL.lower()}", inherited)
            if command == normal:
                return (f"{tool_name} \u00b7 {MODE_NORMAL.lower()}", inherited)
        first = command.splitlines()[0]
        return (first if len(first) <= 38 else first[:37] + "\u2026", inherited)

    def _draw_orbit_mark(self, canvas: tk.Canvas, seed: int, selected: bool, bg: str) -> None:
        """Marca unica por proyecto: orbita inclinada con el satelite en un punto propio."""
        theme = self.theme
        canvas.configure(bg=bg)
        canvas.delete("all")
        c = 23
        phi = math.radians(-28)
        ring = theme["accent"] if selected else theme["muted"]
        canvas.create_line(
            *orbit_line(c, c, 19, 8, phi), fill=ring, width=2 if selected else 1, smooth=True
        )
        canvas.create_oval(c - 4, c - 4, c + 4, c + 4, fill=ring, outline="")
        angle = math.radians(35 + (seed * 67) % 290)
        sx, sy = orbit_point(c, c, 19, 8, phi, angle)
        canvas.create_oval(sx - 6, sy - 6, sx + 6, sy + 6, fill=bg, outline="")
        canvas.create_oval(
            sx - 4, sy - 4, sx + 4, sy + 4,
            fill=theme["beacon"] if selected else theme["accent"], outline="",
        )

    def _build_row(self, index: int, project: Project) -> None:
        theme = self.theme
        pid = project.project_id
        bg = theme["panel_bg"]
        row = tk.Frame(self.list_frame, bg=bg, cursor="hand2")
        row.grid(row=index * 2, column=0, sticky="ew")
        row.columnconfigure(2, weight=1)
        tk.Frame(self.list_frame, bg=theme["separator"], height=1).grid(
            row=index * 2 + 1, column=0, sticky="ew"
        )

        bar = tk.Frame(row, bg=bg, width=4)
        bar.grid(row=0, column=0, sticky="ns")

        mark = tk.Canvas(row, width=46, height=46, highlightthickness=0, bd=0, bg=bg)
        mark.grid(row=0, column=1, sticky="w", padx=(20, 0), pady=16)

        text = tk.Frame(row, bg=bg)
        text.grid(row=0, column=2, sticky="w", padx=(16, 12))
        name = tk.Label(
            text, text=project.name, bg=bg, fg=theme["text"],
            font=(self.FONT_SEMI, 12), anchor="w",
        )
        name.pack(anchor="w")
        path = tk.Label(
            text, text=self._short_path(project.path), bg=bg, fg=theme["muted"],
            font=(self.MONO, 9), anchor="w",
        )
        path.pack(anchor="w", pady=(2, 0))

        chip_text, inherited = self._command_label(project)
        chip = tk.Label(
            row, text=chip_text, bg=theme["panel_alt_bg"],
            fg=theme["muted"] if inherited else theme["text"],
            font=(self.MONO, 9), padx=10, pady=4,
        )
        chip.grid(row=0, column=3, padx=(0, 14))

        actions = tk.Frame(row, bg=bg)
        actions.grid(row=0, column=4, padx=(0, 20))
        FlatButton(
            actions, "Lanzar", lambda p=pid: self._act(p, self.launch_selected),
            bg=theme["accent"], fg=theme["panel_bg"], hover_bg=theme["accent_active"],
            font=(self.FONT_SEMI, 10), padx=18, pady=7,
        ).pack(side="left")
        FlatButton(
            actions, "Editar", lambda p=pid: self._act(p, self.edit_selected),
            bg=theme["accent_soft"], fg=theme["text"], hover_bg=theme["hero_bg"],
            font=(self.FONT, 9), padx=12, pady=7,
        ).pack(side="left", padx=(8, 0))
        FlatButton(
            actions, "Eliminar", lambda p=pid: self._act(p, self.delete_selected),
            bg=theme["accent_soft"], fg=theme["danger"], hover_bg=theme["hero_bg"],
            font=(self.FONT, 9), padx=12, pady=7,
        ).pack(side="left", padx=(8, 0))

        info = {
            "row": row, "bar": bar, "avatar": mark, "text": text, "name": name,
            "path": path, "chip": chip, "actions": actions, "seed": pid, "hover": False,
        }
        self.rows[pid] = info

        clickable = [row, bar, mark, text, name, path, chip]
        for widget in clickable:
            widget.bind("<Button-1>", lambda _e, p=pid: self._select(p))
            widget.bind("<Double-1>", lambda _e, p=pid: self._act(p, self.launch_selected))
        for widget in clickable + [actions]:
            widget.bind("<Enter>", lambda _e, p=pid: self._set_hover(p, True))
            widget.bind("<Leave>", lambda _e, p=pid: self.after_idle(self._check_hover, p))
        self._paint_row(pid)

    def _act(self, project_id: int, command) -> None:
        self._select(project_id)
        command()

    def _check_hover(self, pid: int) -> None:
        info = self.rows.get(pid)
        if not info:
            return
        try:
            widget = self.winfo_containing(*self.winfo_pointerxy())
        except (KeyError, tk.TclError):
            widget = None
        while widget is not None and widget is not info["row"]:
            widget = widget.master
        self._set_hover(pid, widget is info["row"])

    def _set_hover(self, pid: int, value: bool) -> None:
        info = self.rows.get(pid)
        if info and info["hover"] != value:
            info["hover"] = value
            self._paint_row(pid)

    def _paint_row(self, pid: int) -> None:
        info = self.rows.get(pid)
        if not info:
            return
        theme = self.theme
        selected = pid == self.selected_id
        if selected:
            bg = theme["tree_selected_bg"]
        elif info["hover"]:
            bg = theme["tree_row_alt"]
        else:
            bg = theme["panel_bg"]
        for key in ("row", "text", "name", "path", "actions"):
            info[key].configure(bg=bg)
        info["name"].configure(fg=theme["tree_selected_fg"] if selected else theme["text"])
        info["bar"].configure(bg=theme["beacon"] if selected else bg)
        info["chip"].configure(bg=theme["panel_bg"] if selected else theme["panel_alt_bg"])
        for child in info["actions"].winfo_children():
            if isinstance(child, FlatButton) and child.cget("text") != "Lanzar":
                base = theme["panel_bg"] if selected else theme["accent_soft"]
                child._colors = (base, child._colors[1], child._colors[2], child._colors[3])
                child.configure(bg=base)
        self._draw_orbit_mark(info["avatar"], info["seed"], selected, bg)
        if selected or info["hover"]:
            info["actions"].grid()
        else:
            info["actions"].grid_remove()

    def _select(self, pid: int | None) -> None:
        previous = self.selected_id
        self.selected_id = pid
        if previous is not None:
            self._paint_row(previous)
        if pid is not None:
            self._paint_row(pid)
            self._reveal(pid)
        self.focus_set() if self.focus_get() is not self.search_entry else None

    def _reveal(self, pid: int) -> None:
        info = self.rows.get(pid)
        if not info:
            return
        self.update_idletasks()
        row = info["row"]
        top, height = row.winfo_y(), row.winfo_height()
        total = max(self.list_frame.winfo_height(), 1)
        view_h = self.list_canvas.winfo_height()
        first = self.list_canvas.canvasy(0)
        if top < first:
            self.list_canvas.yview_moveto(top / total)
        elif top + height > first + view_h:
            self.list_canvas.yview_moveto((top + height - view_h) / total)

    def _move_selection(self, step: int) -> str | None:
        if not self.filtered_projects:
            return None
        ids = [p.project_id for p in self.filtered_projects]
        if self.selected_id in ids:
            index = min(max(ids.index(self.selected_id) + step, 0), len(ids) - 1)
        else:
            index = 0
        self._select(ids[index])
        return "break"

    def _render_empty(self, query: str) -> None:
        theme = self.theme
        box = tk.Frame(self.list_frame, bg=theme["panel_bg"])
        box.grid(row=0, column=0, sticky="ew", pady=64)
        art = tk.Canvas(box, width=200, height=110, highlightthickness=0, bd=0, bg=theme["panel_bg"])
        art.pack()
        cx, cy, phi = 100, 55, math.radians(-20)
        art.create_line(
            *orbit_line(cx, cy, 86, 30, phi), fill=theme["hero_border"], width=3, smooth=True,
        )
        art.create_line(
            cx - 12, cy - 14, cx + 4, cy, cx - 12, cy + 14, fill=theme["accent"], width=5,
            capstyle=tk.ROUND, joinstyle=tk.ROUND,
        )
        sx, sy = orbit_point(cx, cy, 86, 30, phi, math.radians(-55 if not query else 200))
        art.create_oval(sx - 9, sy - 9, sx + 9, sy + 9, fill=theme["panel_bg"], outline="")
        art.create_oval(sx - 6, sy - 6, sx + 6, sy + 6, fill=theme["beacon"], outline="")
        if query:
            title, body = "Sin resultados", f"Ningun proyecto coincide con \u201c{query}\u201d."
        else:
            title, body = "Aun no hay proyectos", "Agrega una carpeta y elige con que terminal IA se abre."
        tk.Label(box, text=title, bg=theme["panel_bg"], fg=theme["text"],
                 font=(self.FONT_SEMI, 15)).pack(pady=(12, 0))
        tk.Label(box, text=body, bg=theme["panel_bg"], fg=theme["muted"],
                 font=(self.FONT, 10)).pack(pady=(4, 18))
        if query:
            FlatButton(box, "Limpiar busqueda", self.clear_search, bg=theme["accent_soft"],
                       fg=theme["text"], hover_bg=theme["hero_bg"], padx=18, pady=8).pack()
        else:
            FlatButton(box, "Nuevo proyecto", self.add_project, bg=theme["accent"],
                       fg=theme["panel_bg"], hover_bg=theme["accent_active"],
                       font=(self.FONT_SEMI, 10), padx=20, pady=9).pack()

    # ------------------------------------------------------------------- state
    def refresh_projects(self) -> None:
        self.projects = self.repository.list_projects()
        self.apply_filter()

    def apply_filter(self) -> None:
        query = self.search_var.get().strip().lower()
        self._sync_placeholder()

        if query:
            self.filtered_projects = [
                project
                for project in self.projects
                if query in project.name.lower()
                or query in project.path.lower()
                or query in self._effective_command(project).lower()
            ]
        else:
            self.filtered_projects = list(self.projects)

        for child in self.list_frame.winfo_children():
            child.destroy()
        self.rows = {}

        visible_ids = {p.project_id for p in self.filtered_projects}
        if self.selected_id not in visible_ids:
            self.selected_id = self.filtered_projects[0].project_id if self.filtered_projects else None

        if not self.filtered_projects:
            self._render_empty(self.search_var.get().strip())
        for index, project in enumerate(self.filtered_projects):
            self._build_row(index, project)
        self.list_canvas.yview_moveto(0)

        total = len(self.projects)
        visible = len(self.filtered_projects)
        noun = "proyecto" if total == 1 else "proyectos"
        self.count_var.set(f"{visible} de {total} {noun}" if query else f"{total} {noun}")

    def clear_search(self) -> None:
        self.search_var.set("")
        self.apply_filter()

    def _selected_project(self) -> Project | None:
        for project in self.projects:
            if project.project_id == self.selected_id:
                return project
        return None

    def default_tool_mode(self) -> tuple[str, str]:
        tool = self.repository.get_setting("default_ai")
        mode = self.repository.get_setting("default_mode")
        if tool not in AI_TERMINALS and tool != NONE:
            tool = DEFAULT_AI
        return tool, mode if mode in (MODE_NORMAL, MODE_FULL) else MODE_NORMAL

    def default_command(self) -> str:
        tool, mode = self.default_tool_mode()
        return ai_command(tool, mode) or ""

    def _effective_command(self, project: Project) -> str:
        if project.launch_command is None:
            return self.default_command()
        return project.launch_command

    def default_label(self) -> str:
        tool, mode = self.default_tool_mode()
        return tool if tool == NONE else f"{tool} ({mode.lower()})"

    def _open_dialog(self, project: Project | None = None) -> dict | None:
        dialog = ProjectDialog(
            self, self.theme, project, self.default_command(), self.default_label()
        )
        self.wait_window(dialog)
        result = dialog.result
        if result and result.get("default_tool"):
            self.repository.set_setting("default_ai", result["default_tool"])
            self.repository.set_setting("default_mode", result["default_mode"])
        return result

    def add_project(self) -> None:
        result = self._open_dialog()
        if not result:
            return

        self.repository.add_project(
            result["name"],
            result["path"],
            result["launch_command"],
        )
        self.refresh_projects()

    def edit_selected(self) -> None:
        project = self._selected_project()
        if not project:
            messagebox.showinfo("Seleccion requerida", "Selecciona un proyecto.")
            return

        result = self._open_dialog(project)
        if not result:
            return

        self.repository.update_project(
            project.project_id,
            result["name"],
            result["path"],
            result["launch_command"],
        )
        self.refresh_projects()

    def delete_selected(self) -> None:
        project = self._selected_project()
        if not project:
            messagebox.showinfo("Seleccion requerida", "Selecciona un proyecto.")
            return

        confirmed = messagebox.askyesno(
            "Eliminar proyecto",
            f"Se eliminara '{project.name}'.",
        )
        if not confirmed:
            return

        self.selected_id = None
        self.repository.delete_project(project.project_id)
        self.refresh_projects()

    def launch_selected(self, silent: bool = False) -> None:
        project = self._selected_project()
        if not project:
            if not silent:
                messagebox.showinfo("Seleccion requerida", "Selecciona un proyecto.")
            return

        project_path = Path(project.path).expanduser()
        if not project_path.exists():
            messagebox.showerror("Path invalido", f"No existe:\n{project_path}")
            return

        launch_command = self._effective_command(project).strip()

        try:
            subprocess.Popen(
                ["powershell", "-NoExit", "-Command", f"& {{\n{launch_command}\n}}"]
                if launch_command
                else ["powershell", "-NoExit"],
                cwd=str(project_path),
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
        except FileNotFoundError:
            messagebox.showerror(
                "PowerShell no disponible",
                "No fue posible abrir PowerShell para lanzar el comando.",
            )
            return
        except OSError as exc:
            messagebox.showerror("Error al lanzar", str(exc))
            return

        self.status_var.set(f"Lanzado: {project.name}")
        self.after(4000, lambda: self.status_var.set(self.hint_text))


def main() -> None:
    repository = ProjectRepository(DB_PATH)
    app = App(repository)
    app.mainloop()


if __name__ == "__main__":
    main()
