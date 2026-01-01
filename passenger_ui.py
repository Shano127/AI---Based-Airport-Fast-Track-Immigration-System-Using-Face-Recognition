import tkinter as tk
from tkinter import messagebox
from registration_wizard import PassengerRegistration
from face_verify import verify_face

def dashboard():
    win = tk.Tk()
    win.title("Passenger Dashboard")
    win.geometry("400x300")

    tk.Button(
        win,
        text="New Passenger Registration",
        width=25,
        height=2,
        command=PassengerRegistration
    ).pack(pady=15)

    tk.Button(
        win,
        text="Verify at E-Gate",
        width=25,
        height=2,
        command=lambda: messagebox.showinfo(
            "Result",
            verify_face("N1234567")
        )
    ).pack(pady=10)

    win.mainloop()
