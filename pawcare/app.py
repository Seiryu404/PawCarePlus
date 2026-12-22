"""Modern CustomTkinter desktop interface for PawCare+.

Run with: python main.py
Install UI dependency first: pip install -r requirements.txt
"""
from datetime import date, timedelta
from pathlib import Path
import tkinter as tk
import customtkinter as ctk
from .database import Database
from .services import Service
from .ui_theme import (
    COLORS, THEME, RADIUS, attach_focus_ring, draw_sage_bg_circles,
    font_ui, load_rounded_photo, make_badge, make_card,
    make_pill_button, make_soft_entry,
)


class PawCareApp(ctk.CTk):
    ADMIN_NAV = [
        ("Dashboard", "▦"), ("Pemilik & Hewan", "◉"),
        ("Appointment & Antrean", "◷"), ("Rekam Medis & Vaksin", "✚"),
        ("Pet Hotel", "⌂"), ("Inventaris & Restock", "▤"),
        ("Layanan & Transaksi", "◇"), ("Laporan", "▥"),
    ]
    CUSTOMER_NAV = [
        ("Beranda Saya", "▦"), ("Hewan Peliharaan", "◉"),
        ("Buat Appointment", "◷"), ("Riwayat Medis & Vaksin", "✚"),
        ("Penitipan Hewan", "⌂"), ("Tagihan Saya", "▤"),
    ]
    DOCTOR_NAV = [("Jadwal Saya", "◷"), ("Rekam Medis Saya", "✚")]


    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")
        self.title("PawCare+ | Smart Veterinary Clinic & Pet Hotel")
        self.geometry("1480x940")
        self.minsize(1120, 740)
        self.configure(fg_color=COLORS["canvas"])
        self.db = Database()
        self.service = Service(self.db)
        self.active_page = ""
        self.current_user = None
        self.pet_labels = {}
        self.doctor_labels = {}
        self.service_labels = {}
        self.sales_period = 6
        self._photo_cache = {}
        self._photo_dir = Path(__file__).resolve().parent.parent / "assets" / "images"
        self.auth_frame = None
        self.shell = None
        self.show_login()
        self.protocol("WM_DELETE_WINDOW", self._close)

    def show_dialog(self, title, message, level="info", parent=None):
        """Show a modal message using CustomTkinter widgets only."""
        host = parent or self
        palette = {
            "info": (COLORS["teal"], "INFO"),
            "success": (COLORS["teal"], "BERHASIL"),
            "warning": (COLORS["amber"], "PERHATIAN"),
            "error": (COLORS["red"], "TERJADI KESALAHAN"),
        }
        accent, tag = palette.get(level, palette["info"])
        dialog = ctk.CTkToplevel(host)
        dialog.title(title)
        dialog.geometry("440x250")
        dialog.resizable(False, False)
        dialog.configure(fg_color=COLORS["canvas"])
        dialog.transient(host)
        dialog.grid_columnconfigure(0, weight=1)

        card = ctk.CTkFrame(dialog, fg_color=COLORS["white"], corner_radius=18,
                            border_width=1, border_color=COLORS["line"])
        card.pack(fill="both", expand=True, padx=14, pady=14)
        ctk.CTkLabel(card, text=tag, text_color=accent,
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w", padx=20, pady=(18, 5))
        ctk.CTkLabel(card, text=title, text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold")).pack(anchor="w", padx=20)
        ctk.CTkLabel(card, text=str(message), text_color=COLORS["muted"],
                     justify="left", wraplength=365,
                     font=ctk.CTkFont(family="Segoe UI", size=11)).pack(anchor="w", padx=20, pady=(9, 16), fill="x")
        ctk.CTkButton(card, text="Mengerti", width=112, height=36, corner_radius=9,
                      fg_color=accent, hover_color=COLORS["teal_hover"],
                      font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                      command=dialog.destroy).pack(anchor="e", padx=20, pady=(0, 16))
        dialog.update_idletasks()
        x = host.winfo_rootx() + max((host.winfo_width() - 440) // 2, 0)
        y = host.winfo_rooty() + max((host.winfo_height() - 250) // 2, 0)
        dialog.geometry(f"440x250+{x}+{y}")
        dialog.grab_set()
        dialog.focus_force()
        host.wait_window(dialog)

    def ask_dialog(self, title, message, confirm_text="Ya, Lanjutkan", cancel_text="Batal"):
        """Return True/False from a modal CustomTkinter confirmation dialog."""
        result = {"confirmed": False}
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("460x255")
        dialog.resizable(False, False)
        dialog.configure(fg_color=COLORS["canvas"])
        dialog.transient(self)

        card = ctk.CTkFrame(dialog, fg_color=COLORS["white"], corner_radius=18,
                            border_width=1, border_color=COLORS["line"])
        card.pack(fill="both", expand=True, padx=14, pady=14)
        ctk.CTkLabel(card, text="KONFIRMASI AKSI", text_color=COLORS["amber"],
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w", padx=20, pady=(18, 5))
        ctk.CTkLabel(card, text=title, text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold")).pack(anchor="w", padx=20)
        ctk.CTkLabel(card, text=str(message), text_color=COLORS["muted"],
                     justify="left", wraplength=390,
                     font=ctk.CTkFont(family="Segoe UI", size=11)).pack(anchor="w", padx=20, pady=(9, 14), fill="x")
        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkButton(actions, text=cancel_text, width=104, height=36, corner_radius=9,
                      fg_color=COLORS["mint"], hover_color="#E4EFEA", text_color=COLORS["navy"],
                      command=dialog.destroy).pack(side="right", padx=(7, 0))
        def confirm():
            result["confirmed"] = True
            dialog.destroy()
        ctk.CTkButton(actions, text=confirm_text, width=132, height=36, corner_radius=9,
                      fg_color=COLORS["teal"], hover_color=COLORS["teal_hover"],
                      command=confirm).pack(side="right")
        dialog.update_idletasks()
        x = self.winfo_rootx() + max((self.winfo_width() - 460) // 2, 0)
        y = self.winfo_rooty() + max((self.winfo_height() - 255) // 2, 0)
        dialog.geometry(f"460x255+{x}+{y}")
        dialog.grab_set()
        dialog.focus_force()
        self.wait_window(dialog)
        return result["confirmed"]

    def show_login(self, register=False, doctor=False):
        """Render the Fluid Emerald split-floating login & role portal screen."""
        self.auth_mode = "doctor" if doctor else "general"
        if self.shell is not None:
            self.shell.destroy()
            self.shell = None
        if self.auth_frame is not None:
            self.auth_frame.destroy()

        # Soft sage-mint backdrop with subtle overlapping organic circles
        self.auth_frame = ctk.CTkFrame(self, fg_color=THEME["canvas_bg"], corner_radius=0)
        self.auth_frame.pack(fill="both", expand=True)

        bg_canvas = tk.Canvas(
            self.auth_frame, bg=THEME["canvas_bg"], highlightthickness=0, bd=0
        )
        bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        bg_canvas.bind("<Configure>", lambda _e, c=bg_canvas: draw_sage_bg_circles(c))
        bg_canvas.after_idle(lambda c=bg_canvas: draw_sage_bg_circles(c))

        # Centered floating shell (relwidth=0.92, relheight=0.88)
        floating = ctk.CTkFrame(self.auth_frame, fg_color="transparent", corner_radius=0)
        floating.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.92, relheight=0.88)
        floating.grid_columnconfigure(0, weight=11, uniform="fluid_auth")
        floating.grid_columnconfigure(1, weight=10, uniform="fluid_auth")
        floating.grid_rowconfigure(0, weight=1)

        # LEFT FLOATING CARD (Deep Rich Emerald #0B3B35, corner_radius=28)
        left = ctk.CTkFrame(
            floating, fg_color=THEME["hero_bg"], corner_radius=RADIUS["floating"], border_width=0
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14), pady=4)
        left_inner = ctk.CTkFrame(left, fg_color="transparent")
        left_inner.pack(fill="both", expand=True, padx=40, pady=34)

        # Top Bar: logo mark + 24/7 Clinic Active pill
        top_bar = ctk.CTkFrame(left_inner, fg_color="transparent")
        top_bar.pack(fill="x")
        brand = ctk.CTkFrame(top_bar, fg_color="transparent")
        brand.pack(side="left")
        logo = ctk.CTkFrame(
            brand, width=42, height=42, corner_radius=21,
            fg_color=THEME["accent_bright"], border_width=0
        )
        logo.pack(side="left", padx=(0, 12))
        logo.pack_propagate(False)
        ctk.CTkLabel(
            logo, text="PC", text_color=THEME["hero_bg"], font=font_ui(13, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")
        brand_copy = ctk.CTkFrame(brand, fg_color="transparent")
        brand_copy.pack(side="left")
        ctk.CTkLabel(
            brand_copy, text="PawCare+", text_color=THEME["card_white"],
            font=font_ui(19, "bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_copy, text="VETERINARY CARE MANAGEMENT",
            text_color=THEME["text_mint"], font=font_ui(7, "bold")
        ).pack(anchor="w")

        status_pill = ctk.CTkFrame(
            top_bar, fg_color=THEME["hero_surface"], corner_radius=20, border_width=0
        )
        status_pill.pack(side="right", pady=4)
        ctk.CTkLabel(
            status_pill, text="●  24/7 Clinic Active",
            text_color=THEME["text_mint"], font=font_ui(9, "bold")
        ).pack(padx=14, pady=6)

        # Expressive Headline
        hero_copy = ctk.CTkFrame(left_inner, fg_color="transparent")
        hero_copy.pack(fill="x", pady=(32, 22))
        ctk.CTkLabel(
            hero_copy, text="Merawat Sahabat Berbulu,\nLebih Terhubung.",
            justify="left", text_color=THEME["card_white"],
            font=font_ui(29, "bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            hero_copy,
            text="Kelola pasien, jadwal dokter, rekam medis, dan pet hotel\ndalam satu ruang kerja digital yang hangat dan tertata.",
            justify="left", text_color=THEME["text_mint"],
            font=font_ui(11)
        ).pack(anchor="w", pady=(10, 0))

        # Dynamic active patient count from service
        try:
            active_patients = self.service.dashboard().get("pets", 0)
        except Exception:
            active_patients = 0

        # Hero Photo Banner (exact natural ratio, zero dark pillarbox bars)
        hero_wrap = ctk.CTkFrame(left_inner, fg_color="transparent", border_width=0)
        hero_wrap.pack(fill="x", pady=(0, 14))
        hero_photo = self._ctk_photo("hero_vet_dog", (480, 256), radius=20, centering=(0.5, 0.25))
        if hero_photo:
            img_label = ctk.CTkLabel(hero_wrap, text="", image=hero_photo, fg_color="transparent")
            img_label.pack(anchor="center")
        status_strip = ctk.CTkFrame(
            left_inner, fg_color=THEME["hero_surface"],
            corner_radius=14, border_width=0
        )
        status_strip.pack(fill="x", pady=(0, 16))
        status_pill = ctk.CTkFrame(
            status_strip, fg_color=THEME["card_white"],
            corner_radius=12, border_width=0
        )
        status_pill.pack(side="left", padx=10, pady=8)
        ctk.CTkLabel(
            status_pill,
            text=f"🐾  {active_patients} Pasien Aktif Hari Ini",
            text_color=THEME["hero_bg"],
            font=font_ui(9, "bold")
        ).pack(padx=12, pady=4)
        ctk.CTkLabel(
            status_strip,
            text="Operasional klinik & pet hotel aktif terpantau",
            text_color=THEME["text_mint"],
            font=font_ui(9)
        ).pack(side="left", padx=(4, 12))

        # Tonal layered sub-cards (no harsh borders)
        metrics_row = ctk.CTkFrame(left_inner, fg_color="transparent")
        metrics_row.pack(fill="x")
        metrics_row.grid_columnconfigure((0, 1, 2), weight=1, uniform="hero_stat")
        for idx, (label, val) in enumerate([
            ("Rekam Medis", "Terintegrasi"),
            ("Antrean Klinik", "Real-time"),
            ("Pet Hotel", "Otomatis"),
        ]):
            sub = ctk.CTkFrame(
                metrics_row, fg_color=THEME["hero_surface"],
                corner_radius=16, border_width=0
            )
            sub.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 6, 0 if idx == 2 else 6))
            ctk.CTkLabel(sub, text=val, text_color=THEME["card_white"], font=font_ui(11, "bold")).pack(
                anchor="w", padx=14, pady=(12, 1)
            )
            ctk.CTkLabel(sub, text=label, text_color=THEME["text_mint"], font=font_ui(8)).pack(
                anchor="w", padx=14, pady=(0, 12)
            )

        # RIGHT FLOATING CARD (Pure White #FFFFFF, corner_radius=28)
        right = ctk.CTkFrame(
            floating, fg_color=THEME["card_white"], corner_radius=RADIUS["floating"], border_width=0
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(14, 0), pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(0, weight=1)

        form_shell = ctk.CTkFrame(right, fg_color="transparent")
        form_shell.grid(row=0, column=0, padx=44, pady=28, sticky="ew")
        form_shell.grid_columnconfigure(0, weight=1)

        # Top Pill Role Switcher
        role_var = ctk.StringVar(value="Dokter Hewan" if doctor else ("Customer" if register else "Owner / Admin"))

        def _on_role_switch(choice):
            if choice == "Dokter Hewan":
                self.auth_mode = "doctor"
                title_lbl.configure(text="Portal Dokter Hewan")
                sub_lbl.configure(text="Masuk dengan akun dokter yang terdaftar di klinik.")
                cta_btn.configure(text="Masuk ke Portal Dokter  →")
                demo_bar.pack_forget()
            elif choice == "Customer":
                self.auth_mode = "general"
                title_lbl.configure(text="Portal Customer")
                sub_lbl.configure(text="Pantau hewan peliharaan, jadwal, dan tagihan Anda.")
                cta_btn.configure(text="Masuk ke Ruang Kerja  →")
                demo_bar.pack_forget()
            else:
                self.auth_mode = "general"
                title_lbl.configure(text="Selamat Datang")
                sub_lbl.configure(text="Masuk untuk melanjutkan ke ruang kerja PawCare+.")
                cta_btn.configure(text="Masuk ke Ruang Kerja  →")
                if not register:
                    demo_bar.pack(fill="x", pady=(18, 0))

        if not register:
            role_switcher = ctk.CTkSegmentedButton(
                form_shell,
                values=["Owner / Admin", "Dokter Hewan", "Customer"],
                variable=role_var,
                height=40,
                corner_radius=20,
                fg_color=THEME["input_fill"],
                selected_color=THEME["btn_primary"],
                selected_hover_color=THEME["btn_hover"],
                unselected_color=THEME["input_fill"],
                unselected_hover_color=THEME["mint_soft"],
                text_color=THEME["text_dark"],
                font=font_ui(9, "bold"),
                command=_on_role_switch,
            )
            role_switcher.pack(fill="x", pady=(0, 22))

        title_text = (
            "Daftar Akun Customer"
            if register
            else "Portal Dokter Hewan"
            if doctor
            else "Selamat Datang"
        )
        sub_text = (
            "Buat akun untuk mendaftarkan hewan dan reservasi."
            if register
            else "Masuk dengan akun dokter yang terdaftar di klinik."
            if doctor
            else "Masuk untuk melanjutkan ke ruang kerja PawCare+."
        )
        title_lbl = ctk.CTkLabel(
            form_shell, text=title_text, text_color=THEME["text_dark"],
            font=font_ui(25 if not register else 22, "bold")
        )
        title_lbl.pack(anchor="w")
        sub_lbl = ctk.CTkLabel(
            form_shell, text=sub_text, text_color=THEME["text_muted"],
            font=font_ui(11), justify="left", wraplength=380
        )
        sub_lbl.pack(anchor="w", pady=(4, 18 if not register else 10))

        self.auth_entries = {}
        fields = []
        if register:
            fields.extend([
                ("full_name", "Nama lengkap"),
                ("phone", "Nomor telepon"),
                ("email", "Email"),
            ])
        fields.extend([("username", "Username"), ("password", "Password")])
        if register:
            fields.append(("confirm", "Konfirmasi password"))

        entry_h = 46 if not register else 38
        for key, label in fields:
            ctk.CTkLabel(
                form_shell, text=label, text_color=THEME["text_dark"],
                font=font_ui(10, "bold")
            ).pack(anchor="w", pady=(10 if not register else 5, 5 if not register else 2))
            if key in ("password", "confirm"):
                pw_box = ctk.CTkFrame(
                    form_shell, height=entry_h, corner_radius=RADIUS["input"],
                    fg_color=THEME["input_fill"], border_width=0, border_color=THEME["input_fill"]
                )
                pw_box.pack(fill="x")
                pw_box.pack_propagate(False)
                ent = ctk.CTkEntry(
                    pw_box, height=entry_h - 6, corner_radius=RADIUS["input"],
                    border_width=0, fg_color="transparent",
                    text_color=THEME["text_dark"],
                    placeholder_text=f"Masukkan {label.lower()}",
                    show="•", font=font_ui(11)
                )
                ent.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=2)
                attach_focus_ring(ent, target=pw_box)

                def _make_toggle(entry_widget, button_ref):
                    state = {"shown": False}
                    def _toggle():
                        state["shown"] = not state["shown"]
                        entry_widget.configure(show="" if state["shown"] else "•")
                        button_ref.configure(text_color=THEME["btn_primary"] if state["shown"] else THEME["text_muted"])
                    return _toggle

                eye_btn = ctk.CTkButton(
                    pw_box, text="👁", width=36, height=entry_h - 14,
                    corner_radius=10, fg_color="transparent",
                    hover_color=THEME["mint_soft"], text_color=THEME["text_muted"],
                    font=font_ui(13)
                )
                eye_btn.configure(command=_make_toggle(ent, eye_btn))
                eye_btn.pack(side="right", padx=(2, 6), pady=4)
            else:
                ent = make_soft_entry(form_shell, placeholder=f"Masukkan {label.lower()}", height=entry_h)
                ent.pack(fill="x")
            self.auth_entries[key] = ent

        if not register:
            self.auth_entries["password"].bind("<Return>", lambda _e: self._login())
            self.auth_entries["username"].bind("<Return>", lambda _e: self.auth_entries["password"].focus_set())

        if register:
            cta_btn = make_pill_button(
                form_shell, "Daftar Sekarang  →", self._register_customer, height=44
            )
            cta_btn.pack(fill="x", pady=(14, 10))
            ctk.CTkButton(
                form_shell, text="Sudah punya akun? Masuk di sini", height=32,
                fg_color="transparent", hover_color=THEME["mint_soft"],
                text_color=THEME["btn_primary"], font=font_ui(10, "bold"),
                command=lambda: self.show_login(False)
            ).pack(anchor="center")
            demo_bar = ctk.CTkFrame(form_shell, fg_color="transparent")
        else:
            cta_btn = make_pill_button(
                form_shell,
                "Masuk ke Portal Dokter  →" if doctor else "Masuk ke Ruang Kerja  →",
                self._login,
                height=48,
                font_size=11,
            )
            cta_btn.pack(fill="x", pady=(22, 10))

            reg_row = ctk.CTkFrame(form_shell, fg_color="transparent")
            reg_row.pack(anchor="center")
            ctk.CTkLabel(
                reg_row, text="Belum punya akun customer?",
                text_color=THEME["text_muted"], font=font_ui(10)
            ).pack(side="left")
            ctk.CTkButton(
                reg_row, text="Daftar Sekarang", width=108, height=28,
                corner_radius=12, fg_color="transparent",
                hover_color=THEME["mint_soft"], text_color=THEME["btn_primary"],
                font=font_ui(10, "bold"),
                command=lambda: self.show_login(True)
            ).pack(side="left", padx=(2, 0))

            # Demo credential banner removed so owner password is never exposed on the login screen.

    def _login(self):
        username = self.auth_entries["username"].get().strip()
        password = self.auth_entries["password"].get()
        try:
            user = self.service.authenticate(username, password)
        except Exception as exc:
            self.show_dialog("Login", str(exc), level="error", parent=self); return
        if not user:
            self.show_dialog("Login gagal", "Username atau password tidak sesuai.", level="error", parent=self)
            return
        if self.auth_mode == "doctor" and user["role"] != "doctor":
            self.show_dialog("Akun bukan dokter", "Gunakan akun yang terhubung dengan profil dokter klinik.", level="warning", parent=self)
            return
        if self.auth_mode != "doctor" and user["role"] == "doctor":
            self.show_dialog("Gunakan Login Dokter", "Akun dokter harus masuk melalui tombol Login Khusus Dokter.", level="warning", parent=self)
            return
        self.current_user = user
        self.auth_frame.destroy(); self.auth_frame = None
        self._build_shell()
        first_page = {"owner": "Dashboard", "customer": "Beranda Saya", "doctor": "Jadwal Saya"}[user["role"]]
        # Let Tk/CustomTkinter finish mapping the new shell and its persistent
        # scroll viewport before the first page populates the inner container.
        self.after(80, lambda page=first_page: self.show_page(page) if self.current_user else None)

    def _register_customer(self):
        v = {k: w.get().strip() for k, w in self.auth_entries.items()}
        required = {
            "full_name": "Nama lengkap",
            "username": "Username",
            "password": "Password",
            "confirm": "Konfirmasi password",
        }
        for key, label in required.items():
            if not v.get(key):
                self.show_dialog("Pendaftaran", f"{label} wajib diisi.", level="error", parent=self)
                self.auth_entries[key].focus_set()
                return
        if v["password"] != v["confirm"]:
            self.show_dialog("Pendaftaran", "Password dan konfirmasi password harus sama.", level="error", parent=self)
            self.auth_entries["confirm"].focus_set()
            return
        if len(v["password"]) < 8:
            self.show_dialog("Pendaftaran", "Password minimal 8 karakter.", level="error", parent=self)
            self.auth_entries["password"].focus_set()
            return
        try:
            self.service.register_customer(v["username"], v["password"], v["full_name"], v["phone"], v["email"])
            self.show_dialog("Pendaftaran berhasil", "Akun customer berhasil dibuat. Silakan login.", parent=self)
            self.show_login(False)
        except Exception as exc:
            self.show_dialog("Pendaftaran gagal", str(exc), level="error", parent=self)

    def logout(self):
        self.current_user = None
        if self.shell is not None:
            self.shell.destroy(); self.shell = None
        self.show_login(False)

    def _owner_id(self):
        if not self.current_user or self.current_user["role"] != "customer":
            return None
        return self.current_user["owner_id"]


    def _build_shell(self):
        """Create the fluid floating Emerald workspace shell."""
        self.shell = ctk.CTkFrame(self, fg_color=THEME["canvas_bg"], corner_radius=0)
        self.shell.pack(fill="both", expand=True)
        role = self.current_user["role"]
        self.NAV = {
            "owner": self.ADMIN_NAV,
            "customer": self.CUSTOMER_NAV,
            "doctor": self.DOCTOR_NAV,
        }[role]
        self.shell.grid_columnconfigure(1, weight=1)
        self.shell.grid_rowconfigure(0, weight=1)

        # Floating Emerald Sidebar (detached from window edges)
        self.sidebar = ctk.CTkFrame(
            self.shell, width=248, corner_radius=RADIUS["sidebar"],
            fg_color=THEME["hero_bg"], border_width=0
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=16)
        self.sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(22, 18))
        logo = ctk.CTkFrame(
            brand, width=40, height=40, corner_radius=20,
            fg_color=THEME["accent_bright"], border_width=0
        )
        logo.pack(side="left", padx=(0, 11))
        logo.pack_propagate(False)
        ctk.CTkLabel(
            logo, text="PC", text_color=THEME["hero_bg"], font=font_ui(12, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")
        brand_copy = ctk.CTkFrame(brand, fg_color="transparent")
        brand_copy.pack(side="left")
        ctk.CTkLabel(
            brand_copy, text="PawCare+", text_color=THEME["card_white"],
            font=font_ui(18, "bold")
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand_copy, text="CLINIC & PET HOTEL",
            text_color=THEME["text_mint"], font=font_ui(7, "bold")
        ).pack(anchor="w")

        # Reserve bottom profile chip + logout pill FIRST so it is NEVER pushed off-screen
        bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=14, pady=(8, 14))
        user_card = ctk.CTkFrame(
            bottom, fg_color=THEME["hero_surface"],
            corner_radius=16, border_width=0
        )
        user_card.pack(fill="x", pady=(0, 8))
        initials = (self.current_user.get("username") or "U")[:1].upper()
        avatar = ctk.CTkFrame(
            user_card, width=32, height=32, corner_radius=16,
            fg_color=THEME["accent_bright"], border_width=0
        )
        avatar.pack(side="left", padx=10, pady=8)
        avatar.pack_propagate(False)
        ctk.CTkLabel(
            avatar, text=initials, text_color=THEME["hero_bg"], font=font_ui(11, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")
        info = ctk.CTkFrame(user_card, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, pady=6)
        ctk.CTkLabel(
            info, text=self.current_user["username"], text_color=THEME["card_white"],
            font=font_ui(9, "bold")
        ).pack(anchor="w")
        role_text = {"owner": "Owner / Admin", "customer": "Customer", "doctor": "Dokter"}[role]
        ctk.CTkLabel(
            info, text=role_text, text_color=THEME["text_mint"], font=font_ui(8)
        ).pack(anchor="w")

        ctk.CTkButton(
            bottom, text="←  Keluar dari Akun", height=34,
            corner_radius=16, fg_color=THEME["hero_surface"],
            hover_color=THEME["hero_surface_hover"],
            text_color=THEME["card_white"], font=font_ui(9, "bold"),
            command=self.logout
        ).pack(fill="x")

        # Soft rounded photo card in sidebar (compact framing, face & ears visible)
        side_photo = ctk.CTkFrame(
            self.sidebar, fg_color=THEME["hero_surface"],
            corner_radius=16, border_width=0
        )
        side_photo.pack(fill="x", padx=14, pady=(0, 10))
        side_image = self._ctk_photo("pet_golden", (212, 126), radius=12, centering=(0.5, 0.22))
        if side_image:
            ctk.CTkLabel(
                side_photo, text="", image=side_image, fg_color="transparent"
            ).pack(fill="x", padx=4, pady=(4, 4))
        ctk.CTkLabel(
            side_photo, text="●  Klinik aktif melayani",
            text_color=THEME["text_mint"], font=font_ui(8, "bold")
        ).pack(anchor="w", padx=12, pady=(0, 7))

        role_name = {
            "owner": "MANAJEMEN KLINIK",
            "customer": "PORTAL CUSTOMER",
            "doctor": "PORTAL DOKTER",
        }[role]
        ctk.CTkLabel(
            self.sidebar, text=role_name, text_color=THEME["text_mint"],
            font=font_ui(7, "bold")
        ).pack(anchor="w", padx=20, pady=(0, 4))

        self.nav_buttons = {}
        self.nav_indicators = {}
        for name, icon in self.NAV:
            button = ctk.CTkButton(
                self.sidebar, text=f"{icon}   {name}", anchor="w", height=34,
                corner_radius=RADIUS["nav"], fg_color="transparent",
                hover_color=THEME["hero_surface"],
                text_color=THEME["text_mint"], border_width=0,
                border_color=THEME["hero_bg"],
                font=font_ui(10, "normal"),
                command=lambda n=name: self.show_page(n),
            )
            button.pack(fill="x", padx=12, pady=1)
            self.nav_buttons[name] = button

        # Main Content Area
        self.main = ctk.CTkFrame(self.shell, fg_color=THEME["canvas_bg"], corner_radius=0)
        self.main.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=(16, 12))
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        # Floating white topbar pill card
        self.topbar = ctk.CTkFrame(
            self.main, fg_color=THEME["card_white"],
            corner_radius=RADIUS["card"], height=68, border_width=0
        )
        self.topbar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.topbar.grid_columnconfigure(0, weight=1)

        heading_wrap = ctk.CTkFrame(self.topbar, fg_color="transparent")
        heading_wrap.grid(row=0, column=0, sticky="w", padx=22, pady=12)
        ctk.CTkLabel(
            heading_wrap, text="●  PAWCARE+ LIVE WORKSPACE",
            text_color=THEME["accent_bright"], font=font_ui(7, "bold")
        ).pack(anchor="w")
        self.page_heading = ctk.CTkLabel(
            heading_wrap, text="", text_color=THEME["text_dark"],
            font=font_ui(19, "bold")
        )
        self.page_heading.pack(anchor="w")

        search_box = ctk.CTkFrame(
            self.topbar, fg_color=THEME["input_fill"],
            corner_radius=16, border_width=0, border_color=THEME["input_fill"]
        )
        search_box.grid(row=0, column=1, padx=(6, 8), pady=15)
        ctk.CTkLabel(
            search_box, text="⌕", text_color=THEME["text_muted"], font=font_ui(15)
        ).pack(side="left", padx=(12, 2))
        self.global_search_entry = ctk.CTkEntry(
            search_box, width=220, height=34,
            placeholder_text="Cari pasien, hewan, transaksi...",
            border_width=0, fg_color="transparent",
            text_color=THEME["text_dark"], font=font_ui(9)
        )
        self.global_search_entry.pack(side="left", padx=(0, 10), pady=2)
        attach_focus_ring(self.global_search_entry, target=search_box)
        self.global_search_entry.bind("<Return>", self._search_everywhere)

        date_chip = ctk.CTkFrame(
            self.topbar, fg_color=THEME["mint_soft"], corner_radius=16, border_width=0
        )
        date_chip.grid(row=0, column=2, padx=4, pady=15)
        ctk.CTkLabel(
            date_chip, text=date.today().strftime("%d %b %Y"),
            text_color=THEME["btn_primary"], font=font_ui(8, "bold")
        ).pack(padx=13, pady=8)

        role_label = {"owner": "OWNER", "customer": "CUSTOMER", "doctor": "DOKTER"}[role]
        role_chip = ctk.CTkFrame(
            self.topbar, fg_color=THEME["input_fill"], corner_radius=16, border_width=0
        )
        role_chip.grid(row=0, column=3, padx=4, pady=15)
        ctk.CTkLabel(
            role_chip, text=role_label, text_color=THEME["text_dark"],
            font=font_ui(8, "bold")
        ).pack(padx=13, pady=8)

        ctk.CTkButton(
            self.topbar, text="↻", width=36, height=36, corner_radius=18,
            fg_color=THEME["input_fill"], hover_color=THEME["mint_soft"],
            text_color=THEME["btn_primary"], border_width=0,
            font=font_ui(15),
            command=lambda: self.show_page(self.active_page)
        ).grid(row=0, column=4, padx=4, pady=15)

        ctk.CTkButton(
            self.topbar, text="Keluar", width=74, height=34,
            corner_radius=16, fg_color=THEME["soft_red"],
            hover_color="#FEE2E2", text_color=THEME["red"],
            border_width=0, font=font_ui(9, "bold"),
            command=self.logout
        ).grid(row=0, column=5, padx=(4, 18), pady=15)

        self.content_scroll = ctk.CTkScrollableFrame(
            self.main, fg_color=THEME["canvas_bg"], corner_radius=0,
            scrollbar_button_color="#B9D8CE", scrollbar_button_hover_color=THEME["btn_primary"]
        )
        self.content_scroll.grid(row=1, column=0, sticky="nsew")
        self.content = ctk.CTkFrame(self.content_scroll, fg_color="transparent", corner_radius=0)
        self.content.pack(fill="x", anchor="n")

    def _search_everywhere(self, _event=None):
        """Search the most-used clinic records and show a concise result list."""
        if not getattr(self, "global_search_entry", None):
            return
        query = self.global_search_entry.get().strip().casefold()
        if not query:
            return
        matches = []
        try:
            for pet in self.service.pets():
                value = f"{pet['pet']} {pet['owner']} {pet['kind']} {pet['breed']}"
                if query in value.casefold():
                    matches.append(f"Hewan: {pet['pet']} • Pemilik: {pet['owner']} • {pet['kind']}")
            for appointment in self.service.appointments():
                value = f"{appointment['pet']} {appointment['owner']} {appointment['doctor']} {appointment['service']} {appointment['status']}"
                if query in value.casefold():
                    matches.append(f"Appointment: {appointment['pet']} • {appointment['scheduled_at']} • {appointment['status']}")
            for transaction in self.service.transactions():
                value = f"{transaction['id']} {transaction['pet']} {transaction['owner']} {transaction['status']} {transaction['transaction_date']}"
                if query in value.casefold():
                    matches.append(f"Tagihan #{transaction['id']}: {transaction['pet'] or '-'} • Rp{transaction['total']:,.0f} • {transaction['status']}")
            message = "\n".join(matches[:8]) if matches else "Tidak ditemukan data yang cocok."
            if len(matches) > 8:
                message += f"\n...dan {len(matches) - 8} hasil lainnya."
            self.show_dialog("Hasil Pencarian", message, parent=self)
        except Exception as exc:
            self.show_dialog("Pencarian gagal", str(exc), level="error", parent=self)

    def _create_content_area(self):
        """Clear page widgets without touching the persistent scroll viewport.

        CTkScrollableFrame owns internal Canvas/Scrollbar widgets and should
        be created only once per workspace.  The regular CTkFrame stored in
        ``self.content`` is the page root; only its children are replaced.
        """
        if getattr(self, "content", None) is None:
            raise RuntimeError("Area konten belum dibuat. Panggil _build_shell() terlebih dahulu.")
        for child in self.content.winfo_children():
            child.destroy()

    def _close(self):
        try: self.db.close()
        finally: self.destroy()


    def show_page(self, name):
        dispatch_owner = {
            "Dashboard": self.page_dashboard, "Pemilik & Hewan": self.page_pets,
            "Appointment & Antrean": self.page_appointments, "Rekam Medis & Vaksin": self.page_medical,
            "Pet Hotel": self.page_boarding, "Inventaris & Restock": self.page_inventory,
            "Layanan & Transaksi": self.page_transactions, "Laporan": self.page_reports,
        }
        dispatch_customer = {
            "Beranda Saya": self.page_customer_home, "Hewan Peliharaan": self.page_customer_pets,
            "Buat Appointment": self.page_customer_appointments,
            "Riwayat Medis & Vaksin": self.page_customer_medical,
            "Penitipan Hewan": self.page_customer_boarding,
            "Tagihan Saya": self.page_customer_bills,
        }
        dispatch_doctor = {"Jadwal Saya": self.page_doctor_appointments,
                           "Rekam Medis Saya": self.page_doctor_medical}
        dispatch = {"owner": dispatch_owner, "customer": dispatch_customer,
                    "doctor": dispatch_doctor}[self.current_user["role"]]
        if name not in dispatch:
            name = next(iter(dispatch))
        self.active_page = name
        for key, btn in self.nav_buttons.items():
            active = key == name
            btn.configure(
                fg_color=THEME["btn_primary"] if active else "transparent",
                hover_color=THEME["btn_hover"] if active else THEME["hero_surface"],
                text_color=THEME["card_white"] if active else THEME["text_mint"],
                border_width=0,
                border_color=THEME["hero_bg"],
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold" if active else "normal"),
            )
        self.page_heading.configure(text=name)
        # Rebuild the scrollable viewport instead of deleting its internal
        # children. CTkScrollableFrame uses an internal Canvas and Scrollbar;
        # deleting those children was the cause of the blank page after login.
        self._create_content_area()
        try:
            dispatch[name]()
        except Exception as exc:
            import traceback
            traceback.print_exc()
            # Never leave users with an unexplained empty workspace.
            self._create_content_area()
            error_card = ctk.CTkFrame(
                self.content, fg_color=COLORS["white"], corner_radius=14,
                border_width=1, border_color=COLORS["line"]
            )
            error_card.pack(fill="x", padx=28, pady=28)
            ctk.CTkLabel(
                error_card, text="HALAMAN GAGAL DIMUAT", text_color=COLORS["red"],
                font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")
            ).pack(anchor="w", padx=22, pady=(20, 6))
            ctk.CTkLabel(
                error_card, text=f"Menu: {name}", text_color=COLORS["ink"],
                font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold")
            ).pack(anchor="w", padx=22)
            ctk.CTkLabel(
                error_card, text=f"Detail: {type(exc).__name__}: {exc}",
                text_color=COLORS["muted"], wraplength=760, justify="left"
            ).pack(anchor="w", padx=22, pady=(8, 18))
            self.secondary_button(
                error_card, "Coba Muat Ulang", lambda: self.show_page(name)
            ).pack(anchor="w", padx=22, pady=(0, 20))

    def section_intro(self, title, subtitle, actions=None):
        row = ctk.CTkFrame(self.content, fg_color="transparent")
        row.pack(fill="x", padx=28, pady=(25, 17))
        left = ctk.CTkFrame(row, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(left, text="CLINIC WORKSPACE  /  PAWCARE+", text_color=COLORS["teal"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w", pady=(0, 6))
        ctk.CTkLabel(left, text=title, font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
                     text_color=COLORS["ink"]).pack(anchor="w")
        ctk.CTkLabel(left, text=subtitle, font=ctk.CTkFont(family="Segoe UI", size=10),
                     text_color=COLORS["muted"], wraplength=820, justify="left").pack(anchor="w", pady=(5, 0))
        if actions:
            right = ctk.CTkFrame(row, fg_color="transparent")
            right.pack(side="right", padx=(14, 0), anchor="center")
            for label, command in actions:
                self.primary_button(right, label, command).pack(side="left", padx=4)

    def primary_button(self, parent, text, command, width=None):
        return ctk.CTkButton(parent, text=text, command=command, width=width or 154, height=39,
                             corner_radius=24, fg_color=THEME["btn_primary"], hover_color=THEME["btn_hover"],
                             text_color=COLORS["white"], border_width=0,
                             font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"))

    def secondary_button(self, parent, text, command, width=None):
        return ctk.CTkButton(parent, text=text, command=command, width=width or 124, height=36,
                             corner_radius=24, fg_color=THEME["input_fill"], hover_color=THEME["mint_soft"],
                             text_color=THEME["text_dark"], border_width=0,
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"))

    def card(self, parent, title, value, note="", accent=None):
        tone = accent or COLORS["teal"]
        box = ctk.CTkFrame(parent, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
        box.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=15, pady=13)
        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")
        ctk.CTkLabel(top, text=title, text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(side="left", anchor="w")
        marker = ctk.CTkFrame(top, width=28, height=28, corner_radius=8,
                              fg_color=COLORS["surface2"], border_width=1, border_color=COLORS["line"])
        marker.pack(side="right")
        marker.pack_propagate(False)
        ctk.CTkFrame(marker, width=8, height=8, corner_radius=4, fg_color=tone).place(relx=.5, rely=.5, anchor="center")
        ctk.CTkLabel(inner, text=str(value), text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=25, weight="bold")).pack(anchor="w", pady=(9, 1))
        ctk.CTkLabel(inner, text=note or "Ringkasan data", text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=8)).pack(anchor="w")
        return box

    def panel(self, title, parent=None):
        target = parent or self.content
        frame = ctk.CTkFrame(target, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
        frame.pack(fill="x", padx=9 if parent else 28, pady=7)
        heading = ctk.CTkFrame(frame, fg_color="transparent")
        heading.pack(fill="x", padx=17, pady=(14, 10))
        ctk.CTkLabel(heading, text=title, text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")).pack(side="left", anchor="w")
        ctk.CTkFrame(frame, height=1, fg_color=COLORS["line"]).pack(fill="x", padx=16, pady=(0, 10))
        return frame

















    def render_table(self, parent, headers, rows, widths=None):
        """Render a consistent, searchable data table from CustomTkinter components."""
        widths = widths or [1] * len(headers)
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        toolbar = ctk.CTkFrame(wrap, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))
        search_wrap = ctk.CTkFrame(toolbar, fg_color=COLORS["surface2"], corner_radius=9,
                                   border_width=1, border_color=COLORS["line"])
        search_wrap.pack(side="left")
        ctk.CTkLabel(search_wrap, text="⌕", text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=15)).pack(side="left", padx=(10, 2))
        search = ctk.CTkEntry(search_wrap, height=34, width=260, corner_radius=8,
                              border_width=0, fg_color="transparent", text_color=COLORS["ink"],
                              placeholder_text="Cari data...")
        search.pack(side="left", padx=(0, 7))
        count_pill = ctk.CTkFrame(toolbar, fg_color=COLORS["mint2"], corner_radius=8,
                                  border_width=1, border_color="#E5ECE9")
        count_pill.pack(side="right", padx=2)
        count_label = ctk.CTkLabel(count_pill, text=f"{len(rows)} data", text_color=COLORS["teal"],
                                   font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold"))
        count_label.pack(padx=11, pady=6)

        table = ctk.CTkFrame(wrap, fg_color=COLORS["white"], corner_radius=10,
                             border_width=1, border_color=COLORS["line"])
        table.pack(fill="both", expand=True)
        header = ctk.CTkFrame(table, fg_color="#F3F6F5", corner_radius=8)
        header.pack(fill="x", padx=6, pady=(6, 5))
        for i, (label, weight) in enumerate(zip(headers, widths)):
            header.grid_columnconfigure(i, weight=weight, uniform="pawcare_table")
            ctk.CTkLabel(header, text=str(label).upper(), text_color="#6B7280",
                         font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold"), anchor="w").grid(
                row=0, column=i, sticky="ew", padx=8, pady=10)

        body = ctk.CTkScrollableFrame(table, fg_color="transparent", corner_radius=8,
                                      height=min(max(len(rows) * 48, 112), 390),
                                      scrollbar_button_color="#D1FAE5",
                                      scrollbar_button_hover_color=COLORS["teal"])
        body.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        def searchable(value):
            if isinstance(value, tuple) and value and value[0] == "ACTION":
                return " ".join(str(item[0]) for item in value[1])
            return str(value)

        def draw_rows():
            query = search.get().strip().casefold()
            visible = [r for r in rows if not query or query in " ".join(searchable(v) for v in r).casefold()]
            count_label.configure(text=f"{len(visible)} dari {len(rows)} data")
            for child in body.winfo_children():
                child.destroy()
            if not visible:
                empty = ctk.CTkFrame(body, fg_color=COLORS["surface2"], corner_radius=9)
                empty.pack(fill="x", pady=5)
                ctk.CTkLabel(empty, text="Tidak ada data yang cocok dengan pencarian.",
                             text_color=COLORS["muted"],
                             font=ctk.CTkFont(family="Segoe UI", size=9)).pack(pady=22)
                return
            for idx, values in enumerate(visible):
                row = ctk.CTkFrame(body, fg_color=THEME["card_white"], corner_radius=14, border_width=0)
                row.pack(fill="x", pady=3, padx=2)
                def _bind_hover(r):
                    r.bind("<Enter>", lambda _e: r.configure(fg_color=THEME["row_hover"]), add="+")
                    r.bind("<Leave>", lambda _e: r.configure(fg_color=THEME["card_white"]), add="+")
                _bind_hover(row)
                for i, weight in enumerate(widths):
                    row.grid_columnconfigure(i, weight=weight, uniform="pawcare_table")
                for i, value in enumerate(values):
                    if isinstance(value, tuple) and value and value[0] == "ACTION":
                        cell = ctk.CTkFrame(row, fg_color="transparent")
                        cell.grid(row=0, column=i, sticky="ew", padx=3, pady=5)
                        for action_index, (label, command) in enumerate(value[1]):
                            is_primary = action_index == 0
                            ctk.CTkButton(cell, text=label, command=command, width=68, height=27,
                                          corner_radius=7,
                                          fg_color=COLORS["mint"] if is_primary else COLORS["surface2"],
                                          hover_color="#E4EFEA", text_color=COLORS["teal"] if is_primary else COLORS["ink"],
                                          border_width=1, border_color="#E5ECE9" if is_primary else COLORS["line"],
                                          font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(side="left", padx=2)
                    else:
                        text_value = str(value)
                        low = text_value.casefold()
                        status_tone = None
                        status_value = low.strip()
                        if status_value in {"lunas", "selesai", "check-in", "check-out", "disetujui", "aktif"}:
                            status_tone = ("#ECFDF5", "#0D6E61")
                        elif status_value in {"belum dibayar", "menunggu", "terjadwal", "normal", "pending", "sedang diperiksa"}:
                            status_tone = ("#FFFBEB", "#B45309")
                        elif status_value in {"dibatalkan", "ditolak", "darurat", "habis", "tidak aktif", "kedaluwarsa"}:
                            status_tone = ("#FEF2F2", "#DC2626")
                        if status_tone:
                            cell = ctk.CTkFrame(row, fg_color=status_tone[0], corner_radius=999)
                            cell.grid(row=0, column=i, sticky="w", padx=7, pady=7)
                            ctk.CTkLabel(cell, text=text_value, text_color=status_tone[1],
                                         font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold"),
                                         anchor="w", wraplength=160).pack(padx=8, pady=4)
                        else:
                            label = ctk.CTkLabel(row, text=text_value, text_color=COLORS["ink"],
                                                 anchor="w", justify="left", wraplength=210,
                                                 font=ctk.CTkFont(family="Segoe UI", size=9))
                            label.grid(row=0, column=i, sticky="ew", padx=8, pady=10)
        draw_rows()
        search.bind("<KeyRelease>", lambda _event: draw_rows())
        return wrap

    def open_form(self, title, fields, on_submit, size=(620, 740)):
        """Open a modal data-entry workspace with consistent field and action styling."""
        win = ctk.CTkToplevel(self)
        win.title(f"{title} | PawCare+")
        win.geometry(f"{size[0]}x{size[1]}")
        win.minsize(500, 500)
        win.transient(self)
        win.configure(fg_color=COLORS["canvas"])
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(win, fg_color=COLORS["white"], corner_radius=0,
                            border_width=1, border_color=COLORS["line"])
        head.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(head, text="PAWCARE+   /   FORMULIR DATA", text_color=COLORS["teal"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w", padx=25, pady=(17, 4))
        ctk.CTkLabel(head, text=title, font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold"),
                     text_color=COLORS["ink"]).pack(anchor="w", padx=25, pady=(0, 15))

        form = ctk.CTkScrollableFrame(win, fg_color=COLORS["white"], corner_radius=13,
                                      border_width=1, border_color=COLORS["line"],
                                      scrollbar_button_color="#D1FAE5",
                                      scrollbar_button_hover_color=COLORS["teal"])
        form.grid(row=1, column=0, sticky="nsew", padx=17, pady=13)
        widgets = {}
        form.grid_columnconfigure(0, weight=1, uniform="form_col")
        form.grid_columnconfigure(1, weight=1, uniform="form_col")

        def _render_field(parent, field):
            key, label = field["key"], field["label"]
            ctk.CTkLabel(
                parent, text=label, text_color=COLORS["ink"],
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")
            ).pack(anchor="w", pady=(0, 5))
            choices = field.get("choices")
            if choices is not None:
                widget = ctk.CTkComboBox(
                    parent, values=list(choices), height=39,
                    corner_radius=9, border_width=1, border_color=COLORS["line"],
                    fg_color=COLORS["surface2"], text_color=COLORS["ink"],
                    button_color=COLORS["teal"], button_hover_color=COLORS["teal_hover"],
                    dropdown_fg_color=COLORS["white"], dropdown_text_color=COLORS["ink"],
                    state="readonly" if field.get("readonly", True) else "normal"
                )
                widget.pack(fill="x")
                default = field.get("default")
                if default is not None:
                    widget.set(str(default))
                elif choices:
                    widget.set(str(choices[0]))
            elif field.get("multiline"):
                widget = ctk.CTkTextbox(
                    parent, height=92, corner_radius=9,
                    border_width=1, border_color=COLORS["line"],
                    fg_color=COLORS["surface2"], text_color=COLORS["ink"]
                )
                widget.pack(fill="x")
                if field.get("default"):
                    widget.insert("1.0", str(field["default"]))
            else:
                widget = ctk.CTkEntry(
                    parent, height=39, corner_radius=9,
                    border_width=1, border_color=COLORS["line"],
                    fg_color=COLORS["surface2"], text_color=COLORS["ink"],
                    placeholder_text=field.get("placeholder", ""),
                    show="•" if field.get("password") else ""
                )
                widget.pack(fill="x")
                if field.get("default") is not None:
                    widget.insert(0, str(field["default"]))
                if field.get("readonly"):
                    widget.configure(state="disabled")
            widgets[key] = widget
            if field.get("help"):
                ctk.CTkLabel(
                    parent, text=field["help"], text_color=COLORS["muted"],
                    font=ctk.CTkFont(family="Segoe UI", size=8)
                ).pack(anchor="w", pady=(3, 0))

        row_idx = 0
        col_idx = 0
        for field in fields:
            is_full = bool(field.get("multiline") or field.get("full_width"))
            if is_full and col_idx == 1:
                row_idx += 1
                col_idx = 0
            cell = ctk.CTkFrame(form, fg_color="transparent")
            if is_full:
                cell.grid(row=row_idx, column=0, columnspan=2, sticky="ew", padx=18, pady=(10, 4))
                row_idx += 1
                col_idx = 0
            else:
                pad_l = 18 if col_idx == 0 else 8
                pad_r = 8 if col_idx == 0 else 18
                cell.grid(row=row_idx, column=col_idx, sticky="new", padx=(pad_l, pad_r), pady=(10, 4))
                if col_idx == 1:
                    row_idx += 1
                    col_idx = 0
                else:
                    col_idx = 1
            _render_field(cell, field)

        footer = ctk.CTkFrame(win, fg_color=COLORS["white"], corner_radius=0,
                              border_width=1, border_color=COLORS["line"])
        footer.grid(row=2, column=0, sticky="ew")
        def submit():
            values = {}
            for key, widget in widgets.items():
                values[key] = widget.get("1.0", "end").strip() if isinstance(widget, ctk.CTkTextbox) else widget.get().strip()
            try:
                on_submit(values)
                win.destroy()
                self.show_page(self.active_page)
            except Exception as exc:
                self.show_dialog("Tidak dapat menyimpan", str(exc), level="error", parent=win)
        self.secondary_button(footer, "Batal", win.destroy, width=105).pack(side="right", padx=(5, 23), pady=12)
        self.primary_button(footer, "Simpan Data  ✓", submit, width=145).pack(side="right", padx=5, pady=12)
        win.update_idletasks()
        win.grab_set()
        win.focus_force()

    def _pet_choices(self):
        pets = self.service.pets(owner_id=self._owner_id())
        self.pet_labels = {f"{p['pet']} ({p['kind']}) — {p['owner']} [ID:{p['id']}]": p['id'] for p in pets}
        return list(self.pet_labels)

    def _doctor_choices(self):
        doctors = self.service.doctors()
        self.doctor_labels = {f"{d['name']} — {d['specialty']} [ID:{d['id']}]": d['id'] for d in doctors}
        return list(self.doctor_labels)

    def _service_choices(self):
        services = self.service.services()
        self.service_labels = {f"{s['name']} — Rp{s['price']:,.0f} [ID:{s['id']}]": s for s in services}
        return list(self.service_labels)

    def _pet_id(self, label):
        if label not in self.pet_labels: raise ValueError("Pilih hewan dari daftar terlebih dahulu.")
        return self.pet_labels[label]

    # Pages ---------------------------------------------------------------
    def _ctk_photo(self, key, size, radius=12, centering=(0.5, 0.45)) -> ctk.CTkImage | None:
        """Load a local photograph and return a cached rounded CTkImage."""
        cache_key = (key, tuple(size), int(radius), tuple(centering))
        if cache_key in self._photo_cache:
            return self._photo_cache[cache_key]
        path = self._photo_dir / f"{key}.jpg"
        image = load_rounded_photo(path, tuple(size), radius=radius, centering=centering)
        if image is not None:
            self._photo_cache[cache_key] = image
        return image

    def _pet_photo_key(self, kind="", name=""):
        token = f"{kind} {name}".casefold()
        if "kucing" in token or "cat" in token:
            return "pet_cat"
        if "kelinci" in token or "rabbit" in token:
            return "pet_white_dog"
        if "corgi" in token:
            return "pet_corgi"
        if "putih" in token or "maltese" in token:
            return "pet_white_dog"
        return "pet_golden"

    def _photo_tile(self, parent, key, size=(54, 54), radius=12):
        image = self._ctk_photo(key, size)
        tile = ctk.CTkFrame(parent, width=size[0], height=size[1], fg_color=COLORS["mint2"], corner_radius=radius,
                            border_width=1, border_color=COLORS["line"])
        tile.pack_propagate(False)
        if image:
            ctk.CTkLabel(tile, text="", image=image, fg_color="transparent").place(
                relx=0.5, rely=0.5, anchor="center")
        else:
            ctk.CTkLabel(tile, text="🐾", text_color=COLORS["teal"],
                         font=ctk.CTkFont(family="Segoe UI Emoji", size=20)).place(
                relx=0.5, rely=0.5, anchor="center")
        return tile

    def _photo_kpi(self, parent, title, value, note, icon, bg, accent):
        tile = ctk.CTkFrame(parent, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
        tile.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        inner = ctk.CTkFrame(tile, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=13, pady=13)
        icon_box = ctk.CTkFrame(inner, width=42, height=42, corner_radius=13, fg_color=bg)
        icon_box.pack(side="left", padx=(0, 11))
        icon_box.pack_propagate(False)
        ctk.CTkLabel(icon_box, text=icon, text_color=accent,
                     font=ctk.CTkFont(family="Segoe UI Emoji", size=19)).place(relx=.5, rely=.5, anchor="center")
        detail = ctk.CTkFrame(inner, fg_color="transparent")
        detail.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(detail, text=title, text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(detail, text=str(value), text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=19, weight="bold")).pack(anchor="w", pady=(2, 0))
        ctk.CTkLabel(detail, text=note, text_color=accent,
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w", pady=(1, 0))
        return tile

    def _draw_dashboard_sales(self, canvas, months):
        """Draw a crisp bar + trendline dashboard revenue chart (no smooth=True blob)."""
        canvas.delete("all")
        width = max(canvas.winfo_width(), 430)
        height = max(canvas.winfo_height(), 190)
        left, right, top, bottom = 56, 18, 26, 36
        baseline = top + max(height - top - bottom, 80)
        plot_w = max(width - left - right, 100)
        plot_h = baseline - top

        values = [float(m.get("revenue", 0) or 0) for m in months]
        peak = max(values, default=0)
        axis_max = max(1.0, peak * 1.26)
        magnitude = 10 ** max(0, len(str(int(axis_max))) - 1)
        axis_max = max(magnitude, ((int(axis_max) + magnitude - 1) // magnitude) * magnitude)

        for tick in range(4):
            y = baseline - (tick / 3) * plot_h
            if tick == 0:
                canvas.create_line(left, y, width - right, y, fill="#CBD8D3", width=1.5)
            else:
                canvas.create_line(left, y, width - right, y, fill="#E6EEEC", width=1, dash=(3, 4))
            label = self._sales_compact_value(axis_max * tick / 3).replace("Rp", "")
            canvas.create_text(left - 8, y, text=label, fill="#6B7280", anchor="e", font=("Segoe UI", 8))

        if months and any(values):
            n = len(months)
            slot_w = plot_w / max(n, 1)
            bar_w = min(36, max(16, slot_w * 0.52))
            max_index = values.index(peak)
            points = []

            for i, item in enumerate(months):
                cx = left + slot_w * i + slot_w / 2
                val = values[i]
                bar_h = (val / axis_max) * plot_h
                y_top = baseline - bar_h
                is_hi = (i == max_index or i == n - 1)
                if bar_h > 1:
                    canvas.create_rectangle(
                        cx - bar_w / 2, y_top, cx + bar_w / 2, baseline,
                        fill="#0D6E61" if is_hi else "#BCE4D8", outline=""
                    )
                    cap_h = min(5, bar_h)
                    canvas.create_rectangle(
                        cx - bar_w / 2, y_top, cx + bar_w / 2, y_top + cap_h,
                        fill="#0B3B35" if is_hi else "#86C9B8", outline=""
                    )
                points.append((cx, y_top))

            if len(points) > 1:
                canvas.create_line(*[c for p in points for c in p], fill="#0B3B35",
                                   width=2, capstyle=tk.ROUND, joinstyle=tk.ROUND)

            for i, (cx, y_top) in enumerate(points):
                is_hi = (i == max_index or i == n - 1)
                r = 4 if is_hi else 3
                canvas.create_oval(
                    cx - r, y_top - r, cx + r, y_top + r,
                    fill="#10B981" if is_hi else "#FFFFFF",
                    outline="#0B3B35", width=1.8
                )
                canvas.create_text(
                    cx, max(top + 2, y_top - 12),
                    text=self._sales_compact_value(values[i]).replace("Rp", ""),
                    fill="#0B3B35" if is_hi else "#6B7280",
                    font=("Segoe UI", 8, "bold" if is_hi else "normal"),
                    anchor="s"
                )
                canvas.create_text(
                    cx, baseline + 16, text=months[i].get("label", ""),
                    fill="#0B3B35" if is_hi else "#6B7280",
                    font=("Segoe UI", 8, "bold" if is_hi else "normal")
                )
        else:
            canvas.create_text(width / 2, top + plot_h / 2,
                               text="Belum ada transaksi lunas pada periode ini",
                               fill=COLORS["muted"], font=("Segoe UI", 9, "bold"))

    def _dashboard_panel(self, parent, title, icon="•", action=None):
        panel = ctk.CTkFrame(parent, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
        header = ctk.CTkFrame(panel, fg_color="transparent")
        header.pack(fill="x", padx=15, pady=(13, 7))
        ctk.CTkLabel(header, text=icon, text_color=COLORS["teal"],
                     font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold")).pack(side="left", padx=(0,8))
        ctk.CTkLabel(header, text=title, text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")).pack(side="left")
        if action:
            ctk.CTkButton(header, text="Lihat semua  →", width=95, height=25, corner_radius=8,
                          fg_color="transparent", hover_color=COLORS["mint2"], text_color=COLORS["teal"],
                          font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold"),
                          command=action).pack(side="right")
        ctk.CTkFrame(panel, height=1, fg_color=COLORS["line"]).pack(fill="x", padx=14)
        body = ctk.CTkFrame(panel, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=10)
        return panel, body

    def page_dashboard(self):
        """Photo-rich clinic dashboard inspired by modern veterinary SaaS layouts."""
        data = self.service.dashboard()
        trend = self.service.sales_trend(6)
        report = self.service.report_summary()
        appointments = self.service.appointments()
        today = date.today().isoformat()
        today_appointments = [a for a in appointments if str(a["scheduled_at"]).startswith(today)
                              and a["status"] != "Dibatalkan"]
        today_appointments.sort(key=lambda a: a["scheduled_at"])
        boarding_active = self.service.boarding()
        active_boarding = [b for b in boarding_active if b["status"] not in ("Check-out", "Dibatalkan")]

        # Header / welcome area with a large real photograph.
        page_pad = ctk.CTkFrame(self.content, fg_color="transparent")
        page_pad.pack(fill="x", padx=18, pady=(17, 8))
        top = ctk.CTkFrame(page_pad, fg_color="transparent")
        top.pack(fill="x")
        welcome = ctk.CTkFrame(top, fg_color=THEME["card_white"], corner_radius=24, border_width=0)
        welcome.pack(side="left", fill="both", expand=True, padx=(0, 10))
        welcome.grid_columnconfigure(0, weight=1)
        welcome.grid_columnconfigure(1, weight=0)
        copy = ctk.CTkFrame(welcome, fg_color="transparent")
        copy.grid(row=0, column=0, sticky="w", padx=22, pady=19)
        ctk.CTkLabel(copy, text="PAWCARE+  •  SMART VETERINARY CLINIC", text_color=THEME["accent_bright"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(copy, text="Selamat datang, Owner! 👋", text_color="#111827",
                     font=ctk.CTkFont(family="Segoe UI", size=21, weight="bold")).pack(anchor="w", pady=(7, 4))
        ctk.CTkLabel(copy, text="Kelola pasien, appointment, perawatan, dan pet hotel\ndalam satu ruang kerja yang terintegrasi.",
                     text_color="#6B7280", justify="left",
                     font=ctk.CTkFont(family="Segoe UI", size=10)).pack(anchor="w")
        self.primary_button(copy, "Buat Appointment  →", self.form_appointment, width=175).pack(anchor="w", pady=(13, 0))
        hero_photo = self._ctk_photo("hero_vet_dog", (360, 190), radius=12)
        if hero_photo:
            ctk.CTkLabel(welcome, text="", image=hero_photo, fg_color="transparent").grid(
                row=0, column=1, sticky="e", padx=(2, 8), pady=8)

        quick = ctk.CTkFrame(top, fg_color=THEME["card_white"], corner_radius=24, border_width=0)
        quick.pack(side="right", fill="y")
        ctk.CTkLabel(quick, text="Aksi Cepat", text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")).pack(anchor="w", padx=14, pady=(12, 8))
        quick_grid = ctk.CTkFrame(quick, fg_color="transparent")
        quick_grid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        quick_actions = [
            ("▦", "Appointment", self.form_appointment, "#ECFDF5", "#0B3B35"),
            ("✚", "Rekam Medis", self.form_medical, "#F5F3FF", "#7C3AED"),
            ("⌂", "Pet Hotel", self.form_boarding, "#ECFDF5", "#10B981"),
            ("▣", "Transaksi", self.form_transaction, "#EFF6FF", "#2563EB"),
        ]
        for index, (symbol, label, command, bg, accent) in enumerate(quick_actions):
            r, c = divmod(index, 2)
            tile = ctk.CTkButton(quick_grid, text=f"{symbol}\n{label}", command=command,
                                 width=105, height=69, corner_radius=13, fg_color=bg,
                                 hover_color=COLORS["mint"], text_color=accent,
                                 font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"))
            tile.grid(row=r, column=c, padx=4, pady=4, sticky="nsew")
        quick_grid.grid_columnconfigure(0, weight=1)
        quick_grid.grid_columnconfigure(1, weight=1)

        # KPI cards.
        strip = ctk.CTkFrame(page_pad, fg_color="transparent")
        strip.pack(fill="x", pady=(10, 6))
        self._photo_kpi(strip, "Total Hewan", data["pets"], "Pasien terdaftar", "🐾", "#ECFDF5", "#0D6E61")
        self._photo_kpi(strip, "Appointment Hari Ini", data["appointments_today"], "Jadwal klinik", "▦", "#F5F3FF", "#7C3AED")
        self._photo_kpi(strip, "Pet Hotel Aktif", len(active_boarding), "Reservasi aktif", "⌂", "#ECFDF5", "#10B981")
        self._photo_kpi(strip, "Pendapatan Bulan Ini", f"Rp{trend['current_revenue']:,.0f}", "Transaksi lunas", "↗", "#EFF6FF", "#2563EB")

        # Middle row: revenue chart, today's visits and operational reminders.
        middle = ctk.CTkFrame(page_pad, fg_color="transparent")
        middle.pack(fill="x", pady=(0, 8))
        middle.grid_columnconfigure(0, weight=5)
        middle.grid_columnconfigure(1, weight=4)
        middle.grid_columnconfigure(2, weight=3)

        chart_panel, chart_body = self._dashboard_panel(middle, "Tren Pendapatan", "▥",
                                                        action=lambda: self.show_page("Laporan"))
        chart_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        chart_total = ctk.CTkFrame(chart_body, fg_color="transparent")
        chart_total.pack(fill="x", padx=4, pady=(0, 2))
        ctk.CTkLabel(chart_total, text=self._sales_compact_value(trend["total_revenue"]),
                     text_color=COLORS["ink"], font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(chart_total, text="Total penjualan enam bulan terakhir • transaksi lunas",
                     text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=8)).pack(anchor="w")
        chart = tk.Canvas(chart_body, height=205, bg=COLORS["white"], highlightthickness=0, bd=0)
        chart.pack(fill="x", expand=True, padx=1, pady=(3, 0))
        chart.bind("<Configure>", lambda _e, c=chart, m=trend["months"]: self._draw_dashboard_sales(c, m))
        chart.after_idle(lambda c=chart, m=trend["months"]: self._draw_dashboard_sales(c, m))

        agenda_panel, agenda_body = self._dashboard_panel(middle, "Appointment Hari Ini", "▦",
                                                           action=lambda: self.show_page("Appointment & Antrean"))
        agenda_panel.grid(row=0, column=1, sticky="nsew", padx=7)
        if today_appointments:
            for appointment in today_appointments[:4]:
                row = ctk.CTkFrame(agenda_body, fg_color=COLORS["surface2"], corner_radius=11)
                row.pack(fill="x", pady=4)
                photo_key = self._pet_photo_key(appointment.get("pet_kind", ""), appointment.get("pet", ""))
                pic = self._photo_tile(row, photo_key, (43,43), 10)
                pic.pack(side="left", padx=8, pady=7)
                detail = ctk.CTkFrame(row, fg_color="transparent")
                detail.pack(side="left", fill="x", expand=True, pady=7)
                ctk.CTkLabel(detail, text=appointment["pet"], text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w")
                ctk.CTkLabel(detail, text=f"{appointment['doctor']} • {appointment['service']}",
                             text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=7)).pack(anchor="w", pady=(2,0))
                time_text = str(appointment["scheduled_at"])[11:16] if len(str(appointment["scheduled_at"])) >= 16 else str(appointment["scheduled_at"])
                ctk.CTkLabel(row, text=time_text, text_color=COLORS["teal"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(side="right", padx=10)
        else:
            ctk.CTkLabel(agenda_body, text="Belum ada appointment untuk hari ini.", text_color=COLORS["muted"],
                         font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", padx=5, pady=18)

        reminders_panel, reminders_body = self._dashboard_panel(middle, "Pengingat & Informasi", "♧")
        reminders_panel.grid(row=0, column=2, sticky="nsew", padx=(7, 0))
        medicines = self.service.medicines()
        low_stock = [m for m in medicines if m["stock"] <= m["min_stock"]]
        vaccine_due = self.service.vaccinations(upcoming_only=True)
        reminder_items = []
        if vaccine_due:
            reminder_items.append(("✚", f"{len(vaccine_due)} jadwal vaksin", "Periksa jadwal vaksinasi", "#EFF6FF", "#2563EB"))
        if low_stock:
            reminder_items.append(("▣", f"{len(low_stock)} stok menipis", "Perlu ditinjau untuk restock", "#ECFDF5", "#10B981"))
        if active_boarding:
            reminder_items.append(("⌂", f"{len(active_boarding)} hewan di pet hotel", "Pantau status penitipan", "#F5F3FF", "#7C3AED"))
        if not reminder_items:
            reminder_items.append(("✓", "Semua terkendali", "Tidak ada pengingat prioritas", "#ECFDF5", "#0D6E61"))
        for icon, title, note, bg, accent in reminder_items[:4]:
            line = ctk.CTkFrame(reminders_body, fg_color=bg, corner_radius=11)
            line.pack(fill="x", pady=5)
            ctk.CTkLabel(line, text=icon, text_color=accent,
                         font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(side="left", padx=10, pady=9)
            text = ctk.CTkFrame(line, fg_color="transparent")
            text.pack(side="left", fill="x", expand=True, pady=7)
            ctk.CTkLabel(text, text=title, text_color=COLORS["ink"],
                         font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
            ctk.CTkLabel(text, text=note, text_color=COLORS["muted"],
                         font=ctk.CTkFont(family="Segoe UI", size=7), wraplength=155).pack(anchor="w", pady=(2,0))

        # Bottom row: real service ranking and a photo-led clinic banner.
        bottom = ctk.CTkFrame(page_pad, fg_color="transparent")
        bottom.pack(fill="x", pady=(0, 16))
        bottom.grid_columnconfigure(0, weight=5)
        bottom.grid_columnconfigure(1, weight=4)
        services_panel, services_body = self._dashboard_panel(bottom, "Layanan Terlaris", "♕",
                                                                action=lambda: self.show_page("Laporan"))
        services_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        top_services = report["top_services"]
        maximum = max((float(item["quantity"] or 0) for item in top_services), default=0)
        if top_services:
            for idx, item in enumerate(top_services[:4], start=1):
                r = ctk.CTkFrame(services_body, fg_color="transparent")
                r.pack(fill="x", pady=5)
                ctk.CTkLabel(r, text=f"{idx:02d}", width=27, text_color=COLORS["teal"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(side="left")
                detail = ctk.CTkFrame(r, fg_color="transparent")
                detail.pack(side="left", fill="x", expand=True)
                ctk.CTkLabel(detail, text=item["name"], text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
                bar = ctk.CTkProgressBar(detail, height=7, corner_radius=5, fg_color="#F3F6F5", progress_color=COLORS["teal"])
                bar.pack(fill="x", pady=(4,0))
                bar.set(float(item["quantity"] or 0)/maximum if maximum else 0)
                ctk.CTkLabel(r, text=f"{item['quantity']} transaksi", text_color=COLORS["muted"],
                             font=ctk.CTkFont(family="Segoe UI", size=8)).pack(side="right", padx=(8,0))
        else:
            ctk.CTkLabel(services_body, text="Belum ada transaksi layanan berstatus lunas.",
                         text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", pady=16)

        promo = ctk.CTkFrame(bottom, fg_color=THEME["mint_soft"], corner_radius=24, border_width=0)
        promo.grid(row=0, column=1, sticky="nsew", padx=(7,0))
        promo.grid_columnconfigure(0, weight=1)
        copy = ctk.CTkFrame(promo, fg_color="transparent")
        copy.grid(row=0, column=0, sticky="w", padx=16, pady=16)
        ctk.CTkLabel(copy, text="PAWCARE+ CARE MOMENT", text_color=COLORS["teal"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(copy, text="Rawat, lindungi,\ndan bahagiakan mereka.", text_color=COLORS["navy"],
                     justify="left", font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(anchor="w", pady=(6,4))
        ctk.CTkLabel(copy, text="Layanan kesehatan dan pet hotel\ndalam satu sistem terintegrasi.",
                     text_color="#6B7280", justify="left",
                     font=ctk.CTkFont(family="Segoe UI", size=8)).pack(anchor="w")
        care_photo = self._ctk_photo("clinic_care", (210, 145))
        if care_photo:
            ctk.CTkLabel(promo, text="", image=care_photo, fg_color="transparent").grid(
                row=0, column=1, sticky="e", padx=9, pady=9)

    def page_pets(self):
        self.section_intro("Pemilik & Hewan Peliharaan", "Satu pemilik dapat memiliki beberapa hewan dalam satu data pemilik.",
                           [("+ Tambah Hewan", self.form_pet)])
        pet_data = self.service.pets()
        if pet_data:
            photo_panel, photo_body = self._dashboard_panel(self.content, "Galeri Pasien Hewan", "🐾")
            gallery = ctk.CTkFrame(photo_body, fg_color="transparent")
            gallery.pack(fill="x")
            for pet in pet_data[:5]:
                tile = ctk.CTkFrame(gallery, fg_color=COLORS["surface2"], corner_radius=12,
                                    border_width=1, border_color=COLORS["line"])
                tile.pack(side="left", fill="both", expand=True, padx=4, pady=3)
                pet_image = self._ctk_photo(self._pet_photo_key(pet.get("kind", ""), pet.get("pet", "")), (112, 72))
                if pet_image:
                    ctk.CTkLabel(tile, text="", image=pet_image, fg_color="transparent").pack(fill="x", padx=5, pady=(5, 3))
                ctk.CTkLabel(tile, text=pet["pet"], text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w", padx=9)
                ctk.CTkLabel(tile, text=f"{pet['kind']} • {pet['owner']}", text_color=COLORS["muted"],
                             font=ctk.CTkFont(family="Segoe UI", size=7)).pack(anchor="w", padx=9, pady=(1, 8))
        rows = []
        for p in pet_data:
            action=("ACTION",[("Edit",lambda pet=p:self.form_edit_pet(pet))])
            rows.append([p["id"],p["owner"],p["phone"],p["pet"],p["kind"],p["breed"] or "-",p["age"],f"{p['weight']:g} kg",action])
        box = self.panel("Data hewan terdaftar")
        self.render_table(box, ["ID","Pemilik","Telepon","Hewan","Jenis","Ras","Usia","Berat","Aksi"], rows,
                          [1,2,1,2,1,1,1,1,1])
        owners = self.panel("Data pemilik")
        own_rows = [[o["id"],o["name"],o["phone"] or "-",o["email"] or "-",o["pet_count"]] for o in self.service.owners()]
        self.render_table(owners,["ID","Nama Pemilik","Telepon","Email","Jumlah Hewan"],own_rows,[1,2,2,3,1])

    def form_edit_pet(self, pet):
        self.open_form(f"Edit Data Hewan — {pet['pet']}", [
            {"key":"owner","label":"Nama pemilik","default":pet["owner"]},
            {"key":"phone","label":"Nomor telepon","default":pet["phone"]},
            {"key":"email","label":"Email","default":pet["email"]},
            {"key":"name","label":"Nama hewan","default":pet["pet"]},
            {"key":"kind","label":"Jenis hewan","choices":["Kucing","Anjing","Kelinci","Lainnya"],"default":pet["kind"]},
            {"key":"breed","label":"Ras","default":pet["breed"]},
            {"key":"size","label":"Ukuran","choices":["Kecil","Sedang","Besar"],"default":pet["size"]},
            {"key":"age","label":"Usia (tahun)","default":str(pet["age"])},
            {"key":"weight","label":"Berat badan (kg)","default":str(pet["weight"])},
            {"key":"notes","label":"Catatan perawatan","multiline":True,"default":pet["notes"]},
        ], lambda v:self.service.update_pet(pet["id"],v["owner"],v["name"],v["kind"],v["size"],int(v["age"]),v["breed"],float(v["weight"] or 0),v["notes"],v["phone"],v["email"]))

    def form_pet(self):
        self.open_form("Tambah Pemilik & Hewan", [
            {"key":"owner","label":"Nama pemilik"},{"key":"phone","label":"Nomor telepon"},
            {"key":"email","label":"Email"},{"key":"name","label":"Nama hewan"},
            {"key":"kind","label":"Jenis hewan","choices":["Kucing","Anjing","Kelinci","Lainnya"]},
            {"key":"breed","label":"Ras"},{"key":"size","label":"Ukuran","choices":["Kecil","Sedang","Besar"]},
            {"key":"age","label":"Usia (tahun)","default":"0"},{"key":"weight","label":"Berat badan (kg)","default":"0"},
            {"key":"notes","label":"Catatan / riwayat perawatan awal","multiline":True},
        ], lambda v: self.service.add_pet(v["owner"],v["name"],v["kind"],v["size"],int(v["age"]),v["breed"],float(v["weight"] or 0),v["notes"],v["phone"],v["email"]))

    def _kpi_strip(self, items, parent=None):
        """Render a responsive row of Fluid Emerald floating KPI summary cards."""
        host = parent or self.content
        row = ctk.CTkFrame(host, fg_color="transparent")
        row.pack(fill="x", padx=28, pady=(0, 14))
        for idx, item in enumerate(items):
            title, value, note, icon, bg_color, fg_color = item
            row.grid_columnconfigure(idx, weight=1, uniform="kpi_strip")
            card = ctk.CTkFrame(row, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 6, 0 if idx == len(items) - 1 else 6))
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=16, pady=14)
            badge = ctk.CTkFrame(inner, fg_color=bg_color, corner_radius=20, width=40, height=40)
            badge.pack(side="left", padx=(0, 12))
            badge.pack_propagate(False)
            ctk.CTkLabel(badge, text=icon, text_color=fg_color,
                         font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold")).pack(expand=True)
            txt = ctk.CTkFrame(inner, fg_color="transparent")
            txt.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(txt, text=title, text_color=THEME["text_muted"],
                         font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), anchor="w").pack(anchor="w")
            ctk.CTkLabel(txt, text=str(value), text_color=THEME["text_dark"],
                         font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"), anchor="w").pack(anchor="w")
            ctk.CTkLabel(txt, text=note, text_color=fg_color,
                         font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"), anchor="w").pack(anchor="w")
        return row

    def _meter_bar(self, parent, label, right_text, ratio, bar_color=None):
        """Render a clean labeled CTkProgressBar row inside a panel."""
        item = ctk.CTkFrame(parent, fg_color="transparent")
        item.pack(fill="x", padx=18, pady=(0, 10))
        top = ctk.CTkFrame(item, fg_color="transparent")
        top.pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(top, text=label, text_color=THEME["text_dark"],
                     font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold")).pack(side="left")
        ctk.CTkLabel(top, text=right_text, text_color=THEME["text_muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=10)).pack(side="right")
        bar = ctk.CTkProgressBar(item, height=9, corner_radius=5,
                                 fg_color=THEME["input_fill"],
                                 progress_color=bar_color or THEME["accent_bright"])
        bar.pack(fill="x")
        bar.set(max(0.0, min(1.0, float(ratio))))
        return bar

    def page_appointments(self):
        self.section_intro("Appointment & Priority Queue", "Jadwal dokter divalidasi agar tidak saling bertabrakan; antrean diurutkan berdasarkan prioritas medis.",
                           [("+ Tambah Dokter", self.form_doctor), ("+ Buat Appointment", self.form_appointment)])
        all_appts = self.service.appointments()
        all_queue = self.service.queue()
        urgent_cnt = sum(1 for q in all_queue if str(q.get("priority", "")).lower() in ("darurat", "tinggi", "urgent", "high"))
        done_cnt = sum(1 for a in all_appts if a.get("status") == "Selesai")
        billable_cnt = sum(1 for a in all_appts if a.get("status") == "Selesai" and not a.get("invoice_id"))
        self._kpi_strip([
            ("Antrean Aktif", len(all_queue), "Diurutkan prioritas medis", "◷", THEME["mint_soft"], THEME["btn_primary"]),
            ("Prioritas Tinggi", urgent_cnt, "Didahulukan di antrean", "!", THEME["soft_red"], THEME["red"]),
            ("Selesai", done_cnt, "Total pemeriksaan selesai", "✓", THEME["soft_blue"], THEME["blue"]),
            ("Siap Ditagihkan", billable_cnt, "Menunggu pembuatan invoice", "Rp", THEME["soft_amber"], THEME["amber"]),
        ])
        qbox = self.panel("Antrean pemeriksaan — prioritas tertinggi ditampilkan lebih dahulu")
        qrows = [[q["id"],q["pet"],q["doctor"],q["priority"],q["scheduled_at"],q["status"]] for q in self.service.queue()]
        self.render_table(qbox,["ID","Hewan","Dokter","Prioritas","Jadwal","Status"],qrows,[1,2,2,1,2,1])
        abox = self.panel("Jadwal konsultasi & pemeriksaan")
        arows=[]
        billable = []
        for a in self.service.appointments():
            action = ("ACTION", [("Mulai", lambda aid=a["id"]: self._appointment_status(aid,"Sedang Diperiksa")),
                                 ("Selesai", lambda aid=a["id"]: self._appointment_status(aid,"Selesai")),
                                 ("Batal", lambda aid=a["id"]: self._appointment_status(aid,"Dibatalkan"))])
            arows.append([a["id"],a["scheduled_at"],a["pet"],a["doctor"],a["service"],a["priority"],a["status"],action])
            if a["status"] == "Selesai" and not a.get("invoice_id"):
                billable.append([a["id"],a["scheduled_at"],a["pet"],a["owner"],a["service"],
                                 f"Rp{a['service_price']:,.0f}",
                                 ("ACTION", [("Buat Tagihan", lambda item=a: self.form_transaction_from_appointment(item))])])
        self.render_table(abox,["ID","Waktu","Hewan","Dokter","Layanan","Prioritas","Status","Aksi"],arows,[1,2,2,2,2,1,1,2])
        invoice_box = self.panel("Appointment selesai — siap dibuatkan tagihan")
        ctk.CTkLabel(invoice_box,
            text="Tagihan dibuat dari layanan appointment, lalu otomatis terhubung ke akun Customer pemilik hewan.",
            text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=11), anchor="w", wraplength=900
        ).pack(anchor="w", padx=16, pady=(0, 10))
        self.render_table(invoice_box,["ID App.","Jadwal","Hewan","Pemilik","Layanan","Tarif","Aksi"],
                          billable,[1,2,2,2,2,2,2])
        dbox = self.panel("Akun akses dokter")
        doctor_rows = []
        for doctor in self.service.doctors():
            if doctor.get("login_username"):
                access = f"Aktif: {doctor['login_username']}"
                action = "-"
            else:
                access = "Belum memiliki akun"
                action = ("ACTION", [("Buat Akun", lambda item=doctor: self.form_doctor_account(item))])
            doctor_rows.append([doctor["name"], doctor["specialty"],
                                f"{doctor['work_start']}–{doctor['work_end']}", access, action])
        self.render_table(dbox, ["Nama Dokter", "Spesialisasi", "Jam Praktik", "Akses Login", "Aksi"],
                          doctor_rows, [2, 2, 2, 2, 1])

    def _appointment_status(self, aid, status):
        try: self.service.update_appointment_status(aid,status); self.show_page(self.active_page)
        except Exception as exc: self.show_dialog("Appointment", str(exc), level="error")

    def form_doctor(self):
        def save(v):
            self.service.add_doctor_with_account(v["name"], v["specialty"], v["phone"],
                                                 v["work_start"], v["work_end"],
                                                 v["username"], v["password"])
        self.open_form("Tambah Dokter & Akun Login", [
            {"key":"name","label":"Nama dokter"},{"key":"specialty","label":"Spesialisasi","choices":["Umum","Bedah","Kulit","Gigi","Internal Medicine","Lainnya"],"readonly":False},
            {"key":"phone","label":"Nomor telepon"},
            {"key":"work_start","label":"Jam mulai praktik (HH:MM)","default":"08:00"},
            {"key":"work_end","label":"Jam selesai praktik (HH:MM)","default":"17:00"},
            {"key":"username","label":"Username login dokter"},
            {"key":"password","label":"Password login (minimal 8 karakter)","password":True},
        ], save, size=(560,700))

    def form_doctor_account(self, doctor):
        self.open_form(f"Buat Akun Login — {doctor['name']}", [
            {"key":"username", "label":"Username login dokter"},
            {"key":"password", "label":"Password login (minimal 8 karakter)", "password":True},
        ], lambda v: self.service.create_doctor_account(doctor["id"], v["username"], v["password"]),
           size=(520,420))

    def form_appointment(self):
        pets, doctors, services = self._pet_choices(), self._doctor_choices(), self._service_choices()
        if not pets: self.show_dialog("Data belum tersedia", "Tambahkan data hewan terlebih dahulu.", level="warning"); return
        if not doctors: self.show_dialog("Dokter belum tersedia", "Tambahkan dokter terlebih dahulu.", level="warning"); return
        if not services: self.show_dialog("Layanan belum tersedia", "Tambahkan layanan terlebih dahulu.", level="warning"); return
        def save(v):
            sid=self.service_labels[v["service"]]["id"]
            self.service.add_appointment(self._pet_id(v["pet"]),self.doctor_labels[v["doctor"]],sid,v["scheduled_at"],v["priority"],v["duration"] or None,v["notes"])
        self.open_form("Buat Appointment", [
            {"key":"pet","label":"Pilih hewan","choices":pets},
            {"key":"doctor","label":"Dokter","choices":doctors},
            {"key":"service","label":"Layanan","choices":services},
            {"key":"scheduled_at","label":"Tanggal & waktu (YYYY-MM-DD HH:MM)","default":datetime_local()},
            {"key":"priority","label":"Prioritas pemeriksaan","choices":["Normal","Rendah","Tinggi","Darurat"]},
            {"key":"duration","label":"Durasi (menit, kosong = durasi layanan)","default":""},
            {"key":"notes","label":"Catatan","multiline":True},
        ],save)

    def page_medical(self):
        self.section_intro("Rekam Medis & Pengingat Vaksin", "Simpan hasil pemeriksaan dan pantau jadwal vaksinasi atau kontrol berikutnya.",
                           [("+ Rekam Medis", self.form_medical), ("+ Jadwal Vaksin", self.form_vaccine)])
        med_rows = self.service.medical_records()
        vac_rows = self.service.vaccinations()
        vac_sched = sum(1 for v in vac_rows if v.get("status") == "Terjadwal")
        vac_done = sum(1 for v in vac_rows if v.get("status") == "Selesai")
        self._kpi_strip([
            ("Total Rekam Medis", len(med_rows), "Catatan kunjungan tersimpan", "✚", THEME["mint_soft"], THEME["btn_primary"]),
            ("Vaksin Terjadwal", vac_sched, "Menunggu jadwal imunisasi", "◷", THEME["soft_amber"], THEME["amber"]),
            ("Vaksin Selesai", vac_done, "Imunisasi terverifikasi", "✓", THEME["soft_blue"], THEME["blue"]),
        ])
        records=self.panel("Riwayat pemeriksaan")
        rows=[[r["id"],r["visit_date"],r["pet"],r["doctor_name"],r["complaint"],r["diagnosis"],r["treatment"]] for r in self.service.medical_records()]
        self.render_table(records,["ID","Tanggal","Hewan","Dokter","Keluhan","Diagnosis","Tindakan"],rows,[1,1,2,2,2,2,2])
        vbox=self.panel("Pengingat vaksinasi — jadwal terdekat ditandai")
        vrows=[]
        for v in self.service.vaccinations():
            action=("ACTION",[("Tandai selesai",lambda vid=v["id"]:self._vaccine_status(vid,"Selesai"))]) if v["status"]=="Terjadwal" else "-"
            vrows.append([v["id"],v["pet"],v["vaccine_name"],v["due_date"],v["status"],action])
        self.render_table(vbox,["ID","Hewan","Vaksin","Jatuh Tempo","Status","Aksi"],vrows,[1,2,2,2,1,2])

    def form_medical(self):
        pets=self._pet_choices()
        if not pets: self.show_dialog("Data belum tersedia", "Tambahkan hewan terlebih dahulu.", level="warning"); return
        meds=self.service.medicines()
        self.medical_medicine_labels={"-- Tidak menggunakan stok obat --":None}
        self.medical_medicine_labels.update({f"{m['name']} — stok {m['stock']} [ID:{m['id']}]":m['id'] for m in meds})
        def save(v):
            med_id=self.medical_medicine_labels[v["inventory_medicine"]]
            self.service.add_medical_record(self._pet_id(v["pet"]),v["doctor"],v["visit_date"],v["complaint"],v["diagnosis"],v["treatment"],v["medication"],v["notes"],v["next_vaccine"],v["vaccine_due"],med_id,int(v["medicine_qty"] or 0))
        self.open_form("Tambah Rekam Medis",[
            {"key":"pet","label":"Hewan","choices":pets},{"key":"doctor","label":"Nama dokter"},
            {"key":"visit_date","label":"Tanggal kunjungan (YYYY-MM-DD)","default":date.today().isoformat()},
            {"key":"complaint","label":"Keluhan","multiline":True},{"key":"diagnosis","label":"Diagnosis dokter","multiline":True},
            {"key":"treatment","label":"Tindakan medis","multiline":True},{"key":"medication","label":"Catatan obat yang diberikan"},
            {"key":"inventory_medicine","label":"Kurangi stok obat (opsional)","choices":list(self.medical_medicine_labels)},
            {"key":"medicine_qty","label":"Jumlah obat yang digunakan","default":"0"},
            {"key":"notes","label":"Catatan tambahan","multiline":True},
            {"key":"next_vaccine","label":"Vaksin berikutnya (opsional)"},{"key":"vaccine_due","label":"Tanggal vaksin (YYYY-MM-DD, opsional)"},
        ],save)

    def form_vaccine(self):
        pets=self._pet_choices()
        if not pets: self.show_dialog("Data belum tersedia", "Tambahkan hewan terlebih dahulu.", level="warning"); return
        self.open_form("Jadwalkan Vaksinasi",[
            {"key":"pet","label":"Hewan","choices":pets},{"key":"vaccine","label":"Nama vaksin"},
            {"key":"due","label":"Tanggal vaksin (YYYY-MM-DD)","default":date.today().isoformat()},
            {"key":"notes","label":"Catatan","multiline":True},
        ],lambda v:self.service.add_vaccination(self._pet_id(v["pet"]),v["vaccine"],v["due"],v["notes"]),size=(520,500))

    def _vaccine_status(self, vid, status):
        self.service.update_vaccination_status(vid,status); self.show_page(self.active_page)

    def page_boarding(self):
        self.section_intro("Pet Hotel & Intelligent Kennel Allocation", "Sistem mencocokkan jenis dan ukuran hewan serta memeriksa ketersediaan kandang pada rentang tanggal.",
                           [("+ Reservasi Penitipan", self.form_boarding)])
        b_all = self.service.boarding()
        checked_in = sum(1 for b in b_all if b.get("status") == "Check-in")
        booked = sum(1 for b in b_all if b.get("status") == "Dipesan")
        checked_out = sum(1 for b in b_all if b.get("status") == "Check-out")
        total_active = max(1, checked_in + booked)
        occ_ratio = checked_in / max(6, total_active)
        self._kpi_strip([
            ("Sedang Menginap", checked_in, "Status Check-in aktif", "⌂", THEME["mint_soft"], THEME["btn_primary"]),
            ("Reservasi Dipesan", booked, "Menunggu jadwal Check-in", "◷", THEME["soft_amber"], THEME["amber"]),
            ("Sudah Check-out", checked_out, "Riwayat selesai menginap", "✓", THEME["soft_blue"], THEME["blue"]),
        ])
        occ_panel = self.panel("Tingkat Okupansi Penitipan Aktif")
        self._meter_bar(occ_panel, "Hunian Kamar Saat Ini", f"{checked_in} tamu aktif • {int(occ_ratio * 100)}%", occ_ratio, THEME["accent_bright"])
        box=self.panel("Reservasi dan status penitipan")
        rows=[]
        for b in self.service.boarding():
            actions=[]
            if b["status"]=="Dipesan": actions.append(("Check-in",lambda bid=b["id"]:self._boarding_status(bid,"Check-in")))
            if b["status"]=="Check-in": actions.append(("Check-out",lambda bid=b["id"]:self._boarding_status(bid,"Check-out")))
            if b["status"] != "Check-out": actions.append(("Set Tarif",lambda row=b:self.form_boarding_price(row)))
            price_text = f"Rp{b['price']:,.0f}" if b["price"] > 0 else "Belum ditetapkan"
            rows.append([b["id"],b["pet"],b["start_date"],b["end_date"],b["kennel_code"],price_text,b["status"],("ACTION",actions) if actions else "-"])
        self.render_table(box,["ID","Hewan","Mulai","Selesai","Kandang","Biaya","Status","Aksi"],rows,[1,2,1,1,1,1,1,2])

    def form_boarding(self):
        pets=self._pet_choices()
        if not pets: self.show_dialog("Data belum tersedia", "Tambahkan hewan terlebih dahulu.", level="warning"); return
        self.open_form("Reservasi Pet Hotel",[
            {"key":"pet","label":"Pilih hewan","choices":pets},
            {"key":"start","label":"Tanggal check-in (YYYY-MM-DD)","default":date.today().isoformat()},
            {"key":"end","label":"Tanggal check-out (YYYY-MM-DD)","default":date.today().isoformat()},
            {"key":"price","label":"Total biaya penitipan (Rp)","default":"0"},
        ],lambda v:self._save_boarding(v))

    def _save_boarding(self,v):
        code=self.service.book(self._pet_id(v["pet"]),v["start"],v["end"],float(v["price"] or 0))
        self.show_dialog("Kandang direkomendasikan", f"Reservasi tersimpan pada kandang {code}.", parent=self)

    def form_boarding_price(self, booking):
        self.open_form(f"Atur Tarif Penitipan — {booking['pet']}", [
            {"key":"price","label":"Total biaya penitipan (Rp)","default":str(booking["price"])},
        ], lambda v:self.service.update_boarding_price(booking["id"],float(v["price"] or 0)), size=(500,330))

    def _boarding_status(self,bid,status):
        self.service.update_boarding_status(bid,status); self.show_page(self.active_page)

    def page_inventory(self):
        self.section_intro("Medicine Inventory & Restock Recommendation", "Pantau batch, FEFO, stok minimum, kedaluwarsa, dan rekomendasi pengadaan.",
                           [("+ Tambah Obat", self.form_medicine), ("+ Tambah Batch", self.form_batch), ("Hitung Restock", self.generate_restock)])
        inv_meds = self.service.medicines()
        low_cnt = sum(1 for m in inv_meds if m["stock"] <= m["min_stock"])
        safe_cnt = len(inv_meds) - low_cnt
        pending_restock = len(self.service.restock_decisions(pending_only=True))
        self._kpi_strip([
            ("Total SKU Obat", len(inv_meds), "Item terdaftar di gudang", "▤", THEME["mint_soft"], THEME["btn_primary"]),
            ("Stok Aman", safe_cnt, "Di atas batas minimum", "✓", THEME["soft_blue"], THEME["blue"]),
            ("Stok Menipis", low_cnt, "Perlu perhatian restock", "!", THEME["soft_red"], THEME["red"]),
            ("Saran Restock", pending_restock, "Menunggu persetujuan", "↻", THEME["soft_amber"], THEME["amber"]),
        ])
        if inv_meds:
            meter_panel = self.panel("Indikator Kapasitas Stok (Prioritas Terendah)")
            ranked = sorted(inv_meds, key=lambda x: x["stock"] / max(1, x["min_stock"] * 2))[:6]
            for m in ranked:
                denom = max(1, m["min_stock"] * 2)
                ratio = m["stock"] / denom
                bcol = THEME["red"] if m["stock"] <= m["min_stock"] else (THEME["amber"] if ratio < 0.7 else THEME["accent_bright"])
                self._meter_bar(meter_panel, m["name"], f"{m['stock']} {m['unit']} (min. {m['min_stock']})", ratio, bcol)
        medbox=self.panel("Persediaan obat")
        mrows=[]
        today=date.today().isoformat()
        for m in self.service.medicines():
            status="Stok menipis" if m["stock"]<=m["min_stock"] else "Normal"
            if m["nearest_expiry"] and m["nearest_expiry"] <= (date.today() + timedelta(days=30)).isoformat(): status="Segera kedaluwarsa"
            mrows.append([m["id"],m["name"],m["category"],m["stock"],m["unit"],m["min_stock"],f"Rp{m['unit_price']:,.0f}",m["nearest_expiry"] or "-",status])
        self.render_table(medbox,["ID","Obat","Kategori","Stok","Unit","Min.","Harga/unit","Exp. Terdekat","Kondisi"],mrows,[1,2,1,1,1,1,2,2,2])
        batches=self.panel("Batch obat — FEFO menggunakan tanggal kedaluwarsa terdekat lebih dahulu")
        brows=[[b["id"],b["medicine"],b["batch_code"],b["quantity"],b["unit"],b["expiry_date"]] for b in self.service.batches()]
        self.render_table(batches,["ID","Obat","Batch","Jumlah","Unit","Kedaluwarsa"],brows,[1,2,2,1,1,2])
        usage=self.panel("Catat penggunaan obat (stok dikurangi otomatis dengan FEFO)")
        self.primary_button(usage,"Catat Penggunaan Obat",self.form_use_medicine).pack(anchor="w",padx=16,pady=(0,14))
        decision=self.panel("Rekomendasi pengadaan — perlu persetujuan admin")
        drows=[]
        for d in self.service.restock_decisions(pending_only=True):
            actions=("ACTION",[("Tinjau",lambda row=d:self.review_restock(row))])
            drows.append([d["id"],d["medicine"],d["suggested_quantity"],d["reason"],d["status"],actions])
        self.render_table(decision,["ID","Obat","Saran Beli","Alasan","Status","Aksi"],drows,[1,2,1,3,1,1])

    def form_medicine(self):
        self.open_form("Tambah Obat",[
            {"key":"name","label":"Nama obat / perlengkapan"},{"key":"category","label":"Kategori","choices":["Obat","Vitamin","Alat Medis","Perlengkapan"],"readonly":False},
            {"key":"unit","label":"Satuan","default":"pcs"},{"key":"min_stock","label":"Batas stok minimum","default":"5"},
            {"key":"unit_price","label":"Harga jual per unit (Rp)","default":"0"},
        ],lambda v:self.service.add_medicine(v["name"],v["category"],v["unit"],int(v["min_stock"]),float(v["unit_price"] or 0)),size=(520,580))

    def form_batch(self):
        meds=self.service.medicines()
        if not meds: self.show_dialog("Obat belum ada", "Tambahkan data obat terlebih dahulu.", level="warning"); return
        self.medicine_labels={f"{m['name']} [ID:{m['id']}]":m['id'] for m in meds}
        self.open_form("Tambah Batch Stok",[
            {"key":"medicine","label":"Pilih obat","choices":list(self.medicine_labels)},
            {"key":"batch","label":"Kode batch"},{"key":"quantity","label":"Jumlah stok","default":"0"},
            {"key":"expiry","label":"Tanggal kedaluwarsa (YYYY-MM-DD)"},
        ],lambda v:self.service.add_batch(self.medicine_labels[v["medicine"]],v["batch"],int(v["quantity"]),v["expiry"]),size=(520,520))

    def form_use_medicine(self):
        meds=self.service.medicines()
        if not meds: self.show_dialog("Obat belum ada", "Tambahkan data obat terlebih dahulu.", level="warning"); return
        self.medicine_labels={f"{m['name']} — stok {m['stock']} [ID:{m['id']}]":m['id'] for m in meds}
        self.open_form("Catat Penggunaan Obat (FEFO)",[
            {"key":"medicine","label":"Pilih obat","choices":list(self.medicine_labels)},
            {"key":"quantity","label":"Jumlah digunakan","default":"1"},{"key":"purpose","label":"Keperluan / tindakan","multiline":True},
        ],lambda v:self.service.use(self.medicine_labels[v["medicine"]],int(v["quantity"]),v["purpose"]),size=(520,520))

    def generate_restock(self):
        try:
            data=self.service.restock_forecast(14,30)
            count=0
            pending_ids={d["medicine_id"] for d in self.service.restock_decisions(pending_only=True)}
            for item in data:
                if item["suggested"]>0 and item["id"] not in pending_ids:
                    reason=f"Pemakaian {item['used_history']} unit / 30 hari; proyeksi 14 hari."
                    self.service.create_restock_decision(item["id"],item["suggested"],reason); count+=1
            self.show_dialog("Analisis stok", f"Analisis selesai. {count} rekomendasi baru dibuat untuk ditinjau admin.", parent=self)
            self.show_page(self.active_page)
        except Exception as exc: self.show_dialog("Analisis stok", str(exc), level="error")

    def review_restock(self,row):
        self.open_form(f"Tinjau Restock — {row['medicine']}",[
            {"key":"quantity","label":"Jumlah pembelian yang disetujui","default":str(row['suggested_quantity'])},
            {"key":"decision","label":"Keputusan","choices":["Disetujui","Ditolak"]},
        ],lambda v:self.service.resolve_restock(row["id"],v["decision"],int(v["quantity"])),size=(520,400))

    def page_transactions(self):
        self.section_intro("Layanan & Transaksi", "Kelola katalog layanan klinik serta tagihan konsultasi, vaksinasi, pemeriksaan, dan grooming.",
                           [("+ Tambah Layanan", self.form_service), ("+ Buat Transaksi", self.form_transaction)])
        tx_all = self.service.transactions()
        svc_all = self.service.services()
        paid_tx = [t for t in tx_all if t.get("status") == "Lunas"]
        unpaid_tx = [t for t in tx_all if t.get("status") != "Lunas"]
        paid_sum = sum(float(t.get("total", 0) or 0) for t in paid_tx)
        self._kpi_strip([
            ("Omzet Lunas", f"Rp{paid_sum:,.0f}", f"{len(paid_tx)} transaksi lunas", "Rp", THEME["mint_soft"], THEME["btn_primary"]),
            ("Transaksi Lunas", len(paid_tx), "Pembayaran terverifikasi", "✓", THEME["soft_blue"], THEME["blue"]),
            ("Menunggu Bayar", len(unpaid_tx), "Perlu pelunasan", "◷", THEME["soft_amber"], THEME["amber"]),
            ("Layanan Aktif", len(svc_all), "Katalog tarif klinik", "◇", THEME["soft_purple"], THEME["purple"]),
        ])
        sbox=self.panel("Katalog layanan")
        ctk.CTkLabel(
            sbox,
            text="Klik Edit untuk mengubah nama, kategori, harga, atau durasi. Harga baru berlaku untuk transaksi berikutnya.",
            text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=11), anchor="w", wraplength=900
        ).pack(anchor="w", padx=16, pady=(0, 10))
        srows=[]
        for svc in self.service.services():
            actions = ("ACTION", [
                ("Edit", lambda item=svc: self.form_service(item)),
                ("Hapus", lambda sid=svc["id"], name=svc["name"]: self.confirm_deactivate_service(sid, name)),
            ])
            srows.append([svc["id"],svc["name"],svc["category"],f"Rp{svc['price']:,.0f}",f"{svc['duration']} menit",actions])
        self.render_table(sbox,["ID","Layanan","Kategori","Tarif","Durasi","Aksi"],srows,[1,3,2,2,1,2])
        tbox=self.panel("Riwayat transaksi")
        trows=[]
        for t in self.service.transactions():
            action=("ACTION",[("Lunasi",lambda tid=t["id"]:self._payment_status(tid,"Lunas"))]) if t["status"]!="Lunas" else "-"
            trows.append([t["id"],t["transaction_date"],t["pet"] or "-",t["owner"] or "-",f"Rp{t['total']:,.0f}",t["payment_method"],t["status"],action])
        self.render_table(tbox,["ID","Tanggal","Hewan","Pemilik","Total","Metode","Status","Aksi"],trows,[1,2,1,2,2,1,1,1])

    def form_service(self, service=None):
        """Open a form to create a service or edit its name, category, price and duration."""
        editing = service is not None
        title = "Edit Katalog Layanan" if editing else "Tambah Katalog Layanan"
        fields = [
            {"key":"name","label":"Nama layanan","default":service["name"] if editing else ""},
            {"key":"category","label":"Kategori","choices":["Klinik","Medis","Perawatan","Penitipan","Lainnya"],
             "readonly":False,"default":service["category"] if editing else "Klinik"},
            {"key":"price","label":"Harga (Rp)","default":str(service["price"]) if editing else "0"},
            {"key":"duration","label":"Durasi (menit)","default":str(service["duration"]) if editing else "30"},
        ]
        if editing:
            save = lambda v: self.service.update_service(
                service["id"],v["name"],v["category"],float(v["price"]),int(v["duration"])
            )
        else:
            save = lambda v: self.service.add_service(
                v["name"],v["category"],float(v["price"]),int(v["duration"])
            )
        self.open_form(title,fields,save,size=(520,500))

    def confirm_deactivate_service(self, service_id, service_name):
        confirmed = self.ask_dialog(
            "Hapus Layanan",
            f"Apakah kamu yakin ingin menghapus layanan '{service_name}'?\n\n"
            "Layanan tidak akan muncul untuk appointment atau transaksi baru. "
            "Riwayat transaksi dan appointment lama tetap disimpan."
        )
        if not confirmed:
            return
        try:
            self.service.deactivate_service(service_id)
            self.show_page(self.active_page)
        except Exception as exc:
            self.show_dialog("Gagal Menghapus Layanan", str(exc), level="error")

    def form_transaction(self):
        pets, services=self._pet_choices(),self._service_choices()
        meds=self.service.medicines()
        self.transaction_medicine_labels={"-- Tidak ada obat tambahan --":None}
        self.transaction_medicine_labels.update({f"{m['name']} — Rp{m['unit_price']:,.0f}/unit [ID:{m['id']}]":m for m in meds if m["unit_price"]>0})
        if not pets or not services: self.show_dialog("Data belum lengkap", "Tambahkan hewan dan layanan terlebih dahulu.", level="warning"); return
        def save(v):
            svc=self.service_labels[v["service"]]
            items=[{"item_type":svc["category"],"item_name":svc["name"],"quantity":float(v["quantity"]),"unit_price":svc["price"]}]
            med=self.transaction_medicine_labels[v["medicine"]]
            if med:
                items.append({"item_type":"Obat","item_name":med["name"],"quantity":float(v["medicine_qty"] or 1),"unit_price":med["unit_price"]})
            self.service.create_transaction(self._pet_id(v["pet"]),items,v["method"],v["status"],v["notes"],float(v["discount"] or 0))
        self.open_form("Buat Transaksi Pembayaran",[
            {"key":"pet","label":"Hewan","choices":pets},{"key":"service","label":"Pilih layanan","choices":services},
            {"key":"quantity","label":"Kuantitas layanan","default":"1"},
            {"key":"medicine","label":"Tambahkan biaya obat (opsional)","choices":list(self.transaction_medicine_labels)},
            {"key":"medicine_qty","label":"Kuantitas obat","default":"1"},{"key":"discount","label":"Diskon (Rp)","default":"0"},
            {"key":"method","label":"Metode pembayaran","choices":["Tunai","Transfer","QRIS","Kartu"]},
            {"key":"status","label":"Status pembayaran","choices":["Belum Dibayar","Lunas"]},
            {"key":"notes","label":"Catatan","multiline":True},
        ],save)

    def form_transaction_from_appointment(self, appointment):
        """Create an invoice using the service and pet already attached to an appointment."""
        medicines = [m for m in self.service.medicines() if m["unit_price"] > 0]
        medicine_labels = {"-- Tidak ada obat tambahan --": None}
        medicine_labels.update({f"{m['name']} — Rp{m['unit_price']:,.0f}/unit [ID:{m['id']}]": m
                                for m in medicines})
        def save(v):
            extra_items = []
            medicine = medicine_labels[v["medicine"]]
            if medicine:
                extra_items.append({"item_type": "Obat", "item_name": medicine["name"],
                                    "quantity": float(v["medicine_qty"] or 1),
                                    "unit_price": medicine["unit_price"]})
            self.service.create_transaction_from_appointment(
                appointment["id"], payment_method=v["method"], status=v["status"],
                notes=v["notes"], discount=float(v["discount"] or 0), extra_items=extra_items
            )
        self.open_form(f"Buat Tagihan — Appointment #{appointment['id']}", [
            {"key":"appointment_info", "label":"Appointment / Hewan / Customer",
             "default":f"#{appointment['id']} · {appointment['pet']} · {appointment['owner']}", "readonly":True},
            {"key":"service_info", "label":"Layanan otomatis dari appointment",
             "default":f"{appointment['service']} — Rp{appointment['service_price']:,.0f}", "readonly":True},
            {"key":"medicine", "label":"Tambahkan obat (opsional)", "choices":list(medicine_labels)},
            {"key":"medicine_qty", "label":"Jumlah obat", "default":"1"},
            {"key":"discount", "label":"Diskon (Rp)", "default":"0"},
            {"key":"method", "label":"Metode pembayaran", "choices":["Tunai","Transfer","QRIS","Kartu"]},
            {"key":"status", "label":"Status pembayaran", "choices":["Belum Dibayar","Lunas"], "default":"Belum Dibayar"},
            {"key":"notes", "label":"Catatan tagihan", "default":f"Tagihan appointment #{appointment['id']}"},
        ], save, size=(620, 740))

    def _payment_status(self, tid, status):
        self.service.update_payment_status(tid,status); self.show_page(self.active_page)

    def _sales_compact_value(self, value):
        value = float(value or 0)
        if abs(value) >= 1_000_000_000:
            return f"Rp{value / 1_000_000_000:.1f} M"
        if abs(value) >= 1_000_000:
            return f"Rp{value / 1_000_000:.1f} jt"
        if abs(value) >= 1_000:
            return f"Rp{value / 1_000:.0f} rb"
        return f"Rp{value:,.0f}"

    def _draw_sales_infographic(self, canvas, months):
        """Draw a crisp bar + trendline sales infographic on a Tk Canvas (no distorted blobs)."""
        canvas.delete("all")
        width = max(canvas.winfo_width(), 640)
        height = max(canvas.winfo_height(), 300)
        left, right, top, bottom = 84, 30, 38, 52
        baseline = top + max(height - top - bottom, 100)
        plot_w = max(width - left - right, 120)
        plot_h = baseline - top

        values = [float(item.get("revenue", 0) or 0) for item in months]
        peak = max(values, default=0)
        axis_max = max(1.0, peak * 1.24)
        magnitude = 10 ** max(0, len(str(int(axis_max))) - 1)
        axis_max = max(magnitude, ((int(axis_max) + magnitude - 1) // magnitude) * magnitude)
        step = axis_max / 4

        # Subtle dashed horizontal gridlines & clean Y-axis ticks
        for tick in range(5):
            val = step * tick
            y = baseline - (tick / 4) * plot_h
            if tick == 0:
                canvas.create_line(left, y, width - right, y, fill="#CBD8D3", width=1.5)
            else:
                canvas.create_line(left, y, width - right, y, fill="#E6EEEC", width=1, dash=(3, 4))
            canvas.create_text(left - 12, y, text=self._sales_compact_value(val),
                               fill="#6B7280", font=("Segoe UI", 9), anchor="e")

        if months and any(values):
            n = len(months)
            slot_w = plot_w / max(n, 1)
            bar_w = min(54, max(20, slot_w * 0.52))
            max_index = values.index(peak)
            points = []

            for i, month in enumerate(months):
                cx = left + slot_w * i + slot_w / 2
                val = values[i]
                bar_h = (val / axis_max) * plot_h
                y_top = baseline - bar_h
                is_highlight = (i == max_index or i == n - 1)
                fill_color = "#0D6E61" if is_highlight else "#BCE4D8"

                # Clean flat-bottom column anchored flush to X-axis baseline
                if bar_h > 1:
                    canvas.create_rectangle(
                        cx - bar_w / 2, y_top, cx + bar_w / 2, baseline,
                        fill=fill_color, outline=""
                    )
                    # Subtle rounded cap at top of column
                    cap_h = min(6, bar_h)
                    canvas.create_rectangle(
                        cx - bar_w / 2, y_top, cx + bar_w / 2, y_top + cap_h,
                        fill="#0B3B35" if is_highlight else "#86C9B8", outline=""
                    )
                points.append((cx, y_top))

            # Crisp trendline connecting bar tops (no smooth=True distortion)
            if len(points) > 1:
                flat = [c for p in points for c in p]
                canvas.create_line(*flat, fill="#0B3B35", width=2.2,
                                   capstyle=tk.ROUND, joinstyle=tk.ROUND)

            for i, (cx, y_top) in enumerate(points):
                is_highlight = (i == max_index or i == n - 1)
                r = 5 if is_highlight else 3.5
                canvas.create_oval(
                    cx - r, y_top - r, cx + r, y_top + r,
                    fill="#10B981" if is_highlight else "#FFFFFF",
                    outline="#0B3B35", width=2
                )
                # Show values cleanly on all bars for 6m view, selective on 12m
                show_val = (n <= 7) or is_highlight or (i % 2 == 0)
                if show_val:
                    lbl_text = self._sales_compact_value(values[i])
                    canvas.create_text(
                        cx, max(top + 4, y_top - 14), text=lbl_text,
                        fill="#0B3B35" if is_highlight else "#4B5563",
                        font=("Segoe UI", 9, "bold" if is_highlight else "normal"),
                        anchor="s"
                    )
                canvas.create_text(
                    cx, baseline + 22, text=months[i].get("label", ""),
                    fill="#0B3B35" if is_highlight else "#6B7280",
                    font=("Segoe UI", 9, "bold" if is_highlight else "normal")
                )
        else:
            canvas.create_text(width / 2, top + plot_h / 2,
                               text="Belum ada transaksi lunas pada periode ini",
                               fill="#6B7280", font=("Segoe UI", 12, "bold"))

    def _change_sales_period(self, value):
        self.sales_period = 12 if str(value).startswith("12") else 6
        self.show_page("Laporan")

    def _sales_metric(self, parent, title, value, note, accent, symbol):
        tile = ctk.CTkFrame(parent, fg_color=COLORS["white"], corner_radius=17,
                            border_width=1, border_color=COLORS["line"])
        tile.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        head = ctk.CTkFrame(tile, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(15, 7))
        icon = ctk.CTkFrame(head, fg_color="#F3F6F5", corner_radius=10, width=34, height=34)
        icon.pack(side="left")
        icon.pack_propagate(False)
        ctk.CTkLabel(icon, text=symbol, text_color=accent,
                     font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")).place(relx=.5, rely=.5, anchor="center")
        ctk.CTkLabel(head, text=title.upper(), text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(side="left", padx=10)
        ctk.CTkLabel(tile, text=str(value), text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold")).pack(anchor="w", padx=17, pady=(1, 1))
        ctk.CTkLabel(tile, text=note, text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9), wraplength=210, justify="left").pack(anchor="w", padx=17, pady=(0, 14))
        ctk.CTkFrame(tile, fg_color=accent, height=3, corner_radius=2).pack(fill="x", side="bottom", padx=15, pady=(0, 10))
        return tile

    def page_reports(self):
        period = getattr(self, "sales_period", 6)
        period_label = f"{period} bulan terakhir"
        self.section_intro(
            "Laporan & Analitik",
            "Pusat analitik PawCare+ — visualisasi penjualan, performa layanan, dan transaksi berdasarkan pembayaran lunas."
        )
        data = self.service.report_summary()
        trend = self.service.sales_trend(period)
        current = trend["current_revenue"]
        previous = trend["previous_revenue"]
        change = trend["change_percent"]
        average = trend["total_revenue"] / trend["total_transactions"] if trend["total_transactions"] else 0

        # Executive banner: makes the report page visually distinct from CRUD tables.
        hero = ctk.CTkFrame(self.content, fg_color="#ECFDF5", corner_radius=16, border_width=1, border_color="#E5ECE9")
        hero.pack(fill="x", padx=28, pady=(0, 14))
        hero.grid_columnconfigure(0, weight=1)
        left = ctk.CTkFrame(hero, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=24, pady=20)
        ctk.CTkLabel(left, text="PAWCARE+  /  SALES INTELLIGENCE", text_color="#0D6E61",
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(left, text="Performa Penjualan", text_color=COLORS["ink"],
                     font=ctk.CTkFont(family="Segoe UI", size=25, weight="bold")).pack(anchor="w", pady=(5, 2))
        ctk.CTkLabel(left, text=f"Ringkasan {period_label} • hanya transaksi berstatus Lunas",
                     text_color="#6B7280", font=ctk.CTkFont(family="Segoe UI", size=11)).pack(anchor="w")
        ctk.CTkLabel(left, text=f"{self._sales_compact_value(trend['total_revenue'])}",
                     text_color=COLORS["ink"], font=ctk.CTkFont(family="Segoe UI", size=29, weight="bold")).pack(anchor="w", pady=(13, 0))
        ctk.CTkLabel(left, text="TOTAL PENJUALAN TERKUMPUL", text_color="#0D6E61",
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w")

        right = ctk.CTkFrame(hero, fg_color=COLORS["white"], corner_radius=13, width=245, border_width=1, border_color="#E5ECE9")
        right.grid(row=0, column=1, sticky="ns", padx=(0, 22), pady=20)
        right.grid_propagate(False)
        if change is None:
            change_label, change_note, change_color = "—", "Belum ada pembanding bulan lalu", "#0D6E61"
        elif change > 0:
            change_label, change_note, change_color = f"+{change:.1f}%", "Naik dari bulan sebelumnya", "#0D6E61"
        elif change < 0:
            change_label, change_note, change_color = f"-{abs(change):.1f}%", "Turun dari bulan sebelumnya", "#DC2626"
        else:
            change_label, change_note, change_color = "0.0%", "Stabil dari bulan sebelumnya", "#0D6E61"
        ctk.CTkLabel(right, text="PERTUMBUHAN BULANAN", text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w", padx=16, pady=(16, 3))
        ctk.CTkLabel(right, text=change_label, text_color=change_color,
                     font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold")).pack(anchor="w", padx=16)
        ctk.CTkLabel(right, text=change_note, text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9), wraplength=205, justify="left").pack(anchor="w", padx=16, pady=(2, 10))
        ctk.CTkLabel(right, text=f"Bulan tertinggi: {trend['best_month']['label']}",
                     text_color=COLORS["ink"], font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold")).pack(anchor="w", padx=16, pady=(0, 14))

        metrics = ctk.CTkFrame(self.content, fg_color="transparent")
        metrics.pack(fill="x", padx=22, pady=(0, 10))
        self._sales_metric(metrics, "Penjualan bulan ini", self._sales_compact_value(current),
                           "Total transaksi lunas bulan berjalan", "#0D6E61", "↗")
        self._sales_metric(metrics, f"Total {period} bulan", self._sales_compact_value(trend["total_revenue"]),
                           f"{trend['total_transactions']} transaksi lunas", "#2563EB", "Rp")
        self._sales_metric(metrics, "Rata-rata transaksi", self._sales_compact_value(average),
                           "Nilai rata-rata per transaksi lunas", "#6B7280", "Ø")
        peak_month = trend["best_month"]
        self._sales_metric(metrics, "Bulan terbaik", peak_month["label"],
                           self._sales_compact_value(peak_month["revenue"]), "#D97706", "★")

        # Main infographic panel with selectable 6/12-month time window.
        chart_panel = self.panel("Grafik Tren Penjualan", parent=self.content)
        chart_header = ctk.CTkFrame(chart_panel, fg_color="transparent")
        chart_header.pack(fill="x", padx=18, pady=(0, 4))
        ctk.CTkLabel(chart_header, text="Pergerakan pendapatan bulanan (Rupiah)",
                     text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=10)).pack(side="left")
        selector = ctk.CTkSegmentedButton(
            chart_header, values=["6 Bulan", "12 Bulan"], width=170, height=30,
            selected_color=COLORS["teal"], selected_hover_color=COLORS["teal_hover"],
            unselected_color="#F3F6F5", unselected_hover_color="#E4EFEA",
            text_color=COLORS["navy"], font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
            command=self._change_sales_period
        )
        selector.pack(side="right")
        selector.set("12 Bulan" if period == 12 else "6 Bulan")
        legend = ctk.CTkFrame(chart_panel, fg_color="transparent")
        legend.pack(anchor="w", padx=20, pady=(7, 0))
        ctk.CTkFrame(legend, fg_color="#0D6E61", width=18, height=4, corner_radius=2).pack(side="left", pady=5)
        ctk.CTkLabel(legend, text="Pendapatan lunas", text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9)).pack(side="left", padx=(7, 15))
        ctk.CTkLabel(legend, text="●", text_color="#0D6E61", font=ctk.CTkFont(family="Segoe UI", size=9)).pack(side="left")
        ctk.CTkLabel(legend, text="Titik tertinggi / bulan terbaru", text_color=COLORS["muted"],
                     font=ctk.CTkFont(family="Segoe UI", size=9)).pack(side="left", padx=(4, 0))

        chart_canvas = tk.Canvas(chart_panel, height=320, bg="#FFFFFF", highlightthickness=0, bd=0)
        chart_canvas.pack(fill="x", padx=12, pady=(0, 12))
        chart_canvas.bind("<Configure>", lambda _event, c=chart_canvas, m=trend["months"]:
                          self._draw_sales_infographic(c, m))
        chart_canvas.after_idle(lambda c=chart_canvas, m=trend["months"]: self._draw_sales_infographic(c, m))

        # Ranked horizontal bars: second infographic makes service mix easy to compare.
        bottom = ctk.CTkFrame(self.content, fg_color="transparent")
        bottom.pack(fill="x", padx=22, pady=(0, 4))
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=2)
        rank_column = ctk.CTkFrame(bottom, fg_color="transparent")
        rank_column.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        insight_column = ctk.CTkFrame(bottom, fg_color="transparent")
        insight_column.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        rank_panel = self.panel("Layanan Terlaris", parent=rank_column)
        ctk.CTkLabel(rank_panel, text="Peringkat berdasarkan jumlah layanan pada transaksi lunas",
                     text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", padx=18, pady=(0, 10))
        top_services = data["top_services"]
        max_qty = max((float(item["quantity"] or 0) for item in top_services), default=0)
        if top_services:
            for index, item in enumerate(top_services, start=1):
                row = ctk.CTkFrame(rank_panel, fg_color="#F3F6F5", corner_radius=10)
                row.pack(fill="x", padx=14, pady=4)
                row.grid_columnconfigure(1, weight=1)
                ctk.CTkLabel(row, text=f"{index:02d}", width=30, text_color=COLORS["teal"],
                             font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")).grid(row=0, column=0, rowspan=2, padx=(10, 5), pady=8)
                ctk.CTkLabel(row, text=item["name"], text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"), anchor="w").grid(row=0, column=1, sticky="ew", padx=5, pady=(7, 1))
                bar = ctk.CTkProgressBar(row, height=8, corner_radius=5, progress_color="#0D6E61",
                                         fg_color="#E5ECE9")
                bar.grid(row=1, column=1, sticky="ew", padx=5, pady=(2, 8))
                bar.set(float(item["quantity"] or 0) / max_qty if max_qty else 0)
                ctk.CTkLabel(row, text=f"{item['quantity']} terjual", text_color=COLORS["muted"],
                             font=ctk.CTkFont(family="Segoe UI", size=9)).grid(row=0, column=2, padx=(7, 12), pady=8)
                ctk.CTkLabel(row, text=self._sales_compact_value(item["revenue"]), text_color=COLORS["navy"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).grid(row=1, column=2, padx=(7, 12), pady=(0, 7))
        else:
            ctk.CTkLabel(rank_panel, text="Belum ada penjualan layanan berstatus lunas.",
                         text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=10)).pack(anchor="w", padx=18, pady=16)

        insight_panel = self.panel("Sorotan Bisnis", parent=insight_column)
        insight_rows = [
            ("Bulan ini", self._sales_compact_value(current), "#0D6E61"),
            ("Bulan sebelumnya", self._sales_compact_value(previous), "#2563EB"),
            ("Bulan penjualan tertinggi", peak_month["label"], "#D97706"),
            ("Jumlah transaksi lunas", f"{trend['total_transactions']} transaksi", "#6B7280"),
        ]
        for label, value, accent in insight_rows:
            line = ctk.CTkFrame(insight_panel, fg_color="#F3F6F5", corner_radius=10)
            line.pack(fill="x", padx=14, pady=4)
            ctk.CTkLabel(line, text=label, text_color=COLORS["muted"],
                         font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", padx=11, pady=(7, 0))
            ctk.CTkLabel(line, text=value, text_color=accent,
                         font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold")).pack(anchor="w", padx=11, pady=(0, 7))

        transactions_panel = self.panel("Riwayat Transaksi", parent=self.content)
        transactions = self.service.transactions()
        rows = [[t["id"], t["transaction_date"], t["pet"] or "-", t["owner"] or "-",
                 f"Rp{t['subtotal']:,.0f}", f"Rp{t['discount']:,.0f}", f"Rp{t['total']:,.0f}", t["status"]]
                for t in transactions]
        self.render_table(transactions_panel,
                          ["ID", "Tanggal", "Hewan", "Pemilik", "Subtotal", "Diskon", "Total", "Status"],
                          rows, [1, 2, 1, 2, 2, 1, 2, 1])



    # Doctor portal pages --------------------------------------------------
    def page_doctor_appointments(self):
        doctor_id = self.current_user["doctor_id"]
        appointments = self.service.doctor_appointments(doctor_id)
        today = date.today().isoformat()
        today_count = sum(1 for a in appointments if a["scheduled_at"].startswith(today) and a["status"] != "Dibatalkan")
        pending = sum(1 for a in appointments if a["status"] in ("Terjadwal", "Sedang Diperiksa"))
        self.section_intro("Jadwal Praktik Saya", "Daftar appointment yang ditugaskan khusus kepada dokter yang sedang login.")
        doctor_banner = ctk.CTkFrame(self.content, fg_color="#F3F6F5", corner_radius=16,
                                     border_width=1, border_color="#E5ECE9")
        doctor_banner.pack(fill="x", padx=18, pady=(0, 8))
        doctor_copy = ctk.CTkFrame(doctor_banner, fg_color="transparent")
        doctor_copy.pack(side="left", padx=18, pady=14)
        ctk.CTkLabel(doctor_copy, text="DOCTOR WORKSPACE", text_color=COLORS["teal"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(doctor_copy, text="Fokus pada perawatan setiap pasien.", text_color=COLORS["navy"],
                     font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold")).pack(anchor="w", pady=(5, 0))
        doctor_photo = self._ctk_photo("clinic_care", (190, 112))
        if doctor_photo:
            ctk.CTkLabel(doctor_banner, text="", image=doctor_photo, fg_color="transparent").pack(side="right", padx=8, pady=8)
        strip = ctk.CTkFrame(self.content, fg_color="transparent"); strip.pack(fill="x", padx=22)
        self.card(strip, "Appointment hari ini", today_count, "Jadwal tanggal hari ini")
        self.card(strip, "Perlu ditangani", pending, "Terjadwal / sedang diperiksa", COLORS["amber"])
        self.card(strip, "Total jadwal", len(appointments), "Seluruh appointment saya", COLORS["blue"])
        box = self.panel("Jadwal konsultasi dan pemeriksaan")
        rows = []
        for a in appointments:
            actions = []
            if a["status"] == "Terjadwal":
                actions.append(("Mulai", lambda aid=a["id"]: self._doctor_appointment_status(aid, "Sedang Diperiksa")))
            if a["status"] in ("Terjadwal", "Sedang Diperiksa"):
                actions.append(("Rekam Medis", lambda item=a: self.form_doctor_medical(item)))
                actions.append(("Selesai", lambda aid=a["id"]: self._doctor_appointment_status(aid, "Selesai")))
            rows.append([a["scheduled_at"], a["pet"], a["pet_kind"], a["owner"], a["service"],
                         a["priority"], a["status"], ("ACTION", actions) if actions else "-"])
        self.render_table(box, ["Jadwal", "Hewan", "Jenis", "Pemilik", "Layanan", "Prioritas", "Status", "Aksi"],
                          rows, [2, 1, 1, 2, 2, 1, 1, 3])

    def _doctor_appointment_status(self, appointment_id, status):
        try:
            self.service.update_doctor_appointment_status(self.current_user["doctor_id"], appointment_id, status)
            self.show_page(self.active_page)
        except Exception as exc:
            self.show_dialog("Appointment", str(exc), level="error")

    def form_doctor_medical(self, appointment):
        meds = self.service.medicines()
        self.medical_medicine_labels = {"-- Tidak menggunakan stok obat --": None}
        self.medical_medicine_labels.update({f"{m['name']} — stok {m['stock']} [ID:{m['id']}]": m["id"] for m in meds})
        doctor = next((d for d in self.service.doctors() if d["id"] == self.current_user["doctor_id"]), None)
        doctor_name = doctor["name"] if doctor else self.current_user["username"]
        def save(v):
            med_id = self.medical_medicine_labels[v["inventory_medicine"]]
            self.service.add_medical_record(
                appointment["pet_id"], doctor_name, v["visit_date"], v["complaint"],
                v["diagnosis"], v["treatment"], v["medication"], v["notes"],
                v["next_vaccine"], v["vaccine_due"], med_id, int(v["medicine_qty"] or 0),
                appointment_id=appointment["id"], doctor_id=self.current_user["doctor_id"])
        self.open_form(f"Rekam Medis — {appointment['pet']}", [
            {"key":"visit_date", "label":"Tanggal pemeriksaan (YYYY-MM-DD)", "default":date.today().isoformat()},
            {"key":"complaint", "label":"Keluhan", "multiline":True},
            {"key":"diagnosis", "label":"Diagnosis dokter", "multiline":True},
            {"key":"treatment", "label":"Tindakan medis", "multiline":True},
            {"key":"medication", "label":"Catatan obat yang diberikan"},
            {"key":"inventory_medicine", "label":"Kurangi stok obat (opsional)", "choices":list(self.medical_medicine_labels)},
            {"key":"medicine_qty", "label":"Jumlah obat yang digunakan", "default":"0"},
            {"key":"notes", "label":"Catatan tambahan", "multiline":True},
            {"key":"next_vaccine", "label":"Vaksin berikutnya (opsional)"},
            {"key":"vaccine_due", "label":"Tanggal vaksin (YYYY-MM-DD, opsional)"},
        ], save, size=(620, 760))

    def page_doctor_medical(self):
        records = self.service.medical_records(doctor_id=self.current_user["doctor_id"])
        self.section_intro("Rekam Medis Saya", "Riwayat yang tercatat melalui appointment dokter yang sedang login.")
        box = self.panel("Riwayat pemeriksaan yang saya tangani")
        rows = [[r["visit_date"], r["pet"], r["doctor_name"], r["complaint"], r["diagnosis"], r["treatment"]]
                for r in records]
        self.render_table(box, ["Tanggal", "Hewan", "Dokter", "Keluhan", "Diagnosis", "Tindakan"],
                          rows, [1, 2, 2, 2, 2, 2])

    # Customer portal pages ------------------------------------------------
    def page_customer_home(self):
        owner_id = self._owner_id()
        profile = self.service.owner_profile(owner_id) or {"name": self.current_user["username"]}
        pets = self.service.pets(owner_id=owner_id)
        appointments = self.service.appointments(owner_id=owner_id)
        boarding = self.service.boarding(owner_id=owner_id)
        bills = self.service.transactions(owner_id=owner_id)
        active_appointments = [a for a in appointments if a["status"] not in ("Dibatalkan", "Selesai")]
        active_boarding = [b for b in boarding if b["status"] != "Check-out"]
        unpaid_bills = [t for t in bills if t["status"] != "Lunas"]

        wrap = ctk.CTkFrame(self.content, fg_color="transparent")
        wrap.pack(fill="x", padx=18, pady=(17, 12))
        hero = ctk.CTkFrame(wrap, fg_color="#F3F6F5", corner_radius=19,
                            border_width=1, border_color="#E5ECE9")
        hero.pack(fill="x")
        hero.grid_columnconfigure(0, weight=1)
        text = ctk.CTkFrame(hero, fg_color="transparent")
        text.grid(row=0, column=0, sticky="w", padx=22, pady=19)
        ctk.CTkLabel(text, text="PAWCARE+  •  YOUR PET CARE SPACE", text_color=COLORS["teal"],
                     font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(text, text=f"Halo, {profile['name']}! 🐾", text_color=COLORS["navy"],
                     font=ctk.CTkFont(family="Segoe UI", size=21, weight="bold")).pack(anchor="w", pady=(6,4))
        ctk.CTkLabel(text, text="Pantau kesehatan, appointment, penitipan, dan tagihan\nuntuk sahabat kesayangan Anda.",
                     text_color="#6B7280", justify="left",
                     font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w")
        self.primary_button(text, "Buat Appointment  →", self.form_customer_appointment, width=175).pack(anchor="w", pady=(12,0))
        hero_image = self._ctk_photo("hero_vet_dog", (340, 175))
        if hero_image:
            ctk.CTkLabel(hero, text="", image=hero_image, fg_color="transparent").grid(
                row=0, column=1, sticky="e", padx=8, pady=8)

        strip = ctk.CTkFrame(wrap, fg_color="transparent")
        strip.pack(fill="x", pady=(10, 8))
        self._photo_kpi(strip, "Hewan Saya", len(pets), "Profil terdaftar", "🐾", "#ECFDF5", "#0D6E61")
        self._photo_kpi(strip, "Appointment Aktif", len(active_appointments), "Jadwal berjalan", "▦", "#F5F3FF", "#7C3AED")
        self._photo_kpi(strip, "Penitipan Aktif", len(active_boarding), "Belum check-out", "⌂", "#ECFDF5", "#10B981")
        self._photo_kpi(strip, "Tagihan Belum Lunas", len(unpaid_bills), "Perlu ditinjau", "▣", "#EFF6FF", "#2563EB")

        # Pet profiles with local photography.
        pet_panel, pet_body = self._dashboard_panel(wrap, "Hewan Peliharaan Saya", "🐾",
                                                     action=lambda: self.show_page("Hewan Peliharaan"))
        if pets:
            row = ctk.CTkFrame(pet_body, fg_color="transparent")
            row.pack(fill="x")
            for pet in pets[:4]:
                tile = ctk.CTkFrame(row, fg_color=COLORS["surface2"], corner_radius=13,
                                    border_width=1, border_color=COLORS["line"])
                tile.pack(side="left", fill="both", expand=True, padx=4, pady=3)
                img = self._ctk_photo(self._pet_photo_key(pet.get("kind", ""), pet.get("pet", "")), (118, 78))
                if img:
                    ctk.CTkLabel(tile, text="", image=img, fg_color="transparent").pack(fill="x", padx=6, pady=(6,3))
                ctk.CTkLabel(tile, text=pet["pet"], text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w", padx=10)
                ctk.CTkLabel(tile, text=f"{pet['kind']} • {pet['breed'] or 'Ras tidak dicatat'}",
                             text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=7)).pack(anchor="w", padx=10, pady=(2,9))
        else:
            ctk.CTkLabel(pet_body, text="Belum ada hewan terdaftar. Tambahkan profil hewan untuk mulai menggunakan layanan.",
                         text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", pady=12)
            self.secondary_button(pet_body, "+ Daftarkan Hewan", self.form_customer_pet).pack(anchor="w", pady=(0,6))

        lower = ctk.CTkFrame(wrap, fg_color="transparent")
        lower.pack(fill="x", pady=(4, 14))
        lower.grid_columnconfigure(0, weight=3)
        lower.grid_columnconfigure(1, weight=2)
        appointment_panel, appointment_body = self._dashboard_panel(lower, "Appointment Saya", "▦",
                                                                     action=lambda: self.show_page("Buat Appointment"))
        appointment_panel.grid(row=0, column=0, sticky="nsew", padx=(0,7))
        if active_appointments:
            for appointment in active_appointments[:5]:
                line = ctk.CTkFrame(appointment_body, fg_color=COLORS["surface2"], corner_radius=10)
                line.pack(fill="x", pady=4)
                image = self._ctk_photo(self._pet_photo_key(appointment.get("pet_kind", ""), appointment.get("pet", "")), (40,40))
                if image:
                    ctk.CTkLabel(line, text="", image=image, fg_color="transparent").pack(side="left", padx=8, pady=6)
                detail = ctk.CTkFrame(line, fg_color="transparent")
                detail.pack(side="left", fill="x", expand=True, pady=7)
                ctk.CTkLabel(detail, text=appointment["pet"], text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w")
                ctk.CTkLabel(detail, text=f"{appointment['service']} • {appointment['doctor']}", text_color=COLORS["muted"],
                             font=ctk.CTkFont(family="Segoe UI", size=7)).pack(anchor="w")
                ctk.CTkLabel(line, text=appointment["status"], text_color=COLORS["teal"],
                             font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(side="right", padx=10)
        else:
            ctk.CTkLabel(appointment_body, text="Belum ada appointment aktif.", text_color=COLORS["muted"],
                         font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", pady=13)

        vaccine_panel, vaccine_body = self._dashboard_panel(lower, "Pengingat Vaksin", "✚",
                                                             action=lambda: self.show_page("Riwayat Medis & Vaksin"))
        vaccine_panel.grid(row=0, column=1, sticky="nsew", padx=(7,0))
        due = self.service.vaccinations(upcoming_only=True, owner_id=owner_id)
        if due:
            for vaccine in due[:5]:
                line = ctk.CTkFrame(vaccine_body, fg_color="#F3F6F5", corner_radius=10)
                line.pack(fill="x", pady=4)
                ctk.CTkLabel(line, text="✚", text_color=COLORS["teal"],
                             font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold")).pack(side="left", padx=10, pady=9)
                detail = ctk.CTkFrame(line, fg_color="transparent")
                detail.pack(side="left", fill="x", expand=True, pady=7)
                ctk.CTkLabel(detail, text=f"{vaccine['pet']} • {vaccine['vaccine_name']}", text_color=COLORS["ink"],
                             font=ctk.CTkFont(family="Segoe UI", size=8, weight="bold")).pack(anchor="w")
                ctk.CTkLabel(detail, text=f"Jatuh tempo {vaccine['due_date']}", text_color=COLORS["muted"],
                             font=ctk.CTkFont(family="Segoe UI", size=7)).pack(anchor="w")
        else:
            ctk.CTkLabel(vaccine_body, text="Tidak ada vaksin yang mendekati jatuh tempo.",
                         text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=9)).pack(anchor="w", pady=13)

    def page_customer_pets(self):
        owner_id = self._owner_id()
        self.section_intro(
            "Hewan Peliharaan Saya",
            "Kenali profil lengkap, status vaksin, dan akses cepat layanan untuk setiap sahabat berbulu Anda.",
            [("+ Tambah Hewan", self.form_customer_pet)]
        )
        pet_data = self.service.pets(owner_id=owner_id)
        avg_w = (sum(float(p.get("weight", 0) or 0) for p in pet_data) / len(pet_data)) if pet_data else 0
        vaccines = self.service.vaccinations(owner_id=owner_id)
        due_vax = sum(1 for v in vaccines if v.get("status") == "Terjadwal")
        self._kpi_strip([
            ("Total Sahabat", len(pet_data), "Terdaftar di akun Anda", "🐾", THEME["mint_soft"], THEME["btn_primary"]),
            ("Rata-rata Berat", f"{avg_w:.1f} kg", "Pantau pertumbuhan sehat", "⚖", THEME["soft_blue"], THEME["blue"]),
            ("Jadwal Vaksin", due_vax, "Menunggu kunjungan berikutnya", "✚", THEME["soft_amber"], THEME["amber"]),
        ])
        if pet_data:
            grid = ctk.CTkFrame(self.content, fg_color="transparent")
            grid.pack(fill="x", padx=28, pady=(0, 14))
            cols = min(3, max(1, len(pet_data)))
            for c_i in range(cols):
                grid.grid_columnconfigure(c_i, weight=1, uniform="cust_pet_card")
            for idx, pet in enumerate(pet_data):
                r_i, c_i = divmod(idx, cols)
                card = ctk.CTkFrame(grid, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
                card.grid(row=r_i, column=c_i, sticky="nsew", padx=6, pady=6)
                pet_img = self._ctk_photo(self._pet_photo_key(pet.get("kind", ""), pet.get("pet", "")), (240, 150), radius=16, centering=(0.5, 0.25))
                if pet_img:
                    ctk.CTkLabel(card, text="", image=pet_img, fg_color="transparent").pack(padx=12, pady=(12, 8))
                body = ctk.CTkFrame(card, fg_color="transparent")
                body.pack(fill="x", padx=16, pady=(0, 14))
                top_row = ctk.CTkFrame(body, fg_color="transparent")
                top_row.pack(fill="x")
                ctk.CTkLabel(top_row, text=pet["pet"], text_color=THEME["text_dark"],
                             font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold")).pack(side="left")
                chip = ctk.CTkFrame(top_row, fg_color=THEME["mint_soft"], corner_radius=12)
                chip.pack(side="right")
                ctk.CTkLabel(chip, text=pet["kind"], text_color=THEME["btn_primary"],
                             font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(padx=10, pady=3)
                ctk.CTkLabel(body, text=f"{pet['breed'] or '-'}  •  {pet['age']} thn  •  {pet['weight']:g} kg  •  {pet['size']}",
                             text_color=THEME["text_muted"], font=ctk.CTkFont(family="Segoe UI", size=10)).pack(anchor="w", pady=(3, 10))
                btn_row = ctk.CTkFrame(body, fg_color="transparent")
                btn_row.pack(fill="x")
                ctk.CTkButton(btn_row, text="Buat Jadwal", height=32, corner_radius=14,
                              fg_color=THEME["btn_primary"], hover_color=THEME["btn_hover"],
                              text_color=THEME["card_white"], font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
                              command=self.form_customer_appointment).pack(side="left", fill="x", expand=True, padx=(0, 4))
                ctk.CTkButton(btn_row, text="Riwayat Medis", height=32, corner_radius=14,
                              fg_color=THEME["input_fill"], hover_color=THEME["mint_soft"],
                              text_color=THEME["text_dark"], font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold"),
                              command=lambda: self.show_page("Riwayat Medis & Vaksin")).pack(side="left", fill="x", expand=True, padx=(4, 0))
        rows = [[pet["pet"], pet["kind"], pet["breed"] or "-", pet["age"], f"{pet['weight']:g} kg", pet["size"], pet["notes"] or "-"] for pet in pet_data]
        box = self.panel("Tabel detail hewan peliharaan")
        self.render_table(box, ["Nama", "Jenis", "Ras", "Usia", "Berat", "Ukuran", "Catatan"], rows, [2, 1, 2, 1, 1, 1, 2])

    def form_customer_pet(self):
        self.open_form("Daftarkan Hewan Peliharaan", [
            {"key":"name","label":"Nama hewan"},
            {"key":"kind","label":"Jenis hewan","choices":["Kucing","Anjing","Kelinci","Lainnya"]},
            {"key":"breed","label":"Ras"},
            {"key":"size","label":"Ukuran","choices":["Kecil","Sedang","Besar"]},
            {"key":"age","label":"Usia (tahun)","default":"0"},
            {"key":"weight","label":"Berat badan (kg)","default":"0"},
            {"key":"notes","label":"Catatan perawatan awal","multiline":True},
        ], lambda v:self.service.add_pet_for_owner(self._owner_id(),v["name"],v["kind"],v["size"],int(v["age"]),v["breed"],float(v["weight"] or 0),v["notes"]))

    def page_customer_appointments(self):
        owner_id = self._owner_id()
        self.section_intro(
            "Appointment Klinik",
            "Jadwalkan konsultasi, vaksinasi, atau grooming bersama dokter terbaik kami dengan mudah.",
            [("+ Ajukan Appointment", self.form_customer_appointment)]
        )
        appts = self.service.appointments(owner_id=owner_id)
        upcoming = sum(1 for a in appts if a.get("status") in ("Terjadwal", "Menunggu", "Sedang Diperiksa"))
        done = sum(1 for a in appts if a.get("status") == "Selesai")
        self._kpi_strip([
            ("Total Kunjungan", len(appts), "Seluruh jadwal akun Anda", "◷", THEME["mint_soft"], THEME["btn_primary"]),
            ("Akan Datang / Aktif", upcoming, "Menunggu pemeriksaan dokter", "●", THEME["soft_amber"], THEME["amber"]),
            ("Pemeriksaan Selesai", done, "Terhubung ke rekam medis", "✓", THEME["soft_blue"], THEME["blue"]),
        ])
        banner = ctk.CTkFrame(self.content, fg_color=THEME["mint_soft"], corner_radius=20, border_width=0)
        banner.pack(fill="x", padx=28, pady=(0, 14))
        bi = ctk.CTkFrame(banner, fg_color="transparent")
        bi.pack(side="left", padx=20, pady=14)
        ctk.CTkLabel(bi, text="Ingin konsultasi cepat tanpa antre lama?", text_color=THEME["hero_bg"],
                     font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(bi, text="Sistem otomatis memeriksa jam praktik dokter agar jadwal Anda tidak bertabrakan.",
                     text_color=THEME["text_muted"], font=ctk.CTkFont(family="Segoe UI", size=10)).pack(anchor="w")
        ctk.CTkButton(banner, text="+ Pilih Jadwal Sekarang", height=36, corner_radius=18,
                      fg_color=THEME["btn_primary"], hover_color=THEME["btn_hover"],
                      text_color=THEME["card_white"], font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                      command=self.form_customer_appointment).pack(side="right", padx=20, pady=14)
        rows = [[a["pet"], a["doctor"], a["service"], a["scheduled_at"], a["duration"], a["status"]] for a in appts]
        box = self.panel("Riwayat & jadwal appointment saya")
        self.render_table(box, ["Hewan", "Dokter", "Layanan", "Jadwal", "Menit", "Status"], rows, [2, 2, 2, 2, 1, 1])

    def form_customer_appointment(self):
        pets = self._pet_choices(); doctors = self._doctor_choices(); services = self._service_choices()
        if not pets:
            self.show_dialog("Hewan belum terdaftar",
                             "Daftarkan hewan melalui menu Hewan Peliharaan terlebih dahulu.",
                             level="warning")
            return
        if not doctors:
            self.show_dialog("Dokter belum tersedia",
                             "Minta Owner menambahkan dokter dan jam praktik terlebih dahulu.",
                             level="warning")
            return
        if not services:
            self.show_dialog("Layanan belum tersedia",
                             "Klinik belum mengatur layanan untuk appointment.", level="warning")
            return
        def save(v):
            service_id = self.service_labels[v["service"]]["id"]
            self.service.add_appointment(self._pet_id(v["pet"]), self.doctor_labels[v["doctor"]],
                                         service_id, v["scheduled"], priority="Normal",
                                         notes=v["notes"], owner_id=self._owner_id())
        self.open_form("Ajukan Appointment", [
            {"key":"pet","label":"Pilih hewan","choices":pets},
            {"key":"doctor","label":"Pilih dokter","choices":doctors},
            {"key":"service","label":"Pilih layanan","choices":services},
            {"key":"scheduled","label":"Tanggal dan jam (YYYY-MM-DD HH:MM)","default":datetime_local()},
            {"key":"notes","label":"Keluhan / catatan awal","multiline":True},
        ], save)

    def page_customer_medical(self):
        owner_id = self._owner_id()
        self.section_intro("Riwayat Medis & Vaksin", "Pantau buku kesehatan digital, catatan dokter, dan progres imunisasi hewan Anda.")
        records = self.service.medical_records(owner_id=owner_id)
        vaccines = self.service.vaccinations(owner_id=owner_id)
        v_done = sum(1 for v in vaccines if v.get("status") == "Selesai")
        v_sched = sum(1 for v in vaccines if v.get("status") == "Terjadwal")
        v_ratio = (v_done / len(vaccines)) if vaccines else 0.0
        self._kpi_strip([
            ("Total Pemeriksaan", len(records), "Catatan medis tercatat", "✚", THEME["mint_soft"], THEME["btn_primary"]),
            ("Vaksin Selesai", v_done, "Imunisasi terverifikasi", "✓", THEME["soft_blue"], THEME["blue"]),
            ("Jadwal Vaksin", v_sched, "Booster berikutnya", "◷", THEME["soft_amber"], THEME["amber"]),
        ])
        prog_panel = self.panel("Progres Imunisasi & Vaksinasi")
        self._meter_bar(prog_panel, "Kelengkapan Vaksin Tercatat", f"{v_done} dari {len(vaccines)} jadwal selesai ({int(v_ratio*100)}%)", v_ratio, THEME["accent_bright"])
        box = self.panel("Riwayat pemeriksaan dokter")
        rows = [[r["pet"], r["visit_date"], r["doctor_name"], r["complaint"], r["diagnosis"], r["treatment"], r["medication"]] for r in records]
        self.render_table(box, ["Hewan", "Tanggal", "Dokter", "Keluhan", "Diagnosis", "Tindakan", "Obat"], rows, [1, 1, 2, 2, 2, 2, 1])
        vbox = self.panel("Jadwal vaksinasi & pengingat")
        vrows = [[v["pet"], v["vaccine_name"], v["due_date"], v["status"], v["notes"] or "-"] for v in vaccines]
        self.render_table(vbox, ["Hewan", "Vaksin", "Tanggal", "Status", "Catatan"], vrows, [2, 2, 1, 1, 2])

    def page_customer_boarding(self):
        owner_id = self._owner_id()
        self.section_intro("Penitipan Hewan (Pet Hotel)", "Pesan kamar nyaman dan pantau status menginap hewan kesayangan Anda.",
                           [("+ Pesan Penitipan", self.form_customer_boarding)])
        bookings = self.service.boarding(owner_id=owner_id)
        active = sum(1 for b in bookings if b.get("status") == "Check-in")
        booked = sum(1 for b in bookings if b.get("status") == "Dipesan")
        done = sum(1 for b in bookings if b.get("status") == "Check-out")
        self._kpi_strip([
            ("Sedang Menginap", active, "Status Check-in aktif", "⌂", THEME["mint_soft"], THEME["btn_primary"]),
            ("Reservasi Dipesan", booked, "Menunggu jadwal masuk", "◷", THEME["soft_amber"], THEME["amber"]),
            ("Riwayat Selesai", done, "Sudah Check-out", "✓", THEME["soft_blue"], THEME["blue"]),
        ])
        if bookings:
            latest = bookings[0]
            spot = ctk.CTkFrame(self.content, fg_color=THEME["card_white"], corner_radius=22, border_width=0)
            spot.pack(fill="x", padx=28, pady=(0, 14))
            img = self._ctk_photo(self._pet_photo_key("", latest.get("pet", "")), (160, 110), radius=14, centering=(0.5, 0.25))
            if img:
                ctk.CTkLabel(spot, text="", image=img, fg_color="transparent").pack(side="left", padx=16, pady=14)
            si = ctk.CTkFrame(spot, fg_color="transparent")
            si.pack(side="left", fill="x", expand=True, padx=(0, 16), pady=14)
            ctk.CTkLabel(si, text=f"RESERVASI TERBARU  •  KANDANG {latest['kennel_code']}", text_color=THEME["btn_primary"],
                         font=ctk.CTkFont(family="Segoe UI", size=9, weight="bold")).pack(anchor="w")
            ctk.CTkLabel(si, text=f"{latest['pet']}  ({latest['start_date']} s/d {latest['end_date']})", text_color=THEME["text_dark"],
                         font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold")).pack(anchor="w", pady=(2, 4))
            p_txt = f"Rp{latest['price']:,.0f}" if latest["price"] > 0 else "Menunggu konfirmasi tarif"
            ctk.CTkLabel(si, text=f"Status: {latest['status']}  •  Biaya: {p_txt}", text_color=THEME["text_muted"],
                         font=ctk.CTkFont(family="Segoe UI", size=10)).pack(anchor="w")
        rows = [[b["pet"], b["start_date"], b["end_date"], b["kennel_code"],
                 (f"Rp{b['price']:,.0f}" if b["price"] > 0 else "Menunggu konfirmasi"), b["status"]]
                for b in bookings]
        box = self.panel("Daftar reservasi saya")
        self.render_table(box, ["Hewan", "Mulai", "Selesai", "Kandang", "Tarif", "Status"], rows, [2, 1, 1, 1, 2, 1])

    def form_customer_boarding(self):
        pets = self._pet_choices()
        if not pets: raise ValueError("Daftarkan hewan terlebih dahulu sebelum memesan penitipan.")
        self.open_form("Pesan Penitipan Hewan", [
            {"key":"pet","label":"Pilih hewan","choices":pets},
            {"key":"start","label":"Tanggal mulai (YYYY-MM-DD)","default":date.today().isoformat()},
            {"key":"end","label":"Tanggal selesai (YYYY-MM-DD)","default":(date.today()+timedelta(days=1)).isoformat()},
        ], lambda v:self.show_dialog("Reservasi", f"Kandang terpilih: {self.service.book(self._pet_id(v['pet']),v['start'],v['end'],0,owner_id=self._owner_id())}. Tarif akan dikonfirmasi oleh admin klinik."))

    def page_customer_bills(self):
        self.section_intro("Tagihan Saya", "Ringkasan pembayaran transparan dari seluruh layanan dan appointment akun Anda.")
        transactions = self.service.transactions(owner_id=self._owner_id())
        paid_count = sum(1 for t in transactions if t["status"] == "Lunas")
        unpaid = sum(1 for t in transactions if t["status"] != "Lunas")
        outstanding = sum(float(t["total"]) for t in transactions if t["status"] != "Lunas")
        total_ratio = (paid_count / len(transactions)) if transactions else 1.0
        self._kpi_strip([
            ("Total Tagihan", len(transactions), f"{paid_count} sudah lunas", "▤", THEME["mint_soft"], THEME["btn_primary"]),
            ("Belum Dibayar", unpaid, "Menunggu pembayaran", "◷", THEME["soft_amber"], THEME["amber"]),
            ("Sisa Pembayaran", f"Rp{outstanding:,.0f}", "Total belum lunas", "Rp", THEME["soft_blue"], THEME["blue"]),
        ])
        pay_panel = self.panel("Status Pelunasan Tagihan")
        self._meter_bar(pay_panel, "Rasio Invoice Lunas", f"{paid_count} dari {len(transactions)} tagihan selesai ({int(total_ratio*100)}%)", total_ratio, THEME["accent_bright"])
        box = self.panel("Riwayat tagihan dan rincian")
        rows = []
        for t in transactions:
            items = self.service.transaction_items(t["id"])
            item_summary = ", ".join(f"{item['item_name']} x{item['quantity']:g}" for item in items) or "-"
            rows.append([t["id"], f"#{t['appointment_id']}" if t.get("appointment_id") else "Manual",
                         t["transaction_date"], t["pet"] or "-", item_summary,
                         f"Rp{t['subtotal']:,.0f}", f"Rp{t['discount']:,.0f}",
                         f"Rp{t['total']:,.0f}", t["payment_method"], t["status"]])
        self.render_table(box, ["ID", "Appointment", "Tanggal", "Hewan", "Rincian", "Subtotal", "Diskon", "Total", "Metode", "Status"],
                          rows, [1, 1, 2, 1, 3, 2, 1, 2, 1, 1])
        ctk.CTkLabel(self.content,
            text="Tagihan appointment dibuat oleh Owner setelah pemeriksaan berstatus Selesai dan otomatis muncul di halaman ini.",
            text_color=COLORS["muted"], font=ctk.CTkFont(family="Segoe UI", size=11), wraplength=980,
            justify="left").pack(anchor="w", padx=34, pady=(0, 18))


def datetime_local():
    return f"{date.today().isoformat()} 09:00"


def run():
    app=PawCareApp()
    app.mainloop()
