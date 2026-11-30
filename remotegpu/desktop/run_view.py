import shlex
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from remotegpu.backends import BUILTIN, COMPATIBLE
from remotegpu.errors import RemoteGpuError
from remotegpu.settings import read_settings

ENGINE_LABELS = {"Lupine CUDA": COMPATIBLE, "Built-in CUDA": BUILTIN}


class RunView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=20)
        self.app = app
        self.gpus = {}
        self.folder = None
        self.mode = tk.StringVar(value="pool")
        self.engine = tk.StringVar(value="Lupine CUDA")
        self.device = tk.StringVar(value="Auto")
        self.target = tk.StringVar(value=read_settings().get("direct_target", ""))
        self.program = tk.StringVar()

        ttk.Label(self, text="Run with a GPU", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self, text="Your program runs on this computer.", style="Hint.TLabel").pack(
            anchor="w", pady=(2, 14),
        )
        modes = ttk.Frame(self)
        modes.pack(fill="x", pady=(0, 8))
        for label, value in (("Use the pool", "pool"), ("Use SSH login", "direct")):
            ttk.Radiobutton(modes, text=label, variable=self.mode, value=value,
                            command=self.show_connection).pack(side="left", padx=(0, 15))

        self.connection = ttk.Frame(self)
        self.connection.pack(fill="x", pady=(0, 10))
        self.pool = ttk.Frame(self.connection)
        ttk.Label(self.pool, text="GPU").pack(side="left", padx=(0, 12))
        self.selector = ttk.Combobox(self.pool, state="readonly", textvariable=self.device,
                                     values=("Auto",))
        self.selector.pack(side="left", fill="x", expand=True)

        self.direct = ttk.Frame(self.connection)
        ttk.Label(self.direct, text="SSH login").pack(side="left", padx=(0, 12))
        ttk.Entry(self.direct, textvariable=self.target).pack(side="left", fill="x", expand=True)
        self.show_connection()

        engine = ttk.Frame(self)
        engine.pack(fill="x", pady=(0, 10))
        ttk.Label(engine, text="CUDA engine").pack(side="left", padx=(0, 12))
        choice = ttk.Combobox(engine, state="readonly", textvariable=self.engine,
                              values=tuple(ENGINE_LABELS), width=18)
        choice.pack(side="left")
        choice.bind("<<ComboboxSelected>>", lambda _: app.show_devices())

        ttk.Label(self, text="Program or command").pack(anchor="w")
        command = ttk.Frame(self)
        command.pack(fill="x", pady=(5, 14))
        ttk.Entry(command, textvariable=self.program).pack(side="left", fill="x", expand=True)
        ttk.Button(command, text="Browse…", command=self.choose).pack(side="left", padx=(8, 0))

        actions = ttk.Frame(self)
        actions.pack(fill="x")
        self.run = ttk.Button(actions, text="Run with GPU", style="Accent.TButton", command=self.start)
        self.run.pack(side="left")
        self.stop = ttk.Button(actions, text="Stop", command=lambda: app.children.stop("Program"))
        self.stop.pack(side="left", padx=8)

    def show_connection(self):
        self.pool.pack_forget()
        self.direct.pack_forget()
        (self.pool if self.mode.get() == "pool" else self.direct).pack(fill="x")

    def choose(self):
        path = filedialog.askopenfilename(parent=self)
        if not path:
            return
        selected = Path(path)
        self.folder = str(selected.parent)
        args = [sys.executable, path] if selected.suffix == ".py" else [path]
        self.program.set(shlex.join(args))

    def set_devices(self, entries):
        self.gpus = {
            f"{item['name']} · {item['gpu']['model']} ({item['id'][-5:]})": item["id"]
            for item in entries
            if item["engine"] == ENGINE_LABELS[self.engine.get()] and item["status"] == "available"
        }
        self.selector.configure(values=("Auto", *self.gpus))
        if self.device.get() not in self.gpus:
            self.device.set("Auto")

    def start(self):
        try:
            command = shlex.split(self.program.get())
            if not command:
                raise RemoteGpuError("Pick a program or enter a command.")
            options = ["--engine", ENGINE_LABELS[self.engine.get()]]
            if self.mode.get() == "direct":
                target = self.target.get().strip()
                if not target:
                    raise RemoteGpuError("Enter the GPU computer’s SSH login.")
                args = ["direct", *options, "--save", target]
            else:
                if not self.app.profile:
                    raise RemoteGpuError("Join a pool from the Pool tab first.")
                args = ["run", *options]
                if selected := self.gpus.get(self.device.get()):
                    args += ["--device", selected]
            self.app.start_process("Program", [*args, "--", *command], cwd=self.folder)
        except (RemoteGpuError, ValueError, OSError) as error:
            self.app.show_error(str(error))

    def changed(self):
        running = self.app.children.running("Program")
        self.run.configure(state="disabled" if running else "normal")
        self.stop.configure(state="normal" if running else "disabled")
