import tkinter as tk
from tkinter import messagebox
from passport_scanner import scan_passport
from face_enroll import enroll_face
from notification import send_email, send_sms
from db import get_connection


class PassengerRegistration:
    def __init__(self):
        self.win = tk.Tk()
        self.win.title("Passenger Registration - Airport Immigration")
        self.win.geometry("600x700")
        self.win.resizable(False, False)
        self.win.configure(bg="#0A2A66")

        self.data = {}
        self.build_header()
        self.step_passport_scan()
        self.win.mainloop()

    # ================= HEADER =================
    def build_header(self):
        self.header = tk.Frame(self.win, bg="#0A2A66")
        self.header.pack(fill="x", pady=20)

        tk.Label(
            self.header,
            text="✈ PASSENGER REGISTRATION",
            font=("Segoe UI", 18, "bold"),
            fg="white",
            bg="#0A2A66"
        ).pack()

        self.step_label = tk.Label(
            self.header,
            text="Step 1 of 3",
            font=("Segoe UI", 10),
            fg="#C7D2FE",
            bg="#0A2A66"
        )
        self.step_label.pack(pady=5)

    # ================= CARD CONTAINER =================
    def card(self):
        frame = tk.Frame(
            self.win,
            bg="white",
            padx=35,
            pady=30
        )
        frame.pack(pady=10)
        return frame

    # ---------------- STEP 1 ----------------
    def step_passport_scan(self):
        self.clear_card()
        self.step_label.config(text="Step 1 of 3: Passport Scan")

        card = self.card()

        tk.Label(
            card,
            text="Passport Scanning",
            font=("Segoe UI", 14, "bold"),
            fg="#0A2A66",
            bg="white"
        ).pack(pady=15)

        tk.Label(
            card,
            text="Place your passport on the scanner to capture details",
            bg="white"
        ).pack(pady=10)

        def scan():
            self.data = scan_passport()
            messagebox.showinfo("Success", "Passport scanned successfully")
            self.step_details()

        tk.Button(
            card,
            text="SCAN PASSPORT",
            font=("Segoe UI", 11, "bold"),
            bg="#1E5EFF",
            fg="white",
            relief="flat",
            height=2,
            command=scan
        ).pack(fill="x", pady=30)

    # ---------------- STEP 2 ----------------
    def step_details(self):
        self.clear_card()
        self.step_label.config(text="Step 2 of 3: Passenger Details")

        card = self.card()

        tk.Label(
            card,
            text="Verify Passenger Details",
            font=("Segoe UI", 14, "bold"),
            fg="#0A2A66",
            bg="white"
        ).pack(pady=15)

        form = tk.Frame(card, bg="white")
        form.pack()

        def field(label, value):
            tk.Label(
                form,
                text=label,
                bg="white",
                anchor="w",
                font=("Segoe UI", 10)
            ).pack(fill="x")
            e = tk.Entry(form, font=("Segoe UI", 11))
            e.insert(0, value)
            e.pack(fill="x", pady=6)
            return e

        self.name_entry = field("Full Name", self.data["FullName"])
        self.passport_entry = field("Passport Number", self.data["PassportNumber"])
        self.nationality_entry = field("Nationality", self.data["Nationality"])
        self.dob_entry = field("Date of Birth", self.data["DateOfBirth"])
        self.email_entry = field("Email", self.data["Email"])
        self.phone_entry = field("Phone", self.data["Phone"])

        tk.Button(
            card,
            text="CONTINUE TO BIOMETRICS",
            font=("Segoe UI", 11, "bold"),
            bg="#16A34A",
            fg="white",
            relief="flat",
            height=2,
            command=self.collect_and_next
        ).pack(fill="x", pady=20)

    # ---------------- SAFE DATA COLLECTION ----------------
    def collect_and_next(self):
        self.data["FullName"] = self.name_entry.get()
        self.data["PassportNumber"] = self.passport_entry.get()
        self.data["Nationality"] = self.nationality_entry.get()
        self.data["DateOfBirth"] = self.dob_entry.get()
        self.data["Email"] = self.email_entry.get()
        self.data["Phone"] = self.phone_entry.get()
        self.step_face_enrollment()

    # ---------------- STEP 3 ----------------
    def step_face_enrollment(self):
        self.clear_card()
        self.step_label.config(text="Step 3 of 3: Face Enrollment")

        card = self.card()

        tk.Label(
            card,
            text="Biometric Face Enrollment",
            font=("Segoe UI", 14, "bold"),
            fg="#0A2A66",
            bg="white"
        ).pack(pady=15)

        tk.Label(
            card,
            text="Look at the camera and press 'S' to capture your face",
            bg="white"
        ).pack(pady=10)

        def capture():
            self.save_passenger()
            enroll_face(self.data["PassportNumber"])
            messagebox.showinfo("Success", "Face enrolled successfully")
            self.finish()

        tk.Button(
            card,
            text="CAPTURE FACE",
            font=("Segoe UI", 11, "bold"),
            bg="#1E5EFF",
            fg="white",
            relief="flat",
            height=2,
            command=capture
        ).pack(fill="x", pady=30)

    # ---------------- DATABASE SAVE ----------------
    def save_passenger(self):
        db = get_connection()
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO Passenger
            (FullName, PassportNumber, Nationality, DateOfBirth, Email, Phone)
            VALUES (%s,%s,%s,%s,%s,%s)
        """, (
            self.data["FullName"],
            self.data["PassportNumber"],
            self.data["Nationality"],
            self.data["DateOfBirth"],
            self.data["Email"],
            self.data["Phone"]
        ))
        db.commit()

    # ---------------- FINAL ----------------
    def finish(self):
        send_email(self.data["Email"], "Passenger registration completed successfully")
        send_sms(self.data["Phone"], "You are registered for Fast Track Immigration")
        messagebox.showinfo("Completed", "Registration completed successfully")
        self.win.destroy()

    def clear_card(self):
        for widget in self.win.winfo_children():
            if widget != self.header:
                widget.destroy()


if __name__ == "__main__":
    PassengerRegistration()
