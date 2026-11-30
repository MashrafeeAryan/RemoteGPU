import tkinter as tk
from tkinter import messagebox, ttk


def copy_invite(parent, text):
    window = tk.Toplevel(parent)
    window.title("Invite a friend")
    window.transient(parent)
    frame = ttk.Frame(window, padding=18)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Send this one-use invite to your friend.").pack(anchor="w")
    field = ttk.Entry(frame, width=52)
    field.insert(0, text)
    field.configure(state="readonly")
    field.pack(fill="x", pady=12)

    def copy():
        parent.clipboard_clear()
        parent.clipboard_append(text)
        window.destroy()
        messagebox.showinfo("Invite copied", "Share it with the person you want to invite.",
                            parent=parent)

    ttk.Button(frame, text="Copy invite", style="Accent.TButton", command=copy).pack(anchor="e")
    window.grab_set()
    window.focus_set()
