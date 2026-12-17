import sqlite3
import subprocess
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
import os
from pathlib import Path
import sys
from tkinter import filedialog, messagebox, ttk


APP_NAME = "Orbi Pilot"
APP_VERSION = "1.0.0"
DEFAULT_COMMAND = "codex -a never -s danger-full-access"
LIGHT_THEME = {
    "window_bg": "#f3efe7",
    "card_bg": "#fbf8f2",
    "panel_bg": "#fffdf8",
    "panel_alt_bg": "#f1f6f2",
    "hero_bg": "#e3ece4",
    "hero_border": "#c8d6cb",
    "text": "#1f2a1f",
    "muted": "#5e6b60",
    "accent": "#1e6f5c",
    "accent_active": "#185a4b",
    "accent_pressed": "#14463b",
    "accent_soft": "#d8ebe4",
    "entry_bg": "#fffdf8",
    "entry_border": "#d6ddd7",
    "tree_heading_bg": "#dbe7dd",
    "tree_selected_bg": "#c7ddd1",
    "tree_selected_fg": "#142018",
    "tree_row_alt": "#f5f9f6",
    "logo_top": "#1e6f5c",
    "logo_bottom": "#174d41",
    "logo_mark": "#f3efe7",
    "separator": "#d9e2db",
}
DARK_THEME = {
    "window_bg": "#111714",
    "card_bg": "#18201c",
    "panel_bg": "#1f2823",
    "panel_alt_bg": "#16211c",
    "hero_bg": "#223129",
    "hero_border": "#31473b",
    "text": "#eef5ef",
    "muted": "#9fb0a3",
    "accent": "#5cc7a6",
    "accent_active": "#48b492",
    "accent_pressed": "#39917a",
    "accent_soft": "#19352d",
    "entry_bg": "#24302a",
    "entry_border": "#314239",
    "tree_heading_bg": "#223129",
    "tree_selected_bg": "#2f5647",
    "tree_selected_fg": "#f2faf5",
    "tree_row_alt": "#1b2520",
    "logo_top": "#5cc7a6",
    "logo_bottom": "#2f8b72",
    "logo_mark": "#0f1613",
    "separator": "#2d3c34",
}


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


class ProjectDialog(tk.Toplevel):
    def __init__(
        self,
        master: tk.Misc,
        theme: dict[str, str],
        project: Project | None = None,
    ) -> None:
        super().__init__(master)
        self.theme = theme
        self.title("Proyecto")
        self.resizable(False, False)
        self.result: dict[str, str | None] | None = None

        self.name_var = tk.StringVar(value=project.name if project else "")
        self.path_var = tk.StringVar(value=project.path if project else "")
        initial_command = project.launch_command if project and project.launch_command else ""

        self.configure(bg=self.theme["window_bg"])
        self.columnconfigure(0, weight=1)

        card = ttk.Frame(self, style="Card.TFrame", padding=16)
        card.grid(row=0, column=0, padx=14, pady=14, sticky="nsew")
        card.columnconfigure(1, weight=1)

        ttk.Label(card, text="Nombre").grid(row=0, column=0, padx=0, pady=(0, 6), sticky="w")
        ttk.Entry(card, textvariable=self.name_var, width=50, style="Search.TEntry").grid(
            row=0, column=1, padx=(0, 0), pady=(0, 6), sticky="ew"
        )

        ttk.Label(card, text="Path").grid(row=1, column=0, padx=0, pady=6, sticky="w")
        path_frame = ttk.Frame(card, style="Card.TFrame")
        path_frame.grid(row=1, column=1, padx=0, pady=6, sticky="ew")
        path_frame.columnconfigure(0, weight=1)
        ttk.Entry(path_frame, textvariable=self.path_var, width=50, style="Search.TEntry").grid(
            row=0, column=0, sticky="ew"
        )
        ttk.Button(
            path_frame,
            text="Carpeta...",
            command=self._browse_folder,
            style="Secondary.TButton",
        ).grid(row=0, column=1, padx=(8, 0))

        ttk.Label(card, text="Lanzar").grid(row=2, column=0, padx=0, pady=6, sticky="nw")
        self.command_text = tk.Text(
            card,
            width=50,
            height=6,
            wrap="word",
            relief="flat",
            padx=10,
            pady=10,
        )
        self.command_text.grid(row=2, column=1, padx=0, pady=6, sticky="ew")
        self.command_text.insert("1.0", initial_command)
        self._style_text_widget()

        ttk.Label(
            card,
            text=f"Default: {DEFAULT_COMMAND}\nPuedes encadenar comandos en varias lineas o usando ';', '&&' o '|'.",
            style="Hint.TLabel",
            justify="left",
        ).grid(row=3, column=0, columnspan=2, padx=0, pady=(2, 14), sticky="w")

        buttons = ttk.Frame(card, style="Card.TFrame")
        buttons.grid(row=4, column=0, columnspan=2, padx=0, pady=(0, 0), sticky="e")

        ttk.Button(buttons, text="Cancelar", command=self.destroy, style="Secondary.TButton").pack(
            side="right", padx=(8, 0)
        )
        ttk.Button(buttons, text="Guardar", command=self._save, style="Accent.TButton").pack(
            side="right"
        )

        self.transient(master)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Return>", lambda _event: self._save())
        self.bind("<Escape>", lambda _event: self.destroy())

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

        if not name:
            messagebox.showerror("Dato faltante", "El nombre es obligatorio.", parent=self)
            return

        if not path:
            messagebox.showerror("Dato faltante", "El path es obligatorio.", parent=self)
            return

        self.result = {
            "name": name,
            "path": path,
            "launch_command": command,
        }
        self.destroy()


