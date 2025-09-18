import os
import re
import json
import shutil
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_FOLDER = os.path.join(os.environ.get("APPDATA", os.getcwd()), "RepoSwitcher")
CONFIG_PATH = os.path.join(APP_FOLDER, "config.json")
DEFAULT_HTTPD = r"C:\xampp\apache\conf\httpd.conf"

DOCUMENT_REGEX = re.compile(r'^\s*#?\s*(DocumentRoot)\s+"([^"]+)"\s*$', re.IGNORECASE)
DIRECTORY_REGEX = re.compile(r'^\s*#?\s*(<Directory)\s+"([^"]+)"\s*>\s*$', re.IGNORECASE)


# /**
#  * ensure_app_folder
#  * ----------------------------------------------------
#  * Ensures the application data folder exists.
#  *
#  * @return None
#  */
def ensure_app_folder():
    os.makedirs(APP_FOLDER, exist_ok=True)


# /**
#  * load_config
#  * ----------------------------------------------------
#  * Loads configuration JSON if present, otherwise returns defaults.
#  *
#  * @return dict with key "httpd_path"
#  */
def load_config():
    ensure_app_folder()
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {"httpd_path": data.get("httpd_path", DEFAULT_HTTPD)}
        except Exception:
            pass
    return {"httpd_path": DEFAULT_HTTPD}


# /**
#  * save_config
#  * ----------------------------------------------------
#  * Persists configuration JSON to disk.
#  *
#  * @param config dict with key "httpd_path"
#  * @return None
#  */
def save_config(config):
    ensure_app_folder()
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump({"httpd_path": config["httpd_path"]}, f, indent=2)


# /**
#  * is_commented
#  * ----------------------------------------------------
#  * Checks if a line is commented out (first non-space is '#').
#  *
#  * @param line str
#  * @return bool
#  */
def is_commented(line: str) -> bool:
    return bool(re.match(r"^\s*#", line))


# /**
#  * set_comment_state
#  * ----------------------------------------------------
#  * Returns the line with the desired comment state. Preserves indentation.
#  *
#  * @param line str original line
#  * @param should_be_commented bool desired comment state
#  * @return str
#  */
def set_comment_state(line: str, should_be_commented: bool) -> str:
    m = re.match(r"^(\s*)(.*)$", line)
    indent, rest = (m.group(1), m.group(2)) if m else ("", line)
    if should_be_commented:
        if rest.startswith("#"):
            return line
        return f"{indent}#{rest}"
    else:
        if rest.startswith("#"):
            return f"{indent}{rest[1:]}"
        return line


# /**
#  * parse_httpd
#  * ----------------------------------------------------
#  * Parses httpd.conf lines and collects DocumentRoot / <Directory "..."> entries.
#  * Entries are keyed by their quoted path.
#  *
#  * @param lines list[str]
#  * @return dict: path -> { "doc_idx": int|None, "dir_idx": int|None, "doc_com": bool, "dir_com": bool }
#  */
def parse_httpd(lines):
    entries = {}
    for idx, line in enumerate(lines):
        m_doc = DOCUMENT_REGEX.match(line)
        if m_doc:
            path = m_doc.group(2)
            if path not in entries:
                entries[path] = {"doc_idx": None, "dir_idx": None, "doc_com": True, "dir_com": True}
            entries[path]["doc_idx"] = idx
            entries[path]["doc_com"] = is_commented(line)
            continue

        m_dir = DIRECTORY_REGEX.match(line)
        if m_dir:
            path = m_dir.group(2)
            if path not in entries:
                entries[path] = {"doc_idx": None, "dir_idx": None, "doc_com": True, "dir_com": True}
            entries[path]["dir_idx"] = idx
            entries[path]["dir_com"] = is_commented(line)
            continue
    return entries


# /**
#  * get_active_path
#  * ----------------------------------------------------
#  * Determines which path is active: both DocumentRoot and <Directory> lines are not commented.
#  *
#  * @param entries dict from parse_httpd
#  * @return str|None active path if found
#  */
def get_active_path(entries):
    for p, e in entries.items():
        if e["doc_idx"] is not None and e["dir_idx"] is not None and (not e["doc_com"]) and (not e["dir_com"]):
            return p
    return None


