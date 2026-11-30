import tkinter as tk
from tkinter import ttk

from remotegpu.desktop.theme import INK

MAX_LINES = 1500


class Output(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.visible = False
        self.toggle = ttk.Button(self, text="Show output", command=self.flip)
        self.toggle.pack(anchor="w")
        self.body = ttk.Frame(self)
        self.text = tk.Text(self.body, height=7, wrap="word", state="disabled",
                            background="white", foreground=INK, borderwidth=0,
                            font=("Monospace", 10), padx=10, pady=8)
        scroll = ttk.Scrollbar(self.body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def flip(self):
        if self.visible:
            self.body.pack_forget()
            self.toggle.configure(text="Show output")
        else:
            self.body.pack(fill="x", pady=(5, 0))
            self.toggle.configure(text="Hide output")
        self.visible = not self.visible

    def show(self):
        if not self.visible:
            self.flip()

    def append(self, text):
        self.text.configure(state="normal")
        self.text.insert("end", text)
        line_count = int(self.text.index("end-1c").split(".")[0])
        if line_count > MAX_LINES:
            self.text.delete("1.0", f"{line_count - MAX_LINES + 1}.0")
        self.text.see("end")
        self.text.configure(state="disabled")
