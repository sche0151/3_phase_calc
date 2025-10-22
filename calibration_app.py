import tkinter as tk
from tkinter import messagebox, filedialog, ttk, simpledialog
import math, cmath
import numpy as np
from simulator_app import simulator
import json
import ast

def validate_constants(data: dict) -> tuple[bool, str]:
    try:
        # Basic required groups (adapt to your needs)
        for k in ["RL50kA", "RL20kA", "RL8kA", "RLRedInduct", "RBank", "RL76MC", "RLTower", "RLWheel"]:
            if k not in data:
                return False, f"Missing top-level key: {k}"

        # Example validations:

        # RL50kA: materials with float R/X
        for material, vals in data["RL50kA"].items():
            for key in ("R", "X"):
                if key not in vals or not isinstance(vals[key], (int, float)):
                    return False, f"RL50kA.{material}.{key} must be a number"

        # RL20kA: R/W/B each with arrays of same length
        for phase in ("R", "W", "B"):
            grp = data["RL20kA"][phase]
            for required in ("turns", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RL20kA.{phase}.{required} must be a list"
            n = len(grp["turns"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RL20kA.{phase} lists must be equal length"
            # numbers only
            for arrname in ("turns", "R", "X"):
                if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in grp[arrname]):
                    return False, f"RL20kA.{phase}.{arrname} must be finite numbers"

        # check RL8kA
        for phase in ("R", "W", "B"):
            grp = data["RL8kA"][phase]
            for required in ("turns", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RL8kA.{phase}.{required} must be a list"
            n = len(grp["turns"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RL8kA.{phase} lists must be equal length"
            
        # check Red inductance
        for phase in ("R", "W", "B"):
            grp = data["RLRedInduct"][phase]
            for required in ("taps", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RLRedInduct.{phase}.{required} must be a list"
            n = len(grp["taps"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RLRedInduct.{phase} lists must be equal length"
            
        # check Resistor Bank
        for phase in ("R", "W", "B"):
            grp = data["RBank"][phase]
            for required in ("switch", "R", "siemens"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RBank.{phase}.{required} must be a list"
            n = len(grp["switch"])
            if len(grp["R"]) != n or len(grp["siemens"]) != n:
                return False, f"RBank.{phase} lists must be equal length"
            
        # check RL76MC
        for phase in ("R", "W", "B"):
            for required in ("copper", "monel76"):
                for key in ("R", "X"):
                    grp = data["RL76MC"][phase][required]
                    if key not in grp or not isinstance(grp[key], (int, float)):
                        return False, f"RL76MC.{phase}{required}.{key} must be a number"
                        
        # check RLTower
        for phase in ("R", "W", "B"):
            for key in ("R", "X"):
                grp = data["RLTower"][phase]
                if key not in grp or not isinstance(grp[key], (int, float)):
                    return False, f"RL50kA.{phase}{required}.{key} must be a number"
                
        # check Wheel
        for phase in ("R", "W", "B"):
            grp = data["RLWheel"][phase]
            for required in ("turns", "R", "X"):
                if required not in grp or not isinstance(grp[required], list):
                    return False, f"RLWheel.{phase}.{required} must be a list"
            n = len(grp["turns"])
            if len(grp["R"]) != n or len(grp["X"]) != n:
                return False, f"RLWheel.{phase} lists must be equal length"

        # Example: ensure numbers elsewhere are finite if present
        def _walk(o):
            if isinstance(o, dict):
                for v in o.values(): _walk(v)
            elif isinstance(o, list):
                for v in o: _walk(v)
            elif isinstance(o, (int, float)):
                if not math.isfinite(o): raise ValueError("Non-finite number found")
        _walk(data)

        return True, "OK"
    except Exception as e:
        return False, f"Validation error: {e}"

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
        self.name = "Constants"
        self.controller = controller

        try:
            self.sim_app = self.controller.frames[simulator]
        except:
            print("Starting in testing mode")

        self.body_frame = tk.Frame(self)
        self.body_frame.pack(
            pady=(10,30),
            ipady=30
        )

        self.button_frame = tk.Frame(self.body_frame)
        self.button_frame.pack(
            side="top",
            ipadx=10,
            ipady=10
        )
        self.button_frame.rowconfigure((0, 1), weight=1)
        self.button_frame.columnconfigure((0, 1, 2, 3), weight=1)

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

        self.load_button = tk.Button(
            self.button_frame,
            text="Add Entry",
            width=12,
            command = lambda: self.on_add_leaf()
        )
        self.load_button.grid(
            row=0,
            column=2,
        )

        self.load_button = tk.Button(
            self.button_frame,
            text="Remove Entry",
            width=12,
            command = lambda: self.on_delete_selected()
        )
        self.load_button.grid(
            row=0,
            column=3,
        )

        # ------------
        #   Tree diagram
        # ------------
        self.treeholder = ttk.Frame(self.body_frame)
        self.treeholder.pack(fill="both", expand=True)
        # self.treeholder.pack_propagate(False)

        self.tree = ttk.Treeview(
            self.treeholder,
            columns=("value",),
            show="tree headings",
            height=25
        )

        sb_x = ttk.Scrollbar(
            self.treeholder,
            orient="horizontal",
            command=self.tree.xview
        )
        sb_x.pack(side="bottom", fill="x")
        self.tree.configure(xscrollcommand=sb_x.set)
        
        # control the tree column (“#0”) width
        self.tree.column("#0", width=260, minwidth=160, stretch=False)
        self.tree.heading("#0", text="Key / Index", anchor="w")

        # control the Value column; let this one stretch if you like
        self.tree.column("value", width=260, minwidth=160, stretch=True)
        self.tree.heading("value", text="Value", anchor="w")
        self.tree.pack(side="left", fill="both")

        sb_y = ttk.Scrollbar(
            self.treeholder, 
            orient="vertical",
            command=self.tree.yview
        )
        sb_y.pack(side="left", fill="y")
        self.tree.configure(yscrollcommand=sb_y.set)

        self.tree.bind("<Double-1>", self.on_double_click)
        # self.tree.bind("<Enter>", self.on_enter)
        self.refresh_tree(self.controller.constants)

    # ------------------------
    # Functions
    # ------------------------
    def refresh_tree(self, data):
        self.tree.delete(*self.tree.get_children(""))
        insert_into_tree(self.tree, "", "constants", data)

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
        path = filedialog.askopenfilename(
            initialdir=self.controller.settings["import_dir"],
            filetypes=[("JSON files","*.json")]
        )
        if not path: return
        try:
            with open(path, "r", encoding="utf-8") as f:
                candidate = json.load(f)
            ok, msg = validate_constants(candidate)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            self.controller.constant = candidate
            self.refresh_tree(self.controller.constant)
            self.controller.settings["constant_dir"] = path       # this bit updates the default for next startup
            self.controller.save_settings(self.controller.settings)
            messagebox.showinfo("Imported", f"Loaded {path}")

        except Exception as e:
            messagebox.showerror("Error", str(e))

    def on_export(self):
        # Rebuild from tree then validate then write
        try:
            candidate = rebuild_from_tree(self.tree)
            ok, msg = validate_constants(candidate)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            path = filedialog.asksaveasfilename(
                initialdir=self.controller.settings["export_dir"],
                defaultextension=".json",
                filetypes=[("JSON files","*.json")]
            )
            if not path: return
            with open(path, "w", encoding="utf-8") as f:
                json.dump(candidate, f, indent=4)
            self.controller.settings["constant_dir"] = path       # this bit updates the default for next startup
            self.controller.save_settings(self.controller.settings)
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

    def on_enter(self):
        try:
            candidate = rebuild_from_tree(self.tree)
            ok, msg = validate_constants(candidate)
            if not ok:
                messagebox.showerror("Validation failed", msg); return
            self.controller.constant = candidate
        except Exception as e:
            messagebox.showerror("Error", str(e))


    def item_path(self, item):
        """Return path from root labels, e.g. ['constants','RL20kA','R','R', 3]"""
        path = []
        cur = item
        while cur:
            text = self.tree.item(cur, "text")
            # convert list indices "0","1",... to int when possible
            try:
                text = int(text)
            except Exception:
                pass
            path.append(text)
            cur = self.tree.parent(cur)
        path.reverse()
        return path  # starts with 'constants'

    def resolve_parent(self, path, data):
        """Return (parent_obj, last_key_or_index). If path points to the root, returns (None, None)."""
        if len(path) <= 1:  # only 'constants'
            return None, None
        obj = data
        for p in path[1:-1]:  # skip 'constants', stop at parent
            obj = obj[p]
        return obj, path[-1]
    
    def on_add_leaf(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Add leaf", "Select a parent node first.")
            return
        item = sel[0]
        # If a leaf is selected, promote parent as the insertion point
        parent_item = item if self.tree.get_children(item) else self.tree.parent(item)
        if not parent_item:
            messagebox.showwarning("Add leaf", "Select a valid parent node.")
            return

        parent_path = self.item_path(parent_item)
        # Resolve the parent object
        target = self.controller.constants
        for key in parent_path[1:]:  # skip 'constants'
            target = target[key]

        # Dict parent: ask for key and value
        if isinstance(target, dict):
            key = simpledialog.askstring("Add leaf", "Key for new leaf (e.g. R, X, material):", parent=self)
            if key is None or key == "":
                return
            if key in target:
                messagebox.showerror("Add leaf", f"Key '{key}' already exists.")
                return
            raw_val = simpledialog.askstring("Add leaf", "Value (Python literal, e.g. 1.23, 'text', [1,2]):", parent=self)
            if raw_val is None:
                return
            try:
                val = ast.literal_eval(raw_val)
            except Exception:
                val = raw_val  # keep as string if not a literal
            target[key] = val
            self.refresh_tree(self.controller.constants)
            # Expand the parent so the new leaf is visible
            self.tree.item(parent_item, open=True)

        # List parent: ask for index (optional) and value
        elif isinstance(target, list):
            idx_str = simpledialog.askstring("Add leaf", f"Index (0..{len(target)}), empty = append:", parent=self)
            if idx_str in (None, ""):
                insert_at = len(target)
            else:
                try:
                    insert_at = int(idx_str)
                except Exception:
                    messagebox.showerror("Add leaf", "Index must be an integer.")
                    return
                if not (0 <= insert_at <= len(target)):
                    messagebox.showerror("Add leaf", f"Index out of range (0..{len(target)}).")
                    return
            raw_val = simpledialog.askstring("Add leaf", "Value (Python literal):", parent=self)
            if raw_val is None:
                return
            try:
                val = ast.literal_eval(raw_val)
            except Exception:
                val = raw_val
            target.insert(insert_at, val)
            self.refresh_tree(self.controller.constants)
            self.tree.item(parent_item, open=True)
        else:
            messagebox.showerror("Add leaf", "Selected parent is a scalar; pick a dict or list node.")

    def on_delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Delete", "Select a leaf to delete.")
            return
        item = sel[0]
        # Only delete leaves (no children)
        if self.tree.get_children(item):
            messagebox.showwarning("Delete", "Selected item is not a leaf.")
            return

        path = self.item_path(item)             # e.g. ['constants','RL20kA','R','R',3]
        parent, key = self.resolve_parent(path, self.controller.constants) # parent is dict/list; key is index or dict key
        if parent is None:
            messagebox.showerror("Delete", "Cannot delete the root.")
            return

        # Confirm
        label = self.tree.item(item, "text")
        if not messagebox.askyesno("Confirm delete", f"Delete leaf '{label}'?"):
            return

        try:
            if isinstance(parent, dict):
                del parent[key]
            elif isinstance(parent, list):
                # key should be an int index
                parent.pop(key)
            else:
                messagebox.showerror("Delete", "Invalid parent type.")
                return
            self.refresh_tree(self.controller.constants)
        except Exception as e:
            messagebox.showerror("Delete", f"Failed: {e}")

# ------------------------
# Run Locally (for testing this file directly)
# ------------------------
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Refactored Simulator")
    app = calibrator(root, root)
    app.pack(fill="both", expand=True)
    root.mainloop()