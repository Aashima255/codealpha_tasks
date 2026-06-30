import json
import os
import random
import threading
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
from datetime import date

from deep_translator import GoogleTranslator

# Optional dependencies — app still runs if any are missing.
try:
    import pyperclip
except Exception:
    pyperclip = None

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DATA_FILE = os.path.join(os.path.expanduser("~"), ".study_buddy_translator.json")
MAX_HISTORY = 10

LANGUAGES = GoogleTranslator().get_supported_languages(as_dict=True)  # {name: code}
SOURCE_LANGUAGES = {"auto": "auto", **LANGUAGES}

THEMES = {
    "dark": {
        "bg": "#0f172a", "card": "#1e293b", "fg": "#f1f5f9",
        "muted": "#94a3b8", "accent": "#38bdf8", "accent_hover": "#0ea5e9",
        "danger": "#f87171", "ok": "#34d399", "entry_bg": "#0b1220",
    },
    "light": {
        "bg": "#f1f5f9", "card": "#ffffff", "fg": "#0f172a",
        "muted": "#475569", "accent": "#0284c7", "accent_hover": "#0369a1",
        "danger": "#dc2626", "ok": "#059669", "entry_bg": "#f8fafc",
    },
}

BEAR_MOODS = {
    "idle":      "ʕ•ᴥ•ʔ   Hi! Ready to learn a new language?",
    "thinking": "ʕ￫ᴥ￩ʔ   Hmm… let me think about that…",
    "happy":     "ʕ•ᴥ•ʔ✨  Nice translation! Keep going!",
    "excited":   "ʕノ•ᴥ•ʔノ ︵ ┻━┻   Wow! You're on fire!",
    "confused": "ʕ•ᴥ•ʔ?   Hmm, I'm not sure I understood that…",
    "sad":       "ʕ•̀ᴥ•́ʔ   Oh no, something went wrong.",
    "listening": "ʕ◉ᴥ◉ʔ   I'm listening… speak now!",
}

MOTIVATIONS = [
    "Every word you learn opens a new door. 🚪",
    "Tiny daily progress beats occasional bursts. 🌱",
    "Languages are bridges between people. 🌉",
    "Mistakes are proof that you are trying. 💪",
    "Fluency is built one sentence at a time. ✍️",
    "You're doing better than you think! ⭐",
]


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------
def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"history": [], "favorites": [], "stats": {"date": "", "words": 0}}


def save_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Could not save data:", e)


