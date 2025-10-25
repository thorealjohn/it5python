import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from position_page import PositionPage
from overtime_page import OvertimePage
from tkcalendar import DateEntry
from sidebar import Sidebar

class EmployeePage:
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
        sidebar = Sidebar(self.root, self.username, role=self.role, active_page="Employees", on_logout=self.logout)
        
        # Main content
        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        
        # Header
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Employees", font=("Helvetica", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Helvetica", 13), bg="#fff").pack(side="right", padx=30)
        
        # Controls
        controls = tk.Frame(main_frame, bg="#fff")
        controls.pack(fill="x", padx=30, pady=(20, 0))
        new_btn = tk.Button(controls, text="+ New", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=self.add_employee_popup)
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
        records = self._get_filtered_employees()
        max_page = max(1, (len(records) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_employees(self):
        records = self.fetch_employees()
        query = self.search_var.get().lower()
        if query:
            records = [r for r in records if query in str(r[1]).lower() or query in str(r[3])]
        return records

    def refresh_table(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        columns = ["ID", "Name", "Position", "Member Since", "Tools"]
        for i, col in enumerate(columns):
            tk.Label(self.table_frame, text=col, font=("Helvetica", 13, "bold"), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=0, column=i, sticky="nsew")
        records = self._get_filtered_employees()
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_records = records[start:end]
        for r, emp in enumerate(page_records, 1):
            for c, val in enumerate(emp):
                tk.Label(self.table_frame, text=val, font=("Helvetica", 12), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=r, column=c, sticky="nsew")
            # Create a frame to hold both buttons side by side
            btn_frame = tk.Frame(self.table_frame, bg="#fff")
            btn_frame.grid(row=r, column=len(columns)-1, sticky="nsew", padx=(0, 5), pady=2)
            edit_btn = tk.Button(btn_frame, text="\U0001F589", font=("Helvetica", 12), bg="#036407", fg="#fff", relief="flat", width=2, command=lambda e=emp: self.edit_employee_popup(e))
            edit_btn.pack(side="left", padx=(0, 5))
            self._add_tooltip(edit_btn, "Edit")
            del_btn = tk.Button(btn_frame, text="\u2716", font=("Helvetica", 12), bg="#f44336", fg="#fff", relief="flat", width=2, command=lambda e=emp: self.delete_employee(e[0]))
            del_btn.pack(side="left")
            self._add_tooltip(del_btn, "Delete")
        # Update pagination label and button states
        total_records = len(records)
        max_page = max(1, (total_records - 1) // self.rows_per_page + 1)
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def fetch_employees(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT e.employee_id, CONCAT(e.last_name, ', ', e.first_name) AS name, jp.title AS position, e.hire_date
                FROM employee e
                LEFT JOIN job_position jp ON e.position_id = jp.position_id
                WHERE e.is_active = 1
                ORDER BY e.employee_id DESC
            """)
            employees = cursor.fetchall()
            # Format hire_date as string (Member Since)
            formatted = []
            for emp in employees:
                emp = list(emp)
                emp[3] = emp[3].strftime('%Y-%m-%d') if emp[3] else ''
                formatted.append(emp)
            return formatted
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def fetch_positions(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT position_id, title FROM job_position")
            positions = cursor.fetchall()
            return positions
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def add_employee_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Add Employee")
        popup.geometry("400x450")
        fields = ["First Name", "Last Name", "Email", "Phone", "Hire Date (YYYY-MM-DD)"]
        entries = {}
        for i, label in enumerate(fields):
            tk.Label(popup, text=label, font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10 if i==0 else 5, 0))
            if label == "Hire Date (YYYY-MM-DD)":
                ent = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
            else:
                ent = tk.Entry(popup, font=("Helvetica", 12))
            ent.pack(fill="x", padx=20)
            entries[label] = ent
        # Position dropdown
        tk.Label(popup, text="Position", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        positions = self.fetch_positions()
        pos_titles = [p[1] for p in positions]
        pos_map = {p[1]: p[0] for p in positions}
        pos_var = tk.StringVar()
        pos_combo = ttk.Combobox(popup, textvariable=pos_var, values=pos_titles, font=("Helvetica", 12), state="readonly")
        pos_combo.pack(fill="x", padx=20)
        def refresh_positions():
            new_positions = self.fetch_positions()
            new_titles = [p[1] for p in new_positions]
            pos_map.clear()
            pos_map.update({p[1]: p[0] for p in new_positions})
            pos_combo['values'] = new_titles
        def open_position_page():
            pos_page = PositionPage(self.root, username=self.username, on_position_added=refresh_positions)
            pos_page.show()
        tk.Button(popup, text="Add New Position", font=("Helvetica", 11), bg="#ededed", fg="#0b4d2b", command=open_position_page).pack(pady=(5, 0), padx=20, anchor="e")
        def submit():
            vals = [entries[f].get() for f in fields]
            pos_title = pos_var.get()
            if not all(vals) or not pos_title:
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return
            position_id = pos_map.get(pos_title)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("INSERT INTO employee (first_name, last_name, email, phone, hire_date, position_id) VALUES (%s, %s, %s, %s, %s, %s)", (*vals, position_id))
                conn.commit()
                messagebox.showinfo("Success", "Employee added successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Add", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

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

    def edit_employee_popup(self, emp):
        popup = tk.Toplevel(self.root)
        popup.title("Edit Employee")
        popup.geometry("400x450")
        fields = ["First Name", "Last Name", "Email", "Phone", "Hire Date (YYYY-MM-DD)"]
        entries = {}
        # Split name into last, first
        last_name, first_name = emp[1].split(", ") if ", " in emp[1] else (emp[1], "")
        values = [first_name, last_name, "", "", emp[3]]
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT email, phone FROM employee WHERE employee_id=%s", (emp[0],))
            row = cursor.fetchone()
            if row:
                values[2], values[3] = row
        except Exception as e:
            messagebox.showerror("Database Error", str(e), parent=popup)
        finally:
            if 'conn' in locals():
                conn.close()
        for i, label in enumerate(fields):
            tk.Label(popup, text=label, font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10 if i==0 else 5, 0))
            if label == "Hire Date (YYYY-MM-DD)":
                ent = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
                ent.set_date(values[i])
            else:
                ent = tk.Entry(popup, font=("Helvetica", 12))
                ent.insert(0, values[i])
            ent.pack(fill="x", padx=20)
            entries[label] = ent
        # Position dropdown
        tk.Label(popup, text="Position", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        positions = self.fetch_positions()
        pos_titles = [p[1] for p in positions]
        pos_map = {p[1]: p[0] for p in positions}
        pos_var = tk.StringVar(value=emp[2])
        pos_combo = ttk.Combobox(popup, textvariable=pos_var, values=pos_titles, font=("Helvetica", 12), state="readonly")
        pos_combo.pack(fill="x", padx=20)
        def submit():
            vals = [entries[f].get() for f in fields]
            pos_title = pos_var.get()
            if not all(vals) or not pos_title:
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return
            position_id = pos_map.get(pos_title)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE employee SET first_name=%s, last_name=%s, email=%s, phone=%s, hire_date=%s, position_id=%s
                    WHERE employee_id=%s
                """, (vals[0], vals[1], vals[2], vals[3], vals[4], position_id, emp[0]))
                conn.commit()
                messagebox.showinfo("Success", "Employee updated successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Save", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def delete_employee(self, employee_id):
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this employee?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("UPDATE employee SET is_active=0 WHERE employee_id=%s", (employee_id,))
            conn.commit()
            messagebox.showinfo("Success", "Employee deleted (soft delete) successfully!")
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