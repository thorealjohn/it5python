import tkinter as tk
from tkinter import ttk
from sidebar import Sidebar
from page_template import PageTemplate
import mysql.connector
from datetime import datetime, timedelta
from tkinter import messagebox, filedialog
from employee_page import EmployeePage
from payroll_page import PayrollPage
from attendance_page import AttendancePage
from overtime_page import OvertimePage
from fpdf import FPDF
import pandas as pd
import os
import threading
import time
# Add matplotlib for chart widget
try:
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.figure import Figure
except ImportError:
    FigureCanvasTkAgg = None
    plt = None
    mdates = None
    Figure = None

class Dashboard(PageTemplate):
    def __init__(self, root, username="Admin User", role="user"):
        super().__init__(root, username, role, "Dashboard")
        self.refresh_interval = 30  # seconds
        self.auto_refresh = True
        self.refresh_thread = None
        self.stop_refresh = False

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )

    def get_summary_data(self):
        today = datetime.today()
        month_start = today.replace(day=1).strftime('%Y-%m-%d')
        month_end = today.strftime('%Y-%m-%d')
        week_start = (today - timedelta(days=today.weekday())).strftime('%Y-%m-%d')
        
        data = {
            'total_employees': 0,
            'active_employees': 0,
            'total_payroll': 0,
            'monthly_payroll': 0,
            'next_pay_date': 'N/A',
            'pending_approvals': 0,
            'overtime_hours': 0,
            'overtime_pay': 0,
            'attendance_rate': 0,
            'latest_payroll': None,
            'total_users': None,
            'recent_activities': [],
            'upcoming_events': [],
            'budget_usage': 0,
            'payroll_trend': [],
            'department_stats': []
        }
        
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Total Employees
            cursor.execute("SELECT COUNT(*) FROM employee WHERE is_active = 1")
            result = cursor.fetchone()
            data['total_employees'] = int(result[0]) if result and result[0] is not None else 0
            
            # Active Employees (with recent activity)
            cursor.execute("""
                SELECT COUNT(DISTINCT e.employee_id) FROM employee e
                LEFT JOIN attendance a ON e.employee_id = a.employee_id
                WHERE e.is_active = 1 AND (a.date >= %s OR a.date IS NULL)
            """, (week_start,))
            result = cursor.fetchone()
            data['active_employees'] = int(result[0]) if result and result[0] is not None else 0
            
            # Total Payroll This Month
            cursor.execute("SELECT IFNULL(SUM(net_pay),0) FROM payroll WHERE payment_date BETWEEN %s AND %s", (month_start, month_end))
            result = cursor.fetchone()
            data['monthly_payroll'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # Total Payroll (all time)
            cursor.execute("SELECT IFNULL(SUM(net_pay),0) FROM payroll")
            result = cursor.fetchone()
            data['total_payroll'] = float(result[0]) if result and result[0] is not None else 0.0
            
            # Next Pay Date
            cursor.execute("SELECT MIN(payment_date) FROM payroll WHERE payment_date > %s AND status = 'Pending'", (month_end,))
            result = cursor.fetchone()
            next_pay = result[0] if result and result[0] is not None else None
            data['next_pay_date'] = next_pay.strftime('%b %d, %Y') if next_pay else 'N/A'
            
            # Pending Approvals
            cursor.execute("SELECT COUNT(*) FROM payroll WHERE status='Pending'")
            result = cursor.fetchone()
            data['pending_approvals'] = int(result[0]) if result and result[0] is not None else 0
            
            # Overtime Hours This Month (approved only)
            cursor.execute("""
                SELECT IFNULL(SUM(hours),0), IFNULL(SUM(overtime_pay),0) 
                FROM overtime 
                WHERE date BETWEEN %s AND %s AND overtime_pay > 0
            """, (month_start, month_end))
            ot_result = cursor.fetchone()
            data['overtime_hours'] = float(ot_result[0]) if ot_result and ot_result[0] is not None else 0.0
            data['overtime_pay'] = float(ot_result[1]) if ot_result and ot_result[1] is not None else 0.0
            
            # Attendance Rate
            cursor.execute("""
                SELECT 
                    COUNT(CASE WHEN status = 'Present' THEN 1 END) as present,
                    COUNT(*) as total
                FROM attendance 
                WHERE date BETWEEN %s AND %s
            """, (week_start, month_end))
            att_result = cursor.fetchone()
            if att_result and att_result[1] and att_result[1] > 0:
                present_count = int(att_result[0]) if att_result[0] is not None else 0
                total_count = int(att_result[1]) if att_result[1] is not None else 0
                data['attendance_rate'] = round((present_count / total_count) * 100, 1) if total_count > 0 else 0.0
            else:
                data['attendance_rate'] = 0.0
            
            # Latest Payroll
            cursor.execute("""
                SELECT payment_date, pay_period_start, pay_period_end, status, net_pay, gross_pay
                FROM payroll 
                ORDER BY payment_date DESC LIMIT 1
            """)
            row = cursor.fetchone()
            if row and row[0] is not None:
                data['latest_payroll'] = {
                    'last_run': row[0].strftime('%b %d, %Y') if row[0] else 'N/A',
                    'period': f"{row[1].strftime('%b %d')} – {row[2].strftime('%b %d, %Y')}" if row[1] and row[2] else 'N/A',
                    'status': row[3] if row[3] else 'Unknown',
                    'net_pay': float(row[4]) if row[4] is not None else 0.0,
                    'gross_pay': float(row[5]) if row[5] is not None else 0.0
                }
            else:
                data['latest_payroll'] = None
            
            # Recent Activities
            cursor.execute("""
                SELECT 'payroll' as type, CONCAT('Payroll for ', pay_period_start, ' processed') as description, payment_date as date
                FROM payroll 
                WHERE payment_date >= %s
                UNION ALL
                SELECT 'overtime' as type, CONCAT('Overtime request from employee ', e.first_name, ' ', e.last_name) as description, o.date
                FROM overtime o
                JOIN employee e ON o.employee_id = e.employee_id
                WHERE o.date >= %s
                ORDER BY date DESC LIMIT 5
            """, (week_start, week_start))
            activities = cursor.fetchall()
            data['recent_activities'] = activities if activities else []
            
            # Payroll Trend (last 6 months)
            cursor.execute("""
                SELECT 
                    DATE_FORMAT(payment_date, '%Y-%m') as month,
                    IFNULL(SUM(net_pay), 0) as total_payroll
                FROM payroll 
                WHERE payment_date >= DATE_SUB(CURDATE(), INTERVAL 6 MONTH)
                GROUP BY DATE_FORMAT(payment_date, '%Y-%m')
                ORDER BY month
            """)
            trend_data = cursor.fetchall()
            data['payroll_trend'] = trend_data if trend_data else []
            
            # Department Stats
            cursor.execute("""
                SELECT 
                    COALESCE(d.name, 'Unassigned') as dept_name,
                    COUNT(e.employee_id) as emp_count,
                    IFNULL(SUM(p.net_pay), 0) as dept_payroll
                FROM department d
                LEFT JOIN employee e ON d.dept_id = e.dept_id AND e.is_active = 1
                LEFT JOIN payroll p ON e.employee_id = p.employee_id AND p.payment_date BETWEEN %s AND %s
                GROUP BY d.dept_id, d.name
                ORDER BY dept_payroll DESC
            """, (month_start, month_end))
            dept_data = cursor.fetchall()
            data['department_stats'] = dept_data if dept_data else []
            
            # Budget Usage (assuming 60k monthly budget)
            budget = 60000
            monthly_payroll = data['monthly_payroll']
            data['budget_usage'] = min((monthly_payroll / budget) * 100, 100) if budget > 0 and monthly_payroll > 0 else 0
            
            # Total Users (admin only)
            if self.role == 'admin':
                cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
                result = cursor.fetchone()
                data['total_users'] = int(result[0]) if result and result[0] is not None else 0
                
        except Exception as e:
            print("Dashboard DB error:", e)
            # Set default values in case of error
            data.update({
                'total_employees': 0,
                'active_employees': 0,
                'monthly_payroll': 0.0,
                'total_payroll': 0.0,
                'next_pay_date': 'N/A',
                'pending_approvals': 0,
                'overtime_hours': 0.0,
                'overtime_pay': 0.0,
                'attendance_rate': 0.0,
                'latest_payroll': None,
                'recent_activities': [],
                'payroll_trend': [],
                'department_stats': [],
                'budget_usage': 0.0,
                'total_users': 0
            })
        finally:
            if 'conn' in locals():
                conn.close()
        return data

    def start_auto_refresh(self):
        """Start automatic data refresh in background thread"""
        if self.auto_refresh and not self.refresh_thread:
            self.stop_refresh = False
            self.refresh_thread = threading.Thread(target=self._refresh_loop, daemon=True)
            self.refresh_thread.start()
    
    def stop_auto_refresh(self):
        """Stop automatic data refresh"""
        self.stop_refresh = True
        if self.refresh_thread:
            self.refresh_thread.join(timeout=1)
            self.refresh_thread = None
    
    def _refresh_loop(self):
        """Background thread for auto-refresh"""
        while not self.stop_refresh:
            try:
                time.sleep(self.refresh_interval)
                if not self.stop_refresh:
                    self.root.after(0, self._refresh_dashboard_data)
            except Exception as e:
                print(f"Auto-refresh error: {e}")
                break
    
    def _refresh_dashboard_data(self):
        """Refresh dashboard data without full rebuild"""
        try:
            data = self.get_summary_data()
            self._update_dashboard_widgets(data)
        except Exception as e:
            print(f"Dashboard refresh error: {e}")
    
    def _update_dashboard_widgets(self, data):
        """Update existing widgets with new data"""
        # This will be implemented to update specific widgets without full rebuild
        pass
    
    def create_metric_card(self, parent, title, value, icon, color="#036407", bg_color="#fff"):
        """Create a styled metric card"""
        card = tk.Frame(parent, bg=bg_color, relief="solid", bd=1, padx=10, pady=8)
        
        # Icon and title
        header_frame = tk.Frame(card, bg=bg_color)
        header_frame.pack(fill="x")
        
        tk.Label(header_frame, text=icon, font=("Helvetica", 14), bg=bg_color).pack(side="left")
        tk.Label(header_frame, text=title, font=("Helvetica", 9), bg=bg_color, fg="#666").pack(side="left", padx=(3, 0))
        
        # Value
        tk.Label(card, text=str(value), font=("Helvetica", 16, "bold"), bg=bg_color, fg=color).pack(anchor="w")
        
        return card
    
    def create_chart(self, parent, data, chart_type="bar", title="Chart"):
        """Create a chart widget"""
        if not FigureCanvasTkAgg or not plt:
            return tk.Label(parent, text="Charts require matplotlib", bg="#ededed")
        
        fig = Figure(figsize=(3, 2.5), dpi=80)  # Smaller chart size
        ax = fig.add_subplot(111)
        
        if chart_type == "bar" and data:
            try:
                months = [str(item[0])[-2:] for item in data if item and len(item) > 1]  # Extract month from YYYY-MM
                values = [float(item[1]) if item[1] is not None else 0.0 for item in data if item and len(item) > 1]
                if months and values:
                    ax.bar(months, values, color="#036407", alpha=0.8)
                    ax.set_ylabel("Amount (₱)")
                    ax.set_title(title)
                else:
                    ax.text(0.5, 0.5, 'No data available', ha='center', va='center', transform=ax.transAxes)
                    ax.set_title(title)
            except (ValueError, IndexError, TypeError) as e:
                ax.text(0.5, 0.5, 'Data error', ha='center', va='center', transform=ax.transAxes)
                ax.set_title(title)
        elif chart_type == "pie" and data:
            try:
                labels = [str(item[0]) for item in data if item and len(item) > 2]
                values = [float(item[2]) if item[2] is not None else 0.0 for item in data if item and len(item) > 2]
                if labels and values and any(v > 0 for v in values):
                    ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
                    ax.set_title(title)
                else:
                    ax.text(0.5, 0.5, 'No data available', ha='center', va='center', transform=ax.transAxes)
                    ax.set_title(title)
            except (ValueError, IndexError, TypeError) as e:
                ax.text(0.5, 0.5, 'Data error', ha='center', va='center', transform=ax.transAxes)
                ax.set_title(title)
        else:
            ax.text(0.5, 0.5, 'No data available', ha='center', va='center', transform=ax.transAxes)
            ax.set_title(title)
        
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        return canvas.get_tk_widget()

    def add_new_employee(self):
        employee_page = EmployeePage(self.root, username=self.username, role=self.role)
        employee_page.add_employee_popup()
    
    def view_overtime_requests(self):
        overtime_page = OvertimePage(self.root, username=self.username, role=self.role)
        overtime_page.show()

    def generate_payslips(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    e.employee_id,
                    CONCAT(e.last_name, ', ', e.first_name) as employee_name,
                    p.pay_period_start,
                    p.pay_period_end,
                    p.base_salary,
                    p.overtime_pay,
                    p.gross_pay,
                    p.deductions,
                    p.net_pay
                FROM payroll p
                JOIN employee e ON p.employee_id = e.employee_id
                WHERE p.status = 'Completed'
                ORDER BY p.pay_period_end DESC
                LIMIT 1
            """)
            payrolls = cursor.fetchall()
            
            if not payrolls:
                messagebox.showinfo("Info", "No completed payroll records found.")
                return

            # Create PDF
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 16)
            pdf.cell(0, 10, "PayFlow - Payslips", ln=True, align="C")
            pdf.set_font("Arial", "", 12)

            for payroll in payrolls:
                pdf.add_page()
                pdf.set_font("Arial", "B", 14)
                pdf.cell(0, 10, f"Payslip for {payroll[1]}", ln=True)
                pdf.set_font("Arial", "", 12)
                pdf.cell(0, 10, f"Pay Period: {payroll[2].strftime('%Y-%m-%d')} to {payroll[3].strftime('%Y-%m-%d')}", ln=True)
                pdf.cell(0, 10, f"Base Salary: ₱{payroll[4]:,.2f}", ln=True)
                pdf.cell(0, 10, f"Overtime Pay: ₱{payroll[5]:,.2f}", ln=True)
                pdf.cell(0, 10, f"Gross Pay: ₱{payroll[6]:,.2f}", ln=True)
                pdf.cell(0, 10, f"Deductions: ₱{payroll[7]:,.2f}", ln=True)
                pdf.cell(0, 10, f"Net Pay: ₱{payroll[8]:,.2f}", ln=True)

            # Save PDF
            file_path = filedialog.asksaveasfilename(
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")],
                title="Save Payslips"
            )
            if file_path:
                pdf.output(file_path)
                messagebox.showinfo("Success", "Payslips generated successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate payslips: {str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def upload_timesheet(self):
        attendance_page = AttendancePage(self.root, username=self.username, role=self.role)
        attendance_page.add_attendance_popup()

    def run_payroll(self):
        payroll_page = PayrollPage(self.root, username=self.username, role=self.role)
        payroll_page.add_payroll_popup()

    def export_report(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Get payroll data
            cursor.execute("""
                SELECT 
                    CONCAT(e.last_name, ', ', e.first_name) as employee_name,
                    p.pay_period_start,
                    p.pay_period_end,
                    p.base_salary,
                    p.overtime_pay,
                    p.gross_pay,
                    p.deductions,
                    p.net_pay,
                    p.status
                FROM payroll p
                JOIN employee e ON p.employee_id = e.employee_id
                ORDER BY p.pay_period_end DESC
            """)
            payrolls = cursor.fetchall()
            
            # Create DataFrame
            df = pd.DataFrame(payrolls, columns=[
                'Employee', 'Period Start', 'Period End', 'Base Salary',
                'Overtime Pay', 'Gross Pay', 'Deductions', 'Net Pay', 'Status'
            ])
            
            # Ask for export format
            file_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[
                    ("Excel files", "*.xlsx"),
                    ("PDF files", "*.pdf")
                ],
                title="Export Report"
            )
            
            if not file_path:
                return
                
            if file_path.endswith('.xlsx'):
                df.to_excel(file_path, index=False)
            else:  # PDF
                pdf = FPDF()
                pdf.add_page()
                pdf.set_font("Arial", "B", 16)
                pdf.cell(0, 10, "PayFlow - Payroll Report", ln=True, align="C")
                pdf.set_font("Arial", "", 12)
                
                # Add table headers
                headers = df.columns
                for header in headers:
                    pdf.cell(40, 10, str(header), 1)
                pdf.ln()
                
                # Add table data
                for _, row in df.iterrows():
                    for item in row:
                        pdf.cell(40, 10, str(item), 1)
                    pdf.ln()
                
                pdf.output(file_path)
            
            messagebox.showinfo("Success", "Report exported successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export report: {str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

    def show_salary_history_report(self):
        # This function is no longer needed as SalaryHistoryReportPage is removed.
        # If a salary history report page is needed, it should be re-added and integrated.
        messagebox.showinfo("Info", "Salary History Report functionality is currently unavailable.")

    def show_reports(self):
        from reports_page import ReportsPage
        reports_page = ReportsPage(self.root, username=self.username, role=self.role)
        reports_page.show()

    def show(self):
        # Create standard layout
        main_frame = self.create_standard_layout("Dashboard")

        # Create header with custom dashboard elements
        self.create_header("Dashboard", f"Welcome back, {self.username.split('@')[0].title()}!", 
                          show_search=False, show_actions=False)
        
        # Add dashboard-specific header elements
        header_right = tk.Frame(self.header_frame, bg="#fff")
        header_right.pack(side="right", padx=30, pady=20)
        
        # Current time and date
        time_frame = tk.Frame(header_right, bg="#fff")
        time_frame.pack(side="right", padx=(0, 20))
        
        self.time_label = tk.Label(time_frame, text="", font=("Helvetica", 12), bg="#fff", fg="#666")
        self.time_label.pack()
        self.date_label = tk.Label(time_frame, text="", font=("Helvetica", 10), bg="#fff", fg="#999")
        self.date_label.pack()
        
        # Auto-refresh controls
        refresh_frame = tk.Frame(header_right, bg="#fff")
        refresh_frame.pack(side="right")
        
        self.auto_refresh_var = tk.BooleanVar(value=self.auto_refresh)
        refresh_check = tk.Checkbutton(refresh_frame, text="Auto-refresh", variable=self.auto_refresh_var, 
                                     command=self.toggle_auto_refresh, bg="#fff", font=("Helvetica", 10))
        refresh_check.pack()
        
        refresh_btn = tk.Button(refresh_frame, text="🔄 Refresh", font=("Helvetica", 10), 
                              bg="#036407", fg="#fff", relief="flat", command=self.manual_refresh)
        refresh_btn.pack(pady=5)
        
        # Update time display
        self.update_time_display()

        # Fetch data
        data = self.get_summary_data()

        # Create content area
        content_area = self.create_content_area()
        
        # --- Compact Metrics Cards (2 rows of 4) ---
        metrics_frame = tk.Frame(content_area, bg="#f8f9fa")
        metrics_frame.pack(fill="x", pady=(0, 15))
        
        # Row 1: Key Metrics (4 cards)
        row1 = tk.Frame(metrics_frame, bg="#f8f9fa")
        row1.pack(fill="x", pady=(0, 10))
        
        # Total Employees
        emp_card = self.create_metric_card(row1, "Total Employees", data['total_employees'], "👥", "#036407")
        emp_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Active Employees
        active_card = self.create_metric_card(row1, "Active This Week", data['active_employees'], "✅", "#28a745")
        active_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Monthly Payroll
        payroll_card = self.create_metric_card(row1, "Monthly Payroll", f"₱{data['monthly_payroll']:,.0f}", "💰", "#ffc107")
        payroll_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Attendance Rate
        att_card = self.create_metric_card(row1, "Attendance Rate", f"{data['attendance_rate']}%", "📊", "#17a2b8")
        att_card.pack(side="left", fill="x", expand=True)
        
        # Row 2: Secondary Metrics (4 cards)
        row2 = tk.Frame(metrics_frame, bg="#f8f9fa")
        row2.pack(fill="x")
        
        # Overtime Hours
        ot_card = self.create_metric_card(row2, "Overtime Hours", f"{data['overtime_hours']} hrs", "⏰", "#6f42c1")
        ot_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Overtime Pay
        ot_pay_card = self.create_metric_card(row2, "Overtime Pay", f"₱{data['overtime_pay']:,.0f}", "💵", "#e83e8c")
        ot_pay_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Pending Approvals
        pending_card = self.create_metric_card(row2, "Pending Approvals", data['pending_approvals'], "⏳", "#fd7e14")
        pending_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Next Pay Date
        next_pay_card = self.create_metric_card(row2, "Next Pay Date", data['next_pay_date'], "📅", "#20c997")
        next_pay_card.pack(side="left", fill="x", expand=True)

        # --- Compact Charts Section ---
        analytics_frame = tk.Frame(content_area, bg="#f8f9fa")
        analytics_frame.pack(fill="x", pady=(0, 15))
        
        # Left side: Payroll Trend Chart (smaller)
        chart_frame = tk.LabelFrame(analytics_frame, text="📈 Payroll Trend", 
                                  font=("Helvetica", 11, "bold"), bg="#fff", fg="#333", 
                                  relief="solid", bd=1, padx=10, pady=10)
        chart_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))
        
        if data['payroll_trend']:
            chart_widget = self.create_chart(chart_frame, data['payroll_trend'], "bar", "Monthly Payroll")
            chart_widget.pack(fill="both", expand=True)
        else:
            tk.Label(chart_frame, text="No data available", bg="#fff", fg="#666", font=("Helvetica", 10)).pack(expand=True)
        
        # Right side: Department Distribution (smaller)
        dept_frame = tk.LabelFrame(analytics_frame, text="🏢 Department Distribution", 
                                 font=("Helvetica", 11, "bold"), bg="#fff", fg="#333",
                                 relief="solid", bd=1, padx=10, pady=10)
        dept_frame.pack(side="right", fill="both", expand=True, padx=(8, 0))
        
        if data['department_stats']:
            dept_chart = self.create_chart(dept_frame, data['department_stats'], "pie", "Department Payroll")
            dept_chart.pack(fill="both", expand=True)
        else:
            tk.Label(dept_frame, text="No data available", bg="#fff", fg="#666", font=("Helvetica", 10)).pack(expand=True)

        # --- Compact Budget and Info Section ---
        budget_frame = tk.Frame(content_area, bg="#f8f9fa")
        budget_frame.pack(fill="x", pady=(0, 15))
        
        # Budget Usage (compact)
        budget_card = tk.LabelFrame(budget_frame, text="💰 Budget Usage", 
                                  font=("Helvetica", 11, "bold"), bg="#fff", fg="#333",
                                  relief="solid", bd=1, padx=10, pady=10)
        budget_card.pack(side="left", fill="both", expand=True, padx=(0, 8))
        
        budget_used = data['monthly_payroll']
        budget_total = 60000
        budget_percent = min((budget_used / budget_total) * 100, 100) if budget_total > 0 else 0
        
        tk.Label(budget_card, text=f"₱{budget_used:,.0f} / ₱{budget_total:,.0f}", 
                font=("Helvetica", 14, "bold"), bg="#fff", fg="#036407").pack(pady=(0, 8))
        
        progress = ttk.Progressbar(budget_card, orient="horizontal", length=150, mode="determinate")
        progress.pack(pady=3)
        progress['value'] = budget_percent
        
        tk.Label(budget_card, text=f"{budget_percent:.1f}% used", 
                font=("Helvetica", 10), bg="#fff", fg="#666").pack()
        
        # Latest Payroll Info (compact)
        latest_card = tk.LabelFrame(budget_frame, text="📋 Latest Payroll", 
                                   font=("Helvetica", 11, "bold"), bg="#fff", fg="#333",
                                   relief="solid", bd=1, padx=10, pady=10)
        latest_card.pack(side="right", fill="both", expand=True, padx=(8, 0))
        
        if data['latest_payroll']:
            lp = data['latest_payroll']
            tk.Label(latest_card, text=f"Period: {lp['period']}", font=("Helvetica", 10), bg="#fff").pack(anchor="w")
            tk.Label(latest_card, text=f"Status: {lp['status']}", font=("Helvetica", 10), bg="#fff").pack(anchor="w")
            tk.Label(latest_card, text=f"Net Pay: ₱{lp['net_pay']:,.0f}", font=("Helvetica", 10, "bold"), bg="#fff", fg="#036407").pack(anchor="w")
        else:
            tk.Label(latest_card, text="No data available", bg="#fff", fg="#666", font=("Helvetica", 10)).pack(expand=True)

        # --- Compact Activity Section ---
        activity_frame = tk.LabelFrame(content_area, text="🔄 Recent Activities", 
                                     font=("Helvetica", 11, "bold"), bg="#fff", fg="#333",
                                     relief="solid", bd=1, padx=10, pady=10)
        activity_frame.pack(fill="x", pady=(0, 15))
        
        if data['recent_activities']:
            for activity in data['recent_activities'][:3]:  # Show only 3 most recent
                activity_text = f"• {activity[1]}" if len(activity) > 1 else f"• {activity[0]}"
                tk.Label(activity_frame, text=activity_text, font=("Helvetica", 9), 
                        bg="#fff", fg="#666", anchor="w").pack(anchor="w", pady=1)
        else:
            tk.Label(activity_frame, text="No recent activities", bg="#fff", fg="#666", font=("Helvetica", 9)).pack(expand=True)

        # --- Enhanced Quick Actions Bar ---
        actions = [
            ("📥 Upload Timesheet", self.upload_timesheet, "#036407"),
            ("📤 Export Report", self.export_report, "#036407"),
            ("📄 Generate Payslips", self.generate_payslips, "#036407")
        ]
        self.create_action_buttons(content_area, actions)
        
        # Start auto-refresh
        self.start_auto_refresh()
        
        # Update scroll region after all widgets are created
        self.update_scroll_region()
    
    def update_time_display(self):
        """Update the time and date display"""
        now = datetime.now()
        time_str = now.strftime("%I:%M %p")
        date_str = now.strftime("%B %d, %Y")
        
        if hasattr(self, 'time_label'):
            self.time_label.config(text=time_str)
        if hasattr(self, 'date_label'):
            self.date_label.config(text=date_str)
        
        # Schedule next update
        self.root.after(1000, self.update_time_display)
    
    def toggle_auto_refresh(self):
        """Toggle auto-refresh functionality"""
        self.auto_refresh = self.auto_refresh_var.get()
        if self.auto_refresh:
            self.start_auto_refresh()
        else:
            self.stop_auto_refresh()
    
    def manual_refresh(self):
        """Manually refresh dashboard data"""
        self._refresh_dashboard_data()

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root) 