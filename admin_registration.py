import tkinter as tk
from tkinter import messagebox
from db import get_connection
import hashlib
import login   # <-- IMPORTANT: redirect to login page


class AdminRegistration:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Admin Registration – Airport Immigration System")
        self.root.geometry("520x720")
        self.root.resizable(False, False)
        self.root.configure(bg="#0A2A66")

        self.build_ui()
        self.root.mainloop()

    # ================= UI =================
    def build_ui(self):
        # ---------- HEADER ----------
        header = tk.Frame(self.root, bg="#0A2A66")
        header.pack(fill="x", pady=25)

        tk.Label(
            header,
            text="🛂 ADMIN REGISTRATION",
            font=("Segoe UI", 18, "bold"),
            fg="white",
            bg="#0A2A66"
        ).pack()

        tk.Label(
            header,
            text="Immigration & Border Control Authority",
            font=("Segoe UI", 10),
            fg="#C7D2FE",
            bg="#0A2A66"
        ).pack(pady=6)

        # ---------- CARD ----------
        card = tk.Frame(self.root, bg="white", padx=35, pady=30)
        card.pack(pady=10)

        tk.Label(
            card,
            text="Create System Administrator",
            font=("Segoe UI", 14, "bold"),
            fg="#0A2A66",
            bg="white"
        ).pack(pady=15)

        # ---------- INPUTS ----------
        self.username = self.input_field(card, "Username")
        self.password = self.input_field(card, "Password", show="*")
        self.confirm = self.input_field(card, "Confirm Password", show="*")

        # ---------- ROLE ----------
        tk.Label(
            card,
            text="Role",
            font=("Segoe UI", 10),
            bg="white",
            anchor="w"
        ).pack(fill="x", pady=(15, 5))

        self.role = tk.StringVar(value="ADMIN")
        roles = ["ADMIN", "IMMIGRATION_OFFICER", "SUPERVISOR"]

        for r in roles:
            tk.Radiobutton(
                card,
                text=r.replace("_", " "),
                variable=self.role,
                value=r,
                bg="white",
                font=("Segoe UI", 10)
            ).pack(anchor="w")

        # ---------- BUTTON ----------
        tk.Button(
            card,
            text="REGISTER ADMIN",
            font=("Segoe UI", 11, "bold"),
            bg="#1E5EFF",
            fg="white",
            activebackground="#163FCC",
            relief="flat",
            height=2,
            command=self.register_admin
        ).pack(fill="x", pady=25)

        # ---------- FOOTER ----------
        tk.Label(
            self.root,
            text="⚠ Authorized Personnel Only",
            font=("Segoe UI", 9),
            fg="#E0E7FF",
            bg="#0A2A66"
        ).pack(pady=15)

    # ================= INPUT FIELD =================
    def input_field(self, parent, label, show=None):
        tk.Label(
            parent,
            text=label,
            font=("Segoe UI", 10),
            bg="white",
            anchor="w"
        ).pack(fill="x", pady=(10, 2))

        entry = tk.Entry(
            parent,
            font=("Segoe UI", 11),
            width=32,
            show=show
        )
        entry.pack(pady=5)
        return entry

    # ================= REGISTER LOGIC =================
    def register_admin(self):
        username = self.username.get().strip()
        password = self.password.get()
        confirm = self.confirm.get()
        role = self.role.get()

        if not username or not password or not confirm:
            messagebox.showwarning("Validation Error", "All fields are required")
            return

        if password != confirm:
            messagebox.showerror("Password Error", "Passwords do not match")
            return

        password_hash = hashlib.sha256(password.encode()).hexdigest()

        try:
            db = get_connection()
            cur = db.cursor()

            # Check duplicate username
            cur.execute(
                "SELECT * FROM AdminUser WHERE Username=%s",
                (username,)
            )
            if cur.fetchone():
                messagebox.showerror("Error", "Username already exists")
                return

            # Insert admin
            cur.execute("""
                INSERT INTO AdminUser (Username, PasswordHash, Role)
                VALUES (%s, %s, %s)
            """, (username, password_hash, role))

            db.commit()

            messagebox.showinfo(
                "Success",
                f"{role.replace('_',' ')} account created successfully.\nRedirecting to Login..."
            )

            # ---------- REDIRECT ----------
            self.root.destroy()
            login.AirportLoginUI()

        except Exception as e:
            messagebox.showerror("Database Error", str(e))


# ================= RUN =================
if __name__ == "__main__":
    AdminRegistration()
