import tkinter as tk
from tkinter import ttk

from remotegpu.desktop.run_view import ENGINE_LABELS
from remotegpu.inventory import discover


class ShareView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=20)
        self.app = app
        self.name = tk.StringVar(value="My computer")
        self.engine = tk.StringVar(value="Lupine CUDA")
        self.device = tk.StringVar()
        self.available = {}
        self.own_device = None
        self.sharing_uuid = None

        ttk.Label(self, text="Share a GPU", style="Heading.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(self, text="People in your private pool can use it while sharing is on.",
                  style="Hint.TLabel").grid(row=1, column=0, columnspan=3, sticky="w", pady=(2, 14))
        ttk.Label(self, text="Computer name").grid(row=2, column=0, sticky="w", pady=6)
        ttk.Entry(self, textvariable=self.name).grid(row=2, column=1, sticky="ew")
        ttk.Label(self, text="GPU").grid(row=3, column=0, sticky="w", pady=6)
        self.selector = ttk.Combobox(self, textvariable=self.device, state="readonly")
        self.selector.grid(row=3, column=1, sticky="ew")
        ttk.Button(self, text="Find GPUs", command=self.discover).grid(row=3, column=2, padx=(8, 0))
        ttk.Label(self, text="CUDA engine").grid(row=4, column=0, sticky="w", pady=6)
        ttk.Combobox(self, textvariable=self.engine, state="readonly",
                     values=tuple(ENGINE_LABELS)).grid(row=4, column=1, sticky="ew")
        self.columnconfigure(1, weight=1, pad=12)

        actions = ttk.Frame(self)
        actions.grid(row=5, column=0, columnspan=3, sticky="w", pady=(14, 0))
        self.start_button = ttk.Button(actions, text="Share GPU", style="Accent.TButton",
                                       command=self.start)
        self.start_button.pack(side="left")
        self.pause_button = ttk.Button(actions, text="Pause sharing", command=self.toggle)
        self.pause_button.pack(side="left", padx=8)
        self.stop_button = ttk.Button(actions, text="Stop sharing",
                                      command=lambda: app.children.stop("Sharing"))
        self.stop_button.pack(side="left")

    def discover(self):
        self.app.tasks.submit(discover, self.devices_found)

    def devices_found(self, gpus):
        self.available = {
            f"{gpu.model} ({gpu.memory_mib} MiB) · GPU {gpu.index}": gpu for gpu in gpus
        }
        self.selector.configure(values=tuple(self.available))
        if self.device.get() not in self.available:
            self.device.set(next(iter(self.available), ""))

    def start(self):
        if not self.app.profile:
            self.app.show_error("Join or create a pool from the Pool tab first.")
            return
        gpu = self.available.get(self.device.get())
        if gpu is None:
            self.app.show_error("Click Find GPUs, then pick a GPU to share.")
            return
        self.sharing_uuid = gpu.uuid
        self.app.start_process("Sharing", [
            "share", "--name", self.name.get().strip(), "--device", str(gpu.index),
            "--engine", ENGINE_LABELS[self.engine.get()],
        ])

    def toggle(self):
        item = self.own_device
        if item is not None:
            self.app.pool_call(
                "sharing", lambda _: self.app.refresh(),
                device=item["id"], paused=not item.get("paused", False),
            )

    def set_devices(self, entries):
        profile = self.app.profile or {}
        self.own_device = next(
            (item for item in entries if item["owner"] == profile.get("id")
             and item["gpu"]["uuid"] == self.sharing_uuid and item["status"] != "offline"),
            None,
        )
        self.changed()

    def changed(self):
        running = self.app.children.running("Sharing")
        paused = self.own_device and self.own_device.get("paused", False)
        self.start_button.configure(state="disabled" if running else "normal")
        self.pause_button.configure(text="Resume sharing" if paused else "Pause sharing",
                                    state="normal" if running and self.own_device else "disabled")
        self.stop_button.configure(state="normal" if running else "disabled")
