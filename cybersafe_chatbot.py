import math
import datetime
from collections import Counter
import tkinter as tk
from tkinter import font as tkfont


# ---------- Lightweight stopwords ----------
STOPWORDS = {
    "a","an","the","and","or","but","if","then","so","of","at","by","for","with",
    "about","against","between","into","through","during","before","after","above",
    "below","to","from","up","down","in","out","on","off","over","under","again",
    "further","is","am","are","was","were","be","been","being","have","has","had",
    "do","does","did","doing","will","would","should","could","can","may","might",
    "i","me","my","we","our","you","your","he","she","it","its","they","them",
    "this","that","these","those","what","which","who","whom","how","why","when",
    "where","not","no","nor","as","than","too","very","just","also","there","here",
}


# ---------- FAQ Dataset ----------
FAQS = [
    {
        "q": "What should I do if my account is hacked?",
        "keywords": "hacked account compromised stolen broken into someone accessed login",
        "a": ("😱 If your account is hacked:\n"
              "1. Immediately reset your password from a safe device.\n"
              "2. Enable two-factor authentication (2FA).\n"
              "3. Log out of all active sessions.\n"
              "4. Check recent activity & connected apps.\n"
              "5. Report it to the platform's support team. 💖")
    },
    {
        "q": "How do I deal with suspicious links?",
        "keywords": "suspicious link url click unknown shady weird message",
        "a": ("🔗 Never click suspicious links!\n"
              "• Hover to preview the URL before clicking.\n"
              "• Check for misspellings (g00gle.com, faceb00k.net).\n"
              "• Don't open links from unknown senders.\n"
              "• Use a link scanner like VirusTotal if unsure. 🛡️")
    },
    {
        "q": "Is public WiFi safe to use?",
        "keywords": "public wifi cafe airport hotel network open hotspot",
        "a": ("📶 Public WiFi is risky!\n"
              "• Avoid logging into banking or sensitive accounts.\n"
              "• Always use a trusted VPN.\n"
              "• Make sure websites use HTTPS 🔒.\n"
              "• Turn off auto-connect & file sharing. ✨")
    },
    {
        "q": "How can I keep my passwords safe?",
        "keywords": "password safety strong secure manager protect credentials",
        "a": ("🔐 Password tips:\n"
              "• Use 12+ characters with letters, numbers & symbols.\n"
              "• Never reuse passwords across sites.\n"
              "• Use a password manager (Bitwarden, 1Password).\n"
              "• Enable 2FA wherever possible. 💪")
    },
    {
        "q": "What is an OTP scam and how to avoid it?",
        "keywords": "otp one time password scam share code verification sms",
        "a": ("📲 OTP scams trick you into sharing your one-time code.\n"
              "• NEVER share OTPs with ANYONE — not even 'support'.\n"
              "• Banks & companies will never ask for it.\n"
              "• If pressured, hang up immediately.\n"
              "• Report the number to cybercrime authorities. 🚨")
    },
    {
        "q": "How do I identify phishing emails?",
        "keywords": "phishing email fake spam fraud sender attachment scam mail",
        "a": ("📧 Phishing email red flags:\n"
              "• Urgent or threatening language ('Act now!').\n"
              "• Sender address looks slightly off.\n"
              "• Generic greetings ('Dear Customer').\n"
              "• Unexpected attachments or links.\n"
              "• Asks for passwords or personal info. ❌")
    },
    {
        "q": "How do I know if my phone has a virus?",
        "keywords": "phone virus malware infected slow battery ads pop-up mobile",
        "a": ("📱 Signs your phone may have a virus:\n"
              "• Sudden battery drain or overheating.\n"
              "• Unknown apps appearing.\n"
              "• Pop-up ads everywhere.\n"
              "• Data usage spikes.\n"
              "Fix: uninstall suspicious apps, run a trusted antivirus, "
              "or factory reset as last resort. 🧹")
    },
    {
        "q": "How should I handle scam calls?",
        "keywords": "scam call fraud caller fake police bank kyc telephone",
        "a": ("☎️ Scam call survival kit:\n"
              "• Don't share personal info, OTPs, or bank details.\n"
              "• Hang up if they create panic or urgency.\n"
              "• Verify by calling the official number yourself.\n"
              "• Block & report the number. 🚫")
    },
    {
        "q": "How do I safely log out from public computers?",
        "keywords": "public computer logout library cafe cyber shared device sign out",
        "a": ("💻 On public computers:\n"
              "• Always use Incognito / Private browsing.\n"
              "• Log out of every account before leaving.\n"
              "• Clear browsing history, cookies & cache.\n"
              "• Never check 'Remember me'.\n"
              "• Avoid logging into banking sites entirely. 🔓")
    },
]

