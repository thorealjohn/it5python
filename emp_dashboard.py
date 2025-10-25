import tkinter as tk
from tkinter import font, ttk, messagebox
from sidebar import EmployeeSidebar
from employee_attendance_page import EmployeeAttendancePage
from employee_overtime_page import EmployeeOvertimePage
from employee_payslip_page import EmployeePayslipPage
from employee_profile_page import EmployeeProfilePage
import mysql.connector
from datetime import datetime, timedelta
import os
from PIL import Image, ImageTk
import threading
import time

class EmpDashboard:
    def __init__(self, root, username=None):
        self.root = root
        self.username = username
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

    def get_employee_data(self):
        """Get comprehensive employee data for dashboard"""
        data = {
            'employee_info': {},
            'current_payslip': {},
            'attendance_summary': {},
            'overtime_summary': {},
            'recent_activities': [],
            'upcoming_events': []
        }
        
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Get employee basic info
            cursor.execute("""
                SELECT e.employee_id, e.first_name, e.last_name, e.email, e.phone, 
                       jp.title, d.name as dept_name, e.hire_date
                FROM employee e
                LEFT JOIN users u ON e.user_id = u.id
                LEFT JOIN job_position jp ON e.position_id = jp.position_id
                LEFT JOIN department d ON e.dept_id = d.dept_id
                WHERE u.username = %s
            """, (self.username,))
            
            emp_result = cursor.fetchone()
            if emp_result:
                data['employee_info'] = {
                    'employee_id': emp_result[0],
                    'first_name': emp_result[1],
                    'last_name': emp_result[2],
                    'email': emp_result[3],
                    'phone': emp_result[4],
                    'position': emp_result[5] or 'Not assigned',
                    'department': emp_result[6] or 'Not assigned',
                    'hire_date': emp_result[7]
                }
            
            # Get current month payslip
            current_month = datetime.now().strftime('%Y-%m')
            cursor.execute("""
                SELECT p.pay_period_start, p.pay_period_end, p.base_salary, p.overtime_pay, 
                       p.gross_pay, p.deductions, p.net_pay, p.status, p.payment_date
                FROM payroll p
                JOIN employee e ON p.employee_id = e.employee_id
                JOIN users u ON e.user_id = u.id
                WHERE u.username = %s AND DATE_FORMAT(p.payment_date, '%Y-%m') = %s
                ORDER BY p.payment_date DESC LIMIT 1
            """, (self.username, current_month))
            
            payslip_result = cursor.fetchone()
            if payslip_result:
                data['current_payslip'] = {
                    'period_start': payslip_result[0],
                    'period_end': payslip_result[1],
                    'base_salary': float(payslip_result[2]) if payslip_result[2] else 0.0,
                    'overtime_pay': float(payslip_result[3]) if payslip_result[3] else 0.0,
                    'gross_pay': float(payslip_result[4]) if payslip_result[4] else 0.0,
                    'deductions': float(payslip_result[5]) if payslip_result[5] else 0.0,
                    'net_pay': float(payslip_result[6]) if payslip_result[6] else 0.0,
                    'status': payslip_result[7],
                    'payment_date': payslip_result[8]
                }
            
            # Get attendance summary for current month
            month_start = datetime.now().replace(day=1).strftime('%Y-%m-%d')
            month_end = datetime.now().strftime('%Y-%m-%d')
            
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_days,
                    COUNT(CASE WHEN status = 'Present' THEN 1 END) as present_days,
                    COUNT(CASE WHEN status = 'Absent' THEN 1 END) as absent_days,
                    COUNT(CASE WHEN status = 'Leave' THEN 1 END) as leave_days,
                    AVG(CASE WHEN check_in_time IS NOT NULL AND check_out_time IS NOT NULL 
                        THEN TIME_TO_SEC(TIMEDIFF(check_out_time, check_in_time))/3600 END) as avg_hours
                FROM attendance a
                JOIN employee e ON a.employee_id = e.employee_id
                JOIN users u ON e.user_id = u.id
                WHERE u.username = %s AND a.date BETWEEN %s AND %s
            """, (self.username, month_start, month_end))
            
            att_result = cursor.fetchone()
            if att_result:
                data['attendance_summary'] = {
                    'total_days': int(att_result[0]) if att_result[0] else 0,
                    'present_days': int(att_result[1]) if att_result[1] else 0,
                    'absent_days': int(att_result[2]) if att_result[2] else 0,
                    'leave_days': int(att_result[3]) if att_result[3] else 0,
                    'avg_hours': float(att_result[4]) if att_result[4] else 0.0,
                    'attendance_rate': round((int(att_result[1]) / int(att_result[0])) * 100, 1) if att_result[0] and att_result[0] > 0 else 0.0
                }
            
            # Get overtime summary for current month
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_requests,
                    SUM(hours) as total_hours,
                    SUM(overtime_pay) as total_pay,
                    COUNT(CASE WHEN status = 'Approved' THEN 1 END) as approved_requests
                FROM overtime o
                JOIN employee e ON o.employee_id = e.employee_id
                JOIN users u ON e.user_id = u.id
                WHERE u.username = %s AND o.date BETWEEN %s AND %s
            """, (self.username, month_start, month_end))
            
            ot_result = cursor.fetchone()
            if ot_result:
                data['overtime_summary'] = {
                    'total_requests': int(ot_result[0]) if ot_result[0] else 0,
                    'total_hours': float(ot_result[1]) if ot_result[1] else 0.0,
                    'total_pay': float(ot_result[2]) if ot_result[2] else 0.0,
                    'approved_requests': int(ot_result[3]) if ot_result[3] else 0
                }
            
            # Get recent activities (last 5)
            cursor.execute("""
                SELECT 'attendance' as type, CONCAT('Attendance marked as ', status, ' on ', date) as description, date as activity_date
                FROM attendance a
                JOIN employee e ON a.employee_id = e.employee_id
                JOIN users u ON e.user_id = u.id
                WHERE u.username = %s
                UNION ALL
                SELECT 'overtime' as type, CONCAT('Overtime request: ', hours, ' hours on ', date) as description, date as activity_date
                FROM overtime o
                JOIN employee e ON o.employee_id = e.employee_id
                JOIN users u ON e.user_id = u.id
                WHERE u.username = %s
                ORDER BY activity_date DESC LIMIT 5
            """, (self.username, self.username))
            
            activities = cursor.fetchall()
            data['recent_activities'] = activities if activities else []
            
        except Exception as e:
            print(f"Error fetching employee data: {e}")
            # Set default values
            data.update({
                'employee_info': {'first_name': 'Employee', 'last_name': 'User', 'position': 'Not assigned'},
                'current_payslip': {'net_pay': 0.0, 'status': 'No data'},
                'attendance_summary': {'attendance_rate': 0.0, 'total_days': 0},
                'overtime_summary': {'total_hours': 0.0, 'total_pay': 0.0}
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
            data = self.get_employee_data()
            self._update_dashboard_widgets(data)
        except Exception as e:
            print(f"Dashboard refresh error: {e}")

    def _update_dashboard_widgets(self, data):
        """Update existing widgets with new data"""
        # Update time display
        self.update_time_display()
        
        # Update payslip info
        if hasattr(self, 'net_pay_label') and data['current_payslip']:
            self.net_pay_label.config(text=f"₱{data['current_payslip']['net_pay']:,.2f}")
            if hasattr(self, 'gross_pay_label'):
                self.gross_pay_label.config(text=f"₱{data['current_payslip']['gross_pay']:,.2f}")
            if hasattr(self, 'deductions_label'):
                self.deductions_label.config(text=f"₱{data['current_payslip']['deductions']:,.2f}")
        
        # Update attendance info
        if hasattr(self, 'attendance_rate_label') and data['attendance_summary']:
            self.attendance_rate_label.config(text=f"{data['attendance_summary']['attendance_rate']}%")
            if hasattr(self, 'total_hours_label'):
                avg_hours = data['attendance_summary']['avg_hours']
                self.total_hours_label.config(text=f"{avg_hours:.1f} hrs")
        
        # Update overtime info
        if hasattr(self, 'overtime_hours_label') and data['overtime_summary']:
            self.overtime_hours_label.config(text=f"{data['overtime_summary']['total_hours']:.1f} hrs")
            if hasattr(self, 'overtime_pay_label'):
                self.overtime_pay_label.config(text=f"₱{data['overtime_summary']['total_pay']:,.2f}")

    def create_metric_card(self, parent, title, value, icon, color="#036407", bg_color="#fff"):
        """Create a styled metric card"""
        card = tk.Frame(parent, bg=bg_color, relief="solid", bd=1, padx=15, pady=12)
        
        # Icon and title
        header_frame = tk.Frame(card, bg=bg_color)
        header_frame.pack(fill="x")
        
        tk.Label(header_frame, text=icon, font=("Helvetica", 16), bg=bg_color).pack(side="left")
        tk.Label(header_frame, text=title, font=("Helvetica", 10), bg=bg_color, fg="#666").pack(side="left", padx=(5, 0))
        
        # Value
        value_label = tk.Label(card, text=str(value), font=("Helvetica", 18, "bold"), bg=bg_color, fg=color)
        value_label.pack(anchor="w")
        
        return card, value_label

    def show(self):
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Create sidebar
        EmployeeSidebar(self.root, self.username, active_page="Dashboard", on_logout=self.logout)
        
        # Create main content area with scrollable canvas
        main_canvas = tk.Canvas(self.root, bg="#f8f9fa")
        main_canvas.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        
        # Create scrollbar
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=main_canvas.yview)
        scrollbar.place(x=self.root.winfo_width()-20, y=0, relheight=1)
        main_canvas.configure(yscrollcommand=scrollbar.set)
        
        # Main frame inside canvas
        main_frame = tk.Frame(main_canvas, bg="#f8f9fa")
        main_canvas.create_window((0, 0), window=main_frame, anchor="nw")
        
        # Configure scrolling
        def configure_scroll_region(event=None):
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        
        main_frame.bind("<Configure>", configure_scroll_region)
        main_canvas.bind("<MouseWheel>", lambda e: main_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        # Create header
        header = tk.Frame(main_frame, bg="#fff", height=80, relief="solid", bd=1)
        header.pack(fill="x", padx=20, pady=20)
        header.pack_propagate(False)
        
        # Header content
        header_left = tk.Frame(header, bg="#fff")
        header_left.pack(side="left", padx=30, pady=20)
        
        title = tk.Label(header_left, text="Employee Dashboard", font=("Helvetica", 20, "bold"), 
                       bg="#fff", fg="#036407")
        title.pack(anchor="w")
        
        subtitle = tk.Label(header_left, text=f"Welcome back, {self.username.split('@')[0].title()}!", 
                          font=("Helvetica", 12), bg="#fff", fg="#666")
        subtitle.pack(anchor="w", pady=(5, 0))
        
        # Header right side with time and refresh controls
        header_right = tk.Frame(header, bg="#fff")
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
        data = self.get_employee_data()
        
        # Create content area
        content_area = tk.Frame(main_frame, bg="#f8f9fa")
        content_area.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # --- Enhanced Dashboard Content ---
        
        # Welcome section with employee info
        welcome_frame = tk.LabelFrame(content_area, text="👤 Employee Information", 
                                    font=("Helvetica", 12, "bold"), bg="#fff", fg="#333",
                                    relief="solid", bd=1, padx=15, pady=15)
        welcome_frame.pack(fill="x", pady=(0, 15))
        
        if data['employee_info']:
            emp_info = data['employee_info']
            info_text = f"Name: {emp_info['first_name']} {emp_info['last_name']} | "
            info_text += f"Position: {emp_info['position']} | "
            info_text += f"Department: {emp_info['department']}"
            tk.Label(welcome_frame, text=info_text, font=("Helvetica", 11), bg="#fff").pack(anchor="w")
        
        # --- Metrics Cards Section ---
        metrics_frame = tk.Frame(content_area, bg="#f8f9fa")
        metrics_frame.pack(fill="x", pady=(0, 15))
        
        # Row 1: Key Metrics
        row1 = tk.Frame(metrics_frame, bg="#f8f9fa")
        row1.pack(fill="x", pady=(0, 10))
        
        # Current Payslip
        payslip_card, self.net_pay_label = self.create_metric_card(
            row1, "Net Pay This Month", 
            f"₱{data['current_payslip'].get('net_pay', 0):,.2f}", 
            "💰", "#28a745"
        )
        payslip_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Attendance Rate
        att_card, self.attendance_rate_label = self.create_metric_card(
            row1, "Attendance Rate", 
            f"{data['attendance_summary'].get('attendance_rate', 0):.1f}%", 
            "📊", "#17a2b8"
        )
        att_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Total Hours
        hours_card, self.total_hours_label = self.create_metric_card(
            row1, "Avg Hours/Day", 
            f"{data['attendance_summary'].get('avg_hours', 0):.1f} hrs", 
            "⏰", "#6f42c1"
        )
        hours_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Overtime Hours
        ot_card, self.overtime_hours_label = self.create_metric_card(
            row1, "Overtime Hours", 
            f"{data['overtime_summary'].get('total_hours', 0):.1f} hrs", 
            "🔥", "#fd7e14"
        )
        ot_card.pack(side="left", fill="x", expand=True)
        
        # Row 2: Secondary Metrics
        row2 = tk.Frame(metrics_frame, bg="#f8f9fa")
        row2.pack(fill="x")
        
        # Gross Pay
        gross_card, self.gross_pay_label = self.create_metric_card(
            row2, "Gross Pay", 
            f"₱{data['current_payslip'].get('gross_pay', 0):,.2f}", 
            "💵", "#20c997"
        )
        gross_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Deductions
        ded_card, self.deductions_label = self.create_metric_card(
            row2, "Deductions", 
            f"₱{data['current_payslip'].get('deductions', 0):,.2f}", 
            "📉", "#dc3545"
        )
        ded_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Overtime Pay
        ot_pay_card, self.overtime_pay_label = self.create_metric_card(
            row2, "Overtime Pay", 
            f"₱{data['overtime_summary'].get('total_pay', 0):,.2f}", 
            "⚡", "#e83e8c"
        )
        ot_pay_card.pack(side="left", padx=(0, 10), fill="x", expand=True)
        
        # Pay Status
        status_card, self.status_label = self.create_metric_card(
            row2, "Pay Status", 
            data['current_payslip'].get('status', 'No data'), 
            "📋", "#036407"
        )
        status_card.pack(side="left", fill="x", expand=True)
        
        # --- Detailed Information Section ---
        details_frame = tk.Frame(content_area, bg="#f8f9fa")
        details_frame.pack(fill="x", pady=(0, 15))
        
        # Left side: Payslip Details
        payslip_details = tk.LabelFrame(details_frame, text="💳 Payslip Details", 
                                      font=("Helvetica", 12, "bold"), bg="#fff", fg="#333",
                                      relief="solid", bd=1, padx=15, pady=15)
        payslip_details.pack(side="left", fill="both", expand=True, padx=(0, 8))
        
        if data['current_payslip']:
            ps = data['current_payslip']
            details = [
                ("Base Salary:", f"₱{ps.get('base_salary', 0):,.2f}"),
                ("Overtime Pay:", f"₱{ps.get('overtime_pay', 0):,.2f}"),
                ("Gross Pay:", f"₱{ps.get('gross_pay', 0):,.2f}"),
                ("Deductions:", f"₱{ps.get('deductions', 0):,.2f}"),
                ("Net Pay:", f"₱{ps.get('net_pay', 0):,.2f}"),
                ("Status:", ps.get('status', 'No data'))
            ]
            
            for label, value in details:
                detail_frame = tk.Frame(payslip_details, bg="#fff")
                detail_frame.pack(fill="x", pady=2)
                tk.Label(detail_frame, text=label, font=("Helvetica", 10, "bold"), bg="#fff").pack(side="left")
                tk.Label(detail_frame, text=value, font=("Helvetica", 10), bg="#fff", fg="#666").pack(side="right")
        else:
            tk.Label(payslip_details, text="No payslip data available", bg="#fff", fg="#666", 
                    font=("Helvetica", 10)).pack(expand=True)
        
        # Right side: Attendance Summary
        attendance_details = tk.LabelFrame(details_frame, text="📅 Attendance Summary", 
                                         font=("Helvetica", 12, "bold"), bg="#fff", fg="#333",
                                         relief="solid", bd=1, padx=15, pady=15)
        attendance_details.pack(side="right", fill="both", expand=True, padx=(8, 0))
        
        if data['attendance_summary']:
            att = data['attendance_summary']
            att_details = [
                ("Total Days:", str(att.get('total_days', 0))),
                ("Present Days:", str(att.get('present_days', 0))),
                ("Absent Days:", str(att.get('absent_days', 0))),
                ("Leave Days:", str(att.get('leave_days', 0))),
                ("Avg Hours/Day:", f"{att.get('avg_hours', 0):.1f}"),
                ("Attendance Rate:", f"{att.get('attendance_rate', 0):.1f}%")
            ]
            
            for label, value in att_details:
                detail_frame = tk.Frame(attendance_details, bg="#fff")
                detail_frame.pack(fill="x", pady=2)
                tk.Label(detail_frame, text=label, font=("Helvetica", 10, "bold"), bg="#fff").pack(side="left")
                tk.Label(detail_frame, text=value, font=("Helvetica", 10), bg="#fff", fg="#666").pack(side="right")
        else:
            tk.Label(attendance_details, text="No attendance data available", bg="#fff", fg="#666", 
                    font=("Helvetica", 10)).pack(expand=True)
        
        # --- Recent Activities Section ---
        if data['recent_activities']:
            activity_frame = tk.LabelFrame(content_area, text="🔄 Recent Activities", 
                                         font=("Helvetica", 12, "bold"), bg="#fff", fg="#333",
                                         relief="solid", bd=1, padx=15, pady=15)
            activity_frame.pack(fill="x", pady=(0, 15))
            
            for activity in data['recent_activities'][:5]:  # Show only 5 most recent
                activity_text = f"• {activity[1]}" if len(activity) > 1 else f"• {activity[0]}"
                tk.Label(activity_frame, text=activity_text, font=("Helvetica", 10), 
                        bg="#fff", fg="#666", anchor="w").pack(anchor="w", pady=2)
        
        # --- Quick Actions Section ---
        actions_frame = tk.Frame(content_area, bg="#036407", height=60)
        actions_frame.pack(fill="x", pady=(0, 20))
        actions_frame.pack_propagate(False)
        
        tk.Label(actions_frame, text="Quick Actions:", font=("Helvetica", 12, "bold"), 
                bg="#036407", fg="#fff").pack(side="left", padx=20, pady=20)
        
        # Quick action buttons
        actions = [
            ("📊 View Payslip", self.view_payslip),
            ("📅 Check Attendance", self.view_attendance),
            ("⏰ Overtime Request", self.view_overtime),
            ("👤 Update Profile", self.view_profile)
        ]
        
        for text, command in actions:
            btn = tk.Button(actions_frame, text=text, font=("Helvetica", 11), 
                          bg="#fff", fg="#036407", relief="flat", padx=15, pady=8, command=command)
            btn.pack(side="left", padx=5, pady=15)
        
        # Start auto-refresh
        self.start_auto_refresh()
        
        # Update scroll region
        main_canvas.configure(scrollregion=main_canvas.bbox("all"))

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
    
    def view_payslip(self):
        """Navigate to payslip page"""
        from employee_payslip_page import EmployeePayslipPage
        for widget in self.root.winfo_children():
            if widget != self.root.winfo_children()[0]:  # Keep sidebar
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Payslip", on_logout=self.logout)
        EmployeePayslipPage(self.root, username=self.username)
    
    def view_attendance(self):
        """Navigate to attendance page"""
        from employee_attendance_page import EmployeeAttendancePage
        for widget in self.root.winfo_children():
            if widget != self.root.winfo_children()[0]:  # Keep sidebar
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Attendance", on_logout=self.logout)
        EmployeeAttendancePage(self.root, username=self.username)
    
    def view_overtime(self):
        """Navigate to overtime page"""
        from employee_overtime_page import EmployeeOvertimePage
        for widget in self.root.winfo_children():
            if widget != self.root.winfo_children()[0]:  # Keep sidebar
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Overtime", on_logout=self.logout)
        EmployeeOvertimePage(self.root, username=self.username)
    
    def view_profile(self):
        """Navigate to profile page"""
        from employee_profile_page import EmployeeProfilePage
        for widget in self.root.winfo_children():
            if widget != self.root.winfo_children()[0]:  # Keep sidebar
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Profile", on_logout=self.logout)
        EmployeeProfilePage(self.root, username=self.username)

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)

if __name__ == "__main__":
    root = tk.Tk()
    app = EmpDashboard(root)
    app.show()
    root.mainloop() 