# ---------------------------------------------------------------------------
# Hover-effect button
# ---------------------------------------------------------------------------
class HoverButton(tk.Button):
    def __init__(self, master, bg, hover_bg, **kw):
        super().__init__(master, bg=bg, activebackground=hover_bg,
                         relief="flat", bd=0, cursor="hand2",
                         padx=14, pady=8, **kw)
        self._bg, self._hover = bg, hover_bg
        self.bind("<Enter>", lambda e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))

    def set_colors(self, bg, hover_bg):
        self._bg, self._hover = bg, hover_bg
        self.config(bg=bg, activebackground=hover_bg)


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------
class TranslatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🐻 Study Buddy Translator")
        self.root.geometry("980x720")
        self.root.minsize(820, 620)

        self.data = load_data()
        self._reset_daily_stats_if_needed()

        self.theme_name = "dark"
        self.theme = THEMES[self.theme_name]

        self.title_font = tkfont.Font(family="Segoe UI", size=20, weight="bold")
        self.label_font = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.text_font  = tkfont.Font(family="Segoe UI", size=12)
        self.small_font = tkfont.Font(family="Segoe UI", size=9)
        self.bear_font  = tkfont.Font(family="Consolas", size=14)

        self._build_ui()
        self._apply_theme()
        self._refresh_history()
        self._refresh_favorites()
        self._update_stats_label()
        self.set_bear("idle")

    # ---------- UI BUILD ----------
    def _build_ui(self):
        # Top bar
        self.topbar = tk.Frame(self.root)
        self.topbar.pack(fill="x", padx=16, pady=(14, 6))

        self.title_lbl = tk.Label(self.topbar, text="🐻  Study Buddy Translator",
                                  font=self.title_font)
        self.title_lbl.pack(side="left")

        self.theme_btn = HoverButton(self.topbar, bg="#334155", hover_bg="#475569",
                                     text="🌙 Dark", fg="white",
                                     font=self.label_font, command=self.toggle_theme)
        self.theme_btn.pack(side="right")

        # Bear buddy
        self.bear_card = tk.Frame(self.root, bd=0)
        self.bear_card.pack(fill="x", padx=16, pady=6)
        self.bear_lbl = tk.Label(self.bear_card, text=BEAR_MOODS["idle"],
                                 font=self.bear_font, pady=10)
        self.bear_lbl.pack()

        # Body — left = translator, right = history/favorites
        body = tk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=16, pady=8)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self.left = tk.Frame(body)
        self.left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.right = tk.Frame(body)
        self.right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        self._build_translator(self.left)
        self._build_sidebar(self.right)

        # Status bar
        self.status = tk.Label(self.root, text="Ready.", anchor="w",
                               font=self.small_font, padx=12, pady=6)
        self.status.pack(fill="x", side="bottom")

    def _build_translator(self, parent):
        # Language pickers
        lang_row = tk.Frame(parent)
        lang_row.pack(fill="x", pady=(0, 8))

        tk.Label(lang_row, text="From", font=self.label_font).grid(row=0, column=0, sticky="w")
        self.src_var = tk.StringVar(value="auto")
        self.src_box = ttk.Combobox(lang_row, textvariable=self.src_var, width=22,
                                    values=list(SOURCE_LANGUAGES.keys()), state="readonly")
        self.src_box.grid(row=1, column=0, sticky="ew", padx=(0, 6))

        self.swap_btn = HoverButton(lang_row, bg="#475569", hover_bg="#64748b",
                                    text="⇄", fg="white",
                                    font=("Segoe UI", 12, "bold"),
                                    command=self.swap_languages)
        self.swap_btn.grid(row=1, column=1, padx=4)

        tk.Label(lang_row, text="To", font=self.label_font).grid(row=0, column=2, sticky="w")
        self.tgt_var = tk.StringVar(value="spanish")
        self.tgt_box = ttk.Combobox(lang_row, textvariable=self.tgt_var, width=22,
                                    values=list(LANGUAGES.keys()), state="readonly")
        self.tgt_box.grid(row=1, column=2, sticky="ew", padx=(6, 0))

        lang_row.columnconfigure(0, weight=1)
        lang_row.columnconfigure(2, weight=1)

        # Input area
        tk.Label(parent, text="Enter text", font=self.label_font).pack(anchor="w", pady=(8, 2))
        in_frame = tk.Frame(parent)
        in_frame.pack(fill="both", expand=True)
        self.input_text = tk.Text(in_frame, height=7, font=self.text_font,
                                  wrap="word", bd=0, padx=10, pady=10)
        in_scroll = ttk.Scrollbar(in_frame, command=self.input_text.yview)
        self.input_text.config(yscrollcommand=in_scroll.set)
        self.input_text.pack(side="left", fill="both", expand=True)
        in_scroll.pack(side="right", fill="y")
        self.input_text.bind("<KeyRelease>", lambda e: self._update_counts())

        self.count_lbl = tk.Label(parent, text="0 words · 0 characters",
                                  font=self.small_font, anchor="e")
        self.count_lbl.pack(fill="x", pady=(2, 6))

        # Action buttons
        actions = tk.Frame(parent)
        actions.pack(fill="x", pady=(2, 6))

        self.translate_btn = HoverButton(actions, bg=self.theme["accent"],
                                         hover_bg=self.theme["accent_hover"],
                                         text="🌐  Translate", fg="white",
                                         font=self.label_font,
                                         command=self.translate)
        self.translate_btn.pack(side="left")

        self.clear_btn = HoverButton(actions, bg="#475569", hover_bg="#64748b",
                                     text="🧹  Clear", fg="white",
                                     font=self.label_font, command=self.clear_all)
        self.clear_btn.pack(side="left", padx=6)

        self.spinner = tk.Label(actions, text="", font=self.small_font)
        self.spinner.pack(side="right")

        # Output area
        tk.Label(parent, text="Translation", font=self.label_font).pack(anchor="w", pady=(8, 2))
        out_frame = tk.Frame(parent)
        out_frame.pack(fill="both", expand=True)
        self.output_text = tk.Text(out_frame, height=7, font=self.text_font,
                                   wrap="word", bd=0, padx=10, pady=10, state="disabled")
        out_scroll = ttk.Scrollbar(out_frame, command=self.output_text.yview)
        self.output_text.config(yscrollcommand=out_scroll.set)
        self.output_text.pack(side="left", fill="both", expand=True)
        out_scroll.pack(side="right", fill="y")

        out_actions = tk.Frame(parent)
        out_actions.pack(fill="x", pady=(6, 0))
        self.copy_btn  = HoverButton(out_actions, bg="#475569", hover_bg="#64748b",
                                     text="📋  Copy", fg="white",
                                     font=self.label_font, command=self.copy_output)
        self.fav_btn   = HoverButton(out_actions, bg="#f59e0b", hover_bg="#d97706",
                                     text="⭐  Favorite", fg="white",
                                     font=self.label_font, command=self.add_favorite)
        self.copy_btn.pack(side="left")
        self.fav_btn.pack(side="left", padx=6)

        self.stats_lbl = tk.Label(parent, text="", font=self.small_font, anchor="e")
        self.stats_lbl.pack(fill="x", pady=(8, 0))

    def _build_sidebar(self, parent):
        notebook = ttk.Notebook(parent)
        notebook.pack(fill="both", expand=True)
        self.notebook = notebook

        # History tab
        hist_tab = tk.Frame(notebook)
        notebook.add(hist_tab, text="🕘 History")
        self.history_list = tk.Listbox(hist_tab, font=self.small_font,
                                       activestyle="none", bd=0, highlightthickness=0)
        self.history_list.pack(fill="both", expand=True, padx=6, pady=6)
        self.history_list.bind("<Double-Button-1>", self._load_from_history)
        HoverButton(hist_tab, bg="#475569", hover_bg="#64748b",
                    text="Clear History", fg="white", font=self.small_font,
                    command=self.clear_history).pack(fill="x", padx=6, pady=(0, 6))

        # Favorites tab
        fav_tab = tk.Frame(notebook)
        notebook.add(fav_tab, text="⭐ Favorites")
        self.fav_list = tk.Listbox(fav_tab, font=self.small_font,
                                   activestyle="none", bd=0, highlightthickness=0)
        self.fav_list.pack(fill="both", expand=True, padx=6, pady=6)
        self.fav_list.bind("<Double-Button-1>", self._load_from_favorites)
        HoverButton(fav_tab, bg="#475569", hover_bg="#64748b",
                    text="Remove Selected", fg="white", font=self.small_font,
                    command=self.remove_favorite).pack(fill="x", padx=6, pady=(0, 6))

        # Motivation tab
        motiv_tab = tk.Frame(notebook)
        notebook.add(motiv_tab, text="💡 Tip")
        self.motiv_lbl = tk.Label(motiv_tab, text=random.choice(MOTIVATIONS),
                                  wraplength=280, font=("Segoe UI", 11, "italic"),
                                  pady=20, padx=14, justify="center")
        self.motiv_lbl.pack(fill="both", expand=True)
        HoverButton(motiv_tab, bg="#475569", hover_bg="#64748b",
                    text="New Tip", fg="white", font=self.small_font,
                    command=self.new_motivation).pack(fill="x", padx=6, pady=(0, 6))

    # ---------- THEME ----------
    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self.theme = THEMES[self.theme_name]
        self.theme_btn.config(text="☀️ Light" if self.theme_name == "dark" else "🌙 Dark")
        self._apply_theme()

    def _apply_theme(self):
        t = self.theme
        self.root.config(bg=t["bg"])
        for w in (self.topbar, self.bear_card, self.left, self.right):
            w.config(bg=t["bg"])
        self.title_lbl.config(bg=t["bg"], fg=t["fg"])
        self.bear_lbl.config(bg=t["card"], fg=t["fg"])
        self.bear_card.config(bg=t["card"])
        self.status.config(bg=t["card"], fg=t["muted"])

        for lbl in (self.count_lbl, self.stats_lbl, self.motiv_lbl):
            lbl.config(bg=t["bg"] if lbl is not self.motiv_lbl else t["card"], fg=t["muted"])

        for txt in (self.input_text, self.output_text):
            txt.config(bg=t["entry_bg"], fg=t["fg"], insertbackground=t["fg"],
                       selectbackground=t["accent"])

        for lst in (self.history_list, self.fav_list):
            lst.config(bg=t["entry_bg"], fg=t["fg"],
                       selectbackground=t["accent"], selectforeground="white")

        # All frames inside left/right
        def repaint(widget):
            for child in widget.winfo_children():
                if isinstance(child, tk.Frame):
                    child.config(bg=t["bg"])
                    repaint(child)
                elif isinstance(child, tk.Label) and child not in (
                        self.bear_lbl, self.status, self.motiv_lbl):
                    try: child.config(bg=t["bg"], fg=t["fg"])
                    except tk.TclError: pass
        repaint(self.left)
        repaint(self.right)

        self.translate_btn.set_colors(t["accent"], t["accent_hover"])

    # ---------- BEAR ----------
    def set_bear(self, mood):
        self.bear_lbl.config(text=BEAR_MOODS.get(mood, BEAR_MOODS["idle"]))

    # ---------- TRANSLATION ----------
    def translate(self):
        text = self.input_text.get("1.0", "end").strip()
        if not text:
            self.set_bear("confused")
            messagebox.showinfo("Empty", "Please enter some text to translate.")
            return

        src_name = self.src_var.get()
        tgt_name = self.tgt_var.get()
        src = SOURCE_LANGUAGES.get(src_name, "auto")
        tgt = LANGUAGES.get(tgt_name)
        if not tgt:
            messagebox.showwarning("Pick a language", "Please choose a target language.")
            return

        self.set_bear("thinking")
        self._set_busy(True, "Translating…")
        threading.Thread(target=self._do_translate,
                         args=(text, src, tgt, tgt_name), daemon=True).start()

    def _do_translate(self, text, src, tgt, tgt_name):
        try:
            result = GoogleTranslator(source=src, target=tgt).translate(text)
            self.root.after(0, self._on_translation_success, text, result, tgt_name)
        except Exception as e:
            self.root.after(0, self._on_translation_error, e)

    def _on_translation_success(self, text, result, tgt_name):
        self._set_busy(False, "Done ✓")
        self.output_text.config(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", result or "")
        self.output_text.config(state="disabled")

        word_count = len(text.split())
        self.data["stats"]["words"] += word_count
        self._update_stats_label()

        entry = {"src": text, "dst": result, "lang": tgt_name}
        self.data["history"].insert(0, entry)
        self.data["history"] = self.data["history"][:MAX_HISTORY]
        save_data(self.data)
        self._refresh_history()

        self.set_bear("excited" if word_count > 5 else "happy")

    def _on_translation_error(self, err):
        self._set_busy(False, "Error")
        self.set_bear("sad")
        messagebox.showerror("Translation failed",
                             f"Could not translate.\n\n{err}\n\nCheck your internet connection.")

    def _set_busy(self, busy, status_text=""):
        self.translate_btn.config(state="disabled" if busy else "normal")
        self.spinner.config(text="⏳ working…" if busy else "")
        self.status.config(text=status_text or "Ready.")

    # ---------- ACTIONS ----------
    def swap_languages(self):
        s, t = self.src_var.get(), self.tgt_var.get()
        if s == "auto":
            messagebox.showinfo("Swap", "Pick a specific source language to swap.")
            return
        self.src_var.set(t)
        self.tgt_var.set(s)

        in_txt = self.input_text.get("1.0", "end").strip()
        out_txt = self.output_text.get("1.0", "end").strip()
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", out_txt)
        self.output_text.config(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", in_txt)
        self.output_text.config(state="disabled")
        self._update_counts()

    def clear_all(self):
        self.input_text.delete("1.0", "end")
        self.output_text.config(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.config(state="disabled")
        self._update_counts()
        self.set_bear("idle")
        self.status.config(text="Cleared.")

    def copy_output(self):
        text = self.output_text.get("1.0", "end").strip()
        if not text:
            return
        if pyperclip:
            pyperclip.copy(text)
        else:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
        self.status.config(text="Copied to clipboard 📋")

    # ---------- HISTORY / FAVORITES ----------
    def _refresh_history(self):
        self.history_list.delete(0, "end")
        for h in self.data["history"]:
            snippet = h["src"][:40].replace("\n", " ")
            self.history_list.insert("end", f"[{h['lang'][:3]}] {snippet}")

    def _refresh_favorites(self):
        self.fav_list.delete(0, "end")
        for f in self.data["favorites"]:
            snippet = f["src"][:40].replace("\n", " ")
            self.fav_list.insert("end", f"[{f['lang'][:3]}] {snippet}")

    def _load_from_history(self, _evt):
        idx = self.history_list.curselection()
        if not idx: return
        self._load_entry(self.data["history"][idx[0]])

    def _load_from_favorites(self, _evt):
        idx = self.fav_list.curselection()
        if not idx: return
        self._load_entry(self.data["favorites"][idx[0]])

    def _load_entry(self, entry):
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", entry["src"])
        self.output_text.config(state="normal")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", entry["dst"])
        self.output_text.config(state="disabled")
        self.tgt_var.set(entry["lang"])
        self._update_counts()
        self.set_bear("happy")

    def add_favorite(self):
        src = self.input_text.get("1.0", "end").strip()
        dst = self.output_text.get("1.0", "end").strip()
        if not src or not dst:
            return
        entry = {"src": src, "dst": dst, "lang": self.tgt_var.get()}
        if entry not in self.data["favorites"]:
            self.data["favorites"].insert(0, entry)
            save_data(self.data)
            self._refresh_favorites()
            self.status.config(text="Added to favorites ⭐")

    def remove_favorite(self):
        idx = self.fav_list.curselection()
        if not idx: return
        del self.data["favorites"][idx[0]]
        save_data(self.data)
        self._refresh_favorites()

    def clear_history(self):
        if messagebox.askyesno("Clear", "Clear all translation history?"):
            self.data["history"] = []
            save_data(self.data)
            self._refresh_history()

    # ---------- MISC ----------
    def _update_counts(self):
        text = self.input_text.get("1.0", "end").strip()
        words = len(text.split()) if text else 0
        chars = len(text)
        self.count_lbl.config(text=f"{words} words · {chars} characters")

    def _update_stats_label(self):
        w = self.data["stats"]["words"]
        emoji = "🎉" if w >= 10 else "🌱"
        self.stats_lbl.config(text=f"{emoji}  You've translated {w} words today!")

    def _reset_daily_stats_if_needed(self):
        today = date.today().isoformat()
        if self.data["stats"].get("date") != today:
            self.data["stats"] = {"date": today, "words": 0}
            save_data(self.data)

    def new_motivation(self):
        self.motiv_lbl.config(text=random.choice(MOTIVATIONS))


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = TranslatorApp(root)
    root.mainloop()