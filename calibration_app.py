import tkinter as tk
from tkinter import messagebox, filedialog, ttk
import math, cmath
import numpy as np
from simulator_app import simulator
import json



# ---------- Tree <-> Python conversion helpers ----------
def insert_into_tree(tree, parent, key, value):
    """Insert node; return item id. Dicts/lists become branches, scalars become leaves."""
    if isinstance(value, dict):
        iid = tree.insert(parent, "end", text=str(key), values=("<dict>",))
        for k, v in value.items():
            insert_into_tree(tree, iid, k, v)
        return iid
    elif isinstance(value, list):
        iid = tree.insert(parent, "end", text=str(key), values=("<list>",))
        for idx, v in enumerate(value):
            insert_into_tree(tree, iid, idx, v)
        return iid
    else:
        # leaf (scalar)
        return tree.insert(parent, "end", text=str(key), values=(repr(value),))

def tree_to_obj(tree, item):
    """Reconstruct Python object from a branch."""
    # If leaf: value in first value column
    values = tree.item(item, "values")
    children = tree.get_children(item)

    # dict if children keys are non-numeric labels
    # list if children keys are ints 0..N-1 (simple heuristic)
    if children:
        keys = []
        for c in children:
            label = tree.item(c, "text")
            keys.append(label)

        is_list = False
        try:
            idxs = [int(k) for k in keys]
            is_list = (sorted(idxs) == list(range(len(idxs))))
        except ValueError:
            is_list = False

        if is_list:
            return [tree_to_obj(tree, c) for c in children]
        else:
            out = {}
            for c in children:
                out[tree.item(c, "text")] = tree_to_obj(tree, c)
            return out
    else:
        # scalar leaf: parse repr back to python
        raw = values[0] if values else ""
        try:
            return eval(raw, {"__builtins__": {}})
        except Exception:
            # fallback to string
            return raw

def rebuild_from_tree(tree):
    root_children = tree.get_children("")
    if len(root_children) != 1:
        raise ValueError("Expected a single root")
    return tree_to_obj(tree, root_children[0])

class calibrator(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.name = "Settings"
        self.controller = controller

        try:
            self.sim_app = self.controller.frames[simulator]
        except:
            print("Starting in testing mode")

        self.body_frame = tk.Frame(self)
        self.body_frame.pack(ipadx=20, ipady=20)

        self.button_frame = tk.Frame(self.body_frame)
        self.button_frame.pack(
            side="top",
            ipadx=20,
            ipady=20
        )
        self.button_frame.rowconfigure((0, 1), weight=1)
        self.button_frame.columnconfigure((0, 1), weight=1)

        # ------------
        #   Buttons
        # ------------
        self.save_button = tk.Button(
            self.button_frame,
            text="Save Component Values",
            width=20,
            command = lambda: self.on_export()
        )
        self.save_button.grid(
            row=0,
            column=0,
        )

        self.load_button = tk.Button(
            self.button_frame,
            text="Load Component Values",
            width=20,
            command = lambda: self.on_import()
        )
        self.load_button.grid(
            row=0,
            column=1,
        )

        # ------------
        #   Tree diagram
        # ------------
        self.tree = ttk.Treeview(
            self.body_frame,
            columns=("value",),
            show="tree headings"
        )
        self.tree.heading(
            "#0",
            text="Key / Index"
        )
        self.tree.heading(
            "value",
            text="Value"
        )
        self.tree.pack(
            side="top",
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        self.tree.bind("<Double-1>", self.on_double_click)
        self.refresh_tree(self.controller.constants)

    # ------------------------
    # Functions
    # ------------------------
    def refresh_tree(self, data):
        self.tree.delete(*self.tree.get_children(""))
        insert_into_tree(self.tree, "", "constants", data)
        self.tree.expand(self.tree.get_children("")[0])

    def on_double_click(self, event):
        item = self.tree.identify_row(event.y)
        if not item: return
        # Only allow editing leaves (no children)
        if self.tree.get_children(item): return
        x, y, w, h = self.tree.bbox(item, column="value")
        if w <= 0: return

        old = self.tree.set(item, "value")
        entry = tk.Entry(self)
        entry.insert(0, old)
        entry.select_range(0, "end")
        entry.focus()
        entry.place(x=x + self.tree.winfo_rootx() - self.winfo_rootx(),
                    y=y + self.tree.winfo_rooty() - self.winfo_rooty(),
                    width=w, height=h)

        def commit(ev=None):
            newval = entry.get()
            entry.destroy()
            self.tree.set(item, "value", newval)

        def cancel(ev=None):
            entry.destroy()

        entry.bind("<Return>", commit)
        entry.bind("<Escape>", cancel)

    def on_import(self):
        path = filedialog.askopenfilename(filetypes=[("JSON files","*.json")])
        if not path: return
        try:
            with open(path, "r", encoding="utf-8") as f:
                candidate = json.load(f)
            ok, msg = self.validate_constants(candidate)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            self.data = candidate
            self.refresh_tree()
            messagebox.showinfo("Imported", f"Loaded {path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_export(self):
        # Rebuild from tree then validate then write
        try:
            candidate = rebuild_from_tree(self.tree)["constants"]
            ok, msg = validate_constants(candidate)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            path = filedialog.asksaveasfilename(defaultextension=".json",
                                                filetypes=[("JSON files","*.json")])
            if not path: return
            with open(path, "w", encoding="utf-8") as f:
                json.dump(candidate, f, indent=4)
            messagebox.showinfo("Exported", f"Saved to {path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_validate(self):
        try:
            candidate = rebuild_from_tree(self.tree)["constants"]
            ok, msg = validate_constants(candidate)
            if ok: messagebox.showinfo("Validation", "OK")
            else:  messagebox.showerror("Validation failed", msg)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_save_mem(self):
        try:
            self.data = rebuild_from_tree(self.tree)["constants"]
            ok, msg = validate_constants(self.data)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            messagebox.showinfo("Saved", "In-memory constants updated.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

# ------------------------
# Run Locally (for testing this file directly)
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Refactored Simulator")
    app = calibrator(root, root)
    app.pack(fill="both", expand=True)
    root.mainloop()