import json
import tkinter as tk


BG, CARD, TEXT, MUTED, WHITE = "#080808","#202020","#f7f7f7","#aaaaaa","#ffffff"
DEFAULTS = dict(mic=True, speak=True, text_replies=True, continuous=True, scout=True, beep=True, dismiss=True, delay=18)


class Panel:
    def __init__(self, root, rect, path, submit, change, status, restart, dashboard=None, clear_history=None):
        self.clear_history = clear_history
        self.root, self.path, self.change = root, path, change
        self.options = DEFAULTS.copy()
        try:
            data = json.loads(path.read_text())
            for k,v in DEFAULTS.items():
                if isinstance(data,dict) and type(data.get(k)) is type(v):
                    self.options[k] = data[k]
        except (OSError,ValueError):
            pass
        self.options["delay"] = max(5,min(45,self.options["delay"]))
        root.withdraw()
        root.overrideredirect(True)
        root.configure(bg="#393939",padx=1,pady=1)
        root.attributes("-topmost",True)
        self.rect = rect
        self.resize(False)
        body = tk.Frame(root,bg=BG,padx=10,pady=8)
        body.pack(fill="both",expand=True)
        top = tk.Frame(body,bg=BG)
        top.pack(fill="x")

        def button(parent, text, fn, accent=False):
            return tk.Button(parent,text=text,command=fn,font=("Segoe UI",-13,"bold"),
                relief="flat",bd=0,padx=7,pady=3,cursor="hand2",bg=WHITE if accent else CARD,
                fg=BG if accent else TEXT,activebackground="#bbbbbb",activeforeground=BG)
        if dashboard:
            self.dashboard = button(top,"Dashboard",dashboard)
            self.dashboard.pack(side="left")
        else:
            tk.Label(top,text="Bablu",font=("Segoe UI",-17,"bold"),fg=WHITE,bg=BG).pack(side="left")
        button(top,"×",root.withdraw).pack(side="right")
        self.switch = button(top,"Settings",self.toggle)
        self.switch.pack(side="right",padx=4)
        self.restart = button(top,"Restart",restart,True)
        self.restart.pack(side="right")
        tk.Label(body,textvariable=status,bg=BG,fg=MUTED,font=("Segoe UI",-13),anchor="w").pack(fill="x",pady=(1,4))
        self.chat = tk.Frame(body,bg=BG)
        self.chat.pack(fill="both",expand=True)
        line = tk.Frame(self.chat,bg=CARD)
        line.pack(side="bottom",fill="x",pady=(5,0))
        self.entry = tk.Entry(line,bg=CARD,fg=TEXT,insertbackground=WHITE,relief="flat",font=("Segoe UI",-14))
        def send():
            text = self.entry.get().strip()
            if text:
                self.entry.delete(0,"end")
                submit(text)
        button(line,"Send",send,True).pack(side="right")
        self.entry.pack(side="left",fill="x",expand=True,padx=9,ipady=4)
        self.entry.bind("<Return>",lambda e:send())
        self.history = tk.Text(self.chat,bg=BG,fg=TEXT,relief="flat",wrap="word",padx=2,pady=3,
                                    font=("Segoe UI",-13),state="disabled",height=2,width=20,highlightthickness=0)
        self.history.pack(fill="both",expand=True)
        self.history.tag_configure("user",foreground=MUTED)
        self.log("Ask me anything.")
        self.settings = tk.Frame(body,bg=BG)
        self.vars = {}
        for key,label in (("mic","Listen for Hey Bablu"),("continuous","Keep listening after wake"),("speak","Speak replies"),("text_replies","Show replies above Bablu"),("scout","Show animated UFO helper"),("beep","Beep when I wake Bablu"),
                          ("dismiss","Hide panel when I click away")):
            var = self.vars[key] = tk.BooleanVar(value=self.options[key])
            tk.Checkbutton(self.settings,text=label,variable=var,bg=BG,fg=TEXT,selectcolor=CARD,
                activebackground=BG,activeforeground=WHITE,font=("Segoe UI",-13),anchor="w",
                command=lambda k=key:self.save(k,self.vars[k].get())).pack(fill="x",pady=1)
        tk.Scale(self.settings,from_=5,to=45,font=("Segoe UI",-12),label="Single-command timeout (seconds)",orient="horizontal",
                 bg=BG,fg=TEXT,troughcolor=CARD,highlightthickness=0,variable=self.delay_var(),
                 command=lambda n:self.save("delay",int(n))).pack(fill="x")
        button(self.settings,"Clear conversation",self.clear).pack(anchor="w",pady=6)
        root.bind("<Escape>",lambda e:root.withdraw())
        root.bind("<FocusOut>",lambda e:root.after(140,self.blur))
        root.protocol("WM_DELETE_WINDOW",root.withdraw)

    def resize(self, settings):
        h = 378 if settings else 188
        self.root.geometry(f"292x{h}+{max(0,self.rect.right-402)}+{max(0,self.rect.bottom-h-8)}")

    def delay_var(self):
        self.delay = tk.IntVar(value=self.options["delay"])
        return self.delay

    def save(self,key,value):
        self.options[key] = value
        self.change(key,value)
        try:
            self.path.write_text(json.dumps(self.options))
        except OSError:
            self.log("Could not save settings for the next launch.")

    def blur(self):
        focus = self.root.focus_displayof()
        outside = focus is None or focus.winfo_toplevel() != self.root
        if self.options["dismiss"] and outside and not self.root.grab_current():
            self.root.withdraw()

    def open(self):
        if self.settings.winfo_manager():
            self.toggle()
        self.root.deiconify()
        self.root.lift()
        self.entry.focus_force()

    def toggle(self):
        back = bool(self.settings.winfo_manager())
        (self.settings if back else self.chat).pack_forget()
        (self.chat if back else self.settings).pack(fill="both",expand=True)
        self.resize(not back)
        self.switch.configure(text="Settings" if back else "Back")
        if back:
            self.entry.focus_set()

    def clear(self):
        if self.clear_history:
            self.clear_history()
        self.history.configure(state="normal")
        self.history.delete("1.0","end")
        self.history.configure(state="disabled")

    def log(self,text):
        self.history.configure(state="normal")
        self.history.insert("end",str(text)+"\n","user" if str(text).startswith("You  /") else "")
        self.history.see("end")
        self.history.configure(state="disabled")
