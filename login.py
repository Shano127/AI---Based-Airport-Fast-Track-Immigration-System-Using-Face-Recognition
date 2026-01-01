import tkinter as tk
from tkinter import messagebox
from db import get_connection
import admin
import passenger_ui
import admin_registration   # 🔗 registration page


class AirportLoginUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Airport Fast Track Immigration System")
        self.root.geometry("520x600")
        self.root.resizable(False, False)
        self.root.configure(bg="#0A2A66")

        self.build_ui()
        self.root.mainloop()

    # ================= UI =================
    def build_ui(self):
        # ================= HEADER =================
        header = tk.Frame(self.root, bg="#0A2A66")
        header.pack(fill="x", pady=30)

        tk.Label(
            header,
            text="✈ AIRPORT FAST TRACK IMMIGRATION",
            font=("Segoe UI", 16, "bold"),
            fg="white",
            bg="#0A2A66"
        ).pack()

        tk.Label(
            header,
            text="Secure Border Control Management System",
            font=("Segoe UI", 10),
            fg="#C7D2FE",
            bg="#0A2A66"
        ).pack(pady=8)

        # ================= LOGIN CARD =================
        card = tk.Frame(self.root, bg="white", padx=35, pady=30)
        card.pack(pady=10)

        tk.Label(
            card,
            text="System Login",
            font=("Segoe UI", 13, "bold"),
            fg="#0A2A66",
            bg="white"
        ).pack(pady=15)

        # ---------- Username ----------
        tk.Label(card, text="Username", bg="white", anchor="w").pack(fill="x")
        self.username = tk.Entry(card, font=("Segoe UI", 11), width=32)
        self.username.pack(pady=8)

        # ---------- Password ----------
        tk.Label(card, text="Password", bg="white", anchor="w").pack(fill="x")
        self.password = tk.Entry(card, show="*", font=("Segoe UI", 11), width=32)
        self.password.pack(pady=8)

        # ---------- LOGIN BUTTON ----------
        tk.Button(
            card,
            text="LOGIN",
            font=("Segoe UI", 11, "bold"),
            bg="#1E5EFF",
            fg="white",
            activebackground="#163FCC",
            relief="flat",
            height=2,
            command=self.authenticate
        ).pack(fill="x", pady=20)

        # ================= REGISTRATION LINK =================
        tk.Button(
            card,
            text="➕ Create Admin Account",
            font=("Segoe UI", 10, "underline"),
            fg="#1E5EFF",
            bg="white",
            relief="flat",
            cursor="hand2",
            command=self.open_registration
        ).pack(pady=5)

        # ================= FOOTER =================
        tk.Label(
            self.root,
            text="© Developed BY SHINO",
            font=("Segoe UI", 9),
            fg="#E0E7FF",
            bg="#0A2A66"
        ).pack(side="bottom", pady=15)

    # ================= LOGIN LOGIC =================
    def authenticate(self):
        username = self.username.get()
        password = self.password.get()

        if not username or not password:
            messagebox.showwarning("Validation Error", "Please enter both username and password")
            return

        try:
            db = get_connection()
            cur = db.cursor()
            cur.execute(
                "SELECT Role FROM AdminUser WHERE Username=%s AND PasswordHash=%s",
                (username, password)
            )
            result = cur.fetchone()

            if result:
                self.root.destroy()
                role = result[0]
                admin.dashboard(username) if role == "ADMIN" else passenger_ui.dashboard()
            else:
                messagebox.showerror("Access Denied", "Invalid credentials")

        except Exception as e:
            messagebox.showerror("System Error", str(e))

    # ================= OPEN REGISTRATION =================
    def open_registration(self):
        self.root.destroy()
        admin_registration.AdminRegistration()


# ================= RUN =================
if __name__ == "__main__":
    AirportLoginUI()
