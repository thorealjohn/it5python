import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import datetime
import matplotlib.ticker as mticker
import fpdf
from sidebar import Sidebar  # Import Sidebar


class ReportsPage:
    def __init__(self, root, username="Admin User", role="user"):
        self.root = root
        self.username = username
        self.role = role
        self.db_config = dict(host="localhost", user="root", password="", database="payroll")

    def show(self):
        for widget in self.root.winfo_children():
            widget.destroy()

        # Create sidebar with role
        sidebar = Sidebar(self.root, self.username, role=self.role, active_page="Reports", on_logout=self.logout)

        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Reports", font=("Helvetica", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Helvetica", 13), bg="#fff").pack(side="right", padx=30)

        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill="both", expand=True, padx=30, pady=20)

        attendance_summary_tab = tk.Frame(notebook, bg="#fff")
        notebook.add(attendance_summary_tab, text="Attendance Summary")
        self._attendance_summary_tab(attendance_summary_tab)

        daily_attendance_tab = tk.Frame(notebook, bg="#fff")
        notebook.add(daily_attendance_tab, text="Daily Attendance Log")
        self._daily_attendance_tab(daily_attendance_tab)

        overtime_tab = tk.Frame(notebook, bg="#fff")
        notebook.add(overtime_tab, text="Overtime Report")
        self._overtime_tab(overtime_tab)

        payroll_tab = tk.Frame(notebook, bg="#fff")
        notebook.add(payroll_tab, text="Payroll Summary")
        self._payroll_tab(payroll_tab)

        deductions_tab = tk.Frame(notebook, bg="#fff")
        notebook.add(deductions_tab, text="Deductions Report")
        self._deductions_tab(deductions_tab)

        monthly_attendance_tab = tk.Frame(notebook, bg="#fff")
        notebook.add(monthly_attendance_tab, text="Monthly Overview (Graph)")
        self._monthly_attendance_tab(monthly_attendance_tab)

    def _attendance_summary_tab(self, tab):
        # --- Filters ---
        filter_frame = tk.Frame(tab, bg="#fff")
        filter_frame.pack(fill="x", pady=10)
        tk.Label(filter_frame, text="Date Range:", bg="#fff").pack(side="left")
        self.as_start = tk.Entry(filter_frame, width=12)
        self.as_start.pack(side="left", padx=2)
        tk.Label(filter_frame, text="to", bg="#fff").pack(side="left")
        self.as_end = tk.Entry(filter_frame, width=12)
        self.as_end.pack(side="left", padx=2)
        tk.Label(filter_frame, text="Department/Position:", bg="#fff").pack(side="left", padx=10)
        self.as_dept = ttk.Combobox(filter_frame, values=self._get_departments(), width=12)
        self.as_dept.set("All")
        self.as_dept.pack(side="left")
        tk.Label(filter_frame, text="Employee:", bg="#fff").pack(side="left", padx=10)
        self.as_emp = ttk.Combobox(filter_frame, values=self._get_employees(), width=15)
        self.as_emp.set("All")
        self.as_emp.pack(side="left")
        tk.Button(filter_frame, text="Search", command=self._load_attendance_summary).pack(side="left", padx=10)
        # --- Table ---
        columns = ("Employee Name", "Total Days Present", "Total Late", "Total Absent", "Total Leave", "Attendance %")
        self.as_tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            self.as_tree.heading(col, text=col)
            self.as_tree.column(col, width=120)
        self.as_tree.pack(fill="both", expand=True, pady=10)
        # --- Export/Print ---
        btn_frame = tk.Frame(tab, bg="#fff")
        btn_frame.pack(fill="x", pady=5)
        tk.Button(btn_frame, text="Export to Excel", command=self._export_attendance_excel).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Export to PDF", command=self._export_attendance_pdf).pack(side="left", padx=5)
        # Initial load
        self._load_attendance_summary()

    def _get_departments(self):
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM department")
            depts = [row[0] for row in cursor.fetchall()]
            return ["All"] + depts
        except Exception:
            return ["All"]
        finally:
            if 'conn' in locals(): conn.close()

    def _get_employees(self):
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT CONCAT(first_name, ' ', last_name) FROM employee")
            emps = [row[0] for row in cursor.fetchall()]
            return ["All"] + emps
        except Exception:
            return ["All"]
        finally:
            if 'conn' in locals(): conn.close()

    def _load_attendance_summary(self):
        for row in self.as_tree.get_children():
            self.as_tree.delete(row)
        # Build query
        start = self.as_start.get() or "1970-01-01"
        end = self.as_end.get() or "2100-12-31"
        dept = self.as_dept.get()
        emp = self.as_emp.get()
        query = '''
            SELECT e.employee_id, CONCAT(e.first_name, ' ', e.last_name) as name,
                SUM(a.status='Present') as present,
                SUM(a.status='Late') as late,
                SUM(a.status='Absent') as absent,
                SUM(a.status='Leave') as leave_days,
                COUNT(a.date) as total_days
            FROM employee e
            LEFT JOIN attendance a ON e.employee_id = a.employee_id
            LEFT JOIN department d ON e.dept_id = d.dept_id
            WHERE a.date BETWEEN %s AND %s
        '''
        params = [start, end]
        if dept and dept != "All":
            query += " AND d.name = %s"
            params.append(dept)
        if emp and emp != "All":
            query += " AND CONCAT(e.first_name, ' ', e.last_name) = %s"
            params.append(emp)
        query += " GROUP BY e.employee_id"
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            self._attendance_summary_data = []
            for row in rows:
                name = row[1]
                present = row[2] or 0
                late = row[3] or 0
                absent = row[4] or 0
                leave_days = row[5] or 0
                total = row[6] or 1
                att_pct = round(100 * present / total, 2) if total else 0
                self.as_tree.insert('', 'end', values=(name, present, late, absent, leave_days, att_pct))
                self._attendance_summary_data.append({
                    "Employee Name": name,
                    "Total Days Present": present,
                    "Total Late": late,
                    "Total Absent": absent,
                    "Total Leave": leave_days,
                    "Attendance %": att_pct
                })
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals(): conn.close()

    def _export_attendance_excel(self):
        if not hasattr(self, '_attendance_summary_data') or not self._attendance_summary_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        df = pd.DataFrame(self._attendance_summary_data)
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file:
            df.to_excel(file, index=False)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _export_attendance_pdf(self):
        if not hasattr(self, '_attendance_summary_data') or not self._attendance_summary_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        pdf = fpdf.FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        col_names = list(self._attendance_summary_data[0].keys())
        col_width = pdf.w / len(col_names) - 2
        for col in col_names:
            pdf.cell(col_width, 10, col, border=1)
        pdf.ln()
        for row in self._attendance_summary_data:
            for col in col_names:
                pdf.cell(col_width, 10, str(row[col]), border=1)
            pdf.ln()
        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if file:
            pdf.output(file)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _daily_attendance_tab(self, tab):
        filter_frame = tk.Frame(tab, bg="#fff")
        filter_frame.pack(fill="x", pady=10)
        tk.Label(filter_frame, text="Date:", bg="#fff").pack(side="left")
        self.dal_date = tk.Entry(filter_frame, width=12)
        self.dal_date.pack(side="left", padx=2)
        tk.Label(filter_frame, text="Department:", bg="#fff").pack(side="left", padx=10)
        self.dal_dept = ttk.Combobox(filter_frame, values=self._get_departments(), width=12)
        self.dal_dept.set("All")
        self.dal_dept.pack(side="left")
        tk.Label(filter_frame, text="Employee:", bg="#fff").pack(side="left", padx=10)
        self.dal_emp = ttk.Combobox(filter_frame, values=self._get_employees(), width=15)
        self.dal_emp.set("All")
        self.dal_emp.pack(side="left")
        tk.Button(filter_frame, text="Search", command=self._load_daily_attendance_log).pack(side="left", padx=10)
        columns = ("Date", "Employee Name", "Check-in Time", "Check-out Time", "Status", "Remarks")
        self.dal_tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            self.dal_tree.heading(col, text=col)
            self.dal_tree.column(col, width=110)
        self.dal_tree.pack(fill="both", expand=True, pady=10)
        btn_frame = tk.Frame(tab, bg="#fff")
        btn_frame.pack(fill="x", pady=5)
        tk.Button(btn_frame, text="Export to Excel", command=self._export_dal_excel).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Export to PDF", command=self._export_dal_pdf).pack(side="left", padx=5)
        self._load_daily_attendance_log()

    def _load_daily_attendance_log(self):
        for row in self.dal_tree.get_children():
            self.dal_tree.delete(row)
        date = self.dal_date.get()
        dept = self.dal_dept.get()
        emp = self.dal_emp.get()
        query = '''
            SELECT a.date, CONCAT(e.first_name, ' ', e.last_name) as name, a.check_in_time, a.check_out_time, a.status, a.notes
            FROM attendance a
            LEFT JOIN employee e ON a.employee_id = e.employee_id
            LEFT JOIN department d ON e.dept_id = d.dept_id
            WHERE 1=1
        '''
        params = []
        if date:
            query += " AND a.date = %s"
            params.append(date)
        if dept and dept != "All":
            query += " AND d.name = %s"
            params.append(dept)
        if emp and emp != "All":
            query += " AND CONCAT(e.first_name, ' ', e.last_name) = %s"
            params.append(emp)
        query += " ORDER BY a.date DESC, name"
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            self._dal_data = []
            for row in rows:
                self.dal_tree.insert('', 'end', values=row)
                self._dal_data.append({
                    "Date": row[0],
                    "Employee Name": row[1],
                    "Check-in Time": row[2],
                    "Check-out Time": row[3],
                    "Status": row[4],
                    "Remarks": row[5]
                })
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals(): conn.close()

    def _export_dal_excel(self):
        if not hasattr(self, '_dal_data') or not self._dal_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        df = pd.DataFrame(self._dal_data)
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file:
            df.to_excel(file, index=False)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _export_dal_pdf(self):
        if not hasattr(self, '_dal_data') or not self._dal_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        pdf = fpdf.FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        col_names = list(self._dal_data[0].keys())
        col_width = pdf.w / len(col_names) - 2
        for col in col_names:
            pdf.cell(col_width, 10, col, border=1)
        pdf.ln()
        for row in self._dal_data:
            for col in col_names:
                pdf.cell(col_width, 10, str(row[col]), border=1)
            pdf.ln()
        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if file:
            pdf.output(file)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _overtime_tab(self, tab):
        filter_frame = tk.Frame(tab, bg="#fff")
        filter_frame.pack(fill="x", pady=10)
        tk.Label(filter_frame, text="Date Range:", bg="#fff").pack(side="left")
        self.ot_start = tk.Entry(filter_frame, width=12)
        self.ot_start.pack(side="left", padx=2)
        tk.Label(filter_frame, text="to", bg="#fff").pack(side="left")
        self.ot_end = tk.Entry(filter_frame, width=12)
        self.ot_end.pack(side="left", padx=2)
        tk.Label(filter_frame, text="Employee:", bg="#fff").pack(side="left", padx=10)
        self.ot_emp = ttk.Combobox(filter_frame, values=self._get_employees(), width=15)
        self.ot_emp.set("All")
        self.ot_emp.pack(side="left")
        tk.Button(filter_frame, text="Search", command=self._load_overtime_report).pack(side="left", padx=10)
        columns = ("Employee Name", "OT Date", "OT Hours", "OT Rate", "OT Pay")
        self.ot_tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            self.ot_tree.heading(col, text=col)
            self.ot_tree.column(col, width=110)
        self.ot_tree.pack(fill="both", expand=True, pady=10)
        btn_frame = tk.Frame(tab, bg="#fff")
        btn_frame.pack(fill="x", pady=5)
        tk.Button(btn_frame, text="Export to Excel", command=self._export_ot_excel).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Export to PDF", command=self._export_ot_pdf).pack(side="left", padx=5)
        self._load_overtime_report()

    def _load_overtime_report(self):
        for row in self.ot_tree.get_children():
            self.ot_tree.delete(row)
        start = self.ot_start.get() or "1970-01-01"
        end = self.ot_end.get() or "2100-12-31"
        emp = self.ot_emp.get()
        query = '''
            SELECT CONCAT(e.first_name, ' ', e.last_name) as name, o.date, o.hours, o.overtime_pay
            FROM overtime o
            LEFT JOIN employee e ON o.employee_id = e.employee_id
            WHERE o.date BETWEEN %s AND %s
        '''
        params = [start, end]
        if emp and emp != "All":
            query += " AND CONCAT(e.first_name, ' ', e.last_name) = %s"
            params.append(emp)
        query += " ORDER BY o.date DESC, name"
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            self._ot_data = []
            for row in rows:
                name, ot_date, hours, ot_pay = row
                ot_rate = round(ot_pay / hours, 2) if ot_pay and hours else ''
                self.ot_tree.insert('', 'end', values=(name, ot_date, hours, ot_rate, ot_pay))
                self._ot_data.append({
                    "Employee Name": name,
                    "OT Date": ot_date,
                    "OT Hours": hours,
                    "OT Rate": ot_rate,
                    "OT Pay": ot_pay
                })
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals(): conn.close()

    def _export_ot_excel(self):
        if not hasattr(self, '_ot_data') or not self._ot_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        df = pd.DataFrame(self._ot_data)
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file:
            df.to_excel(file, index=False)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _export_ot_pdf(self):
        if not hasattr(self, '_ot_data') or not self._ot_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        pdf = fpdf.FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        col_names = list(self._ot_data[0].keys())
        col_width = pdf.w / len(col_names) - 2
        for col in col_names:
            pdf.cell(col_width, 10, col, border=1)
        pdf.ln()
        for row in self._ot_data:
            for col in col_names:
                pdf.cell(col_width, 10, str(row[col]), border=1)
            pdf.ln()
        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if file:
            pdf.output(file)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _payroll_tab(self, tab):
        filter_frame = tk.Frame(tab, bg="#fff")
        filter_frame.pack(fill="x", pady=10)
        tk.Label(filter_frame, text="Payroll Period:", bg="#fff").pack(side="left")
        self.ps_period = ttk.Combobox(filter_frame, values=self._get_pay_periods(), width=20)
        self.ps_period.set("All")
        self.ps_period.pack(side="left")
        tk.Label(filter_frame, text="Department:", bg="#fff").pack(side="left", padx=10)
        self.ps_dept = ttk.Combobox(filter_frame, values=self._get_departments(), width=12)
        self.ps_dept.set("All")
        self.ps_dept.pack(side="left")
        tk.Label(filter_frame, text="Employee:", bg="#fff").pack(side="left", padx=10)
        self.ps_emp = ttk.Combobox(filter_frame, values=self._get_employees(), width=15)
        self.ps_emp.set("All")
        self.ps_emp.pack(side="left")
        tk.Button(filter_frame, text="Search", command=self._load_payroll_summary).pack(side="left", padx=10)
        columns = ("Employee Name", "Basic Pay", "Deductions", "Overtime Pay", "Net Pay")
        self.ps_tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            self.ps_tree.heading(col, text=col)
            self.ps_tree.column(col, width=120)
        self.ps_tree.pack(fill="both", expand=True, pady=10)
        btn_frame = tk.Frame(tab, bg="#fff")
        btn_frame.pack(fill="x", pady=5)
        tk.Button(btn_frame, text="Export to Excel", command=self._export_ps_excel).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Export to PDF", command=self._export_ps_pdf).pack(side="left", padx=5)
        self._load_payroll_summary()

    def _get_pay_periods(self):
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT CONCAT(pay_period_start, ' to ', pay_period_end) FROM payroll ORDER BY pay_period_start DESC")
            periods = [row[0] for row in cursor.fetchall()]
            return ["All"] + periods
        except Exception:
            return ["All"]
        finally:
            if 'conn' in locals(): conn.close()

    def _load_payroll_summary(self):
        for row in self.ps_tree.get_children():
            self.ps_tree.delete(row)
        period = self.ps_period.get()
        dept = self.ps_dept.get()
        emp = self.ps_emp.get()
        query = '''
            SELECT CONCAT(e.first_name, ' ', e.last_name) as name, p.basic_salary, p.deductions, p.overtime_pay, p.net_pay
            FROM payroll p
            LEFT JOIN employee e ON p.employee_id = e.employee_id
            LEFT JOIN department d ON e.dept_id = d.dept_id
            WHERE 1=1
        '''
        params = []
        if period and period != "All" and ' to ' in period:
            start, end = period.split(' to ')
            query += " AND p.pay_period_start = %s AND p.pay_period_end = %s"
            params.extend([start.strip(), end.strip()])
        if dept and dept != "All":
            query += " AND d.name = %s"
            params.append(dept)
        if emp and emp != "All":
            query += " AND CONCAT(e.first_name, ' ', e.last_name) = %s"
            params.append(emp)
        query += " ORDER BY p.pay_period_start DESC, name"
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            self._ps_data = []
            for row in rows:
                self.ps_tree.insert('', 'end', values=row)
                self._ps_data.append({
                    "Employee Name": row[0],
                    "Basic Pay": row[1],
                    "Deductions": row[2],
                    "Overtime Pay": row[3],
                    "Net Pay": row[4]
                })
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals(): conn.close()

    def _export_ps_excel(self):
        if not hasattr(self, '_ps_data') or not self._ps_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        df = pd.DataFrame(self._ps_data)
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file:
            df.to_excel(file, index=False)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _export_ps_pdf(self):
        if not hasattr(self, '_ps_data') or not self._ps_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        pdf = fpdf.FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        col_names = list(self._ps_data[0].keys())
        col_width = pdf.w / len(col_names) - 2
        for col in col_names:
            pdf.cell(col_width, 10, col, border=1)
        pdf.ln()
        for row in self._ps_data:
            for col in col_names:
                pdf.cell(col_width, 10, str(row[col]), border=1)
            pdf.ln()
        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if file:
            pdf.output(file)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _deductions_tab(self, tab):
        filter_frame = tk.Frame(tab, bg="#fff")
        filter_frame.pack(fill="x", pady=10)
        tk.Label(filter_frame, text="Deduction Type:", bg="#fff").pack(side="left")
        self.dr_type = ttk.Combobox(filter_frame, values=self._get_deduction_types(), width=15)
        self.dr_type.set("All")
        self.dr_type.pack(side="left")
        tk.Label(filter_frame, text="Date Range:", bg="#fff").pack(side="left", padx=10)
        self.dr_start = tk.Entry(filter_frame, width=12)
        self.dr_start.pack(side="left", padx=2)
        tk.Label(filter_frame, text="to", bg="#fff").pack(side="left")
        self.dr_end = tk.Entry(filter_frame, width=12)
        self.dr_end.pack(side="left", padx=2)
        tk.Label(filter_frame, text="Employee:", bg="#fff").pack(side="left", padx=10)
        self.dr_emp = ttk.Combobox(filter_frame, values=self._get_employees(), width=15)
        self.dr_emp.set("All")
        self.dr_emp.pack(side="left")
        tk.Button(filter_frame, text="Search", command=self._load_deductions_report).pack(side="left", padx=10)
        columns = ("Employee Name", "Deduction Type", "Amount")
        self.dr_tree = ttk.Treeview(tab, columns=columns, show="headings")
        for col in columns:
            self.dr_tree.heading(col, text=col)
            self.dr_tree.column(col, width=120)
        self.dr_tree.pack(fill="both", expand=True, pady=10)
        btn_frame = tk.Frame(tab, bg="#fff")
        btn_frame.pack(fill="x", pady=5)
        tk.Button(btn_frame, text="Export to Excel", command=self._export_dr_excel).pack(side="left", padx=5)
        tk.Button(btn_frame, text="Export to PDF", command=self._export_dr_pdf).pack(side="left", padx=5)
        self._load_deductions_report()

    def _get_deduction_types(self):
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute("SELECT DISTINCT name FROM deduction")
            types = [row[0] for row in cursor.fetchall()]
            return ["All"] + types
        except Exception:
            return ["All"]
        finally:
            if 'conn' in locals(): conn.close()

    def _load_deductions_report(self):
        for row in self.dr_tree.get_children():
            self.dr_tree.delete(row)
        dtype = self.dr_type.get()
        start = self.dr_start.get() or "1970-01-01"
        end = self.dr_end.get() or "2100-12-31"
        emp = self.dr_emp.get()
        query = '''
            SELECT CONCAT(e.first_name, ' ', e.last_name) as name, d.name, pd.amount
            FROM payroll_deduction pd
            LEFT JOIN payroll p ON pd.payroll_id = p.payroll_id
            LEFT JOIN employee e ON p.employee_id = e.employee_id
            LEFT JOIN deduction d ON pd.deduction_id = d.deduction_id
            WHERE p.pay_period_start BETWEEN %s AND %s
        '''
        params = [start, end]
        if dtype and dtype != "All":
            query += " AND d.name = %s"
            params.append(dtype)
        if emp and emp != "All":
            query += " AND CONCAT(e.first_name, ' ', e.last_name) = %s"
            params.append(emp)
        query += " ORDER BY p.pay_period_start DESC, name"
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            self._dr_data = []
            for row in rows:
                self.dr_tree.insert('', 'end', values=row)
                self._dr_data.append({
                    "Employee Name": row[0],
                    "Deduction Type": row[1],
                    "Amount": row[2]
                })
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals(): conn.close()

    def _export_dr_excel(self):
        if not hasattr(self, '_dr_data') or not self._dr_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        df = pd.DataFrame(self._dr_data)
        file = filedialog.asksaveasfilename(defaultextension=".xlsx", filetypes=[("Excel files", "*.xlsx")])
        if file:
            df.to_excel(file, index=False)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _export_dr_pdf(self):
        if not hasattr(self, '_dr_data') or not self._dr_data:
            messagebox.showinfo("No Data", "No data to export.")
            return
        pdf = fpdf.FPDF()
        pdf.add_page()
        pdf.set_font("Arial", size=10)
        col_names = list(self._dr_data[0].keys())
        col_width = pdf.w / len(col_names) - 2
        for col in col_names:
            pdf.cell(col_width, 10, col, border=1)
        pdf.ln()
        for row in self._dr_data:
            for col in col_names:
                pdf.cell(col_width, 10, str(row[col]), border=1)
            pdf.ln()
        file = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if file:
            pdf.output(file)
            messagebox.showinfo("Exported", f"Data exported to {file}")

    def _monthly_attendance_tab(self, tab):
        filter_frame = tk.Frame(tab, bg="#fff")
        filter_frame.pack(fill="x", pady=10)
        tk.Label(filter_frame, text="Month:", bg="#fff").pack(side="left")
        self.ma_month = ttk.Combobox(filter_frame, values=self._get_months(), width=15)
        self.ma_month.set(self._get_current_month())
        self.ma_month.pack(side="left")
        tk.Button(filter_frame, text="Show Graphs", command=self._load_monthly_attendance_charts).pack(side="left",
                                                                                                       padx=10)
        # Chart area
        self.chart_frame = tk.Frame(tab, bg="#fff", height=300)
        self.chart_frame.pack(fill="both", expand=True, pady=10)
        self._load_monthly_attendance_charts()

    def _get_months(self):
        import calendar
        return [calendar.month_name[i] for i in range(1, 13)]

    def _get_current_month(self):
        import datetime
        return datetime.date.today().strftime('%B')

    def _load_monthly_attendance_charts(self):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()
        month = self.ma_month.get()
        import calendar, datetime
        month_num = list(calendar.month_name).index(
            month) if month in calendar.month_name else datetime.date.today().month
        year = datetime.date.today().year
        # Query attendance for the selected month
        try:
            conn = mysql.connector.connect(**self.db_config)
            cursor = conn.cursor()
            # Bar chart: attendance per department
            cursor.execute('''
                SELECT d.name, SUM(a.status='Present') as present
                FROM attendance a
                LEFT JOIN employee e ON a.employee_id = e.employee_id
                LEFT JOIN department d ON e.dept_id = d.dept_id
                WHERE MONTH(a.date) = %s AND YEAR(a.date) = %s
                GROUP BY d.name
            ''', (month_num, year))
            dept_data = cursor.fetchall()
            depts = [row[0] or 'N/A' for row in dept_data]
            presents = [row[1] or 0 for row in dept_data]
            # Line graph: late arrivals over time
            cursor.execute('''
                SELECT a.date, SUM(a.status='Late') as late
                FROM attendance a
                WHERE MONTH(a.date) = %s AND YEAR(a.date) = %s
                GROUP BY a.date
                ORDER BY a.date
            ''', (month_num, year))
            late_data = cursor.fetchall()
            dates = [row[0] for row in late_data]
            lates = [row[1] or 0 for row in late_data]
            # Pie chart: present vs absent ratio
            cursor.execute('''
                SELECT SUM(a.status='Present'), SUM(a.status='Absent')
                FROM attendance a
                WHERE MONTH(a.date) = %s AND YEAR(a.date) = %s
            ''', (month_num, year))
            pie_row = cursor.fetchone()
            present_count = pie_row[0] or 0
            absent_count = pie_row[1] or 0
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return
        finally:
            if 'conn' in locals(): conn.close()
        # Plot charts
        import matplotlib.pyplot as plt
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        fig, axs = plt.subplots(1, 3, figsize=(12, 4))
        # Bar chart
        axs[0].bar(depts, presents, color='skyblue')
        axs[0].set_title('Attendance per Department')
        axs[0].set_ylabel('Days Present')
        axs[0].set_xticks(range(len(depts)))
        axs[0].xaxis.set_major_locator(mticker.FixedLocator(range(len(depts))))
        axs[0].set_xticklabels(depts, rotation=45, ha='right')
        # Line graph
        axs[1].plot(dates, lates, marker='o', color='orange')
        axs[1].set_title('Late Arrivals Over Time')
        axs[1].set_ylabel('Late Count')
        axs[1].set_xticks(range(len(dates)))
        axs[1].xaxis.set_major_locator(mticker.FixedLocator(range(len(dates))))
        axs[1].set_xticklabels([str(d) for d in dates], rotation=45, ha='right')
        # Pie chart
        axs[2].pie([present_count, absent_count], labels=['Present', 'Absent'], autopct='%1.1f%%',
                   colors=['green', 'red'])
        axs[2].set_title('Present vs Absent Ratio')
        plt.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)