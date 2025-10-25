import tkinter as tk
from tkinter import font, ttk, messagebox, simpledialog
from datetime import datetime
# Add this import for the calendar widget
try:
    from tkcalendar import DateEntry
except ImportError:
    DateEntry = None  # Will handle in code
import mysql.connector

class EmployeeAttendancePage:
    def __init__(self, root, username=None, corrections_enabled=True):
        self.root = root
        self.username = username
        self.corrections_enabled = corrections_enabled
        self.root.title("Attendance / Timesheet - PayFlow")
        self.root.geometry("700x500")
        self.title_font = font.Font(family="Helvetica", size=18, weight="bold")
        self.section_font = font.Font(family="Helvetica", size=12, weight="bold")
        self.value_font = font.Font(family="Helvetica", size=11)
        self.create_widgets()

    def create_widgets(self):
        # Title
        title = tk.Label(self.root, text="Attendance / Timesheet", font=self.title_font, bg="#f5f5f5", fg="#036407")
        title.pack(pady=(18, 8))

        # Subtitle
        subtitle = tk.Label(self.root, text="View your daily attendance logs", font=self.value_font, bg="#f5f5f5", fg="#555")
        subtitle.pack(pady=(0, 10))

        # Attendance List (Treeview)
        columns = ("date", "status", "checkin", "checkout", "notes")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", height=12)
        self.tree.heading("date", text="Date")
        self.tree.heading("status", text="Status")
        self.tree.heading("checkin", text="Check-in")
        self.tree.heading("checkout", text="Check-out")
        self.tree.heading("notes", text="Notes")
        self.tree.column("date", width=100)
        self.tree.column("status", width=80)
        self.tree.column("checkin", width=80)
        self.tree.column("checkout", width=80)
        self.tree.column("notes", width=200)
        self.tree.pack(padx=30, pady=10)

        # Sample attendance data
        self.attendance_logs = [
            {"date": "2024-04-01", "status": "Present", "checkin": "08:00", "checkout": "17:00", "notes": ""},
            {"date": "2024-04-02", "status": "Late", "checkin": "08:30", "checkout": "17:00", "notes": "Traffic"},
            {"date": "2024-04-03", "status": "Absent", "checkin": "", "checkout": "", "notes": "Sick leave"},
            {"date": "2024-04-04", "status": "Present", "checkin": "08:00", "checkout": "17:00", "notes": ""},
            {"date": "2024-04-05", "status": "Present", "checkin": "08:00", "checkout": "17:00", "notes": ""},
            {"date": "2024-04-06", "status": "Late", "checkin": "08:20", "checkout": "17:00", "notes": ""},
            {"date": "2024-04-07", "status": "Present", "checkin": "08:00", "checkout": "17:00", "notes": ""},
        ]
        self.refresh_tree()

        # Button Frame
        btn_frame = tk.Frame(self.root, bg="#f5f5f5")
        btn_frame.pack(pady=(10, 0))

        # Add Attendance Button
        add_btn = tk.Button(btn_frame, text="Add Attendance", font=self.section_font, bg="#036407", fg="#fff", command=self.open_add_attendance)
        add_btn.pack(side="left", padx=5)

        # Correction Request Button
        if self.corrections_enabled:
            correction_btn = tk.Button(btn_frame, text="Request Correction", font=self.section_font, bg="#0b4d2b", fg="#fff", command=self.request_correction)
            correction_btn.pack(side="left", padx=5)

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )

    def get_employee_id(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            # 1. Try join on user_id
            cursor.execute("""
                SELECT e.employee_id FROM employee e
                JOIN users u ON e.user_id = u.id
                WHERE u.username = %s
            """, (self.username,))
            row = cursor.fetchone()
            if row:
                return row[0]
            # 2. Try matching by email and user_id is NULL
            cursor.execute("""
                SELECT employee_id FROM employee WHERE email = %s AND user_id IS NULL
            """, (self.username,))
            row = cursor.fetchone()
            if row:
                # Auto-link this employee to the user
                cursor.execute("SELECT id FROM users WHERE username = %s", (self.username,))
                user_row = cursor.fetchone()
                if user_row:
                    user_id = user_row[0]
                    cursor.execute("UPDATE employee SET user_id = %s WHERE employee_id = %s", (user_id, row[0]))
                    conn.commit()
                    return row[0]
            messagebox.showerror("Error", "No employee record found for this user (checked by user_id and email).")
            return None
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return None
        finally:
            if 'conn' in locals():
                conn.close()

    def fetch_attendance(self):
        emp_id = self.get_employee_id()
        if not emp_id:
            return []
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT date, status, check_in_time, check_out_time, notes
                FROM attendance
                WHERE employee_id = %s
                ORDER BY date DESC
            """, (emp_id,))
            records = cursor.fetchall()
            logs = []
            for row in records:
                logs.append({
                    "date": row[0].strftime("%Y-%m-%d") if row[0] else "",
                    "status": row[1],
                    "checkin": row[2] or "",
                    "checkout": row[3] or "",
                    "notes": row[4] or ""
                })
            return logs
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def refresh_tree(self):
        self.attendance_logs = self.fetch_attendance()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for log in self.attendance_logs:
            self.tree.insert("", "end", values=(log["date"], log["status"], log["checkin"], log["checkout"], log["notes"]))

    def open_add_attendance(self):
        win = tk.Toplevel(self.root)
        win.title("Add Attendance")
        win.geometry("350x400")
        win.resizable(False, False)

        # Date
        tk.Label(win, text="Date").pack(anchor="w", padx=10, pady=(10,0))
        if DateEntry:
            date_var = tk.StringVar()
            date_entry = DateEntry(win, textvariable=date_var, date_pattern='yyyy-mm-dd')
            date_entry.set_date(datetime.now())
            date_entry.pack(fill="x", padx=10, pady=2)
        else:
            date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
            date_entry = tk.Entry(win, textvariable=date_var)
            date_entry.pack(fill="x", padx=10, pady=2)
            tk.Label(win, text="(Install tkcalendar for calendar widget)", fg="red").pack(anchor="w", padx=10, pady=(0,2))

        # Status
        tk.Label(win, text="Status").pack(anchor="w", padx=10, pady=(10,0))
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(win, textvariable=status_var, values=["Present", "Late", "Absent"], state="readonly")
        status_combo.pack(fill="x", padx=10, pady=2)
        status_combo.current(0)

        # Check-in Time
        tk.Label(win, text="Check-in Time (HH:MM)").pack(anchor="w", padx=10, pady=(10,0))
        checkin_hour = tk.StringVar(value="08")
        checkin_min = tk.StringVar(value="00")
        checkin_frame = tk.Frame(win)
        checkin_frame.pack(anchor="w", padx=10)
        checkin_hour_spin = tk.Spinbox(checkin_frame, from_=0, to=23, width=3, textvariable=checkin_hour, format="%02.0f")
        checkin_hour_spin.pack(side="left")
        tk.Label(checkin_frame, text=":").pack(side="left")
        checkin_min_spin = tk.Spinbox(checkin_frame, from_=0, to=59, width=3, textvariable=checkin_min, format="%02.0f")
        checkin_min_spin.pack(side="left")

        # Check-out Time
        tk.Label(win, text="Check-out Time (HH:MM)").pack(anchor="w", padx=10, pady=(10,0))
        checkout_hour = tk.StringVar(value="17")
        checkout_min = tk.StringVar(value="00")
        checkout_frame = tk.Frame(win)
        checkout_frame.pack(anchor="w", padx=10)
        checkout_hour_spin = tk.Spinbox(checkout_frame, from_=0, to=23, width=3, textvariable=checkout_hour, format="%02.0f")
        checkout_hour_spin.pack(side="left")
        tk.Label(checkout_frame, text=":").pack(side="left")
        checkout_min_spin = tk.Spinbox(checkout_frame, from_=0, to=59, width=3, textvariable=checkout_min, format="%02.0f")
        checkout_min_spin.pack(side="left")

        # Notes
        tk.Label(win, text="Notes").pack(anchor="w", padx=10, pady=(10,0))
        notes_var = tk.StringVar()
        notes_entry = tk.Entry(win, textvariable=notes_var)
        notes_entry.pack(fill="x", padx=10, pady=2)

        # Add Button
        def add_attendance():
            date = date_var.get().strip()
            status = status_var.get().strip()
            checkin = f"{int(checkin_hour.get()):02d}:{int(checkin_min.get()):02d}" if status != "Absent" else ""
            checkout = f"{int(checkout_hour.get()):02d}:{int(checkout_min.get()):02d}" if status != "Absent" else ""
            notes = notes_var.get().strip()
            if not date or not status:
                messagebox.showerror("Error", "Date and status are required.", parent=win)
                return
            emp_id = self.get_employee_id()
            if not emp_id:
                return
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO attendance (employee_id, date, status, check_in_time, check_out_time, notes) VALUES (%s, %s, %s, %s, %s, %s)",
                    (emp_id, date, status, checkin, checkout, notes)
                )
                conn.commit()
                messagebox.showinfo("Success", "Attendance added successfully!", parent=win)
                win.destroy()
                self.refresh_tree()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=win)
            finally:
                if 'conn' in locals():
                    conn.close()

        add_btn = tk.Button(win, text="Add", font=self.section_font, bg="#036407", fg="#fff", command=add_attendance)
        add_btn.pack(pady=18)

    def request_correction(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select an attendance log to request a correction.")
            return
        index = self.tree.index(selected[0])
        log = self.attendance_logs[index]
        reason = simpledialog.askstring("Correction Request", f"Enter reason for correction on {log['date']} ({log['status']}):")
        if reason:
            # Here you would send the correction request to the backend/database
            messagebox.showinfo("Request Sent", f"Correction request for {log['date']} submitted.\nReason: {reason}")
        else:
            messagebox.showinfo("Cancelled", "Correction request cancelled.")


if __name__ == "__main__":
    root = tk.Tk()
    app = EmployeeAttendancePage(root)
    root.mainloop() 