SUGGESTIONS = [
    "My account got hacked!",
    "Is public WiFi safe?",
    "How to spot phishing emails?",
    "What is an OTP scam?",
]


# ---------- Preprocessing (no regex) ----------
def tokenize(text: str) -> list:
    """Lowercase, strip punctuation, drop stopwords — pure Python, no regex."""
    text = text.lower()
    cleaned = []
    for ch in text:
        cleaned.append(ch if (ch.isalnum() or ch == " ") else " ")
    tokens = "".join(cleaned).split()
    return [t for t in tokens if len(t) > 1 and t not in STOPWORDS]


# ---------- Lightweight TF-IDF ----------
def _build_index(docs):
    """Compute IDF and TF-IDF vectors for each document."""
    N = len(docs)
    df = Counter()
    for d in docs:
        for term in set(d):
            df[term] += 1
    idf = {t: math.log((N + 1) / (c + 1)) + 1 for t, c in df.items()}

    vectors = []
    for d in docs:
        tf = Counter(d)
        total = sum(tf.values()) or 1
        vec = {t: (count / total) * idf.get(t, 0.0) for t, count in tf.items()}
        vectors.append(vec)
    return idf, vectors


def _vectorize(tokens, idf):
    tf = Counter(tokens)
    total = sum(tf.values()) or 1
    return {t: (c / total) * idf.get(t, 0.0) for t, c in tf.items() if t in idf}


