from tkinter import simpledialog, ttk

from remotegpu.desktop.dialogs import copy_invite
from remotegpu.desktop.theme import STATUS_COLORS
from remotegpu.paths import DEFAULT_POOL_PORT, POOL_DIRECTORY
from remotegpu.pool_client import join_pool
from remotegpu.pool_setup import initialize


class PoolView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=20)
        self.app = app
        head = ttk.Frame(self)
        head.pack(fill="x", pady=(0, 10))
        ttk.Label(head, text="GPU pool", style="Heading.TLabel").pack(side="left")
        ttk.Button(head, text="Refresh", command=app.refresh).pack(side="right")

        names = ("computer", "gpu", "memory", "status")
        self.table = ttk.Treeview(self, columns=names, show="headings", height=5)
        for field, title, width in zip(names, ("Computer", "GPU", "Memory", "Status"),
                                        (120, 235, 95, 100)):
            self.table.heading(field, text=title)
            self.table.column(field, width=width, minwidth=65, stretch=field in ("computer", "gpu"))
        for status, color in STATUS_COLORS.items():
            self.table.tag_configure(status, foreground=color)
        self.table.pack(fill="both", expand=True)

        actions = ttk.Frame(self)
        actions.pack(fill="x", pady=(12, 0))
        ttk.Button(actions, text="Join with invite", command=self.join).pack(side="left")
        self.create_button = ttk.Button(actions, text="Create pool", command=self.create_or_start)
        self.create_button.pack(side="left", padx=7)
        self.invite_button = ttk.Button(actions, text="Invite friend", command=self.invite)
        self.invite_button.pack(side="left")
        self.members_button = ttk.Button(actions, text="Members", command=app.show_members)
        self.members_button.pack(side="left", padx=7)

    def set_devices(self, entries):
        for item in self.table.get_children():
            self.table.delete(item)
        for entry in sorted(entries, key=lambda item: (item["status"] != "available", item["name"])):
            gpu = entry["gpu"]
            status = entry["status"]
            self.table.insert("", "end", values=(
                entry["name"], gpu["model"], f"{gpu['memory_mib']} MiB", status.capitalize(),
            ), tags=(status,))

    def join(self):
        text = simpledialog.askstring("Join a pool", "Paste the invite from your friend.", parent=self)
        if not text:
            return
        name = simpledialog.askstring("Your name", "Name your friends will see.", parent=self)
        if name:
            self.app.run_task(lambda: join_pool(text, name), lambda _: self.app.reload_profile())

    def create_or_start(self):
        if POOL_DIRECTORY.exists():
            self.app.start_process("Pool", ["serve"])
            return
        name = simpledialog.askstring("Create a pool", "Your name in the pool.", parent=self)
        if not name:
            return
        address = simpledialog.askstring(
            "Pool address", "Enter an address friends can reach, such as your Tailscale IP.",
            parent=self,
        )
        if address:
            def start(_):
                self.app.reload_profile()
                self.app.start_process("Pool", ["serve"])

            self.app.tasks.submit(lambda: initialize(address.strip(), DEFAULT_POOL_PORT, name), start)

    def invite(self):
        self.app.pool_call("invite", lambda response: copy_invite(self, response["invite"]))

    def changed(self):
        owner = (self.app.profile or {}).get("admin", False)
        self.invite_button.configure(state="normal" if owner else "disabled")
        self.members_button.configure(state="normal" if owner else "disabled")
        text = "Start pool" if POOL_DIRECTORY.exists() else "Create pool"
        self.create_button.configure(text=text, state=(
            "disabled" if self.app.children.running("Pool") else "normal"
        ))
