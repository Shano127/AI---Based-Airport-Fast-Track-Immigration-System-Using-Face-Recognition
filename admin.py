import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        # Get selected row values
        name, passport, old_status, _ = table.item(selected)["values"]

        # --- 1. UPDATE DATABASE ---
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        # --- 2. LIVE UPDATE TABLE ROW (THIS IS KEY) ---
        table.item(
            selected,
            values=(name, passport, status, "Today"),
            tags=(status,)
        )

        # --- 3. OPTIONAL EMAIL ---
        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")


    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from db import get_connection
from notification import send_email
import csv
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def dashboard(admin_user):
    win = tk.Tk()
    win.title("Immigration Admin Dashboard")
    win.geometry("1150x720")
    win.configure(bg="#0A2A66")
    win.resizable(False, False)

    # ================= HEADER =================
    header = tk.Frame(win, bg="#0A2A66")
    header.pack(fill="x", pady=10)

    tk.Label(
        header, text="✈ IMMIGRATION CONTROL PANEL",
        font=("Segoe UI", 18, "bold"),
        fg="white", bg="#0A2A66"
    ).pack()

    tk.Label(
        header, text=f"Logged in as: {admin_user}",
        font=("Segoe UI", 10),
        fg="#C7D2FE", bg="#0A2A66"
    ).pack()

    # ================= MAIN CARD =================
    card = tk.Frame(win, bg="white", padx=15, pady=15)
    card.pack(expand=True, fill="both", padx=20, pady=10)

    # ================= FILTER PANEL =================
    filter_frame = tk.Frame(card, bg="white")
    filter_frame.pack(fill="x", pady=5)

    tk.Label(filter_frame, text="From Date:", bg="white").pack(side="left")
    from_date = tk.Entry(filter_frame, width=12)
    from_date.pack(side="left", padx=5)

    tk.Label(filter_frame, text="To Date:", bg="white").pack(side="left")
    to_date = tk.Entry(filter_frame, width=12)
    to_date.pack(side="left", padx=5)

    status_filter = ttk.Combobox(
        filter_frame,
        values=["ALL", "APPROVED", "REJECTED", "PENDING"],
        width=15
    )
    status_filter.set("ALL")
    status_filter.pack(side="left", padx=10)

    # ================= TABLE =================
    cols = ("Name", "Passport", "Status", "Date")
    table = ttk.Treeview(card, columns=cols, show="headings", height=14)

    for c in cols:
        table.heading(c, text=c)
        table.column(c, anchor="center", width=220)

    table.pack(expand=True, fill="both", pady=10)

    table.tag_configure("APPROVED", background="#DCFCE7")
    table.tag_configure("REJECTED", background="#FEE2E2")
    table.tag_configure("PENDING", background="#FEF9C3")

    def load_data():
        table.delete(*table.get_children())
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT P.FullName, P.PassportNumber,
                   IFNULL(I.DecisionStatus,'PENDING'),
                   DATE(I.CheckTime)
            FROM Passenger P
            LEFT JOIN Travel T ON P.PassengerID=T.PassengerID
            LEFT JOIN ImmigrationProcess I ON T.TravelID=I.TravelID
        """)

        f = from_date.get()
        t = to_date.get()
        s = status_filter.get()

        for row in cur.fetchall():
            name, passport, status, date = row
            if f and date and str(date) < f:
                continue
            if t and date and str(date) > t:
                continue
            if s != "ALL" and status != s:
                continue
            table.insert("", "end", values=row, tags=(status,))

    load_data()

    tk.Button(filter_frame, text="APPLY FILTER", command=load_data).pack(side="left", padx=5)

    # ================= DECISION CONTROL =================
    decision_frame = tk.Frame(card, bg="white")
    decision_frame.pack(fill="x", pady=10)

    tk.Label(
        decision_frame,
        text="Decision Control",
        font=("Segoe UI", 12, "bold"),
        bg="white"
    ).pack(anchor="w")

    def get_email(passport):
        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Email, FullName FROM Passenger WHERE PassportNumber=%s", (passport,))
        return cur.fetchone()

    def apply_decision(status):
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            UPDATE ImmigrationProcess I
            JOIN Travel T ON I.TravelID=T.TravelID
            JOIN Passenger P ON T.PassengerID=P.PassengerID
            SET I.DecisionStatus=%s,
                I.OfficerDecision=%s,
                I.CheckTime=NOW()
            WHERE P.PassportNumber=%s
        """, (status, status, passport))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES (%s,%s,%s)
        """, (status, passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration status is {status}.")

        messagebox.showinfo("Decision Applied", f"Passenger {status}")
        load_data()

    def add_watchlist():
        selected = table.focus()
        if not selected:
            messagebox.showwarning("Select Passenger", "Please select a passenger")
            return

        name, passport, _, _ = table.item(selected)["values"]
        db = get_connection()
        cur = db.cursor()

        cur.execute("""
            INSERT INTO SecurityWatchlist (PassportNumber, RiskLevel, Remarks)
            VALUES (%s,'HIGH','Flagged by Immigration Officer')
        """, (passport,))

        cur.execute("""
            INSERT INTO AuditLog (Action, PassportNumber, PerformedBy)
            VALUES ('WATCHLISTED', %s, %s)
        """, (passport, admin_user))

        db.commit()

        email, pname = get_email(passport)
        send_email(email, f"Dear {pname}, your immigration requires manual review.")

        messagebox.showinfo("Watchlist", "Passenger added to watchlist")

    btns = tk.Frame(decision_frame, bg="white")
    btns.pack(pady=5)

    tk.Button(btns, text="✅ APPROVE", bg="#16A34A", fg="white",
              width=15, height=2, command=lambda: apply_decision("APPROVED")).pack(side="left", padx=5)

    tk.Button(btns, text="❌ REJECT", bg="#DC2626", fg="white",
              width=15, height=2, command=lambda: apply_decision("REJECTED")).pack(side="left", padx=5)

    tk.Button(btns, text="🚨 WATCHLIST", bg="#F59E0B", fg="white",
              width=18, height=2, command=add_watchlist).pack(side="left", padx=5)

    # ================= ANALYTICS =================
    def show_pie():
        db = get_connection()
        cur = db.cursor()
        cur.execute("""
            SELECT IFNULL(DecisionStatus,'PENDING'), COUNT(*)
            FROM ImmigrationProcess GROUP BY DecisionStatus
        """)
        data = dict(cur.fetchall())
        plt.pie(data.values(), labels=data.keys(), autopct='%1.1f%%')
        plt.title("Immigration Decision Distribution")
        plt.show()

    tk.Button(card, text="📊 VIEW ANALYTICS",
              bg="#1E5EFF", fg="white",
              height=2, command=show_pie).pack(fill="x", pady=5)

    # ================= AUDIT LOG =================
    def open_logs():
        log = tk.Toplevel(win)
        log.title("Audit Logs")
        log.geometry("750x400")

        tree = ttk.Treeview(log, columns=("Action", "Passport", "By", "Time"), show="headings")
        for c in ("Action", "Passport", "By", "Time"):
            tree.heading(c, text=c)
            tree.column(c, width=170)
        tree.pack(expand=True, fill="both")

        db = get_connection()
        cur = db.cursor()
        cur.execute("SELECT Action, PassportNumber, PerformedBy, LogTime FROM AuditLog ORDER BY LogTime DESC")
        for r in cur.fetchall():
            tree.insert("", "end", values=r)

    tk.Button(card, text="📜 VIEW AUDIT LOGS",
              bg="#334155", fg="white",
              height=2, command=open_logs).pack(fill="x", pady=5)

    win.mainloop()
