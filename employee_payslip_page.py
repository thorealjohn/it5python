import tkinter as tk
from tkinter import font, ttk, messagebox
from tkinter.filedialog import asksaveasfilename
import mysql.connector
from datetime import datetime, timedelta, date
import calendar
try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

class EmployeePayslipPage:
    def __init__(self, root, username=None):
        self.root = root
        self.username = username
        self.root.title("Payslips - PayFlow")
        self.root.geometry("1000x600")
        self.title_font = font.Font(family="Helvetica", size=18, weight="bold")
        self.section_font = font.Font(family="Helvetica", size=12, weight="bold")
        self.value_font = font.Font(family="Helvetica", size=11)
        self.payslips = []
        self.create_widgets()

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )

    def get_employee_id(self, username):
        # Try to get employee_id from users.username (email)
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT employee_id FROM employee WHERE email=%s", (username,))
            row = cursor.fetchone()
            return row[0] if row else None
        except Exception as e:
            messagebox.showerror("Database Error", f"Error fetching employee_id: {e}")
            return None
        finally:
            if 'conn' in locals():
                conn.close()

    def get_salary(self, employee_id, period_end):
        # Get latest salary for the period from employee_salary_history, else from job_position
        try:
            conn = self.connect_db()
            cursor = conn.cursor(dictionary=True)
            cursor.execute("""
                SELECT base_salary FROM employee_salary_history
                WHERE employee_id=%s AND effective_from <= %s
                ORDER BY effective_from DESC LIMIT 1
            """, (employee_id, period_end))
            row = cursor.fetchone()
            if row:
                return float(row['base_salary'])
            # fallback: get from job_position
            cursor.execute("""
                SELECT jp.base_salary FROM employee e
                JOIN job_position jp ON e.position_id = jp.position_id
                WHERE e.employee_id=%s
            """, (employee_id,))
            row = cursor.fetchone()
            return float(row['base_salary']) if row else 0
        except Exception as e:
            messagebox.showerror("Database Error", f"Error fetching salary: {e}")
            return 0
        finally:
            if 'conn' in locals():
                conn.close()

    def get_attendance_table(self):
        return 'attendance'

    def get_pay_periods(self, employee_id):
        # Get all months with attendance for this employee
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            attendance_table = self.get_attendance_table()
            cursor.execute(f"SELECT MIN(date), MAX(date) FROM {attendance_table} WHERE employee_id=%s", (employee_id,))
            row = cursor.fetchone()
            if not row or not row[0] or not row[1]:
                return []
            min_date, max_date = row
            periods = []
            current = date(min_date.year, min_date.month, 1)
            last = date(max_date.year, max_date.month, 1)
            while current <= last:
                start = current
                end = date(current.year, current.month, calendar.monthrange(current.year, current.month)[1])
                periods.append((start, end))
                # Next month
                if current.month == 12:
                    current = date(current.year + 1, 1, 1)
                else:
                    current = date(current.year, current.month + 1, 1)
            return periods
        except Exception as e:
            messagebox.showerror("Database Error", f"Error fetching pay periods: {e}")
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def calculate_payslip(self, employee_id, period_start, period_end):
        try:
            conn = self.connect_db()
            cursor = conn.cursor(dictionary=True)
            attendance_table = self.get_attendance_table()
            # 1. Salary
            base_salary = self.get_salary(employee_id, period_end)
            # 2. Attendance
            cursor.execute(f"""
                SELECT date, status
                FROM attendance
                WHERE employee_id=%s AND date BETWEEN %s AND %s
            """, (employee_id, period_start, period_end))
            attendance = cursor.fetchall()
            # 3. Overtime
            cursor.execute("""
                SELECT SUM(hours) as total_ot, SUM(overtime_pay) as total_ot_pay
                FROM overtime
                WHERE employee_id=%s AND date BETWEEN %s AND %s AND status='Approved'
            """, (employee_id, period_start, period_end))
            ot = cursor.fetchone()
            overtime_hours = ot['total_ot'] or 0
            overtime_pay = ot['total_ot_pay'] or 0
            # 4. Holidays
            cursor.execute("""
                SELECT date FROM holiday WHERE date BETWEEN %s AND %s
            """, (period_start, period_end))
            holidays = set(row['date'] for row in cursor.fetchall())
            # 5. Deductions (statutory and others)
            cursor.execute("""
                SELECT SUM(amount) as total_deduction
                FROM payroll_deduction pd
                JOIN payroll p ON pd.payroll_id = p.payroll_id
                WHERE p.employee_id=%s AND p.pay_period_start=%s AND p.pay_period_end=%s
            """, (employee_id, period_start, period_end))
            ded = cursor.fetchone()
            total_deductions = ded['total_deduction'] or 0
            # 6. Attendance calculations
            working_days = sum(1 for a in attendance if a['status'].lower() == 'present')
            absences = sum(1 for a in attendance if a['status'].lower() == 'absent')
            # Holiday pay: if present on a holiday, add 1 day pay per holiday worked
            holiday_worked = sum(1 for a in attendance if a['status'].lower() == 'present' and a['date'] in holidays)
            # Pro-rate base salary
            month_days = calendar.monthrange(period_start.year, period_start.month)[1]
            prorated_salary = (base_salary / month_days) * (working_days + holiday_worked)
            holiday_pay = (base_salary / month_days) * holiday_worked  # already included in prorated_salary, but shown for breakdown
            gross_pay = prorated_salary + overtime_pay
            net_pay = gross_pay - total_deductions
            return {
                "period": f"{period_start.strftime('%B %Y')}",
                "start": period_start,
                "end": period_end,
                "base_salary": base_salary,
                "prorated_salary": round(prorated_salary, 2),
                "overtime_pay": round(overtime_pay, 2),
                "holiday_pay": round(holiday_pay, 2),
                "gross_pay": round(gross_pay, 2),
                "total_deductions": round(total_deductions, 2),
                "net_pay": round(net_pay, 2),
                "working_days": working_days,
                "absences": absences,
                "holiday_worked": holiday_worked,
                "overtime_hours": overtime_hours,
            }
        except Exception as e:
            messagebox.showerror("Database Error", f"Error calculating payslip: {e}")
            return None
        finally:
            if 'conn' in locals():
                conn.close()

    def create_widgets(self):
        # Main container with compact layout
        main_container = tk.Frame(self.root, bg="#f5f5f5")
        main_container.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Title section (compact)
        title_frame = tk.Frame(main_container, bg="#f5f5f5")
        title_frame.pack(fill="x", pady=(0, 10))
        
        title = tk.Label(title_frame, text="Payslips", font=self.title_font, bg="#f5f5f5", fg="#036407")
        title.pack()
        subtitle = tk.Label(title_frame, text="View and download your payslips", font=self.value_font, bg="#f5f5f5", fg="#555")
        subtitle.pack(pady=(2, 0))
        
        # Content area with two columns (better proportions)
        content_frame = tk.Frame(main_container, bg="#f5f5f5")
        content_frame.pack(fill="both", expand=True)
        
        # Left column - Payslip list (60% width)
        left_frame = tk.Frame(content_frame, bg="#f5f5f5")
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Table section (compact)
        table_label = tk.Label(left_frame, text="Your Payslips", font=self.section_font, bg="#f5f5f5", fg="#036407")
        table_label.pack(anchor="w", pady=(0, 8))
        
        # Table container (fixed height)
        table_container = tk.Frame(left_frame, bg="#fff", bd=1, relief="solid")
        table_container.pack(fill="x", pady=(0, 10))
        
        columns = ("period", "gross", "deductions", "net")
        self.tree = ttk.Treeview(table_container, columns=columns, show="headings", height=4)
        self.tree.heading("period", text="Pay Period")
        self.tree.heading("gross", text="Gross Salary")
        self.tree.heading("deductions", text="Deductions")
        self.tree.heading("net", text="Net Pay")
        self.tree.column("period", width=100)
        self.tree.column("gross", width=100)
        self.tree.column("deductions", width=100)
        self.tree.column("net", width=100)
        self.tree.pack(fill="x", padx=8, pady=8)
        
        # Action buttons (compact)
        button_frame = tk.Frame(left_frame, bg="#f5f5f5")
        button_frame.pack(fill="x", pady=(5, 0))
        
        view_btn = tk.Button(button_frame, text="View Details", font=self.section_font, bg="#036407", fg="#fff", command=self.show_details, width=10)
        view_btn.pack(side="left", padx=(0, 8))
        
        if PDF_AVAILABLE:
            pdf_btn = tk.Button(button_frame, text="Download PDF", font=self.section_font, bg="#0b4d2b", fg="#fff", command=self.download_pdf, width=10)
            pdf_btn.pack(side="left")
        else:
            pdf_btn = tk.Button(button_frame, text="PDF Unavailable", font=self.section_font, bg="#666", fg="#fff", state="disabled", width=10)
            pdf_btn.pack(side="left")
        
        # Right column - Details panel (40% width)
        right_frame = tk.Frame(content_frame, bg="#f5f5f5", width=300)
        right_frame.pack(side="right", fill="y", padx=(10, 0))
        right_frame.pack_propagate(False)
        
        details_label = tk.Label(right_frame, text="Payslip Details", font=self.section_font, bg="#f5f5f5", fg="#036407")
        details_label.pack(anchor="w", pady=(0, 8))
        
        # Details Frame (compact)
        self.details_frame = tk.Frame(right_frame, bg="#fff", bd=1, relief="solid")
        self.details_frame.pack(fill="both", expand=True)
        
        # Load payslips
        self.load_payslips()
        self.clear_details()

    def _on_details_mousewheel(self, event):
        self.details_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def get_payslip_summary(self):
        """Get payslip summary statistics"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            employee_id = self.get_employee_id(self.username)
            if not employee_id:
                return {'total_net_pay': 0, 'avg_net_pay': 0, 'highest_net_pay': 0, 'last_payment': 'N/A'}
            
            cursor.execute("""
                SELECT 
                    SUM(net_pay) as total_net_pay,
                    AVG(net_pay) as avg_net_pay,
                    MAX(net_pay) as highest_net_pay,
                    MAX(payment_date) as last_payment
                FROM payroll 
                WHERE employee_id = %s
            """, (employee_id,))
            
            result = cursor.fetchone()
            if result:
                return {
                    'total_net_pay': float(result[0]) if result[0] else 0.0,
                    'avg_net_pay': float(result[1]) if result[1] else 0.0,
                    'highest_net_pay': float(result[2]) if result[2] else 0.0,
                    'last_payment': result[3].strftime('%Y-%m-%d') if result[3] else 'N/A'
                }
            return {'total_net_pay': 0, 'avg_net_pay': 0, 'highest_net_pay': 0, 'last_payment': 'N/A'}
        except Exception as e:
            print(f"Error getting payslip summary: {e}")
            return {'total_net_pay': 0, 'avg_net_pay': 0, 'highest_net_pay': 0, 'last_payment': 'N/A'}
        finally:
            if 'conn' in locals():
                conn.close()

    def _on_search(self):
        """Handle search functionality"""
        self.current_page = 1
        self.refresh_table()

    def prev_page(self):
        """Go to previous page"""
        if self.current_page > 1:
            self.current_page -= 1
            self.refresh_table()

    def next_page(self):
        """Go to next page"""
        records = self._get_filtered_payslips()
        max_page = max(1, (len(records) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_payslips(self):
        """Get filtered payslip records"""
        records = self.payslips
        query = self.search_var.get().lower()
        if query:
            records = [r for r in records if query in str(r.get('period', '')).lower()]
        return records

    def refresh_table(self):
        """Refresh the payslip table"""
        # Clear existing table rows
        for widget in self.table_frame.winfo_children():
            if isinstance(widget, tk.Label) and widget.grid_info().get('row', 0) > 0:
                widget.destroy()
        
        # Get filtered records
        records = self._get_filtered_payslips()
        
        # Calculate pagination
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_records = records[start:end]
        
        # Add table rows
        for r, record in enumerate(page_records, 1):
            # Create row data
            row_data = [
                record.get('period', ''),
                f"₱{record.get('gross_pay', 0):,.2f}",
                f"₱{record.get('total_deductions', 0):,.2f}",
                f"₱{record.get('net_pay', 0):,.2f}",
                "Completed"  # Default status
            ]
            
            # Add row to table
            for c, val in enumerate(row_data):
                cell = tk.Label(self.table_frame, text=str(val), font=("Helvetica", 11), 
                              bg="#fff", relief="solid", bd=1, width=15, anchor="w")
                cell.grid(row=r, column=c, sticky="nsew", padx=1, pady=1)
        
        # Update pagination
        total_records = len(records)
        max_page = max(1, (total_records - 1) // self.rows_per_page + 1)
        self.total_pages = max_page
        
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def load_payslips(self):
        self.payslips = []
        employee_id = self.get_employee_id(self.username)
        if not employee_id:
            messagebox.showerror("Error", "Employee record not found for this user.")
            return
        periods = self.get_pay_periods(employee_id)
        for period_start, period_end in periods:
            payslip = self.calculate_payslip(employee_id, period_start, period_end)
            if payslip:
                self.payslips.append(payslip)
        
        # Refresh table after loading
        self.refresh_table()

    def clear_details(self):
        for widget in self.details_frame.winfo_children():
            widget.destroy()
        placeholder = tk.Label(
            self.details_frame,
            text="Select a payslip to view details.",
            font=self.value_font,
            bg="#fff",
            fg="#888",
            anchor="center",
            pady=30
        )
        placeholder.pack(expand=True, fill="both")

    def show_details(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a payslip to view details.")
            return
        index = self.tree.index(selected[0])
        payslip = self.payslips[index]
        for widget in self.details_frame.winfo_children():
            widget.destroy()
        
        # Compact header
        tk.Label(self.details_frame, text=f"Payslip for {payslip['period']}", font=self.section_font, bg="#fff", fg="#036407").pack(pady=(8, 5))
        
        # Compact breakdown
        breakdown = tk.Frame(self.details_frame, bg="#fff")
        breakdown.pack(pady=3, padx=8, fill="x")
        
        # Salary details (compact)
        tk.Label(breakdown, text="Base Salary:", font=self.value_font, bg="#fff").grid(row=0, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"₱ {payslip['base_salary']:,}", font=self.value_font, bg="#fff").grid(row=0, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Pro-rated:", font=self.value_font, bg="#fff").grid(row=1, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"₱ {payslip['prorated_salary']:,}", font=self.value_font, bg="#fff").grid(row=1, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Overtime:", font=self.value_font, bg="#fff").grid(row=2, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"₱ {payslip['overtime_pay']:,}", font=self.value_font, bg="#fff").grid(row=2, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Holiday:", font=self.value_font, bg="#fff").grid(row=3, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"₱ {payslip['holiday_pay']:,}", font=self.value_font, bg="#fff").grid(row=3, column=1, sticky="e", pady=1)
        
        # Separator line
        separator = tk.Frame(breakdown, height=1, bg="#ddd")
        separator.grid(row=4, column=0, columnspan=2, sticky="ew", pady=3)
        
        tk.Label(breakdown, text="Gross Pay:", font=self.value_font, bg="#fff").grid(row=5, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"₱ {payslip['gross_pay']:,}", font=self.value_font, bg="#fff").grid(row=5, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Deductions:", font=self.value_font, bg="#fff").grid(row=6, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"₱ {payslip['total_deductions']:,}", font=self.value_font, bg="#fff").grid(row=6, column=1, sticky="e", pady=1)
        
        # Net pay (highlighted)
        tk.Label(breakdown, text="Net Pay:", font=self.value_font, bg="#fff", fg="#1b5e20").grid(row=7, column=0, sticky="w", pady=(3,1))
        tk.Label(breakdown, text=f"₱ {payslip['net_pay']:,}", font=self.value_font, bg="#fff", fg="#1b5e20").grid(row=7, column=1, sticky="e", pady=(3,1))
        
        # Attendance summary (compact)
        tk.Label(breakdown, text="Working Days:", font=self.value_font, bg="#fff").grid(row=8, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"{payslip['working_days']}", font=self.value_font, bg="#fff").grid(row=8, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Absences:", font=self.value_font, bg="#fff").grid(row=9, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"{payslip['absences']}", font=self.value_font, bg="#fff").grid(row=9, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Holidays:", font=self.value_font, bg="#fff").grid(row=10, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"{payslip['holiday_worked']}", font=self.value_font, bg="#fff").grid(row=10, column=1, sticky="e", pady=1)
        
        tk.Label(breakdown, text="Overtime Hours:", font=self.value_font, bg="#fff").grid(row=11, column=0, sticky="w", pady=1)
        tk.Label(breakdown, text=f"{payslip['overtime_hours']}", font=self.value_font, bg="#fff").grid(row=11, column=1, sticky="e", pady=1)

    def download_pdf(self):
        if not PDF_AVAILABLE:
            messagebox.showerror("PDF Error", "FPDF library is not available. Please install it using: pip install fpdf")
            return
            
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a payslip to download.")
            return
            
        index = self.tree.index(selected[0])
        payslip = self.payslips[index]
        
        file_path = asksaveasfilename(
            defaultextension=".pdf", 
            filetypes=[("PDF files", "*.pdf")], 
            title="Save Payslip as PDF"
        )
        if not file_path:
            return
            
        try:
            pdf = FPDF()
            pdf.add_page()
            
            # Use built-in fonts that don't have Unicode issues
            # Header
            pdf.set_font("Arial", "B", 20)
            pdf.cell(0, 15, "PAYFLOW PAYSLIP", ln=True, align="C")
            pdf.ln(5)
            
            # Period
            pdf.set_font("Arial", "B", 16)
            pdf.cell(0, 10, f"Pay Period: {payslip['period']}", ln=True, align="C")
            pdf.ln(10)
            
            # Employee info (if available)
            if self.username:
                pdf.set_font("Arial", "", 12)
                pdf.cell(0, 8, f"Employee: {self.username}", ln=True)
                pdf.ln(5)
            
            # Salary breakdown
            pdf.set_font("Arial", "B", 14)
            pdf.cell(0, 8, "SALARY BREAKDOWN", ln=True)
            pdf.ln(3)
            
            pdf.set_font("Arial", "", 12)
            pdf.cell(100, 8, "Base Salary:", 0, 0)
            pdf.cell(0, 8, f"PHP {payslip['base_salary']:,.2f}", ln=True)
            
            pdf.cell(100, 8, "Pro-rated Salary:", 0, 0)
            pdf.cell(0, 8, f"PHP {payslip['prorated_salary']:,.2f}", ln=True)
            
            pdf.cell(100, 8, "Overtime Pay:", 0, 0)
            pdf.cell(0, 8, f"PHP {payslip['overtime_pay']:,.2f}", ln=True)
            
            pdf.cell(100, 8, "Holiday Pay:", 0, 0)
            pdf.cell(0, 8, f"PHP {payslip['holiday_pay']:,.2f}", ln=True)
            
            pdf.ln(3)
            pdf.set_font("Arial", "B", 12)
            pdf.cell(100, 8, "Gross Pay:", 0, 0)
            pdf.cell(0, 8, f"PHP {payslip['gross_pay']:,.2f}", ln=True)
            
            pdf.set_font("Arial", "", 12)
            pdf.cell(100, 8, "Deductions:", 0, 0)
            pdf.cell(0, 8, f"PHP {payslip['total_deductions']:,.2f}", ln=True)
            
            pdf.ln(5)
            pdf.set_font("Arial", "B", 14)
            pdf.cell(100, 10, "NET PAY:", 0, 0)
            pdf.cell(0, 10, f"PHP {payslip['net_pay']:,.2f}", ln=True)
            
            pdf.ln(10)
            
            # Attendance summary
            pdf.set_font("Arial", "B", 14)
            pdf.cell(0, 8, "ATTENDANCE SUMMARY", ln=True)
            pdf.ln(3)
            
            pdf.set_font("Arial", "", 12)
            pdf.cell(100, 8, "Working Days:", 0, 0)
            pdf.cell(0, 8, f"{payslip['working_days']}", ln=True)
            
            pdf.cell(100, 8, "Absences:", 0, 0)
            pdf.cell(0, 8, f"{payslip['absences']}", ln=True)
            
            pdf.cell(100, 8, "Holidays Worked:", 0, 0)
            pdf.cell(0, 8, f"{payslip['holiday_worked']}", ln=True)
            
            pdf.cell(100, 8, "Overtime Hours:", 0, 0)
            pdf.cell(0, 8, f"{payslip['overtime_hours']}", ln=True)
            
            # Footer
            pdf.ln(15)
            pdf.set_font("Arial", "", 10)
            pdf.cell(0, 5, "Generated by PayFlow System", ln=True, align="C")
            pdf.cell(0, 5, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True, align="C")
            
            pdf.output(file_path)
            messagebox.showinfo("PDF Saved", f"Payslip saved as PDF:\n{file_path}")
            
        except Exception as e:
            messagebox.showerror("PDF Error", f"Error creating PDF: {str(e)}")

    def logout(self):
        """Logout functionality"""
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)

if __name__ == "__main__":
    root = tk.Tk()
    app = EmployeePayslipPage(root)
    root.mainloop() 