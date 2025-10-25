import tkinter as tk
from tkinter import font, ttk, messagebox, simpledialog
from datetime import datetime
# Add this import for the calendar widget
try:
    from tkcalendar import DateEntry
except ImportError:
    DateEntry = None  # Will handle in code
import mysql.connector

class EmployeeOvertimePage:
    def __init__(self, root, username=None):
        self.root = root
        self.username = username
        self.root.title("Overtime Requests - PayFlow")
        self.root.geometry("650x500")
        self.title_font = font.Font(family="Helvetica", size=18, weight="bold")
        self.section_font = font.Font(family="Helvetica", size=12, weight="bold")
        self.value_font = font.Font(family="Helvetica", size=11)
        self.create_widgets()

    def create_widgets(self):
        # Title
        title = tk.Label(self.root, text="Overtime Requests", font=self.title_font, bg="#f5f5f5", fg="#036407")
        title.pack(pady=(18, 8))

        # Subtitle
        subtitle = tk.Label(self.root, text="Submit and view your overtime requests", font=self.value_font, bg="#f5f5f5", fg="#555")
        subtitle.pack(pady=(0, 10))

        # Total OT hours this month
        self.total_ot_label = tk.Label(self.root, text="Total OT hours this month: 0", font=self.section_font, bg="#f5f5f5", fg="#0b4d2b")
        self.total_ot_label.pack(pady=(0, 10))

        # Overtime Requests Table
        columns = ("date", "hours", "reason", "status")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", height=10)
        self.tree.heading("date", text="Date")
        self.tree.heading("hours", text="Hours")
        self.tree.heading("reason", text="Reason")
        self.tree.heading("status", text="Status")
        self.tree.column("date", width=100)
        self.tree.column("hours", width=60)
        self.tree.column("reason", width=250)
        self.tree.column("status", width=100)
        self.tree.pack(padx=30, pady=10)

        # Sample overtime data
        self.overtime_requests = [
            {"date": "2024-04-03", "hours": 2, "reason": "Project deadline", "status": "Approved"},
            {"date": "2024-04-10", "hours": 1.5, "reason": "System maintenance", "status": "Pending"},
            {"date": "2024-04-15", "hours": 3, "reason": "Client meeting", "status": "Rejected"},
        ]
        self.refresh_tree()
        self.update_total_ot()

        # Submit Overtime Button
        submit_btn = tk.Button(self.root, text="Submit Overtime", font=self.section_font, bg="#036407", fg="#fff", command=self.open_submit_overtime)
        submit_btn.pack(pady=(10, 0))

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

    def fetch_overtime(self):
        emp_id = self.get_employee_id()
        if not emp_id:
            return []
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT date, hours, reason, 
                    CASE 
                        WHEN overtime_pay IS NULL THEN 'Pending'
                        WHEN overtime_pay = -1 THEN 'Rejected'
                        ELSE 'Approved' 
                    END as status
                FROM overtime
                WHERE employee_id = %s
                ORDER BY date DESC
            """, (emp_id,))
            records = cursor.fetchall()
            reqs = []
            for row in records:
                reqs.append({
                    "date": row[0].strftime("%Y-%m-%d") if row[0] else "",
                    "hours": float(row[1]),
                    "reason": row[2] or "",
                    "status": row[3]
                })
            return reqs
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def refresh_tree(self):
        self.overtime_requests = self.fetch_overtime()
        for row in self.tree.get_children():
            self.tree.delete(row)
        for req in self.overtime_requests:
            self.tree.insert("", "end", values=(req["date"], req["hours"], req["reason"], req["status"]))

    def update_total_ot(self):
        # Calculate total OT hours for current month
        now = datetime.now()
        total = sum(req["hours"] for req in self.overtime_requests if req["date"].startswith(now.strftime("%Y-%m")) and req["status"] == "Approved")
        self.total_ot_label.config(text=f"Total OT hours this month: {total}")

    def open_submit_overtime(self):
        win = tk.Toplevel(self.root)
        win.title("Submit Overtime")
        win.geometry("350x320")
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

        # Hours
        tk.Label(win, text="Hours").pack(anchor="w", padx=10, pady=(10,0))
        hours_var = tk.DoubleVar(value=1.0)
        hours_spin = tk.Spinbox(win, from_=0.5, to=12, increment=0.5, textvariable=hours_var, width=5)
        hours_spin.pack(fill="x", padx=10, pady=2)

        # Reason
        tk.Label(win, text="Reason").pack(anchor="w", padx=10, pady=(10,0))
        reason_var = tk.StringVar()
        reason_entry = tk.Entry(win, textvariable=reason_var)
        reason_entry.pack(fill="x", padx=10, pady=2)

        # Submit Button
        def submit_ot():
            date = date_var.get().strip()
            hours = hours_var.get()
            reason = reason_var.get().strip()
            if not date or not reason or hours <= 0:
                messagebox.showerror("Error", "All fields are required and hours must be positive.", parent=win)
                return
            emp_id = self.get_employee_id()
            if not emp_id:
                return
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO overtime (employee_id, date, hours, reason) VALUES (%s, %s, %s, %s)",
                    (emp_id, date, hours, reason)
                )
                conn.commit()
                messagebox.showinfo("Success", "Overtime request submitted!", parent=win)
                win.destroy()
                self.refresh_tree()
                self.update_total_ot()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=win)
            finally:
                if 'conn' in locals():
                    conn.close()

        submit_btn = tk.Button(win, text="Submit", font=self.section_font, bg="#036407", fg="#fff", command=submit_ot)
        submit_btn.pack(pady=18)


if __name__ == "__main__":
    root = tk.Tk()
    app = EmployeeOvertimePage(root)
    root.mainloop() 