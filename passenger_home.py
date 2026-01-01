import tkinter as tk
from registration_wizard import PassengerRegistration


def start_registration():
    PassengerRegistration()


def passenger_home():
    root = tk.Tk()
    root.title("International Airport Immigration – Passenger Portal")
    root.geometry("1100x700")
    root.resizable(False, False)
    root.configure(bg="#050E2D")

    # ================= HERO BAR =================
    hero = tk.Frame(root, bg="#050E2D", height=150)
    hero.pack(fill="x")

    tk.Label(
        hero,
        text="✈ INTERNATIONAL AIRPORT IMMIGRATION",
        font=("Segoe UI", 28, "bold"),
        fg="white",
        bg="#050E2D"
    ).pack(pady=(35, 5))

    tk.Label(
        hero,
        text="Smart Border Control • Fast Passenger Clearance • Secure Travel",
        font=("Segoe UI", 12),
        fg="#A5B4FC",
        bg="#050E2D"
    ).pack()

    # ================= BACKGROUND AREA =================
    body = tk.Frame(root, bg="#EAF0FF")
    body.pack(expand=True, fill="both")

    # ================= GLASS CARD =================
    card = tk.Frame(body, bg="white")
    card.place(relx=0.5, rely=0.5, anchor="center", width=950, height=480)

    # ================= LEFT INFO =================
    left = tk.Frame(card, bg="white", padx=40, pady=35)
    left.pack(side="left", fill="both", expand=True)

    tk.Label(
        left,
        text="Welcome to the Passenger Portal",
        font=("Segoe UI", 20, "bold"),
        fg="#050E2D",
        bg="white"
    ).pack(anchor="w")

    tk.Label(
        left,
        text=(
            "This advanced digital immigration system allows passengers to complete "
            "mandatory immigration procedures before arrival at the airport.\n\n"
            "By using this platform, passengers experience faster clearance, "
            "enhanced security, and reduced waiting time at immigration counters."
        ),
        wraplength=430,
        justify="left",
        font=("Segoe UI", 12),
        fg="#1E293B",
        bg="white"
    ).pack(anchor="w", pady=18)

    # ================= FEATURE BOX =================
    def feature(icon, title, desc):
        box = tk.Frame(left, bg="#F1F5FF", padx=15, pady=10)
        box.pack(fill="x", pady=8)

        tk.Label(
            box, text=icon,
            font=("Segoe UI", 18),
            bg="#F1F5FF"
        ).pack(side="left")

        text_box = tk.Frame(box, bg="#F1F5FF")
        text_box.pack(side="left", padx=15)

        tk.Label(
            text_box,
            text=title,
            font=("Segoe UI", 12, "bold"),
            fg="#0F172A",
            bg="#F1F5FF"
        ).pack(anchor="w")

        tk.Label(
            text_box,
            text=desc,
            font=("Segoe UI", 10),
            fg="#475569",
            bg="#F1F5FF"
        ).pack(anchor="w")

    feature("🧾", "Digital Registration", "Submit passport and personal details securely")
    feature("🔍", "Automated Screening", "Real-time security and travel validation")
    feature("⏱", "Fast Track Clearance", "Significantly reduce immigration queue time")
    feature("🔐", "Officer Verification", "Final approval by immigration authorities")

    # ================= RIGHT PANEL =================
    right = tk.Frame(card, bg="#0A2A66", width=300)
    right.pack(side="right", fill="y")

    tk.Label(
        right,
        text="Passenger Clearance Flow",
        font=("Segoe UI", 15, "bold"),
        fg="white",
        bg="#0A2A66"
    ).pack(pady=(30, 15))

    steps = [
        "① Start Registration",
        "② Passport Verification",
        "③ Personal Information",
        "④ Security & Immigration Review",
        "⑤ Final Approval Status"
    ]

    for step in steps:
        tk.Label(
            right,
            text=step,
            font=("Segoe UI", 11),
            fg="#E0E7FF",
            bg="#0A2A66"
        ).pack(anchor="w", padx=35, pady=8)

    # ================= ACTION =================
    tk.Button(
        right,
        text="START REGISTRATION",
        font=("Segoe UI", 14, "bold"),
        bg="#22C55E",
        fg="white",
        activebackground="#16A34A",
        relief="flat",
        height=2,
        width=20,
        command=start_registration
    ).pack(pady=40)

    # ================= FOOTER =================
    footer = tk.Frame(root, bg="#050E2D")
    footer.pack(fill="x")

    tk.Label(
        footer,
        text="© Developed BY SHINO",
        font=("Segoe UI", 9),
        fg="#CBD5F5",
        bg="#050E2D"
    ).pack(pady=10)

    root.mainloop()


if __name__ == "__main__":
    passenger_home()
