import tkinter as tk
from tkinter import messagebox
import os
from PIL import Image, ImageTk


class Sidebar:
    def __init__(self, root, username, role="user", active_page=None, on_logout=None):
        self.root = root
        self.username = username
        self.role = role.lower()  # Normalize role to lowercase
        self.active_page = active_page
        self.on_logout = on_logout
        self.create_sidebar()

    def create_sidebar(self):
        # Sidebar
        self.sidebar = tk.Frame(self.root, bg="#036407", width=220)
        self.sidebar.place(x=0, y=0, relheight=1)

        # Logo
        logo_frame = tk.Frame(self.sidebar, bg="#036407")
        logo_frame.pack(pady=20)
        # Get the absolute path to the logo.png file
        script_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(script_dir, "logo.png")
        if not os.path.exists(logo_path):
            # If not found, try one directory up (if logo.png is with payflow_gui.py)
            logo_path = os.path.join(os.path.dirname(script_dir), "logo.png")

        # Open and resize the image
        logo_img = Image.open(logo_path)
        logo_img = logo_img.resize((130, 130), Image.LANCZOS)

        # Convert to Tkinter-compatible image
        self.logo = ImageTk.PhotoImage(logo_img)

        logo_label = tk.Label(logo_frame, image=self.logo, bg="#036407")
        logo_label.image = self.logo  # Prevent garbage collection
        logo_label.pack()

        # Define buttons for different roles
        buttons = []

        if self.role == "admin":
            buttons = [
                ("Dashboard", self.show_dashboard),
                ("Employees", self.show_employees),
                ("Overtime", self.show_overtime),
                ("Payroll", self.show_payroll),
                ("Attendance", self.show_attendance),
                ("Position", self.show_position),
                ("Deduction", self.show_deduction),
                ("Users", self.show_users),
                ("Reports", self.show_reports),
            ]
        elif self.role == "manager":
            buttons = [
                ("Dashboard", self.show_dashboard),
                ("Employees", self.show_employees),
                ("Overtime", self.show_overtime),
                ("Payroll", self.show_payroll),
                ("Attendance", self.show_attendance),
                ("Position", self.show_position),
                ("Deduction", self.show_deduction),
                # Managers might not manage users or reports directly in this setup
            ]
        else:  # Default user role
            buttons = [
                ("Dashboard", self.show_dashboard),
                ("Attendance", self.show_attendance),
                ("Overtime", self.show_overtime),
                # Other employee-specific pages will be handled by EmployeeSidebar
            ]

        for i, (text, command) in enumerate(buttons):
            is_active = (text == self.active_page)
            btn = tk.Button(
                self.sidebar,
                text=text,
                font=("Helvetica", 14, "bold"),
                fg="#fff" if is_active else "#036407",
                bg="#036407" if is_active else "#fff",
                relief="flat",
                anchor="w",
                padx=20,
                pady=8,
                command=command
            )
            btn.pack(fill="x", pady=(0, 2) if i else (20, 2))

        # Logout button
        logout_btn = tk.Button(
            self.sidebar,
            text="Logout",
            font=("Helvetica", 16, "bold"),
            fg="#fff",
            bg="#0b4d2b",
            relief="flat",
            pady=8,
            command=self.on_logout if self.on_logout else self.logout
        )
        logout_btn.pack(side="bottom", fill="x", padx=20, pady=30)

    def show_dashboard(self):
        from dashboard import Dashboard  # Local import to avoid circular import
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        dashboard = Dashboard(self.root, username=self.username, role=self.role)
        dashboard.show()

    def show_employees(self):
        from employee_page import EmployeePage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        emp_page = EmployeePage(self.root, username=self.username, role=self.role)
        emp_page.show()

    def show_overtime(self):
        from overtime_page import OvertimePage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        overtime_page = OvertimePage(self.root, username=self.username, role=self.role)
        overtime_page.show()

    def show_payroll(self):
        from payroll_page import PayrollPage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        payroll_page = PayrollPage(self.root, username=self.username, role=self.role)
        payroll_page.show()

    def show_attendance(self):
        from attendance_page import AttendancePage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        att_page = AttendancePage(self.root, username=self.username, role=self.role)
        att_page.show()

    def show_position(self):
        from position_page import PositionPage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        pos_page = PositionPage(self.root, username=self.username, role=self.role)
        pos_page.show()

    def show_deduction(self):
        from deduction_page import DeductionPage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        ded_page = DeductionPage(self.root, username=self.username, role=self.role)
        ded_page.show()

    def show_users(self):
        if self.role != "admin":
            messagebox.showerror("Access Denied", "Only admin can access the User Management page.")
            return
        from user_page import UserPage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        user_page = UserPage(self.root, username=self.username)
        user_page.create_page()  # Call create_page to set up the UI
        user_page.show()  # Ensure the page is lifted to the front

    def show_reports(self):
        from reports_page import ReportsPage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        reports_page = ReportsPage(self.root, username=self.username, role=self.role)
        reports_page.show()

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)


