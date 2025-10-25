import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from tkcalendar import DateEntry
from sidebar import Sidebar

class OvertimePage:
    def __init__(self, root, username="Admin User", role="user"):
        self.root = root
        self.username = username
        self.role = role
        self.current_page = 1
        self.rows_per_page = 10
        self.search_var = tk.StringVar()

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
            
        # Create sidebar with role
        sidebar = Sidebar(self.root, self.username, role=self.role, active_page="Overtime", on_logout=self.logout)
        
        # Main content
        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        
        # Header
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Overtime", font=("Helvetica", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Helvetica", 13), bg="#fff").pack(side="right", padx=30)
        
        # Controls
        controls = tk.Frame(main_frame, bg="#fff")
        controls.pack(fill="x", padx=30, pady=(20, 0))
        new_btn = tk.Button(controls, text="+ New", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=self.add_overtime_popup)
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
        records = self._get_filtered_overtimes()
        max_page = max(1, (len(records) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_overtimes(self):
        records = self.fetch_overtimes()
        query = self.search_var.get().lower()
        if query:
            records = [r for r in records if query in str(r[1]).lower() or query in str(r[2])]
        return records

    def refresh_table(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        columns = ["ID", "Employee", "Date", "Hours", "Reason", "Status", "Tools"]
        for i, col in enumerate(columns):
            tk.Label(self.table_frame, text=col, font=("Helvetica", 13, "bold"), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=0, column=i, sticky="nsew")
        records = self._get_filtered_overtimes()
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_records = records[start:end]
        for r, ot in enumerate(page_records, 1):
            for c, val in enumerate(ot[:-1]):  # skip status for now
                tk.Label(self.table_frame, text=val, font=("Helvetica", 12), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=r, column=c, sticky="nsew")
            # Status column
            tk.Label(self.table_frame, text=ot[-1], font=("Helvetica", 12), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=r, column=len(columns)-2, sticky="nsew")
            # Tools
            btn_frame = tk.Frame(self.table_frame, bg="#fff")
            btn_frame.grid(row=r, column=len(columns)-1, sticky="nsew", padx=(0, 5), pady=2)
            # Only show Approve/Decline if Pending
            if ot[-1] == "Pending":
                approve_btn = tk.Button(btn_frame, text="Approve", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", relief="flat", width=8, command=lambda ot=ot: self.approve_overtime(ot[0]))
                approve_btn.pack(side="left", padx=(0, 5))
                decline_btn = tk.Button(btn_frame, text="Decline", font=("Helvetica", 12, "bold"), bg="#f44336", fg="#fff", relief="flat", width=8, command=lambda ot=ot: self.decline_overtime(ot[0]))
                decline_btn.pack(side="left")
            else:
                edit_btn = tk.Button(btn_frame, text="\U0001F589", font=("Helvetica", 12), bg="#036407", fg="#fff", relief="flat", width=2, command=lambda ot=ot: self.edit_overtime_popup(ot))
                edit_btn.pack(side="left", padx=(0, 5))
                self._add_tooltip(edit_btn, "Edit")
                del_btn = tk.Button(btn_frame, text="\u2716", font=("Helvetica", 12), bg="#f44336", fg="#fff", relief="flat", width=2, command=lambda ot=ot: self.delete_overtime(ot[0]))
                del_btn.pack(side="left")
                self._add_tooltip(del_btn, "Delete")
        # Update pagination label and button states
        total_records = len(records)
        max_page = max(1, (total_records - 1) // self.rows_per_page + 1)
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def fetch_overtimes(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT o.overtime_id, CONCAT(e.last_name, ', ', e.first_name), o.date, o.hours, o.reason,
                    CASE 
                        WHEN o.overtime_pay IS NULL THEN 'Pending'
                        WHEN o.overtime_pay = -1 THEN 'Declined'
                        ELSE 'Approved' 
                    END as status
                FROM overtime o
                JOIN employee e ON o.employee_id = e.employee_id
                ORDER BY o.overtime_id DESC
            """)
            overtimes = cursor.fetchall()
            return overtimes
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

    def add_overtime_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Add Overtime")
        popup.geometry("400x350")
        employees = self.fetch_employees()
        emp_names = [f"{e[1]}, {e[2]}" for e in employees]
        emp_map = {f"{e[1]}, {e[2]}": e[0] for e in employees}
        tk.Label(popup, text="Employee", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        emp_var = tk.StringVar()
        emp_combo = ttk.Combobox(popup, textvariable=emp_var, values=emp_names, font=("Helvetica", 12), state="readonly")
        emp_combo.pack(fill="x", padx=20)
        tk.Label(popup, text="Date (YYYY-MM-DD)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        date_entry = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        date_entry.pack(fill="x", padx=20)
        fields = ["Hours", "Reason"]
        entries = {}
        for i, label in enumerate(fields):
            tk.Label(popup, text=label, font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10 if i==0 else 5, 0))
            ent = tk.Entry(popup, font=("Helvetica", 12))
            ent.pack(fill="x", padx=20)
            entries[label] = ent
        def submit():
            emp_name = emp_var.get()
            date_val = date_entry.get()
            vals = [entries[f].get() for f in fields]
            if not emp_name or not date_val or not all(vals):
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return
            employee_id = emp_map.get(emp_name)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                # Duplicate validation
                cursor.execute("SELECT COUNT(*) FROM overtime WHERE employee_id=%s AND date=%s", (employee_id, date_val))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Duplicate Entry", "Overtime for this employee and date already exists.", parent=popup)
                    return
                cursor.execute(
                    "INSERT INTO overtime (employee_id, date, hours, reason) VALUES (%s, %s, %s, %s)",
                    (employee_id, date_val, vals[0], vals[1])
                )
                conn.commit()
                messagebox.showinfo("Success", "Overtime added successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Add", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=submit).pack(pady=20)

    def edit_overtime_popup(self, ot):
        popup = tk.Toplevel(self.root)
        popup.title("Edit Overtime")
        popup.geometry("400x350")
        employees = self.fetch_employees()
        emp_names = [f"{e[1]}, {e[2]}" for e in employees]
        emp_map = {f"{e[1]}, {e[2]}": e[0] for e in employees}
        # Prefill employee
        tk.Label(popup, text="Employee", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        emp_var = tk.StringVar(value=ot[1])
        emp_combo = ttk.Combobox(popup, textvariable=emp_var, values=emp_names, font=("Helvetica", 12), state="readonly")
        emp_combo.pack(fill="x", padx=20)
        # Prefill date
        tk.Label(popup, text="Date (YYYY-MM-DD)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        date_entry = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        date_entry.set_date(ot[2])
        date_entry.pack(fill="x", padx=20)
        # Prefill hours and reason
        fields = ["Hours", "Reason"]
        entries = {}
        values = [ot[3], ot[4]]
        for i, label in enumerate(fields):
            tk.Label(popup, text=label, font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10 if i==0 else 5, 0))
            ent = tk.Entry(popup, font=("Helvetica", 12))
            ent.insert(0, values[i])
            ent.pack(fill="x", padx=20)
            entries[label] = ent
        def submit():
            emp_name = emp_var.get()
            date_val = date_entry.get()
            vals = [entries[f].get() for f in fields]
            if not emp_name or not date_val or not all(vals):
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return
            employee_id = emp_map.get(emp_name)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE overtime SET employee_id=%s, date=%s, hours=%s, reason=%s WHERE overtime_id=%s",
                    (employee_id, date_val, vals[0], vals[1], ot[0])
                )
                conn.commit()
                messagebox.showinfo("Success", "Overtime updated successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Save", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=submit).pack(pady=20)

    def delete_overtime(self, overtime_id):
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this overtime record?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM overtime WHERE overtime_id=%s", (overtime_id,))
            conn.commit()
            messagebox.showinfo("Success", "Overtime record deleted successfully!")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def approve_overtime(self, overtime_id):
        if not messagebox.askyesno("Approve Overtime", "Are you sure you want to approve this overtime request?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Get overtime details to calculate pay
            cursor.execute("""
                SELECT o.hours, e.employee_id, jp.base_salary 
                FROM overtime o
                JOIN employee e ON o.employee_id = e.employee_id
                JOIN job_position jp ON e.position_id = jp.position_id
                WHERE o.overtime_id = %s
            """, (overtime_id,))
            result = cursor.fetchone()
            
            if result:
                hours, employee_id, base_salary = result
                # Calculate overtime pay (1.5x hourly rate for overtime)
                hourly_rate = float(base_salary) / 8 / 22  # Assuming 8 hours/day, 22 working days/month
                overtime_pay = float(hours) * hourly_rate * 1.5  # 1.5x rate for overtime
                
                cursor.execute("UPDATE overtime SET overtime_pay = %s WHERE overtime_id = %s", (overtime_pay, overtime_id))
                conn.commit()
                messagebox.showinfo("Success", f"Overtime request approved! Overtime pay: ₱{overtime_pay:.2f}")
            else:
                messagebox.showerror("Error", "Could not find overtime record or employee details.")
            
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def decline_overtime(self, overtime_id):
        # For demo, set overtime_pay to -1 to indicate declined (or you can add a new column for status if needed)
        if not messagebox.askyesno("Decline Overtime", "Are you sure you want to decline this overtime request?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("UPDATE overtime SET overtime_pay = -1 WHERE overtime_id = %s", (overtime_id,))
            conn.commit()
            messagebox.showinfo("Success", "Overtime request declined!")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root) 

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