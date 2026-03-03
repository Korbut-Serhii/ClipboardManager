"""
Clipboard Manager with System Tray Support
"""

import tkinter as tk
from tkinter import ttk, messagebox
import pyperclip
import json
import threading
import time
from datetime import datetime
from pathlib import Path

import pystray
from PIL import Image, ImageDraw
import keyboard


def create_tray_icon():
    img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 4, 56, 60], radius=8, fill='#2196F3')
    d.rounded_rectangle([22, 0, 42, 14], radius=5, fill='#1565C0')
    d.rounded_rectangle([24, 2, 40, 12], radius=4, fill='#2196F3')
    for y in [22, 34, 46]:
        d.rounded_rectangle([16, y, 48, y + 5], radius=2, fill='white')
    return img


class ClipboardManager:

    HOTKEY        = 'ctrl+shift+v'
    MAX_HISTORY   = 200
    POLL_INTERVAL = 0.5
    PREVIEW_LEN   = 120

    def __init__(self):
        self.data_file = Path.home() / '.clipboard_manager_data.json'
        self.history = []
        self.pinned  = []
        self.last_clip = ''
        self.running = True
        self._window_visible = False

        self.load_data()
        self._build_window()
        self._start_tray()
        self._start_monitor()
        self._register_hotkey()

    # ─── Window ─────────────────────────────────────────────────────────────
    def _build_window(self):
        self.root = tk.Tk()
        self.root.title("Clipboard Manager")
        self.root.geometry("720x540")
        self.root.configure(bg='#f5f5f5')
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)
        self._build_ui()
        self.root.withdraw()

    def _build_ui(self):
        # Header bar
        hdr = tk.Frame(self.root, bg='#1976D2', height=55)
        hdr.pack(fill='x')
        hdr.pack_propagate(False)
        tk.Label(hdr, text="Clipboard Manager",
                font=('Segoe UI', 15, 'bold'),
                bg='#1976D2', fg='white').pack(side='left', padx=16, pady=14)
        tk.Label(hdr, text=f"  {self.HOTKEY.upper()} — show / hide",
                font=('Segoe UI', 9), bg='#1976D2', fg='#BBDEFB').pack(side='right', padx=16)

        # Search bar
        sf = tk.Frame(self.root, bg='#f5f5f5')
        sf.pack(fill='x', padx=12, pady=(8, 2))
        tk.Label(sf, text="Search", font=('Segoe UI', 12), bg='#f5f5f5').pack(side='left')
        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', lambda *_: self._filter())
        tk.Entry(sf, textvariable=self.search_var,
                font=('Segoe UI', 11), relief='flat',
                bg='white', bd=1).pack(side='left', fill='x', expand=True, padx=6, ipady=4)

        # Tab notebook
        nb = ttk.Notebook(self.root)
        nb.pack(fill='both', expand=True, padx=12, pady=6)

        hist_frame = tk.Frame(nb, bg='white')
        pin_frame  = tk.Frame(nb, bg='white')
        nb.add(hist_frame, text='  History  ')
        nb.add(pin_frame,  text='  Pinned  ')

        self.history_lb = self._make_listbox(hist_frame, 'history')
        self.pinned_lb  = self._make_listbox(pin_frame,  'pinned')

        # Preview panel
        pf = tk.LabelFrame(self.root, text=' Content Preview ',
                        font=('Segoe UI', 9), bg='#f5f5f5', fg='#555')
        pf.pack(fill='x', padx=12, pady=(0, 4))
        self.preview = tk.Text(pf, height=3, wrap='word',
                            font=('Consolas', 9), bg='#fafafa',
                            relief='flat', state='disabled', fg='#333')
        self.preview.pack(fill='x', padx=4, pady=4)

        # Status bar
        sb = tk.Frame(self.root, bg='#e0e0e0')
        sb.pack(fill='x', side='bottom')
        self.status_lbl = tk.Label(sb, text='● Monitoring active',
                                font=('Segoe UI', 9), bg='#e0e0e0', fg='#2e7d32')
        self.status_lbl.pack(side='left', padx=10, pady=4)
        self.count_lbl = tk.Label(sb, text='', font=('Segoe UI', 9), bg='#e0e0e0', fg='#555')
        self.count_lbl.pack(side='left', padx=6)

        btn = dict(font=('Segoe UI', 9), relief='flat', cursor='hand2', padx=8)
        tk.Button(sb, text='Hide to Tray', command=self.hide_window,
                  bg='#78909C', fg='white', **btn).pack(side='right', pady=3, padx=4)
        tk.Button(sb, text='Clear History', command=self._clear_history,
                  bg='#e53935', fg='white', **btn).pack(side='right', pady=3)

        self._refresh('history')
        self._refresh('pinned')

    def _make_listbox(self, parent, ltype):
        frame = tk.Frame(parent, bg='white')
        frame.pack(fill='both', expand=True, padx=4, pady=4)
        sb = tk.Scrollbar(frame)
        sb.pack(side='right', fill='y')
        lb = tk.Listbox(frame, yscrollcommand=sb.set,
                        font=('Consolas', 10), bg='white',
                        selectbackground='#BBDEFB', selectforeground='#0D47A1',
                        activestyle='none', borderwidth=0, highlightthickness=0)
        lb.pack(fill='both', expand=True)
        sb.config(command=lb.yview)
        lb.bind('<<ListboxSelect>>', lambda e: self._show_preview(ltype))
        lb.bind('<Double-Button-1>',  lambda e: self._copy_item(ltype))
        lb.bind('<Button-3>',         lambda e: self._context_menu(e, ltype))
        return lb

    # ─── Data helpers ────────────────────────────────────────────────────────
    def _visible_history(self):
        q = self.search_var.get().lower()
        return [i for i in self.history if q in i['text'].lower()] if q else self.history

    def _refresh(self, ltype):
        lb   = self.history_lb if ltype == 'history' else self.pinned_lb
        data = self._visible_history() if ltype == 'history' else self.pinned
        lb.delete(0, 'end')
        for item in data:
            text    = item['text']
            preview = text[:self.PREVIEW_LEN].replace('\n', ' ').replace('\r', '')
            if len(text) > self.PREVIEW_LEN:
                preview += '…'
            ts = datetime.fromisoformat(item['timestamp']).strftime('%d.%m %H:%M')
            lb.insert('end', f"  {ts}   {preview}")
        self.count_lbl.config(text=f"Entries: {len(self.history)} / {self.MAX_HISTORY}")

    def _filter(self):
        self._refresh('history')

    def _show_preview(self, ltype):
        lb   = self.history_lb if ltype == 'history' else self.pinned_lb
        data = self._visible_history() if ltype == 'history' else self.pinned
        sel  = lb.curselection()
        if not sel or sel[0] >= len(data):
            return
        text = data[sel[0]]['text']
        self.preview.config(state='normal')
        self.preview.delete('1.0', 'end')
        self.preview.insert('1.0', text[:600])
        self.preview.config(state='disabled')

    def _copy_item(self, ltype):
        lb   = self.history_lb if ltype == 'history' else self.pinned_lb
        data = self._visible_history() if ltype == 'history' else self.pinned
        sel  = lb.curselection()
        if not sel or sel[0] >= len(data):
            return
        text = data[sel[0]]['text']
        pyperclip.copy(text)
        self.last_clip = text
        self._set_status('Copied!', '#1565C0', 2000)

    def _context_menu(self, event, ltype):
        lb   = self.history_lb if ltype == 'history' else self.pinned_lb
        data = self._visible_history() if ltype == 'history' else self.pinned
        idx  = lb.nearest(event.y)
        lb.selection_clear(0, 'end')
        lb.selection_set(idx)
        if idx >= len(data):
            return
        menu = tk.Menu(self.root, tearoff=0, font=('Segoe UI', 10))
        menu.add_command(label='Copy',   command=lambda: self._copy_item(ltype))
        if ltype == 'history':
            menu.add_command(label='Pin',    command=lambda: self._pin(idx))
            menu.add_separator()
            menu.add_command(label='Delete', command=lambda: self._delete(idx))
        else:
            menu.add_command(label='Unpin', command=lambda: self._unpin(idx))
        menu.post(event.x_root, event.y_root)

    def _pin(self, idx):
        items = self._visible_history()
        if idx >= len(items):
            return
        item = items[idx]
        if not any(p['text'] == item['text'] for p in self.pinned):
            self.pinned.append(item)
            self._refresh('pinned')
            self.save_data()
            self._set_status('Pinned!', '#6a1b9a', 2000)

    def _unpin(self, idx):
        if idx < len(self.pinned):
            self.pinned.pop(idx)
            self._refresh('pinned')
            self.save_data()

    def _delete(self, idx):
        items = self._visible_history()
        if idx < len(items):
            real = self.history.index(items[idx])
            self.history.pop(real)
            self._refresh('history')
            self.save_data()

    def _clear_history(self):
        if messagebox.askyesno('Clear History',
                            'Clear all history?\n(Pinned items will be kept)'):
            self.history.clear()
            self._refresh('history')
            self.save_data()

    def _set_status(self, text, color='#2e7d32', reset_ms=0):
        self.status_lbl.config(text=text, fg=color)
        if reset_ms:
            self.root.after(reset_ms, lambda: self.status_lbl.config(
                text='● Monitoring active', fg='#2e7d32'))

    # ─── Persistence ────────────────────────────────────────────────────────
    def save_data(self):
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump({'history': self.history, 'pinned': self.pinned},
                        f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'Save error: {e}')

    def load_data(self):
        try:
            if self.data_file.exists():
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    d = json.load(f)
                    self.history = d.get('history', [])
                    self.pinned  = d.get('pinned',  [])
        except Exception as e:
            print(f'Load error: {e}')

    # ─── Clipboard monitor ──────────────────────────────────────────────────
    def _start_monitor(self):
        threading.Thread(target=self._monitor_loop, daemon=True).start()

    def _monitor_loop(self):
        while self.running:
            try:
                current = pyperclip.paste()
                if current and current != self.last_clip:
                    self.last_clip = current
                    if not self.history or self.history[0]['text'] != current:
                        self.history.insert(0, {
                            'text': current,
                            'timestamp': datetime.now().isoformat()
                        })
                        if len(self.history) > self.MAX_HISTORY:
                            self.history = self.history[:self.MAX_HISTORY]
                        self.save_data()
                        if self._window_visible:
                            self.root.after(0, lambda: self._refresh('history'))
            except Exception as e:
                print(f'Monitor error: {e}')
            time.sleep(self.POLL_INTERVAL)

    # ─── Global hotkey ──────────────────────────────────────────────────────
    def _register_hotkey(self):
        try:
            keyboard.add_hotkey(self.HOTKEY, self._toggle_window)
        except Exception as e:
            print(f'Hotkey error: {e}')

    # ─── System tray ────────────────────────────────────────────────────────
    def _start_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem('Show',          self._show_window, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem('Clear History',  self._tray_clear),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem('Exit',            self._quit),
        )
        self.tray = pystray.Icon(
            'ClipboardManager', create_tray_icon(),
            f'Clipboard Manager\n{self.HOTKEY.upper()} — show / hide', menu)
        threading.Thread(target=self.tray.run, daemon=True).start()

    def _tray_clear(self):
        self.history.clear()
        self.save_data()
        if self._window_visible:
            self.root.after(0, lambda: self._refresh('history'))

    # ─── Show / hide ────────────────────────────────────────────────────────
    def _toggle_window(self):
        if self._window_visible:
            self.root.after(0, self.hide_window)
        else:
            self.root.after(0, self._show_window)

    def _show_window(self, *_):
        self._window_visible = True
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self._refresh('history')
        self._refresh('pinned')

    def hide_window(self, *_):
        self._window_visible = False
        self.root.withdraw()

    def _quit(self, *_):
        self.running = False
        try:
            keyboard.unhook_all()
        except Exception:
            pass
        self.save_data()
        self.tray.stop()
        self.root.after(0, self.root.destroy)

    # ─── Entry point ────────────────────────────────────────────────────────
    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    app = ClipboardManager()
    app.run()