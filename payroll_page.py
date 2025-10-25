import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from tkcalendar import DateEntry
from sidebar import Sidebar
from datetime import datetime, timedelta

class PayrollPage:
    def __init__(self, root, username="Admin User", role="user"):
        self.root = root
        self.username = username
        self.role = role
        self.current_page = 1
        self.rows_per_page = 10
        self.search_var = tk.StringVar()
        self.selected_payrolls = set()

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )

    def calculate_payroll(self, employee_id, pay_period_start, pay_period_end):
        import calendar
        from datetime import datetime

        try:
            conn = self.connect_db()
            cursor = conn.cursor(dictionary=True)

            # 1. Get latest salary for the period from employee_salary_history, else from job_position
            cursor.execute("""
                SELECT base_salary FROM employee_salary_history
                WHERE employee_id=%s AND effective_from <= %s
                ORDER BY effective_from DESC LIMIT 1
            """, (employee_id, pay_period_end))
            row = cursor.fetchone()
            if row:
                base_salary = float(row['base_salary'])
            else:
                cursor.execute("""
                    SELECT jp.base_salary FROM employee e
                    JOIN job_position jp ON e.position_id = jp.position_id
                    WHERE e.employee_id=%s
                """, (employee_id,))
                row = cursor.fetchone()
                base_salary = float(row['base_salary']) if row else 0

            # 2. Attendance
            attendance_table = 'attendance'
            cursor.execute(f"""
                SELECT date, status FROM {attendance_table}
                WHERE employee_id=%s AND date BETWEEN %s AND %s
            """, (employee_id, pay_period_start, pay_period_end))
            attendance = cursor.fetchall()

            # 3. Overtime (approved only - overtime_pay > 0 means approved)
            cursor.execute("""
                SELECT SUM(hours) as total_ot, SUM(overtime_pay) as total_ot_pay
                FROM overtime
                WHERE employee_id=%s AND date BETWEEN %s AND %s AND overtime_pay > 0
            """, (employee_id, pay_period_start, pay_period_end))
            ot = cursor.fetchone()
            overtime_hours = float(ot['total_ot']) if ot['total_ot'] is not None else 0.0
            overtime_pay = float(ot['total_ot_pay']) if ot['total_ot_pay'] is not None else 0.0

            # 4. Holidays
            cursor.execute("""
                SELECT date FROM holiday WHERE date BETWEEN %s AND %s
            """, (pay_period_start, pay_period_end))
            holidays = set(row['date'] for row in cursor.fetchall())

            # 5. Deductions (statutory and others)
            cursor.execute("""
                SELECT SUM(amount) as total_deduction
                FROM payroll_deduction pd
                JOIN payroll p ON pd.payroll_id = p.payroll_id
                WHERE p.employee_id=%s AND p.pay_period_start=%s AND p.pay_period_end=%s
            """, (employee_id, pay_period_start, pay_period_end))
            ded = cursor.fetchone()
            total_deductions = float(ded['total_deduction']) if ded['total_deduction'] is not None else 0.0

            # 5b. Deduction breakdown
            cursor.execute("""
                SELECT d.name, pd.amount
                FROM payroll_deduction pd
                JOIN payroll p ON pd.payroll_id = p.payroll_id
                JOIN deduction d ON pd.deduction_id = d.deduction_id
                WHERE p.employee_id=%s AND p.pay_period_start=%s AND p.pay_period_end=%s
            """, (employee_id, pay_period_start, pay_period_end))
            deduction_breakdown = [(row['name'], float(row['amount'])) for row in cursor.fetchall()]

            # 6. Attendance calculations
            working_days = sum(1 for a in attendance if a['status'].lower() == 'present')
            absences = sum(1 for a in attendance if a['status'].lower() == 'absent')
            holiday_worked = sum(1 for a in attendance if a['date'] in holidays) # Corrected to check if date is in holidays
            # Pro-rate base salary
            start = datetime.strptime(pay_period_start, "%Y-%m-%d")
            month_days = calendar.monthrange(start.year, start.month)[1]
            prorated_salary = (base_salary / month_days) * (working_days + holiday_worked)
            holiday_pay = (base_salary / month_days) * holiday_worked  # already included in prorated_salary, but shown for breakdown
            gross_pay = prorated_salary + overtime_pay
            net_pay = gross_pay - total_deductions

            return {
                'base_salary': base_salary,
                'prorated_salary': round(prorated_salary, 2),
                'overtime_hours': overtime_hours,
                'overtime_pay': round(overtime_pay, 2),
                'holiday_pay': round(holiday_pay, 2),
                'gross_pay': round(gross_pay, 2),
                'total_deduction': round(total_deductions, 2),
                'deduction_breakdown': deduction_breakdown,
                'net_pay': round(net_pay, 2),
                'working_days': working_days,
                'absences': absences,
                'holiday_worked': holiday_worked
            }

        except Exception as e:
            messagebox.showerror("Calculation Error", str(e))
            return None

        finally:
            if 'conn' in locals():
                conn.close()

    def show(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        sidebar = Sidebar(self.root, self.username, role=self.role, active_page="Payroll", on_logout=self.logout)
        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Payroll", font=("Segoe UI", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Segoe UI", 13), bg="#fff").pack(side="right", padx=30)
        controls = tk.Frame(main_frame, bg="#fff")
        controls.pack(fill="x", padx=30, pady=(20, 0))
        new_btn = tk.Button(controls, text="+ New", font=("Segoe UI", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=self.add_payroll_popup)
        new_btn.pack(side="left", padx=(0, 10))
        # Search bar
        tk.Label(controls, text="Search:", font=("Segoe UI", 12), bg="#fff").pack(side="left", padx=(10, 2))
        search_entry = tk.Entry(controls, textvariable=self.search_var, font=("Segoe UI", 12), width=20)
        search_entry.pack(side="left", padx=(0, 10))
        self.search_var.trace_add('write', lambda *args: self._on_search())
        # Bulk actions
        bulk_frame = tk.Frame(controls, bg="#fff")
        bulk_frame.pack(side="right")
        tk.Button(bulk_frame, text="Delete Selected ✖", font=("Segoe UI", 11), bg="#f44336", fg="#fff", relief="flat", command=self.delete_selected_payrolls).pack(side="right", padx=2)
        tk.Button(bulk_frame, text="Mark Completed ✓", font=("Segoe UI", 11), bg="#036407", fg="#fff", relief="flat", command=self.mark_selected_completed).pack(side="right", padx=2)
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
        self.prev_btn = tk.Button(pag_frame, text="Previous", font=("Segoe UI", 11), command=self.prev_page)
        self.prev_btn.pack(side="left")
        self.page_label = tk.Label(pag_frame, text=f"Page {self.current_page}", font=("Segoe UI", 11), bg="#fff")
        self.page_label.pack(side="left", padx=10)
        self.next_btn = tk.Button(pag_frame, text="Next", font=("Segoe UI", 11), command=self.next_page)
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
        payrolls = self._get_filtered_payrolls()
        max_page = max(1, (len(payrolls) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_payrolls(self):
        payrolls = self.fetch_payrolls()
        query = self.search_var.get().lower()
        if query:
            payrolls = [p for p in payrolls if query in str(p[1]).lower() or query in str(p[2]).lower()]
        return payrolls

    def refresh_table(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        columns = ["", "Payroll ID", "Employee", "Pay Period", "Base Salary", "Overtime", "Gross Pay", "Deductions", "Net Pay", "Status", "Tools"]
        for i, col in enumerate(columns):
            tk.Label(self.table_frame, text=col, font=("Segoe UI", 13, "bold"), bg="#fff", borderwidth=1, relief="solid", width=10, padx=4, pady=4).grid(row=0, column=i, sticky="nsew")
        payrolls = self._get_filtered_payrolls()
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_payrolls = payrolls[start:end]
        for r, p in enumerate(page_payrolls, 1):
            # Checkbox
            var = tk.BooleanVar(value=p[0] in self.selected_payrolls)
            cb = tk.Checkbutton(self.table_frame, variable=var, command=lambda pid=p[0], v=var: self._toggle_select(pid, v))
            cb.grid(row=r, column=0, sticky="nsew", padx=2)
            for c, val in enumerate(p):
                # Status column (8th index)
                if c == 8:
                    if val == 'Pending':
                        def make_complete_handler(payroll_id):
                            return lambda: self.mark_completed(payroll_id)
                        complete_btn = tk.Button(self.table_frame, text="✓", font=("Segoe UI", 12, "bold"), bg="#036407", fg="#fff", relief="flat", width=3, command=make_complete_handler(p[0]))
                        complete_btn.grid(row=r, column=c+1, sticky="nsew", padx=2, pady=2)
                    else:
                        tk.Label(self.table_frame, text=val, font=("Segoe UI", 12), bg="#fff", borderwidth=1, relief="solid", width=10).grid(row=r, column=c+1, sticky="nsew")
                else:
                    tk.Label(self.table_frame, text=val, font=("Segoe UI", 12), bg="#fff", borderwidth=1, relief="solid", width=10).grid(row=r, column=c+1, sticky="nsew")
            # Action buttons (icon style)
            view_btn = tk.Button(self.table_frame, text="🖉", font=("Segoe UI", 12), bg="#036407", fg="#fff", relief="flat", width=3, command=lambda p=p: self.view_payroll_details(p))
            view_btn.grid(row=r, column=10, sticky="w", padx=(0, 2), pady=2)
            delete_btn = tk.Button(self.table_frame, text="✖", font=("Segoe UI", 12), bg="#f44336", fg="#fff", relief="flat", width=3, command=lambda p=p: self.delete_payroll(p[0]))
            delete_btn.grid(row=r, column=10, sticky="e", padx=(2, 0), pady=2)
        # Update pagination label
        payrolls = self._get_filtered_payrolls()
        max_page = max(1, (len(payrolls) - 1) // self.rows_per_page + 1)
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def _toggle_select(self, payroll_id, var):
        if var.get():
            self.selected_payrolls.add(payroll_id)
        else:
            self.selected_payrolls.discard(payroll_id)

    def delete_selected_payrolls(self):
        if not self.selected_payrolls:
            messagebox.showwarning("No Selection", "No payrolls selected.")
            return
        if not messagebox.askyesno("Confirm Delete", f"Delete {len(self.selected_payrolls)} selected payroll(s)?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            for pid in self.selected_payrolls:
                cursor.execute("DELETE FROM payroll WHERE payroll_id=%s", (pid,))
            conn.commit()
            self.selected_payrolls.clear()
            messagebox.showinfo("Success", "Selected payrolls deleted.")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def mark_selected_completed(self):
        if not self.selected_payrolls:
            messagebox.showwarning("No Selection", "No payrolls selected.")
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            for pid in self.selected_payrolls:
                cursor.execute("UPDATE payroll SET status='Completed' WHERE payroll_id=%s", (pid,))
            conn.commit()
            self.selected_payrolls.clear()
            messagebox.showinfo("Success", "Selected payrolls marked as completed.")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def fetch_payrolls(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    p.payroll_id,
                    CONCAT(e.last_name, ', ', e.first_name),
                    CONCAT(p.pay_period_start, ' to ', p.pay_period_end),
                    p.base_salary,
                    p.overtime_pay,
                    p.gross_pay,
                    p.deductions,
                    p.net_pay,
                    p.status
                FROM payroll p
                JOIN employee e ON p.employee_id = e.employee_id
                ORDER BY p.pay_period_start DESC
            """)
            payrolls = cursor.fetchall()
            return payrolls
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def add_payroll_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Add Payroll")
        popup.geometry("400x500")
        
        # Employee selection
        employees = self.fetch_employees()
        emp_names = [f"{e[1]}, {e[2]}" for e in employees]
        emp_map = {f"{e[1]}, {e[2]}": e[0] for e in employees}
        
        tk.Label(popup, text="Employee", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        emp_var = tk.StringVar()
        emp_combo = ttk.Combobox(popup, textvariable=emp_var, values=emp_names, font=("Helvetica", 12), state="readonly")
        emp_combo.pack(fill="x", padx=20)
        
        # Pay period selection
        tk.Label(popup, text="Pay Period Start", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        start_date = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        start_date.pack(fill="x", padx=20)
        
        tk.Label(popup, text="Pay Period End", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        end_date = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        end_date.pack(fill="x", padx=20)
        
        # Payment date
        tk.Label(popup, text="Payment Date", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        payment_date = DateEntry(popup, font=("Helvetica", 12), date_pattern='yyyy-mm-dd')
        payment_date.pack(fill="x", padx=20)
        
        # Preview frame
        preview_frame = tk.Frame(popup, bg="#f5f5f5", padx=20, pady=10)
        preview_frame.pack(fill="x", padx=20, pady=20)
        
        def calculate_preview():
            emp_name = emp_var.get()
            if not emp_name:
                messagebox.showerror("Error", "Please select an employee.", parent=popup)
                return
                
            employee_id = emp_map.get(emp_name)
            pay_period_start = start_date.get()
            pay_period_end = end_date.get()
            
            calculations = self.calculate_payroll(employee_id, pay_period_start, pay_period_end)
            if calculations:
                # Clear previous preview
                for widget in preview_frame.winfo_children():
                    widget.destroy()
                
                # Show calculations
                tk.Label(preview_frame, text="Payroll Preview", font=("Helvetica", 12, "bold"), bg="#f5f5f5").pack(anchor="w")
                tk.Label(preview_frame, text=f"Base Salary: ₱{calculations['base_salary']:.2f}", bg="#f5f5f5").pack(anchor="w")
                tk.Label(preview_frame, text=f"Overtime Hours: {calculations['overtime_hours']}", bg="#f5f5f5").pack(anchor="w")
                tk.Label(preview_frame, text=f"Overtime Pay: ₱{calculations['overtime_pay']:.2f}", bg="#f5f5f5").pack(anchor="w")
                tk.Label(preview_frame, text=f"Gross Pay: ₱{calculations['gross_pay']:.2f}", bg="#f5f5f5").pack(anchor="w")
                tk.Label(preview_frame, text=f"Deductions: ₱{calculations['total_deduction']:.2f}", bg="#f5f5f5").pack(anchor="w")
                for name, amount in calculations['deduction_breakdown']:
                    tk.Label(preview_frame, text=f"  {name}: ₱{amount:.2f}", bg="#f5f5f5").pack(anchor="w")
                tk.Label(preview_frame, text=f"Net Pay: ₱{calculations['net_pay']:.2f}", font=("Helvetica", 12, "bold"), bg="#f5f5f5").pack(anchor="w")
        
        # Calculate button
        calc_btn = tk.Button(popup, text="Calculate", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=calculate_preview)
        calc_btn.pack(pady=10)
        
        def submit():
            emp_name = emp_var.get()
            if not emp_name:
                messagebox.showerror("Error", "Please select an employee.", parent=popup)
                return
                
            employee_id = emp_map.get(emp_name)
            pay_period_start = start_date.get()
            pay_period_end = end_date.get()
            payment_date_val = payment_date.get()
            
            # Duplicate validation
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM payroll WHERE employee_id=%s AND pay_period_start=%s AND pay_period_end=%s", (employee_id, pay_period_start, pay_period_end))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Duplicate Entry", "A payroll entry for this employee and pay period already exists.", parent=popup)
                    return
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
                return
            finally:
                if 'conn' in locals():
                    conn.close()

            calculations = self.calculate_payroll(employee_id, pay_period_start, pay_period_end)
            if calculations:
                try:
                    conn = self.connect_db()
                    cursor = conn.cursor()
                    # 1. Insert payroll record
                    cursor.execute("""
                        INSERT INTO payroll (
                            employee_id, pay_period_start, pay_period_end, payment_date,
                            base_salary, overtime_pay, gross_pay, deductions, net_pay, status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        employee_id, pay_period_start, pay_period_end, payment_date_val,
                        calculations['base_salary'], calculations['overtime_pay'],
                        calculations['gross_pay'], calculations['total_deduction'],
                        calculations['net_pay'], 'Pending'
                    ))
                    payroll_id = cursor.lastrowid
                    # 2. Fetch all deduction types
                    cursor.execute("SELECT deduction_id, percentage FROM deduction")
                    deductions = cursor.fetchall()
                    # 3. Calculate and insert each deduction (split equally for semi-monthly)
                    for deduction_id, percentage in deductions:
                        # Split deduction: half per pay period
                        amount = ((calculations['base_salary'] * float(percentage)) / 100.0) / 2.0
                        cursor.execute(
                            "INSERT INTO payroll_deduction (payroll_id, deduction_id, amount) VALUES (%s, %s, %s)",
                            (payroll_id, deduction_id, amount)
                        )
                    conn.commit()
                    messagebox.showinfo("Success", "Payroll and deductions added successfully! (Deductions split for semi-monthly)", parent=popup)
                    popup.destroy()
                    self.refresh_table()
                except Exception as e:
                    messagebox.showerror("Database Error", str(e), parent=popup)
                finally:
                    if 'conn' in locals():
                        conn.close()
        
        # Submit button
        submit_btn = tk.Button(popup, text="Submit", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit)
        submit_btn.pack(pady=10)

    def view_payroll_details(self, payroll):
        popup = tk.Toplevel(self.root)
        popup.title("Payroll Details")
        popup.geometry("400x500")
        
        # Display payroll details
        details = [
            ("Employee:", payroll[1]),
            ("Pay Period:", payroll[2]),
            ("Base Salary:", f"${payroll[3]:.2f}"),
            ("Overtime Pay:", f"${payroll[4]:.2f}"),
            ("Gross Pay:", f"${payroll[5]:.2f}"),
            ("Deductions:", f"${payroll[6]:.2f}"),
            ("Net Pay:", f"${payroll[7]:.2f}"),
            ("Status:", payroll[8])
        ]
        
        for label, value in details:
            frame = tk.Frame(popup, bg="#fff")
            frame.pack(fill="x", padx=20, pady=5)
            tk.Label(frame, text=label, font=("Helvetica", 12, "bold"), bg="#fff", width=15, anchor="w").pack(side="left")
            tk.Label(frame, text=value, font=("Helvetica", 12), bg="#fff").pack(side="left")

    def delete_payroll(self, payroll_id):
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this payroll record?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM payroll WHERE payroll_id=%s", (payroll_id,))
            conn.commit()
            messagebox.showinfo("Success", "Payroll record deleted successfully!")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def mark_completed(self, payroll_id):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("UPDATE payroll SET status='Completed' WHERE payroll_id=%s", (payroll_id,))
            conn.commit()
            messagebox.showinfo("Success", "Payroll marked as completed!")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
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

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root) 