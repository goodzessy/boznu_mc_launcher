import os
import json
import threading
import subprocess
import uuid
import traceback
import webbrowser
import tkinter as tk
import customtkinter as ctk
from tkinter import filedialog
import minecraft_launcher_lib

import random

# --- КОНФИГУРАЦИЯ ---
VERSION = "0.2 Beta Adaptive"
APP_NAME = "boznu-mc"
BASE_DIR = os.path.join(os.getenv("APPDATA"), APP_NAME)
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

if not os.path.exists(BASE_DIR):
    os.makedirs(BASE_DIR)

# Цвета стиля (Мягкий зеленый)
ACCENT = "#2ecc71"
ACCENT_HOVER = "#27ae60"
BG_DARK = "#0a0a0a"
CARD_BG = "#141414"

LANGS = {
    "ru": {
        "play": "ГЛАВНАЯ", "settings": "НАСТРОЙКИ", "contact": "СВЯЗЬ",
        "version_sel": "ДОСТУПНЫЕ ВЕРСИИ", "launch": "ИГРАТЬ",
        "nick": "Никнейм", "ram": "Память (MB)", "snapshots": "Снапшоты",
        "alpha": "Альфа / Бета", "mp_fix": "Разблокировать онлайн",
        "save": "СОХРАНИТЬ", "lang": "Язык интерфейса", "ready": "Готов",
        "downloading": "ПРОВЕРКА...", "game_started": "Запуск!",
        "saved": "Сохранено", "error_ram": "Ошибка RAM", "net_err": "Нет сети",
        "folders": "УПРАВЛЕНИЕ ПАПКАМИ", "open_mods": "Моды",
        "open_shaders": "Шейдеры", "open_res": "Текстуры"
    },
    "en": {
        "play": "HOME", "settings": "SETTINGS", "contact": "SUPPORT",
        "version_sel": "VERSIONS", "launch": "PLAY",
        "nick": "Nickname", "ram": "RAM (MB)", "snapshots": "Snapshots",
        "alpha": "Alpha / Beta", "mp_fix": "Unlock Online",
        "save": "SAVE", "lang": "Language", "ready": "Ready",
        "downloading": "CHECKING...", "game_started": "Starting!",
        "saved": "Saved", "error_ram": "RAM Error", "net_err": "No Internet",
        "folders": "FOLDER MANAGEMENT", "open_mods": "Mods",
        "open_shaders": "Shaders", "open_res": "ResourcePacks"
    }
}

ctk.set_appearance_mode("dark")

class RainDrop:
    def __init__(self, canvas):
        self.canvas = canvas
        self.x = random.randint(0, 2000)
        self.y = random.randint(-1000, 0)
        self.speed = random.randint(10, 25)
        self.length = random.randint(5, 15)
        self.id = self.canvas.create_line(self.x, self.y, self.x, self.y + self.length, fill="#2ecc71", width=1)

    def fall(self):
        self.y += self.speed
        if self.y > self.canvas.winfo_height():
            self.y = random.randint(-50, -10)
            self.x = random.randint(0, self.canvas.winfo_width())
        self.canvas.coords(self.id, self.x, self.y, self.x, self.y + self.length)

class RainBackground(tk.Canvas):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs, highlightthickness=0, bg="#0a0a0a")
        self.drops = [RainDrop(self) for _ in range(60)]
        self.animate()

    def animate(self):
        for drop in self.drops:
            drop.fall()
        self.after(30, self.animate)

class Toast(ctk.CTkFrame):

    def __init__(self, master, message, color=ACCENT):
        super().__init__(master, fg_color="#121212", corner_radius=10, border_width=1, border_color=color)
        ctk.CTkLabel(self, text=message, font=ctk.CTkFont(size=13, weight="bold")).pack(padx=20, pady=12)
        self.place(relx=0.97, rely=0.95, anchor="se")
        self.after(3000, self.destroy)