class EmployeeSidebar:
    def __init__(self, root, username, active_page=None, on_logout=None):
        self.root = root
        self.username = username
        self.active_page = active_page
        self.on_logout = on_logout
        self.create_sidebar()

    def create_sidebar(self):
        self.sidebar = tk.Frame(self.root, bg="#036407", width=220)
        self.sidebar.place(x=0, y=0, relheight=1)

        # Logo
        logo_frame = tk.Frame(self.sidebar, bg="#036407")
        logo_frame.pack(pady=20)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(script_dir, "logo.png")
        if not os.path.exists(logo_path):
            logo_path = os.path.join(os.path.dirname(script_dir), "logo.png")
        logo_img = Image.open(logo_path)
        logo_img = logo_img.resize((130, 130), Image.LANCZOS)
        self.logo = ImageTk.PhotoImage(logo_img)
        logo_label = tk.Label(logo_frame, image=self.logo, bg="#036407")
        logo_label.image = self.logo
        logo_label.pack()

        buttons = [
            ("Dashboard", self.show_dashboard),
            ("Attendance", self.show_attendance),
            ("Overtime", self.show_overtime),
            ("Payslip", self.show_payslip),
            ("Profile", self.show_profile),
        ]
        for i, (text, command) in enumerate(buttons):
            is_active = (text == self.active_page)
            btn = tk.Button(
                self.sidebar,
                text=text,
                font=("Helvetica", 14, "bold"),
                fg="#fff" if is_active else "#036407",
                bg="#036407" if is_active else "#fff",
                relief="flat",
                anchor="w",
                padx=20,
                pady=8,
                command=command
            )
            btn.pack(fill="x", pady=(0, 2) if i else (20, 2))

        logout_btn = tk.Button(
            self.sidebar,
            text="Logout",
            font=("Helvetica", 16, "bold"),
            fg="#fff",
            bg="#0b4d2b",
            relief="flat",
            pady=8,
            command=self.on_logout if self.on_logout else self.logout
        )
        logout_btn.pack(side="bottom", fill="x", padx=20, pady=30)

    def show_dashboard(self):
        from emp_dashboard import EmpDashboard
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        EmpDashboard(self.root, username=self.username).show()

    def show_attendance(self):
        from employee_attendance_page import EmployeeAttendancePage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Attendance", on_logout=self.on_logout)
        EmployeeAttendancePage(self.root, username=self.username)

    def show_overtime(self):
        from employee_overtime_page import EmployeeOvertimePage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Overtime", on_logout=self.on_logout)
        EmployeeOvertimePage(self.root, username=self.username)

    def show_payslip(self):
        from employee_payslip_page import EmployeePayslipPage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Payslip", on_logout=self.on_logout)
        EmployeePayslipPage(self.root, username=self.username)

    def show_profile(self):
        from employee_profile_page import EmployeeProfilePage
        for widget in self.root.winfo_children():
            if widget != self.sidebar:
                widget.destroy()
        EmployeeSidebar(self.root, self.username, active_page="Profile", on_logout=self.on_logout)
        EmployeeProfilePage(self.root, username=self.username)

    def logout(self):
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)