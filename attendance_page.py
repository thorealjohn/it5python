import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from tkcalendar import DateEntry
from sidebar import Sidebar

class AttendancePage:
    def __init__(self, root, username="Admin User", role="user"):
        self.root = root
        self.username = username
        self.role = role
        self.current_page = 1
        self.rows_per_page = 10
        self.search_var = tk.StringVar()
        self.total_pages = 1

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )

    def show(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        # Use the shared Sidebar with role
        sidebar = Sidebar(self.root, self.username, role=self.role, active_page="Attendance", on_logout=self.logout)
        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Attendance", font=("Helvetica", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Helvetica", 13), bg="#fff").pack(side="right", padx=30)
        controls = tk.Frame(main_frame, bg="#fff")
        controls.pack(fill="x", padx=30, pady=(20, 0))
        
        # Only show "Add Attendance" button for admin users
        if self.role != "user":
            new_btn = tk.Button(controls, text="+ New Attendance", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=self.add_attendance_popup)
            new_btn.pack(side="left", padx=(0, 10))
        # Search bar
        tk.Label(controls, text="Search:", font=("Helvetica", 12), bg="#fff").pack(side="left", padx=(10, 2))
        search_entry = tk.Entry(controls, textvariable=self.search_var, font=("Helvetica", 12), width=20)
        search_entry.pack(side="left", padx=(0, 10))
        self.search_var.trace_add('write', lambda *args: self._on_search())
        # Table with scrollbar
        table_container = tk.Frame(main_frame, bg="#fff")
        table_container.pack(fill="both", expand=True, padx=30, pady=20)
        
        # Create canvas and scrollbar for scrollable table
        self.canvas = tk.Canvas(table_container, bg="#fff")
        self.scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#fff")
        
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Pack canvas and scrollbar
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel to canvas
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        
        # Use scrollable_frame instead of table_frame
        self.table_frame = self.scrollable_frame
        # Pagination controls
        pag_frame = tk.Frame(main_frame, bg="#fff")
        pag_frame.pack(fill="x", padx=30, pady=(0, 10))
        self.prev_btn = tk.Button(pag_frame, text="Previous", font=("Helvetica", 11), command=self.prev_page)
        self.prev_btn.pack(side="left")
        self.page_label = tk.Label(pag_frame, text=f"Page {self.current_page}", font=("Helvetica", 11), bg="#fff")
        self.page_label.pack(side="left", padx=10)
        self.next_btn = tk.Button(pag_frame, text="Next", font=("Helvetica", 11), command=self.next_page)
        self.next_btn.pack(side="left")
        self.refresh_table()

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    def _on_search(self):
        self.current_page = 1
        self.refresh_table()

    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.refresh_table()

    def next_page(self):
        records = self._get_filtered_attendance()
        max_page = max(1, (len(records) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_attendance(self):
        records = self.fetch_attendance()
        query = self.search_var.get().lower()
        if query:
            records = [r for r in records if query in str(r[1]).lower() or query in str(r[2])]
        return records

    def refresh_table(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        columns = ["ID", "Employee", "Email", "Date", "Status", "Check-in", "Check-out", "Notes", "Tools"]
        for i, col in enumerate(columns):
            tk.Label(self.table_frame, text=col, font=("Helvetica", 13, "bold"), bg="#fff", borderwidth=1, relief="solid", width=14).grid(row=0, column=i, sticky="nsew")
        records = self._get_filtered_attendance()
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_records = records[start:end]
        for r, rec in enumerate(page_records, 1):
            for c, val in enumerate(rec):
                tk.Label(self.table_frame, text=val, font=("Helvetica", 12), bg="#fff", borderwidth=1, relief="solid", width=14).grid(row=r, column=c, sticky="nsew")
            btn_frame = tk.Frame(self.table_frame, bg="#fff")
            btn_frame.grid(row=r, column=8, sticky="nsew", padx=(0, 5), pady=2)
            
            # Only show edit/delete buttons for admin users
            if self.role != "user":
                # Icon Edit button
                edit_btn = tk.Button(btn_frame, text="🖉", font=("Helvetica", 12), bg="#036407", fg="#fff", relief="flat", width=2, command=lambda rec=rec: self.edit_attendance_popup(rec))
                edit_btn.pack(side="left", padx=(0, 5))
                self._add_tooltip(edit_btn, "Edit")
                # Icon Delete button
                del_btn = tk.Button(btn_frame, text="✖", font=("Helvetica", 12), bg="#f44336", fg="#fff", relief="flat", width=2, command=lambda rec=rec: self.delete_attendance(rec[0]))
                del_btn.pack(side="left")
                self._add_tooltip(del_btn, "Delete")
            else:
                # For employee users, show a "View" button or just leave empty
                view_btn = tk.Button(btn_frame, text="👁", font=("Helvetica", 12), bg="#036407", fg="#fff", relief="flat", width=2, command=lambda rec=rec: self.view_attendance_details(rec))
                view_btn.pack(side="left")
                self._add_tooltip(view_btn, "View Details")
        # Update pagination label and button states
        total_records = len(records)
        max_page = max(1, (total_records - 1) // self.rows_per_page + 1)
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def fetch_attendance(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            if self.role == "user":
                # For employee users, show only their own attendance records
                cursor.execute("""
                    SELECT a.attendance_id, CONCAT(e.last_name, ', ', e.first_name), e.email, a.date, a.status, a.check_in_time, a.check_out_time, a.notes
                    FROM attendance a
                    JOIN employee e ON a.employee_id = e.employee_id
                    JOIN users u ON e.user_id = u.id
                    WHERE u.username = %s
                    ORDER BY a.date ASC
                """, (self.username,))
            else:
                # For admin users, show all attendance records
                cursor.execute("""
                    SELECT a.attendance_id, CONCAT(e.last_name, ', ', e.first_name), e.email, a.date, a.status, a.check_in_time, a.check_out_time, a.notes
                    FROM attendance a
                    JOIN employee e ON a.employee_id = e.employee_id
                    ORDER BY a.date ASC
                """)
            
            records = cursor.fetchall()
            return records
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def fetch_employees(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT employee_id, last_name, first_name FROM employee")
            employees = cursor.fetchall()
            return employees
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def add_attendance_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Add Attendance")
        popup.geometry("420x480")
        employees = self.fetch_employees()
        emp_names = [f"{e[1]}, {e[2]}" for e in employees]
        emp_map = {f"{e[1]}, {e[2]}": e[0] for e in employees}
        tk.Label(popup, text="Employee", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        emp_var = tk.StringVar()
        emp_combo = ttk.Combobox(popup, textvariable=emp_var, values=emp_names, font=("Helvetica", 12), state="readonly")
        emp_combo.pack(fill="x", padx=20)
        tk.Label(popup, text="Date", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        date_entry = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        date_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Status", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(popup, textvariable=status_var, values=["Present", "Absent", "Leave"], font=("Helvetica", 12), state="readonly")
        status_combo.pack(fill="x", padx=20)
        tk.Label(popup, text="Check-in Time (HH:MM)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        checkin_frame = tk.Frame(popup)
        checkin_frame.pack(fill="x", padx=20)
        hours = [f"{h:02d}" for h in range(24)]
        minutes = [f"{m:02d}" for m in range(0, 60, 5)]
        checkin_hour = tk.StringVar(value="08")
        checkin_min = tk.StringVar(value="00")
        checkin_hour_cb = ttk.Combobox(checkin_frame, textvariable=checkin_hour, values=hours, width=3, state="readonly", font=("Helvetica", 12))
        checkin_hour_cb.pack(side="left")
        tk.Label(checkin_frame, text=":", font=("Helvetica", 12)).pack(side="left")
        checkin_min_cb = ttk.Combobox(checkin_frame, textvariable=checkin_min, values=minutes, width=3, state="readonly", font=("Helvetica", 12))
        checkin_min_cb.pack(side="left")
        tk.Label(popup, text="Check-out Time (HH:MM)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        checkout_frame = tk.Frame(popup)
        checkout_frame.pack(fill="x", padx=20)
        checkout_hour = tk.StringVar(value="17")
        checkout_min = tk.StringVar(value="00")
        checkout_hour_cb = ttk.Combobox(checkout_frame, textvariable=checkout_hour, values=hours, width=3, state="readonly", font=("Helvetica", 12))
        checkout_hour_cb.pack(side="left")
        tk.Label(checkout_frame, text=":", font=("Helvetica", 12)).pack(side="left")
        checkout_min_cb = ttk.Combobox(checkout_frame, textvariable=checkout_min, values=minutes, width=3, state="readonly", font=("Helvetica", 12))
        checkout_min_cb.pack(side="left")
        tk.Label(popup, text="Notes", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        notes_entry = tk.Entry(popup, font=("Helvetica", 12))
        notes_entry.pack(fill="x", padx=20)
        def submit():
            emp_name = emp_var.get()
            date_val = date_entry.get()
            status_val = status_var.get()
            checkin_val = f"{checkin_hour.get()}:{checkin_min.get()}"
            checkout_val = f"{checkout_hour.get()}:{checkout_min.get()}"
            notes_val = notes_entry.get()
            if not emp_name or not date_val or not status_val:
                messagebox.showerror("Error", "Employee, Date, and Status are required.", parent=popup)
                return
            employee_id = emp_map.get(emp_name)
            # Duplicate validation
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM attendance WHERE employee_id=%s AND date=%s", (employee_id, date_val))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Duplicate Entry", "Attendance for this employee and date already exists.", parent=popup)
                    return
                cursor.execute(
                    "INSERT INTO attendance (employee_id, date, status, check_in_time, check_out_time, notes) VALUES (%s, %s, %s, %s, %s, %s)",
                    (employee_id, date_val, status_val, checkin_val, checkout_val, notes_val)
                )
                conn.commit()
                messagebox.showinfo("Success", "Attendance added successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Add", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def edit_attendance_popup(self, rec):
        popup = tk.Toplevel(self.root)
        popup.title("Edit Attendance")
        popup.geometry("420x480")
        employees = self.fetch_employees()
        emp_names = [f"{e[1]}, {e[2]}" for e in employees]
        emp_map = {f"{e[1]}, {e[2]}": e[0] for e in employees}
        tk.Label(popup, text="Employee", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        emp_var = tk.StringVar(value=rec[1])
        emp_combo = ttk.Combobox(popup, textvariable=emp_var, values=emp_names, font=("Helvetica", 12), state="readonly")
        emp_combo.pack(fill="x", padx=20)
        tk.Label(popup, text="Date", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        date_entry = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        date_entry.set_date(rec[2])
        tk.Label(popup, text="Status", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        status_var = tk.StringVar(value=rec[3])
        status_combo = ttk.Combobox(popup, textvariable=status_var, values=["Present", "Absent", "Leave"], font=("Helvetica", 12), state="readonly")
        status_combo.pack(fill="x", padx=20)
        tk.Label(popup, text="Check-in Time (HH:MM)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        checkin_frame = tk.Frame(popup)
        checkin_frame.pack(fill="x", padx=20)
        hours = [f"{h:02d}" for h in range(24)]
        minutes = [f"{m:02d}" for m in range(0, 60, 5)]
        checkin_hour = tk.StringVar(value=rec[4][:2])
        checkin_min = tk.StringVar(value=rec[4][3:5])
        checkin_hour_cb = ttk.Combobox(checkin_frame, textvariable=checkin_hour, values=hours, width=3, state="readonly", font=("Helvetica", 12))
        checkin_hour_cb.pack(side="left")
        tk.Label(checkin_frame, text=":", font=("Helvetica", 12)).pack(side="left")
        checkin_min_cb = ttk.Combobox(checkin_frame, textvariable=checkin_min, values=minutes, width=3, state="readonly", font=("Helvetica", 12))
        checkin_min_cb.pack(side="left")
        tk.Label(popup, text="Check-out Time (HH:MM)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        checkout_frame = tk.Frame(popup)
        checkout_frame.pack(fill="x", padx=20)
        checkout_hour = tk.StringVar(value=rec[5][:2])
        checkout_min = tk.StringVar(value=rec[5][3:5])
        checkout_hour_cb = ttk.Combobox(checkout_frame, textvariable=checkout_hour, values=hours, width=3, state="readonly", font=("Helvetica", 12))
        checkout_hour_cb.pack(side="left")
        tk.Label(checkout_frame, text=":", font=("Helvetica", 12)).pack(side="left")
        checkout_min_cb = ttk.Combobox(checkout_frame, textvariable=checkout_min, values=minutes, width=3, state="readonly", font=("Helvetica", 12))
        checkout_min_cb.pack(side="left")
        tk.Label(popup, text="Notes", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        notes_entry = tk.Entry(popup, font=("Helvetica", 12))
        notes_entry.insert(0, rec[6])
        notes_entry.pack(fill="x", padx=20)
        def submit():
            emp_name = emp_var.get()
            date_val = date_entry.get()
            status_val = status_var.get()
            checkin_val = f"{checkin_hour.get()}:{checkin_min.get()}"
            checkout_val = f"{checkout_hour.get()}:{checkout_min.get()}"
            notes_val = notes_entry.get()
            if not emp_name or not date_val or not status_val:
                messagebox.showerror("Error", "Employee, Date, and Status are required.", parent=popup)
                return
            employee_id = emp_map.get(emp_name)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute(
                    """
                    UPDATE attendance SET employee_id=%s, date=%s, status=%s, check_in_time=%s, check_out_time=%s, notes=%s WHERE attendance_id=%s
                    """,
                    (employee_id, date_val, status_val, checkin_val, checkout_val, notes_val, rec[0])
                )
                conn.commit()
                messagebox.showinfo("Success", "Attendance updated successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Save", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def delete_attendance(self, attendance_id):
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this attendance record?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM attendance WHERE attendance_id=%s", (attendance_id,))
            conn.commit()
            messagebox.showinfo("Success", "Attendance record deleted successfully!")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def view_attendance_details(self, rec):
        """View attendance details for employee users (read-only)"""
        popup = tk.Toplevel(self.root)
        popup.title("Attendance Details")
        popup.geometry("400x300")
        popup.resizable(False, False)
        
        # Center the popup
        popup.transient(self.root)
        popup.grab_set()
        
        # Title
        title = tk.Label(popup, text="Attendance Details", font=("Helvetica", 16, "bold"), fg="#036407")
        title.pack(pady=20)
        
        # Details frame
        details_frame = tk.Frame(popup, bg="#f5f5f5", relief="groove", bd=2)
        details_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Employee name
        tk.Label(details_frame, text="Employee:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        tk.Label(details_frame, text=rec[1], font=("Helvetica", 12), bg="#f5f5f5").grid(row=0, column=1, sticky="w", padx=10, pady=5)
        
        # Email
        tk.Label(details_frame, text="Email:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        tk.Label(details_frame, text=rec[2], font=("Helvetica", 12), bg="#f5f5f5").grid(row=1, column=1, sticky="w", padx=10, pady=5)
        
        # Date
        tk.Label(details_frame, text="Date:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        tk.Label(details_frame, text=str(rec[3]), font=("Helvetica", 12), bg="#f5f5f5").grid(row=2, column=1, sticky="w", padx=10, pady=5)
        
        # Status
        tk.Label(details_frame, text="Status:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        status_color = "#4CAF50" if rec[4] == "Present" else "#f44336" if rec[4] == "Absent" else "#FF9800"
        tk.Label(details_frame, text=rec[4], font=("Helvetica", 12), bg="#f5f5f5", fg=status_color).grid(row=3, column=1, sticky="w", padx=10, pady=5)
        
        # Check-in time
        tk.Label(details_frame, text="Check-in:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=4, column=0, sticky="w", padx=10, pady=5)
        tk.Label(details_frame, text=rec[5] or "N/A", font=("Helvetica", 12), bg="#f5f5f5").grid(row=4, column=1, sticky="w", padx=10, pady=5)
        
        # Check-out time
        tk.Label(details_frame, text="Check-out:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=5, column=0, sticky="w", padx=10, pady=5)
        tk.Label(details_frame, text=rec[6] or "N/A", font=("Helvetica", 12), bg="#f5f5f5").grid(row=5, column=1, sticky="w", padx=10, pady=5)
        
        # Notes
        tk.Label(details_frame, text="Notes:", font=("Helvetica", 12, "bold"), bg="#f5f5f5").grid(row=6, column=0, sticky="nw", padx=10, pady=5)
        notes_text = rec[7] or "No notes"
        tk.Label(details_frame, text=notes_text, font=("Helvetica", 12), bg="#f5f5f5", wraplength=200, justify="left").grid(row=6, column=1, sticky="nw", padx=10, pady=5)
        
        # Close button
        close_btn = tk.Button(popup, text="Close", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=popup.destroy)
        close_btn.pack(pady=20)

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)

    # Tooltip helper
    def _add_tooltip(self, widget, text):
        tooltip = tk.Toplevel(widget)
        tooltip.withdraw()
        tooltip.overrideredirect(True)
        label = tk.Label(tooltip, text=text, background="#ffffe0", relief="solid", borderwidth=1, font=("Helvetica", 10))
        label.pack()
        def enter(event):
            x = widget.winfo_rootx() + 20
            y = widget.winfo_rooty() + 20
            tooltip.geometry(f"+{x}+{y}")
            tooltip.deiconify()
        def leave(event):
            tooltip.withdraw()
        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave) 