def _cosine(a: dict, b: dict) -> float:
    if not a or not b:
        return 0.0
    small, large = (a, b) if len(a) < len(b) else (b, a)
    dot = sum(v * large.get(t, 0.0) for t, v in small.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


CORPUS_TOKENS = [tokenize(f["q"] + " " + f["keywords"]) for f in FAQS]
IDF, FAQ_VECTORS = _build_index(CORPUS_TOKENS)


def get_response(user_input: str) -> str:
    user_input_lower = user_input.lower()
    tokens = tokenize(user_input)

    # 🚪 Exit first
    if any(word in tokens for word in ["bye", "exit", "quit"]):
        return "Goodbye! Stay safe online 💖✨"

    # 🚨 PRIORITY: real cybersecurity topics (THIS fixes your phishing issue)
    if "phishing" in user_input_lower:
        for faq in FAQS:
            if "phishing" in faq["keywords"]:
                return faq["a"]

    if "otp" in user_input_lower:
        for faq in FAQS:
            if "otp" in faq["keywords"]:
                return faq["a"]

    if any(word in user_input_lower for word in ["hacked", "compromised"]):
        for faq in FAQS:
            if "hacked" in faq["keywords"]:
                return faq["a"]

    # ❓ Help AFTER real topics
    if "help" in tokens:
        return ("Heyy! I can help with OTP scams, phishing, hacked accounts, "
                "public WiFi, passwords, and more! 🛡️✨\n"
                "What do you need help with? 😊")

    # 👋 Greeting LAST (so it doesn't override everything)
    if any(word in tokens for word in ["hi", "hello", "hey"]):
        return "Hey there! 😊 How can I help you stay safe online? 💖"

    # 🤖 TF-IDF fallback (your original system)
    tokens = tokenize(user_input)
    if not tokens:
        return "Hmm, I didn't catch that 🤔. Try asking about OTPs, phishing, or hacked accounts!"

    qv = _vectorize(tokens, IDF)
    sims = [_cosine(qv, fv) for fv in FAQ_VECTORS]
    best = max(range(len(sims)), key=lambda i: sims[i])

    if sims[best] < 0.10:  # slightly lowered threshold
        return ("Sorry, I didn't understand 😅\n"
                "Try asking about: OTP scams, phishing, hacked accounts, "
                "public WiFi, passwords, or scam calls. 💖")

    return FAQS[best]["a"]

# ---------- UI ----------
PALETTE = {
    "bg":           "#FFF0F6",
    "bg_alt":       "#FBE4F0",
    "panel":        "#FFFFFF",
    "header_top":   "#FFC8DD",
    "header_mid":   "#FFAFCC",
    "header_bot":   "#CDB4DB",
    "header_text":  "#4A2840",
    "user_bubble":  "#C8B6FF",
    "user_text":    "#1F1640",
    "user_avatar":  "#A084E8",
    "bot_bubble":   "#FFE0EC",
    "bot_text":     "#3D2B3D",
    "bot_avatar":   "#FF8FB1",
    "accent":       "#A084E8",
    "accent_dark":  "#6C4AB6",
    "accent_soft":  "#E0D4FA",
    "muted":        "#9A8AA0",
    "chip_bg":      "#FFFFFF",
    "chip_border":  "#F2D5E4",
    "input_bg":     "#FFFFFF",
    "input_border": "#F0D5E5",
    "danger":       "#FF8FA3",
    "success":      "#7BD389",
    "shadow":       "#F4D7E5",
}

FONT_FAMILY = "Segoe UI"


# ---------- Rounded-rect helpers ----------
def _round_rect(canvas, x1, y1, x2, y2, r, **kw):
    pts = [
        x1+r, y1,  x2-r, y1,  x2, y1,
        x2, y1+r,  x2, y2-r,  x2, y2,
        x2-r, y2,  x1+r, y2,  x1, y2,
        x1, y2-r,  x1, y1+r,  x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


def _circle(canvas, cx, cy, r, **kw):
    return canvas.create_oval(cx-r, cy-r, cx+r, cy+r, **kw)


class ChatApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("🌸 CyberSafe — Your Online Safety Buddy 💖")
        root.geometry("620x780")
        root.minsize(520, 640)
        root.configure(bg=PALETTE["bg"])

        self.f_header = tkfont.Font(family=FONT_FAMILY, size=17, weight="bold")
        self.f_sub    = tkfont.Font(family=FONT_FAMILY, size=10)
        self.f_msg    = tkfont.Font(family=FONT_FAMILY, size=11)
        self.f_time   = tkfont.Font(family=FONT_FAMILY, size=8)
        self.f_btn    = tkfont.Font(family=FONT_FAMILY, size=10, weight="bold")
        self.f_chip   = tkfont.Font(family=FONT_FAMILY, size=10)
        self.f_avatar = tkfont.Font(family=FONT_FAMILY, size=14)
        self.f_footer = tkfont.Font(family=FONT_FAMILY, size=9)

        self._build_header()
        self._build_chat_area()
        self._build_input_area()
        self._build_footer()

        self.placeholder = "  Ask me anything about staying safe online…  ✨"
        self._set_placeholder()

        root.bind("<Return>", lambda e: self.send_message())
        self._welcome()
        self._pulse_heart()

    # ----- Header -----
    def _build_header(self):
        H = 110
        self.header_canvas = tk.Canvas(self.root, height=H,
                                       bg=PALETTE["header_top"],
                                       highlightthickness=0, bd=0)
        self.header_canvas.pack(fill="x")

        def _draw_header(_=None):
            c = self.header_canvas
            c.delete("all")
            w = c.winfo_width() or 620
            c.create_rectangle(0, 0, w, H, fill=PALETTE["header_top"], outline="")
            sparkles = [(40, 22, "✦"), (95, 80, "✧"), (w-60, 30, "✦"),
                        (w-110, 78, "✧"), (180, 14, "·"), (w-200, 90, "·")]
            for x, y, ch in sparkles:
                c.create_text(x, y, text=ch, fill="#FFFFFF",
                              font=tkfont.Font(family=FONT_FAMILY, size=12))

            _circle(c, 44, H//2, 24, fill="#FFFFFF", outline="")
            self.heart_id = c.create_text(44, H//2, text="💖",
                                          font=tkfont.Font(family=FONT_FAMILY, size=18))

            c.create_text(82, H//2 - 12, anchor="w",
                          text="CyberSafe Assistant",
                          fill=PALETTE["header_text"], font=self.f_header)
            c.create_text(82, H//2 + 12, anchor="w",
                          text="Your friendly online-safety buddy  ✨",
                          fill=PALETTE["header_text"], font=self.f_sub)

        self.header_canvas.bind("<Configure>", _draw_header)

        clear = tk.Button(self.root, text="✦ Clear", command=self.clear_chat,
                          bg=PALETTE["danger"], fg="white",
                          font=self.f_btn, relief="flat",
                          activebackground="#FF6F91", activeforeground="white",
                          padx=14, pady=6, cursor="hand2", bd=0)
        clear.place(in_=self.header_canvas, relx=0.97, rely=0.15, anchor="ne")

    def _pulse_heart(self):
        if not hasattr(self, "_pulse_big"):
            self._pulse_big = True
        size = 20 if self._pulse_big else 17
        try:
            self.header_canvas.itemconfigure(
                self.heart_id,
                font=tkfont.Font(family=FONT_FAMILY, size=size))
        except Exception:
            pass
        self._pulse_big = not self._pulse_big
        self.root.after(700, self._pulse_heart)

    # ----- Chat area -----
    def _build_chat_area(self):
        wrap = tk.Frame(self.root, bg=PALETTE["bg"])
        wrap.pack(fill="both", expand=True, padx=18, pady=(14, 8))

        self.canvas = tk.Canvas(wrap, bg=PALETTE["bg"], highlightthickness=0)
        scroll = tk.Scrollbar(wrap, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.msg_frame = tk.Frame(self.canvas, bg=PALETTE["bg"])
        self.msg_window = self.canvas.create_window((0, 0), window=self.msg_frame, anchor="nw")

        self.msg_frame.bind("<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
            lambda e: self.canvas.itemconfig(self.msg_window, width=e.width))

        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll(1, "units"))

    # ----- Input area -----
    def _build_input_area(self):
        hint = tk.Label(self.root, text="✨  Try asking…",
                        font=tkfont.Font(family=FONT_FAMILY, size=9, weight="bold"),
                        bg=PALETTE["bg"], fg=PALETTE["accent_dark"])
        hint.pack(anchor="w", padx=22, pady=(0, 2))

        self.chips_frame = tk.Frame(self.root, bg=PALETTE["bg"])
        self.chips_frame.pack(fill="x", padx=18, pady=(0, 6))
        emojis = ["🚨", "📶", "📧", "📲"]
        for s, em in zip(SUGGESTIONS, emojis):
            wrap = tk.Frame(self.chips_frame, bg=PALETTE["chip_border"])
            wrap.pack(side="left", padx=4, pady=4)
            b = tk.Button(wrap, text=f"{em}  {s}", font=self.f_chip,
                          bg=PALETTE["chip_bg"], fg=PALETTE["accent_dark"],
                          relief="flat", bd=0, padx=14, pady=7,
                          activebackground=PALETTE["bot_bubble"],
                          activeforeground=PALETTE["accent_dark"],
                          cursor="hand2",
                          command=lambda t=s: self._send_suggestion(t))
            b.pack(padx=1, pady=1)
            b.bind("<Enter>", lambda e, btn=b: btn.config(bg=PALETTE["bot_bubble"]))
            b.bind("<Leave>", lambda e, btn=b: btn.config(bg=PALETTE["chip_bg"]))

        bar = tk.Frame(self.root, bg=PALETTE["bg"])
        bar.pack(fill="x", padx=18, pady=(4, 6))

        entry_card = tk.Frame(bar, bg=PALETTE["input_border"])
        entry_card.pack(side="left", fill="x", expand=True)

        entry_wrap = tk.Frame(entry_card, bg=PALETTE["input_bg"])
        entry_wrap.pack(fill="both", expand=True, padx=1, pady=1)

        self.entry = tk.Entry(entry_wrap, font=self.f_msg,
                              bg=PALETTE["input_bg"], fg=PALETTE["muted"],
                              insertbackground=PALETTE["accent"],
                              relief="flat", bd=0)
        self.entry.pack(fill="x", expand=True, padx=14, pady=12)
        self.entry.bind("<FocusIn>",  self._clear_placeholder)
        self.entry.bind("<FocusOut>", self._restore_placeholder)

        send = tk.Button(bar, text="Send  💌", command=self.send_message,
                         bg=PALETTE["accent"], fg="white",
                         font=self.f_btn, relief="flat", bd=0,
                         activebackground=PALETTE["accent_dark"],
                         activeforeground="white",
                         padx=20, pady=12, cursor="hand2")
        send.pack(side="left", padx=(10, 0))
        send.bind("<Enter>", lambda e: send.config(bg=PALETTE["accent_dark"]))
        send.bind("<Leave>", lambda e: send.config(bg=PALETTE["accent"]))

    def _build_footer(self):
        footer = tk.Label(self.root,
                          text="🌸  stay safe out there, friend  🌸",
                          bg=PALETTE["bg"], fg=PALETTE["muted"],
                          font=self.f_footer)
        footer.pack(pady=(2, 10))

    # ----- Placeholder -----
    def _set_placeholder(self):
        self.entry.delete(0, "end")
        self.entry.insert(0, self.placeholder)
        self.entry.config(fg=PALETTE["muted"])
        self._has_placeholder = True

    def _clear_placeholder(self, _=None):
        if getattr(self, "_has_placeholder", False):
            self.entry.delete(0, "end")
            self.entry.config(fg=PALETTE["user_text"])
            self._has_placeholder = False

    def _restore_placeholder(self, _=None):
        if not self.entry.get().strip():
            self._set_placeholder()

    # ----- Bubbles -----
    def _make_avatar(self, parent, sender):
        size = 36
        c = tk.Canvas(parent, width=size, height=size,
                      bg=PALETTE["bg"], highlightthickness=0, bd=0)
        if sender == "user":
            _circle(c, size//2, size//2, size//2 - 1,
                    fill=PALETTE["user_avatar"], outline="")
            c.create_text(size//2, size//2, text="🧑",
                          font=self.f_avatar, fill="white")
        else:
            _circle(c, size//2, size//2, size//2 - 1,
                    fill=PALETTE["bot_avatar"], outline="")
            c.create_text(size//2, size//2, text="🤖",
                          font=self.f_avatar, fill="white")
        return c

    def _make_bubble(self, parent, text, sender, reveal_full=True):
        is_user = sender == "user"
        bg = PALETTE["user_bubble"] if is_user else PALETTE["bot_bubble"]
        fg = PALETTE["user_text"]   if is_user else PALETTE["bot_text"]

        wraplen = 380
        padx, pady, radius = 16, 12, 18

        probe = tk.Label(parent, text=text, font=self.f_msg,
                         wraplength=wraplen, justify="left")
        probe.update_idletasks()
        tw, th = probe.winfo_reqwidth(), probe.winfo_reqheight()
        probe.destroy()

        W, H = tw + padx * 2, th + pady * 2 + 4
        c = tk.Canvas(parent, width=W, height=H,
                      bg=PALETTE["bg"], highlightthickness=0, bd=0)
        _round_rect(c, 2, 4, W, H, radius, fill=PALETTE["shadow"], outline="")
        _round_rect(c, 0, 0, W - 2, H - 4, radius, fill=bg, outline="")
        text_id = c.create_text(padx, pady, text=text if reveal_full else "",
                                font=self.f_msg, fill=fg,
                                anchor="nw", width=wraplen)
        return c, text_id

    def _add_bubble(self, text: str, sender: str):
        ts = datetime.datetime.now().strftime("%H:%M")
        is_user = sender == "user"
        prefix  = "You" if is_user else "CyberSafe"

        row = tk.Frame(self.msg_frame, bg=PALETTE["bg"])
        row.pack(fill="x", padx=6, pady=6)

        col = tk.Frame(row, bg=PALETTE["bg"])
        col.pack(side="right" if is_user else "left",
                 anchor="e" if is_user else "w")

        meta_text = f"💖 {prefix} • {ts}" if not is_user else f"{prefix} • {ts} 💌"
        tk.Label(col, text=meta_text, font=self.f_time,
                 bg=PALETTE["bg"], fg=PALETTE["muted"]
                 ).pack(anchor="e" if is_user else "w", padx=8, pady=(0, 2))

        inner = tk.Frame(col, bg=PALETTE["bg"])
        inner.pack(anchor="e" if is_user else "w")

        if is_user:
            bubble, _ = self._make_bubble(inner, text, sender)
            bubble.pack(side="left", padx=(0, 8))
            self._make_avatar(inner, sender).pack(side="left")
        else:
            self._make_avatar(inner, sender).pack(side="left")
            bubble, _ = self._make_bubble(inner, text, sender)
            bubble.pack(side="left", padx=(8, 0))

        self.root.update_idletasks()
        self.canvas.yview_moveto(1.0)

    def _welcome(self):
        msg = ("Hi there, friend!  👋✨\n"
               "I'm CyberSafe — your online-safety buddy. 💖\n\n"
               "I can help with:\n"
               "  🔐  Passwords & OTPs\n"
               "  📧  Phishing & suspicious links\n"
               "  📶  Public WiFi safety\n"
               "  📱  Phone viruses & scam calls\n"
               "  💻  Logging out of public computers\n\n"
               "Tap a suggestion below, or type your own question! 🌸")
        self._add_bubble(msg, "bot")

    # ----- Actions -----
    def _send_suggestion(self, text: str):
        self._clear_placeholder()
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self.send_message()

    def send_message(self):
        if getattr(self, "_has_placeholder", False):
            return
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._add_bubble(text, "user")
        self.root.after(350, lambda: self._type_response(get_response(text)))

    def _type_response(self, full_text: str):
        ts = datetime.datetime.now().strftime("%H:%M")
        row = tk.Frame(self.msg_frame, bg=PALETTE["bg"])
        row.pack(fill="x", padx=6, pady=6)
        col = tk.Frame(row, bg=PALETTE["bg"])
        col.pack(side="left", anchor="w")

        tk.Label(col, text=f"💖 CyberSafe • {ts}", font=self.f_time,
                 bg=PALETTE["bg"], fg=PALETTE["muted"]
                 ).pack(anchor="w", padx=8, pady=(0, 2))

        inner = tk.Frame(col, bg=PALETTE["bg"])
        inner.pack(anchor="w")
        self._make_avatar(inner, "bot").pack(side="left")
        bubble, text_id = self._make_bubble(inner, full_text, "bot",
                                            reveal_full=False)
        bubble.pack(side="left", padx=(8, 0))

        chunk = 3
        def step(i=0):
            bubble.itemconfigure(text_id, text=full_text[:i])
            self.canvas.yview_moveto(1.0)
            if i < len(full_text):
                self.root.after(14, lambda: step(i + chunk))
        step()

    def clear_chat(self):
        for w in self.msg_frame.winfo_children():
            w.destroy()
        self._welcome()


if __name__ == "__main__":
    root = tk.Tk()
    ChatApp(root)
    root.mainloop()