# /**
#  * backup_file
#  * ----------------------------------------------------
#  * Creates a timestamped backup copy next to the original file.
#  *
#  * @param file_path str
#  * @return str backup path
#  */
def backup_file(file_path: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{file_path}.{ts}.bak"
    shutil.copy2(file_path, backup)
    return backup


# /**
#  * set_active
#  * ----------------------------------------------------
#  * Comment-out all known entries, then uncomment the chosen pair.
#  *
#  * @param lines list[str]
#  * @param entries dict from parse_httpd
#  * @param target_path str the path to activate
#  * @return list[str] updated lines
#  * @raises ValueError if target pair is incomplete/missing
#  */
def set_active(lines, entries, target_path):
    if target_path not in entries:
        raise ValueError(f"Path not found in file: {target_path}")

    e = entries[target_path]
    if e["doc_idx"] is None or e["dir_idx"] is None:
        raise ValueError("Selected path does not have a full DocumentRoot/<Directory> pair.")

    # Comment out all pairs
    for p, data in entries.items():
        if data["doc_idx"] is not None:
            lines[data["doc_idx"]] = set_comment_state(lines[data["doc_idx"]], True)
        if data["dir_idx"] is not None:
            lines[data["dir_idx"]] = set_comment_state(lines[data["dir_idx"]], True)

    # Uncomment target
    lines[e["doc_idx"]] = set_comment_state(lines[e["doc_idx"]], False)
    lines[e["dir_idx"]] = set_comment_state(lines[e["dir_idx"]], False)
    return lines


# /**
#  * read_text_file
#  * ----------------------------------------------------
#  * Reads a text file and returns list of lines preserving line endings where possible.
#  *
#  * @param path str
#  * @return list[str]
#  */
def read_text_file(path: str):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()
    # Normalize to '\n' for processing; we will write back with '\n'
    return content.splitlines()


# /**
#  * write_text_file
#  * ----------------------------------------------------
#  * Writes lines to a file using UTF-8 encoding and '\n' newlines.
#  *
#  * @param path str
#  * @param lines list[str]
#  * @return None
#  */
def write_text_file(path: str, lines):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


# /**
#  * format_display_label
#  * ----------------------------------------------------
#  * Short helper to mark active item in the list box.
#  *
#  * @param path str
#  * @param is_active bool
#  * @return str display label
#  */
def format_display_label(path: str, is_active: bool) -> str:
    return f"[ACTIVE] {path}" if is_active else path


# /**
#  * RepoSwitcherApp
#  * ----------------------------------------------------
#  * Tkinter GUI application class.
#  */
class RepoSwitcherApp(tk.Tk):
    # /**
    #  * __init__
    #  * ------------------------------------------------
    #  * Initializes the GUI, loads config, and populates the list.
    #  *
    #  * @return None
    #  */
    def __init__(self):
        super().__init__()
        self.title("XAMPP DocumentRoot Switcher")
        self.geometry("800x500")
        self.minsize(700, 420)

        self.config_data = load_config()
        self.httpd_path_var = tk.StringVar(value=self.config_data["httpd_path"])
        self.active_path = None
        self.entries = {}
        self.lines = []

        self._build_gui()
        self._load_and_refresh()

    # /**
    #  * _build_gui
    #  * ------------------------------------------------
    #  * Builds all Tkinter widgets.
    #  *
    #  * @return None
    #  */
    def _build_gui(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill=tk.X)

        ttk.Label(top, text="httpd.conf:").pack(side=tk.LEFT)
        self.path_entry = ttk.Entry(top, textvariable=self.httpd_path_var)
        self.path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)

        ttk.Button(top, text="Browse...", command=self._browse_httpd).pack(side=tk.LEFT)
        ttk.Button(top, text="Save Path", command=self._save_path).pack(side=tk.LEFT, padx=(6, 0))

        mid = ttk.Frame(self, padding=(10, 0, 10, 10))
        mid.pack(fill=tk.BOTH, expand=True)

        self.listbox = tk.Listbox(mid, selectmode=tk.SINGLE)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(mid, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.LEFT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)

        right = ttk.Frame(mid)
        right.pack(side=tk.LEFT, fill=tk.Y, padx=(10, 0))

        self.active_label = ttk.Label(right, text="Active: -", foreground="green")
        self.active_label.pack(anchor="w", pady=(0, 10))

        ttk.Button(right, text="Activate Selected", command=self._activate_selected).pack(fill=tk.X)
        ttk.Button(right, text="Refresh", command=self._load_and_refresh).pack(fill=tk.X, pady=(6, 0))

        help_text = (
            "Notes:\n"
            "• The list shows all DocumentRoot / <Directory \"...\"> pairs found in httpd.conf.\n"
            "• \"[ACTIVE]\" indicates the currently active path (both lines uncommented).\n"
            "• Switching creates a timestamped .bak backup next to httpd.conf.\n"
            "• You might need to restart Apache in XAMPP for changes to take effect."
        )
        ttk.Label(right, text=help_text, wraplength=280, justify="left").pack(anchor="w", pady=(12, 0))

        bottom = ttk.Frame(self, padding=10)
        bottom.pack(fill=tk.X)
        ttk.Button(bottom, text="Exit", command=self.destroy).pack(side=tk.RIGHT)

    # /**
    #  * _browse_httpd
    #  * ------------------------------------------------
    #  * Opens a file dialog to choose the httpd.conf file.
    #  *
    #  * @return None
    #  */
    def _browse_httpd(self):
        initial = self.httpd_path_var.get() or DEFAULT_HTTPD
        path = filedialog.askopenfilename(
            initialdir=os.path.dirname(initial),
            title="Select httpd.conf",
            filetypes=[("Apache config", "httpd.conf"), ("All files", "*.*")]
        )
        if path:
            self.httpd_path_var.set(path)

    # /**
    #  * _save_path
    #  * ------------------------------------------------
    #  * Persists the chosen httpd.conf path to the config file.
    #  *
    #  * @return None
    #  */
    def _save_path(self):
        p = self.httpd_path_var.get().strip()
        if not p:
            messagebox.showwarning("Invalid path", "Please enter a valid path.")
            return
        if not os.path.exists(p):
            messagebox.showwarning("Not found", f"File does not exist:\n{p}")
            return
        self.config_data["httpd_path"] = p
        save_config(self.config_data)
        messagebox.showinfo("Saved", f"Saved httpd.conf path:\n{p}")
        self._load_and_refresh()

    # /**
    #  * _load_and_refresh
    #  * ------------------------------------------------
    #  * Loads the httpd.conf, parses entries, and refreshes the listbox.
    #  *
    #  * @return None
    #  */
    def _load_and_refresh(self):
        path = self.httpd_path_var.get().strip()
        self.listbox.delete(0, tk.END)
        self.entries = {}
        self.active_path = None
        self.lines = []

        if not os.path.exists(path):
            self.active_label.config(text="Active: -")
            return

        try:
            self.lines = read_text_file(path)
        except Exception as e:
            messagebox.showerror("Read error", f"Could not read file:\n{e}")
            return

        self.entries = parse_httpd(self.lines)
        self.active_path = get_active_path(self.entries)

        if self.active_path:
            self.active_label.config(text=f"Active: {self.active_path}")
        else:
            self.active_label.config(text="Active: (none)")

        for p in sorted(self.entries.keys(), key=lambda s: s.lower()):
            label = format_display_label(p, p == self.active_path)
            self.listbox.insert(tk.END, label)

    # /**
    #  * _activate_selected
    #  * ------------------------------------------------
    #  * Activates the selected DocumentRoot/<Directory> pair, writes back to disk.
    #  *
    #  * @return None
    #  */
    def _activate_selected(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showinfo("No selection", "Please select a path first.")
            return

        # Map selection index back to path
        sorted_paths = sorted(self.entries.keys(), key=lambda s: s.lower())
        target_path = sorted_paths[sel[0]]

        if self.active_path == target_path:
            messagebox.showinfo("Already active", "The selected path is already active.")
            return

        try:
            backup = backup_file(self.httpd_path_var.get().strip())
        except Exception as e:
            messagebox.showerror("Backup failed", f"Could not create backup:\n{e}")
            return

        try:
            updated = set_active(self.lines[:], self.entries, target_path)
            write_text_file(self.httpd_path_var.get().strip(), updated)
        except Exception as e:
            messagebox.showerror("Switch failed", f"Could not switch active root:\n{e}")
            return

        messagebox.showinfo(
            "Switched",
            f"Switched active root to:\n{target_path}\n\nBackup created:\n{backup}\n\n"
            f"Reminder: restart Apache in XAMPP for changes to take effect."
        )
        self._load_and_refresh()


# /**
#  * main
#  * ----------------------------------------------------
#  * Application entry point.
#  *
#  * @return None
#  */
def main():
    app = RepoSwitcherApp()
    app.mainloop()


if __name__ == "__main__":
    main()
