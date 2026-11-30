import asyncio
import tkinter as tk
from tkinter import messagebox, ttk

from remotegpu.desktop.children import Children
from remotegpu.desktop.members_view import show_members
from remotegpu.desktop.output import Output
from remotegpu.desktop.pool_view import PoolView
from remotegpu.desktop.run_view import RunView
from remotegpu.desktop.share_view import ShareView
from remotegpu.desktop.task_queue import Tasks
from remotegpu.desktop.theme import configure
from remotegpu.errors import RemoteGpuError
from remotegpu.paths import PROJECT
from remotegpu.pool_client import request
from remotegpu.settings import read_settings


class App:
    def __init__(self, root):
        self.root = root
        self.profile = read_settings().get("membership")
        self.entries = []
        self.refreshing = False
        configure(root)
        root.title("RemoteGPU")
        root.geometry("760x585")
        root.minsize(650, 495)
        root.protocol("WM_DELETE_WINDOW", self.close)

        shell = ttk.Frame(root, padding=(22, 16))
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 13))
        try:
            logo = tk.PhotoImage(file=PROJECT / "assets" / "remotegpu.png")
            self.logo = logo.subsample(max(1, logo.width() // 45))
            ttk.Label(header, image=self.logo).pack(side="left", padx=(0, 8))
        except tk.TclError:
            self.logo = None
        ttk.Label(header, text="RemoteGPU", style="Title.TLabel").pack(side="left")
        self.connection = ttk.Label(header, text="Pool not connected", style="Hint.TLabel")
        self.connection.pack(side="right")

        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)
        self.output = Output(shell)
        self.output.pack(fill="x", pady=(9, 0))
        self.tasks = Tasks(root, self.show_error)
        self.children = Children(root, self.output.append, self.changed)

        self.run = RunView(self.tabs, self)
        self.share = ShareView(self.tabs, self)
        self.pool = PoolView(self.tabs, self)
        for label, frame in (("Run", self.run), ("Share", self.share), ("Pool", self.pool)):
            self.tabs.add(frame, text=label)
        self.changed()
        self.refresh()
        self.timer = root.after(4000, self.tick)

    def show_error(self, text):
        messagebox.showerror("RemoteGPU", text, parent=self.root)

    def changed(self):
        self.run.changed()
        self.share.changed()
        self.pool.changed()

    def start_process(self, label, arguments, cwd=None):
        try:
            self.children.start(label, arguments, cwd)
        except OSError as error:
            self.show_error(str(error))
        else:
            self.output.show()

    def run_task(self, operation, finish):
        self.tasks.submit(lambda: asyncio.run(operation()), finish)

    def pool_call(self, operation, finish, **fields):
        profile = self.profile
        if not profile:
            self.show_error("Join or create a pool first.")
            return
        self.run_task(lambda: request(profile, operation, **fields), finish)

    def show_members(self):
        self.pool_call("members", lambda result: show_members(self, result["members"]))

    def reload_profile(self):
        self.profile = read_settings().get("membership")
        self.entries = []
        self.show_devices()
        self.changed()
        self.refresh()

    def show_devices(self):
        self.run.set_devices(self.entries)
        self.share.set_devices(self.entries)
        self.pool.set_devices(self.entries)

    def refresh(self):
        if self.refreshing or not self.profile:
            return
        self.refreshing = True
        profile = self.profile

        def received(result):
            self.refreshing = False
            if self.profile != profile:
                self.refresh()
                return
            self.entries = result["gpus"]
            count = sum(item["status"] == "available" for item in self.entries)
            self.connection.configure(text=f"{count} free in pool")
            self.show_devices()

        def failed(_):
            self.refreshing = False
            if self.profile != profile:
                self.refresh()
                return
            self.entries = []
            self.connection.configure(text="Pool not reachable")
            self.show_devices()

        self.tasks.submit(lambda: asyncio.run(request(profile, "list")), received, failed)

    def tick(self):
        self.refresh()
        self.timer = self.root.after(4000, self.tick)

    def close(self):
        if any(self.children.running(label) for label in ("Program", "Sharing", "Pool")):
            if not messagebox.askyesno(
                "Close RemoteGPU", "Closing stops programs, sharing, and any pool you started here.",
                parent=self.root,
            ):
                return
        self.tasks.close()
        self.root.after_cancel(self.timer)
        self.children.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()
