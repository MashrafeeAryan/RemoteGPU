from tkinter import ttk

BACKGROUND = "#eef3f9"
INK = "#14213d"
SECONDARY = "#50617a"
ACCENT = "#175cce"
STATUS_COLORS = {
    "available": "#136b44", "busy": "#854a00", "paused": "#526580", "offline": "#526580",
}


def configure(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Sans", 11))
    style.configure("TFrame", background=BACKGROUND)
    style.configure("TLabel", background=BACKGROUND, foreground=INK)
    style.configure("Title.TLabel", font=("Sans", 23, "bold"))
    style.configure("Heading.TLabel", font=("Sans", 14, "bold"))
    style.configure("Hint.TLabel", foreground=SECONDARY)
    style.configure("Accent.TButton", background=ACCENT, foreground="white", padding=(14, 7))
    style.map("Accent.TButton", background=[
        ("disabled", "#94a5c0"), ("active", "#1249a5"), ("!disabled", ACCENT),
    ])
    style.configure("TButton", padding=(9, 5))
    style.configure("Treeview", rowheight=31)
    style.configure("Treeview.Heading", font=("Sans", 11, "bold"))
    root.configure(background=BACKGROUND)
