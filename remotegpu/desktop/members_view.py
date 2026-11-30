import tkinter as tk
from tkinter import messagebox, ttk


def show_members(app, members):
    window = tk.Toplevel(app.root)
    window.title("Pool members")
    window.transient(app.root)
    frame = ttk.Frame(window, padding=18)
    frame.pack(fill="both", expand=True)
    people = tk.Listbox(frame, height=7, width=36, exportselection=False)
    people.pack(fill="both", expand=True)
    for member in members:
        suffix = " (pool owner)" if member["admin"] else ""
        people.insert("end", member["name"] + suffix)

    def remove():
        if not people.curselection():
            return
        member = members[people.curselection()[0]]
        if member["admin"]:
            app.show_error("The pool owner keeps access.")
            return
        if messagebox.askyesno("Remove access", f"Remove {member['name']} from the pool?",
                               parent=window):
            def removed(_):
                window.destroy()
                app.refresh()

            app.pool_call("revoke", removed, member=member["id"])

    ttk.Button(frame, text="Remove access", command=remove).pack(anchor="e", pady=(10, 0))
