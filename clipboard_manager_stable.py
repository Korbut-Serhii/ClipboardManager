"""
Clipboard Manager — Stable Build
A lightweight Windows utility that persists your clipboard history across sessions.
"""

import tkinter as tk
from tkinter import ttk, messagebox
import pyperclip
import json
import os
from datetime import datetime
from pathlib import Path
import threading
import time


class ClipboardManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Clipboard Manager")
        self.root.geometry("700x500")
        self.root.configure(bg='#f0f0f0')

        # Path to the persistent data file
        self.data_file = Path.home() / '.clipboard_manager_data.json'

        # In-memory history and pinned collections
        self.history = []
        self.pinned = []
        self.last_clipboard = ""
        self.monitoring = True

        # Load saved data from disk
        self.load_data()

        # Build the UI
        self.create_widgets()

        # Start clipboard polling in a background thread
        self.monitor_thread = threading.Thread(target=self.monitor_clipboard, daemon=True)
        self.monitor_thread.start()

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def create_widgets(self):
        # ── Header ──────────────────────────────────────────────────────────
        header = tk.Frame(self.root, bg='#2196F3', height=60)
        header.pack(fill='x')

        tk.Label(header, text="Clipboard Manager",
                font=('Segoe UI', 16, 'bold'),
                bg='#2196F3', fg='white').pack(pady=15)

        # ── Search bar ──────────────────────────────────────────────────────
        search_frame = tk.Frame(self.root, bg='#f0f0f0')
        search_frame.pack(fill='x', padx=10, pady=5)

        tk.Label(search_frame, text="Search:",
                font=('Segoe UI', 10), bg='#f0f0f0').pack(side='left', padx=5)

        self.search_var = tk.StringVar()
        self.search_var.trace('w', self.filter_items)
        search_entry = tk.Entry(search_frame, textvariable=self.search_var,
                                font=('Segoe UI', 10), width=50)
        search_entry.pack(side='left', padx=5, fill='x', expand=True)

        # ── Tab notebook ────────────────────────────────────────────────────
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill='both', expand=True, padx=10, pady=5)

        history_frame = tk.Frame(notebook, bg='white')
        notebook.add(history_frame, text='History')

        pinned_frame = tk.Frame(notebook, bg='white')
        notebook.add(pinned_frame, text='Pinned')

        # Populate both tabs with scrollable lists
        self.create_list(history_frame, 'history')
        self.create_list(pinned_frame,  'pinned')

        # ── Status bar ──────────────────────────────────────────────────────
        status_frame = tk.Frame(self.root, bg='#e0e0e0', height=30)
        status_frame.pack(fill='x', side='bottom')

        self.status_label = tk.Label(status_frame, text="✅ Monitoring active",
                                    font=('Segoe UI', 9),
                                    bg='#e0e0e0', fg='#2196F3')
        self.status_label.pack(side='left', padx=10, pady=5)

        tk.Button(status_frame, text="Clear History",
                    command=self.clear_history,
                    font=('Segoe UI', 9),
                    bg='#f44336', fg='white',
                    relief='flat', cursor='hand2').pack(side='right', padx=10, pady=3)

    def create_list(self, parent, list_type):
        """Build a scrollable Listbox inside the given parent frame."""
        list_frame = tk.Frame(parent, bg='white')
        list_frame.pack(fill='both', expand=True, padx=5, pady=5)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side='right', fill='y')

        listbox = tk.Listbox(list_frame,
                            yscrollcommand=scrollbar.set,
                            font=('Consolas', 10),
                            bg='white',
                            selectmode='single',
                            activestyle='none')
        listbox.pack(fill='both', expand=True)
        scrollbar.config(command=listbox.yview)

        # Double-click copies the selected item back to the clipboard
        listbox.bind('<Double-Button-1>',
                    lambda e: self.copy_to_clipboard(list_type))
        # Right-click opens the context menu
        listbox.bind('<Button-3>',
                    lambda e: self.show_context_menu(e, list_type))

        if list_type == 'history':
            self.history_listbox = listbox
        else:
            self.pinned_listbox = listbox

        self.refresh_list(list_type)

    def refresh_list(self, list_type):
        """Reload all entries into the specified listbox."""
        listbox = self.history_listbox if list_type == 'history' else self.pinned_listbox
        data    = self.history         if list_type == 'history' else self.pinned

        listbox.delete(0, 'end')

        for item in data:
            # Truncate long text for display
            text = item['text'][:100]
            if len(item['text']) > 100:
                text += '...'
            timestamp = datetime.fromisoformat(item['timestamp']).strftime('%H:%M:%S')
            listbox.insert('end', f"[{timestamp}] {text}")

    def filter_items(self, *args):
        """Filter the history list in real time as the user types in the search box."""
        search_text = self.search_var.get().lower()

        self.history_listbox.delete(0, 'end')

        for item in self.history:
            if search_text in item['text'].lower():
                text = item['text'][:100]
                if len(item['text']) > 100:
                    text += '...'
                timestamp = datetime.fromisoformat(item['timestamp']).strftime('%H:%M:%S')
                self.history_listbox.insert('end', f"[{timestamp}] {text}")

    def monitor_clipboard(self):
        """Poll the system clipboard every 0.5 s and record new entries."""
        while self.monitoring:
            try:
                current = pyperclip.paste()

                if current and current != self.last_clipboard:
                    self.last_clipboard = current

                    item = {
                        'text':      current,
                        'timestamp': datetime.now().isoformat()
                    }

                    # Skip duplicates already present in history
                    if not any(i['text'] == current for i in self.history):
                        self.history.insert(0, item)

                        # Enforce maximum history size (100 entries)
                        if len(self.history) > 100:
                            self.history = self.history[:100]

                        # Refresh the UI and autosave on the main thread
                        self.root.after(0, lambda: self.refresh_list('history'))
                        self.root.after(0, self.save_data)

            except Exception as e:
                print(f"Monitor error: {e}")

            time.sleep(0.5)

    def copy_to_clipboard(self, list_type):
        """Copy the selected item's full text back to the system clipboard."""
        listbox = self.history_listbox if list_type == 'history' else self.pinned_listbox
        data    = self.history         if list_type == 'history' else self.pinned

        selection = listbox.curselection()
        if selection:
            index = selection[0]
            if index < len(data):
                pyperclip.copy(data[index]['text'])
                self.status_label.config(text="Copied to clipboard!")
                self.root.after(2000, lambda: self.status_label.config(
                    text="Monitoring active"))

    def show_context_menu(self, event, list_type):
        """Display a right-click context menu for the item under the cursor."""
        listbox = self.history_listbox if list_type == 'history' else self.pinned_listbox

        listbox.selection_clear(0, 'end')
        index = listbox.nearest(event.y)
        listbox.selection_set(index)

        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Copy",
                        command=lambda: self.copy_to_clipboard(list_type))

        if list_type == 'history':
            menu.add_command(label="Pin",
                            command=lambda: self.pin_item(index))
            menu.add_command(label="Delete",
                            command=lambda: self.delete_item(index, list_type))
        else:
            menu.add_command(label="Unpin",
                            command=lambda: self.unpin_item(index))

        menu.post(event.x_root, event.y_root)

    def pin_item(self, index):
        """Move a history entry to the Pinned tab (no duplicates allowed)."""
        if index < len(self.history):
            item = self.history[index]
            if not any(i['text'] == item['text'] for i in self.pinned):
                self.pinned.append(item)
                self.refresh_list('pinned')
                self.save_data()
                self.status_label.config(text="Item pinned!")
                self.root.after(2000, lambda: self.status_label.config(
                    text="Monitoring active"))

    def unpin_item(self, index):
        """Remove an entry from the Pinned tab."""
        if index < len(self.pinned):
            self.pinned.pop(index)
            self.refresh_list('pinned')
            self.save_data()

    def delete_item(self, index, list_type):
        """Permanently delete a history entry."""
        if list_type == 'history' and index < len(self.history):
            self.history.pop(index)
            self.refresh_list('history')
            self.save_data()

    def clear_history(self):
        """Wipe all history after user confirmation (pinned items are preserved)."""
        if messagebox.askyesno("Confirm",
                                "Are you sure you want to clear all history?\n"
                                "Pinned items will not be affected."):
            self.history = []
            self.refresh_list('history')
            self.save_data()
            self.status_label.config(text="History cleared")
            self.root.after(2000, lambda: self.status_label.config(
                text="Monitoring active"))

    def save_data(self):
        """Persist history and pinned items to disk as JSON."""
        try:
            data = {'history': self.history, 'pinned': self.pinned}
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"Save error: {e}")

    def load_data(self):
        """Load history and pinned items from disk, or start fresh on failure."""
        try:
            if self.data_file.exists():
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.history = data.get('history', [])
                    self.pinned  = data.get('pinned',  [])
        except Exception as e:
            print(f"Load error: {e}")
            self.history = []
            self.pinned  = []

    def on_closing(self):
        """Gracefully stop the monitor thread, save data, and exit."""
        self.monitoring = False
        self.save_data()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ClipboardManager(root)
    root.mainloop()


if __name__ == '__main__':
    main()