class App(tk.Tk):
    def __init__(self, repository: ProjectRepository) -> None:
        super().__init__()
        self.repository = repository
        self.projects: list[Project] = []
        self.filtered_projects: list[Project] = []
        self.search_var = tk.StringVar()
        self.theme_name = self._load_theme_preference()
        self.theme = LIGHT_THEME.copy()
        self.status_var = tk.StringVar(value=f"Default de lanzamiento: {DEFAULT_COMMAND}")
        self.summary_var = tk.StringVar()
        self.theme_button_var = tk.StringVar()

        self.title(APP_NAME)
        self.geometry("1120x680")
        self.minsize(920, 520)

        self._configure_styles()
        self._build_layout()
        self.apply_theme()
        self._set_window_icon()
        self.refresh_projects()

    def _load_theme_preference(self) -> str:
        saved_theme = self.repository.get_setting("theme")
        if saved_theme in {"light", "dark"}:
            return saved_theme
        return "light"

    def _configure_styles(self) -> None:
        self.option_add("*Font", "{Segoe UI} 10")
        heading_font = tkfont.Font(family="Segoe UI Semibold", size=11)
        title_font = tkfont.Font(family="Georgia", size=22, weight="bold")
        subtitle_font = tkfont.Font(family="Segoe UI", size=10)
        hero_font = tkfont.Font(family="Segoe UI Semibold", size=12)

        self.title_font = title_font
        self.subtitle_font = subtitle_font
        self.hero_font = hero_font

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.style = style
        self.heading_font = heading_font

    def _build_layout(self) -> None:
        container = ttk.Frame(self, style="Root.TFrame", padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(2, weight=1)

        header = ttk.Frame(container, style="Root.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.columnconfigure(1, weight=1)

        self.logo_canvas = tk.Canvas(
            header,
            width=64,
            height=64,
            highlightthickness=0,
            bd=0,
        )
        self.logo_canvas.grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 14))

        ttk.Label(header, text=APP_NAME, style="HeaderTitle.TLabel").grid(
            row=0, column=1, sticky="w"
        )
        ttk.Label(
            header,
            text=f"SQLite + lanzadores por proyecto con comando default configurable y filtros rapidos. v{APP_VERSION}",
            style="HeaderSubtitle.TLabel",
        ).grid(row=1, column=1, sticky="w", pady=(4, 0))
        ttk.Button(
            header,
            textvariable=self.theme_button_var,
            command=self.toggle_theme,
            style="Secondary.TButton",
        ).grid(row=0, column=2, rowspan=2, sticky="e")

        top_card = ttk.Frame(container, style="Card.TFrame", padding=16)
        top_card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        top_card.columnconfigure(1, weight=1)

        ttk.Label(top_card, text="Buscar", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        search_entry = ttk.Entry(top_card, textvariable=self.search_var, style="Search.TEntry")
        search_entry.grid(row=0, column=1, sticky="ew", padx=(14, 12))
        search_entry.bind("<KeyRelease>", lambda _event: self.apply_filter())
        ttk.Button(top_card, text="Limpiar", command=self.clear_search, style="Secondary.TButton").grid(
            row=0, column=2, sticky="e"
        )

        ttk.Label(top_card, textvariable=self.summary_var, style="Hint.TLabel").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(10, 0)
        )

        content_card = ttk.Frame(container, style="Card.TFrame", padding=16)
        content_card.grid(row=2, column=0, sticky="nsew")
        content_card.columnconfigure(0, weight=1)
        content_card.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(content_card, style="Toolbar.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        toolbar.columnconfigure(4, weight=1)

        ttk.Label(toolbar, text="Proyectos", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Button(toolbar, text="Agregar", command=self.add_project, style="Secondary.TButton").grid(
            row=0, column=1, padx=(12, 0)
        )
        ttk.Button(toolbar, text="Editar", command=self.edit_selected, style="Secondary.TButton").grid(
            row=0, column=2, padx=(8, 0)
        )
        ttk.Button(toolbar, text="Eliminar", command=self.delete_selected, style="Secondary.TButton").grid(
            row=0, column=3, padx=(8, 0)
        )
        ttk.Button(toolbar, text="Lanzar", command=self.launch_selected, style="Accent.TButton").grid(
            row=0, column=5, sticky="e"
        )

        table_frame = ttk.Frame(content_card, style="Card.TFrame")
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            table_frame,
            columns=("name", "path", "command"),
            show="headings",
            selectmode="browse",
        )
        self.tree.heading("name", text="Proyecto")
        self.tree.heading("path", text="Path")
        self.tree.heading("command", text="Lanzar")
        self.tree.column("name", width=210, anchor="w")
        self.tree.column("path", width=470, anchor="w")
        self.tree.column("command", width=320, anchor="w")
        self.tree.bind("<Double-1>", lambda _event: self.launch_selected())
        self.tree.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)

        ttk.Label(container, textvariable=self.status_var, style="Status.TLabel").grid(
            row=3, column=0, sticky="ew", pady=(12, 0)
        )

    def apply_theme(self) -> None:
        self.theme = LIGHT_THEME.copy() if self.theme_name == "light" else DARK_THEME.copy()
        theme = self.theme

        self.configure(bg=theme["window_bg"])
        self.style.configure("Root.TFrame", background=theme["window_bg"])
        self.style.configure("Card.TFrame", background=theme["card_bg"], relief="flat")
        self.style.configure("Toolbar.TFrame", background=theme["card_bg"])
        self.style.configure(
            "HeaderTitle.TLabel",
            background=theme["window_bg"],
            foreground=theme["text"],
            font=self.title_font,
        )
        self.style.configure(
            "HeaderSubtitle.TLabel",
            background=theme["window_bg"],
            foreground=theme["muted"],
            font=self.subtitle_font,
        )
        self.style.configure(
            "Section.TLabel",
            background=theme["card_bg"],
            foreground=theme["text"],
            font=self.heading_font,
        )
        self.style.configure("Hint.TLabel", background=theme["card_bg"], foreground=theme["muted"])
        self.style.configure("Status.TLabel", background=theme["window_bg"], foreground=theme["muted"])
        self.style.configure(
            "Accent.TButton",
            background=theme["accent"],
            foreground=theme["panel_bg"],
            borderwidth=0,
            padding=(14, 8),
        )
        self.style.map(
            "Accent.TButton",
            background=[
                ("active", theme["accent_active"]),
                ("pressed", theme["accent_pressed"]),
            ],
            foreground=[("disabled", theme["muted"])],
        )
        self.style.configure(
            "Secondary.TButton",
            background=theme["panel_alt_bg"],
            foreground=theme["text"],
            bordercolor=theme["separator"],
            lightcolor=theme["panel_alt_bg"],
            darkcolor=theme["panel_alt_bg"],
            padding=(12, 8),
        )
        self.style.map(
            "Secondary.TButton",
            background=[("active", theme["hero_bg"]), ("pressed", theme["panel_bg"])],
        )
        self.style.configure(
            "Search.TEntry",
            fieldbackground=theme["entry_bg"],
            foreground=theme["text"],
            bordercolor=theme["entry_border"],
            lightcolor=theme["entry_border"],
            darkcolor=theme["entry_border"],
            insertcolor=theme["text"],
            padding=8,
        )
        self.style.configure(
            "Treeview",
            background=theme["panel_bg"],
            fieldbackground=theme["panel_bg"],
            foreground=theme["text"],
            bordercolor=theme["separator"],
            rowheight=34,
        )
        self.style.configure(
            "Treeview.Heading",
            background=theme["tree_heading_bg"],
            foreground=theme["text"],
            borderwidth=0,
            padding=(10, 10),
            font=self.heading_font,
        )
        self.style.map(
            "Treeview",
            background=[("selected", theme["tree_selected_bg"])],
            foreground=[("selected", theme["tree_selected_fg"])],
        )

        self.theme_button_var.set(
            "Modo oscuro" if self.theme_name == "light" else "Modo claro"
        )
        self._draw_logo()
        self._apply_tree_tags()
        self._refresh_dialog_theme_defaults()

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
        canvas.configure(bg=theme["window_bg"])
        canvas.delete("all")
        canvas.create_oval(4, 4, 60, 60, fill=theme["logo_bottom"], outline="")
        canvas.create_oval(8, 8, 56, 56, fill=theme["logo_top"], outline="")
        canvas.create_round_rect = None
        canvas.create_polygon(
            22, 20,
            18, 24,
            26, 32,
            18, 40,
            22, 44,
            34, 32,
            fill=theme["logo_mark"],
            outline="",
        )
        canvas.create_line(
            37,
            42,
            46,
            42,
            fill=theme["logo_mark"],
            width=4,
            capstyle=tk.ROUND,
        )
        canvas.create_line(
            31,
            17,
            44,
            17,
            fill=theme["accent_soft"],
            width=2,
            capstyle=tk.ROUND,
        )

    def _apply_tree_tags(self) -> None:
        self.tree.tag_configure("even", background=self.theme["panel_bg"])
        self.tree.tag_configure("odd", background=self.theme["tree_row_alt"])

    def toggle_theme(self) -> None:
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self.repository.set_setting("theme", self.theme_name)
        self.apply_theme()
        self.apply_filter()

    def refresh_projects(self) -> None:
        self.projects = self.repository.list_projects()
        self.apply_filter()

    def apply_filter(self) -> None:
        query = self.search_var.get().strip().lower()

        if query:
            self.filtered_projects = [
                project
                for project in self.projects
                if query in project.name.lower()
                or query in project.path.lower()
                or query in (project.launch_command or DEFAULT_COMMAND).lower()
            ]
        else:
            self.filtered_projects = list(self.projects)

        for item_id in self.tree.get_children():
            self.tree.delete(item_id)

        for index, project in enumerate(self.filtered_projects):
            command = project.launch_command or DEFAULT_COMMAND
            self.tree.insert(
                "",
                "end",
                iid=str(project.project_id),
                values=(project.name, project.path, command),
                tags=("even" if index % 2 == 0 else "odd",),
            )

        total = len(self.projects)
        visible = len(self.filtered_projects)
        if query:
            self.summary_var.set(f"{visible} de {total} proyectos visibles para '{query}'.")
        else:
            self.summary_var.set(f"{total} proyectos cargados.")

    def clear_search(self) -> None:
        self.search_var.set("")
        self.apply_filter()

    def _selected_project(self) -> Project | None:
        selection = self.tree.selection()
        if not selection:
            return None

        project_id = int(selection[0])
        for project in self.projects:
            if project.project_id == project_id:
                return project
        return None

    def add_project(self) -> None:
        dialog = ProjectDialog(self, self.theme)
        self.wait_window(dialog)
        if not dialog.result:
            return

        self.repository.add_project(
            dialog.result["name"],
            dialog.result["path"],
            dialog.result["launch_command"],
        )
        self.refresh_projects()

    def edit_selected(self) -> None:
        project = self._selected_project()
        if not project:
            messagebox.showinfo("Seleccion requerida", "Selecciona un proyecto.")
            return

        dialog = ProjectDialog(self, self.theme, project)
        self.wait_window(dialog)
        if not dialog.result:
            return

        self.repository.update_project(
            project.project_id,
            dialog.result["name"],
            dialog.result["path"],
            dialog.result["launch_command"],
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

        self.repository.delete_project(project.project_id)
        self.refresh_projects()

    def launch_selected(self) -> None:
        project = self._selected_project()
        if not project:
            messagebox.showinfo("Seleccion requerida", "Selecciona un proyecto.")
            return

        project_path = Path(project.path).expanduser()
        if not project_path.exists():
            messagebox.showerror("Path invalido", f"No existe:\n{project_path}")
            return

        launch_command = project.launch_command or DEFAULT_COMMAND

        try:
            subprocess.Popen(
                ["powershell", "-NoExit", "-Command", f"& {{\n{launch_command}\n}}"],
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

        self.status_var.set(f"Lanzado en {project_path}: {launch_command}")


def main() -> None:
    repository = ProjectRepository(DB_PATH)
    app = App(repository)
    app.mainloop()


if __name__ == "__main__":
    main()