class BoznuMC(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("boznu mc")
        self.geometry("950x650")
        self.minsize(800, 500)
        
        self.rain = RainBackground(self)
        self.rain.place(relx=0, rely=0, relwidth=1, relheight=1)
        
        # ВОЗВРАЩАЕМ ПРОЗРАЧНОСТЬ
        self.attributes("-alpha", 0.95)
        
        self.settings = self.load_settings()
        self.versions_data = []
        self.selected_version = None
        self.ver_buttons = []

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=30, pady=30)

        self._build_home_tab()
        self._build_settings_tab()
        self.select_tab("home")
        self._load_versions_async()

    def t(self, key):
        return LANGS.get(self.settings.get("lang", "ru"), LANGS["ru"]).get(key, key)

    def load_settings(self):
        defaults = {"username": "boznu", "path": os.path.join(BASE_DIR, "game"), "ram": 4096, 
                    "show_snapshots": False, "show_alpha": False, "mp_fix": True, "lang": "ru"}
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r") as f: 
                    loaded = json.load(f)
                    defaults.update(loaded)
            except: pass
        return defaults

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=BG_DARK)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(self.sidebar, text="BOZNU", font=ctk.CTkFont(size=32, weight="bold"), text_color=ACCENT).pack(pady=(40, 5))
        ctk.CTkLabel(self.sidebar, text=VERSION, font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(0, 40))
        
        self.btn_h = self._side_btn("play", lambda: self.select_tab("home"))
        self.btn_s = self._side_btn("settings", lambda: self.select_tab("settings"))
        self.btn_c = self._side_btn("contact", lambda: webbrowser.open("https://t.me/Boznubot"))

    def _side_btn(self, lang_key, cmd):
        btn = ctk.CTkButton(self.sidebar, text=self.t(lang_key), height=45, corner_radius=8, 
                            fg_color="transparent", border_width=1, border_color="#222", hover_color="#1a1a1a", command=cmd)
        btn.pack(pady=5, padx=20, fill="x")
        return btn

    def _build_home_tab(self):
        self.home_tab = ctk.CTkFrame(self.content, fg_color="transparent")
        self.ver_frame = ctk.CTkScrollableFrame(self.home_tab, height=350, border_width=1, border_color="#222", fg_color=CARD_BG)
        self.ver_frame.pack(fill="x", pady=10)
        self.status_lbl = ctk.CTkLabel(self.home_tab, text=self.t("ready"), font=ctk.CTkFont(size=13))
        self.status_lbl.pack(pady=10)
        self.progress_bar = ctk.CTkProgressBar(self.home_tab, height=8, progress_color=ACCENT)
        self.progress_bar.pack(fill="x"); self.progress_bar.set(0)
        self.launch_btn = ctk.CTkButton(self.home_tab, text=self.t("launch"), height=60, font=ctk.CTkFont(size=22, weight="bold"), 
                                        fg_color=ACCENT, text_color="#000", hover_color=ACCENT_HOVER, command=self.launch_game)
        self.launch_btn.pack(pady=20, fill="x")

    def _build_settings_tab(self):
        self.settings_tab = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        
        self.entry_nick = self._create_input("nick", "username")
        self.entry_ram = self._create_input("ram", "ram")
        
        ctk.CTkLabel(self.settings_tab, text=self.t("folders"), font=ctk.CTkFont(size=14, weight="bold"), text_color=ACCENT).pack(pady=(20, 10))
        folder_row = ctk.CTkFrame(self.settings_tab, fg_color="transparent")
        folder_row.pack(fill="x")
        for k, folder in [("open_mods", "mods"), ("open_shaders", "shaderpacks"), ("open_res", "resourcepacks")]:
            ctk.CTkButton(folder_row, text=self.t(k), fg_color=CARD_BG, width=100, command=lambda f=folder: self._open_mc_folder(f)).pack(side="left", padx=5, expand=True, fill="x")

        ctk.CTkLabel(self.settings_tab, text="", height=10).pack()
        
        # Поле пути
        path_f = ctk.CTkFrame(self.settings_tab, fg_color=CARD_BG, corner_radius=10); path_f.pack(fill="x", pady=4)
        self.entry_path = ctk.CTkEntry(path_f, width=350, fg_color="#0a0a0a")
        self.entry_path.insert(0, self.settings.get("path", ""))
        self.entry_path.pack(side="left", padx=15, pady=15)
        ctk.CTkButton(path_f, text="...", width=40, command=self._browse_path).pack(side="right", padx=15)

        self.lang_menu = ctk.CTkOptionMenu(self.settings_tab, values=["ru", "en"], fg_color=CARD_BG, button_color="#222")
        self.lang_menu.set(self.settings.get("lang", "ru")); self.lang_menu.pack(pady=10)

        self.sw_snap = self._create_switch("snapshots", "show_snapshots")
        self.sw_alpha = self._create_switch("alpha", "show_alpha")
        self.sw_mp = self._create_switch("mp_fix", "mp_fix")

        ctk.CTkButton(self.settings_tab, text=self.t("save"), height=50, fg_color="transparent", border_width=2, 
                      border_color=ACCENT, text_color=ACCENT, command=self._save_action).pack(pady=30, fill="x")

    def _create_input(self, lang_key, set_key):
        f = ctk.CTkFrame(self.settings_tab, fg_color=CARD_BG, corner_radius=10); f.pack(fill="x", pady=4)
        ctk.CTkLabel(f, text=self.t(lang_key)).pack(side="left", padx=15, pady=15)
        e = ctk.CTkEntry(f, width=200, fg_color="#0a0a0a"); e.insert(0, str(self.settings.get(set_key, ""))); e.pack(side="right", padx=15)
        return e

    def _create_switch(self, lang_key, set_key):
        s = ctk.CTkSwitch(self.settings_tab, text=self.t(lang_key), progress_color=ACCENT)
        if self.settings.get(set_key): s.select()
        s.pack(pady=8, padx=10, anchor="w"); return s

    def _open_mc_folder(self, folder_name):
        path = os.path.join(self.settings.get("path"), folder_name)
        if not os.path.exists(path): os.makedirs(path)
        os.startfile(path)

    def select_tab(self, name):
        self.home_tab.pack_forget(); self.settings_tab.pack_forget()
        if name == "home": self.home_tab.pack(fill="both", expand=True)
        else: self.settings_tab.pack(fill="both", expand=True)

    def _save_action(self):
        try:
            self.settings.update({"username": self.entry_nick.get(), "ram": int(self.entry_ram.get()), 
                                  "path": self.entry_path.get(),
                                  "show_snapshots": self.sw_snap.get(), "show_alpha": self.sw_alpha.get(), 
                                  "mp_fix": self.sw_mp.get(), "lang": self.lang_menu.get()})
            with open(CONFIG_PATH, "w") as f: json.dump(self.settings, f)
            Toast(self, self.t("saved")); self._filter_versions()
        except: Toast(self, self.t("error_ram"), "#e74c3c")

    def _load_versions_async(self):
        def t():
            try:
                self.versions_data = minecraft_launcher_lib.utils.get_version_list()
                self.after(0, self._filter_versions)
            except: self.after(0, lambda: Toast(self, self.t("net_err"), "#e74c3c"))
        threading.Thread(target=t, daemon=True).start()

    def _filter_versions(self):
        for b in self.ver_buttons: b.destroy()
        self.ver_buttons = []
        f = [v["id"] for v in self.versions_data if v["type"] == "release" or 
             (v["type"] == "snapshot" and self.settings.get("show_snapshots")) or 
             (v["type"] in ["old_alpha", "old_beta"] and self.settings.get("show_alpha"))]
        for vid in f:
            btn = ctk.CTkButton(self.ver_frame, text=vid, fg_color="transparent", anchor="w", hover_color="#1a1a1a", 
                                height=35, command=lambda x=vid: self._set_version(x))
            btn.pack(fill="x", padx=5, pady=1); self.ver_buttons.append(btn)
        if f: self._set_version(f[0])

    def _set_version(self, vid):
        self.selected_version = vid; self.status_lbl.configure(text=vid, text_color=ACCENT)
        for b in self.ver_buttons: b.configure(fg_color=ACCENT if b.cget("text") == vid else "transparent", 
                                               text_color="black" if b.cget("text") == vid else "white")

    def launch_game(self):
        if not self.selected_version: return
        self.launch_btn.configure(state="disabled", text=self.t("downloading"))
        threading.Thread(target=self._launch_worker, daemon=True).start()

    def _launch_worker(self):
        v, p, u, r = self.selected_version, self.settings.get("path"), self.settings.get("username"), self.settings.get("ram")
        try:
            if not os.path.exists(p): os.makedirs(p)
            minecraft_launcher_lib.install.install_minecraft_version(v, p, callback={
                "setStatus": lambda t: self.after(0, lambda: self.status_lbl.configure(text=t)),
                "setProgress": lambda *a: self.after(0, lambda: self.progress_bar.set(a[0]/a[1] if len(a)>1 else 0))
            })
            
            # --- ФИКС МУЛЬТИПЛЕЕРА ---
            if self.settings.get("mp_fix"):
                opt = os.path.join(p, "options.txt")
                if not os.path.exists(opt):
                    with open(opt, "w") as f: f.write("multiplayerDisabled:false\n")
                else:
                    with open(opt, "r") as f: lines = f.readlines()
                    with open(opt, "w") as f:
                        found = False
                        for l in lines:
                            if "multiplayerDisabled:" in l:
                                f.write("multiplayerDisabled:false\n")
                                found = True
                            else: f.write(l)
                        if not found: f.write("multiplayerDisabled:false\n")
            
            # Старые версии часто требуют токен "0" или пустой для оффлайна
            # или специфический тип аккаунта
            is_old = any(x in v for x in ["1.7", "1.6", "1.5", "alpha", "beta"])
            
            unique_id = str(uuid.uuid4())
            opts = {
                "username": u,
                "uuid": unique_id.replace("-", ""),
                "token": "0" if is_old else unique_id,
                "jvmArguments": [f"-Xmx{r}M", f"-Xms{r}M"],
                "launcherName": "boznu-mc",
                "user_type": "legacy" if is_old else "mojang",
                "user_properties": "{}"
            }
            
            cmd = minecraft_launcher_lib.command.get_minecraft_command(v, p, opts)
            self.after(0, lambda: Toast(self, self.t("game_started"))); subprocess.run(cmd)
        except: traceback.print_exc()
        finally:
            self.after(0, lambda: self.launch_btn.configure(state="normal", text=self.t("launch")))
            self.after(0, lambda: self.progress_bar.set(0))

    def _browse_path(self):
        p = filedialog.askdirectory()
        if p: self.entry_path.delete(0, "end"); self.entry_path.insert(0, p)

if __name__ == "__main__":
    BoznuMC().mainloop()
