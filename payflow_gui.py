import tkinter as tk
from tkinter import font
from tkinter import ttk
import mysql.connector
from tkinter import messagebox
import bcrypt
import re
from dashboard import Dashboard
from emp_dashboard import EmpDashboard
import os
from tkinter import PhotoImage
from PIL import Image, ImageTk


class PayFlowApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PayFlow")
        self.root.geometry("1200x700")
        self.root.configure(bg="#036407")
        self.title_font = font.Font(family="Helvetica", size=24, weight="bold")
        self.label_font = font.Font(family="Helvetica", size=12, weight="bold")
        self.entry_font = font.Font(family="Helvetica", size=12)
        self.button_font = font.Font(family="Helvetica", size=14)
        self.create_logo_frame()
        self.form_frame = tk.Frame(self.root, bg="#036407")
        self.form_frame.pack(side="right", fill="both", expand=True, padx=40, pady=40)
        self.show_registration()

    def create_logo_frame(self):
        logo_frame = tk.Frame(self.root, width=300, height=400, bg="#D4D0D0")
        logo_frame.pack(side="left", fill="both")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        logo_path = os.path.join(script_dir, "logo.png")

        # Open and resize the image
        logo_img = Image.open(logo_path)
        logo_img = logo_img.resize((200, 200), Image.LANCZOS)  

        # Convert to Tkinter-compatible image
        logo = ImageTk.PhotoImage(logo_img)

        logo_label = tk.Label(logo_frame, image=logo, bg="white")
        logo_label.image = logo  # Prevent garbage collection
        logo_label.place(relx=0.5, rely=0.5, anchor="center")

    def clear_form(self):
        for widget in self.form_frame.winfo_children():
            widget.destroy()
    
    def clear_all(self):
        """Clear all widgets from the root window"""
        for widget in self.root.winfo_children():
            widget.destroy()

    def show_registration(self):
        self.clear_form()
        title = tk.Label(self.form_frame, text="Welcome to PayFlow", font=self.title_font, bg="#036407", fg="white")
        title.grid(row=0, column=0, columnspan=2, pady=(0, 10), sticky="w")
        subtitle = tk.Label(self.form_frame, text="Register your account", font=self.entry_font, bg="#036407", fg="white")
        subtitle.grid(row=1, column=0, columnspan=2, pady=(0, 20), sticky="w")
        fields = [
            ("First Name", 2, 0), ("Last Name", 2, 1),
            ("E-mail Address", 3, 0), ("Phone Number", 3, 1),
            ("Password", 4, 0), ("Confirm Password", 4, 1)
        ]
        self.reg_entries = {}
        self.reg_password_vars = {}
        for label, row, col in fields:
            lbl = tk.Label(self.form_frame, text=label, font=self.label_font, bg="#036407", fg="white")
            lbl.grid(row=row*2, column=col, sticky="w", padx=5, pady=(0, 2))
            show = "*" if "Password" in label else ""
            var = tk.StringVar()
            ent = tk.Entry(self.form_frame, font=self.entry_font, show=show, textvariable=var)
            ent.grid(row=row*2+1, column=col, padx=5, pady=(0, 10), ipadx=40, ipady=5)
            self.reg_entries[label] = ent
            if "Password" in label:
                self.reg_password_vars[label] = var
        
        
        # Show/Hide password toggle
        self.reg_show_password = tk.BooleanVar(value=False)
        def toggle_reg_password():
            show = "" if self.reg_show_password.get() else "*"
            self.reg_entries["Password"].config(show=show)
            self.reg_entries["Confirm Password"].config(show=show)
        show_pw_btn = tk.Checkbutton(self.form_frame, text="Show Password", variable=self.reg_show_password, command=toggle_reg_password, bg="#036407", fg="white")
        show_pw_btn.grid(row=10, column=0, sticky="w", padx=5)
        create_btn = tk.Button(self.form_frame, text="Create Account", font=self.button_font, bg="#063904", fg="white", relief="flat", padx=10, pady=5, command=self.register_user)
        create_btn.grid(row=11, column=0, columnspan=2, pady=20)
        login_label = tk.Label(self.form_frame, text="Already have an account? ", font=self.entry_font, bg="#036407", fg="white")
        login_label.grid(row=12, column=0, sticky="e")
        login_link = tk.Label(self.form_frame, text="Log In", font=self.entry_font, bg="#036407", fg="black", cursor="hand2")
        login_link.grid(row=12, column=1, sticky="w")
        login_link.bind("<Button-1>", lambda e: self.show_login())

    def show_login(self):
        self.clear_form()
        # Shadow effect (place first)
        shadow = tk.Frame(self.form_frame, bg="#b2dfdb", width=410, height=350)
        shadow.place(relx=0.5, rely=0.5, anchor="center", x=8, y=8)
        # Centered container for the form (place on top)
        container = tk.Frame(self.form_frame, bg="#fff", bd=0, relief="flat")
        container.place(relx=0.5, rely=0.5, anchor="center")
        container.lift()
        # Title
        title = tk.Label(container, text="Welcome to PayFlow", font=self.title_font, bg="#fff", fg="#036407")
        title.pack(pady=(24, 5), anchor="w", padx=32)
        subtitle = tk.Label(container, text="Log in to your account", font=self.entry_font, bg="#fff", fg="#555")
        subtitle.pack(pady=(0, 18), anchor="w", padx=32)
        # Email
        email_label = tk.Label(container, text="E-mail Address", font=self.label_font, bg="#fff", fg="#222")
        email_label.pack(anchor="w", padx=32)
        email_entry = tk.Entry(container, font=self.entry_font, width=28, relief="solid", bd=1)
        email_entry.pack(padx=32, pady=(0, 14), ipady=6)
        self.login_entries = {"E-mail Address": email_entry}
        # Password
        password_label = tk.Label(container, text="Password", font=self.label_font, bg="#fff", fg="#222")
        password_label.pack(anchor="w", padx=32)
        self.login_password_var = tk.StringVar()
        password_entry = tk.Entry(container, font=self.entry_font, show="*", textvariable=self.login_password_var, width=28, relief="solid", bd=1)
        password_entry.pack(padx=32, pady=(0, 5), ipady=6)
        self.login_entries["Password"] = password_entry
        # Show/Hide password toggle
        self.login_show_password = tk.BooleanVar(value=False)
        def toggle_login_password():
            show = "" if self.login_show_password.get() else "*"
            password_entry.config(show=show)
        show_pw_btn = tk.Checkbutton(container, text="Show Password", variable=self.login_show_password, command=toggle_login_password, bg="#fff", fg="#222", font=("Helvetica", 10), anchor="w")
        show_pw_btn.pack(anchor="w", padx=34, pady=(0, 10))
        # Login button
        login_btn = tk.Button(container, text="Log In", font=self.button_font, bg="#0A6A0E", fg="#fff", relief="flat", padx=10, pady=5, width=18, height=1, bd=0, activebackground="#036407")
        login_btn.pack(pady=(10, 10))
        login_btn.config(command=self.login_user)
        # Register link
        link_frame = tk.Frame(container, bg="#fff")
        link_frame.pack(pady=(0, 10), fill="x", padx=32)
        register_label = tk.Label(link_frame, text="Don't have an account?", font=("Helvetica", 10), bg="#fff", fg="#555")
        register_label.pack(side="left")
        register_link = tk.Label(link_frame, text="Register", font=("Helvetica", 10, "underline"), bg="#fff", fg="#036407", cursor="hand2")
        register_link.pack(side="left", padx=(4, 0))
        register_link.bind("<Button-1>", lambda e: self.show_registration())

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )


    def register_user(self):
        first_name = self.reg_entries["First Name"].get().strip()
        last_name = self.reg_entries["Last Name"].get().strip()
        email = self.reg_entries["E-mail Address"].get().strip()
        phone = self.reg_entries["Phone Number"].get().strip()
        password = self.reg_entries["Password"].get()
        confirm_password = self.reg_entries["Confirm Password"].get()
        
        # Validate fields
        if not all([first_name, last_name, email, phone, password, confirm_password]):
            messagebox.showerror("Error", "All fields are required.")
            return
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            messagebox.showerror("Error", "Invalid email address.")
            return
        if password != confirm_password:
            messagebox.showerror("Error", "Passwords do not match.")
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username=%s", (email,))
            if cursor.fetchone():
                messagebox.showerror("Error", "User already exists.")
                return
            
            # Hash password
            hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            # Insert into users table
            cursor.execute(
                "INSERT INTO users (username, password_hash, role, is_active, created_at) VALUES (%s, %s, %s, %s, NOW())",
                (email, hashed.decode('utf-8'), 'user', 1)
            )
            
            # Insert into user table (for employee linking)
            cursor.execute(
                "INSERT INTO user (username, password_hash, role, is_active, created_at) VALUES (%s, %s, %s, %s, NOW())",
                (email, hashed.decode('utf-8'), 'employee', 1)
            )
            
            # Get the user_id from the user table for employee linking
            cursor.execute("SELECT user_id FROM user WHERE username=%s", (email,))
            user_table_id = cursor.fetchone()[0]
            
            # Insert into employee table without position and department (admin will assign later)
            cursor.execute(
                "INSERT INTO employee (first_name, last_name, email, phone, hire_date, user_id, is_active) VALUES (%s, %s, %s, %s, CURDATE(), %s, 1)",
                (first_name, last_name, email, phone, user_table_id)
            )
            
            # Commit all changes
            conn.commit()
            messagebox.showinfo("Success", "Account and employee profile created successfully!\nPosition and department will be assigned by admin.")
            self.show_login()
        except Exception as e:
            # Rollback on error
            if 'conn' in locals():
                conn.rollback()
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

    def login_user(self):
        email = self.login_entries["E-mail Address"].get().strip()
        password = self.login_entries["Password"].get()
        if not email or not password:
            messagebox.showerror("Error", "Please enter both email and password.")
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            # 1. Check 'user' table for admin
            cursor.execute("SELECT password_hash, role, is_active FROM user WHERE username=%s AND role='admin'", (email,))
            row = cursor.fetchone()
            if row:
                password_hash, role, is_active = row
                if not is_active:
                    messagebox.showerror("Error", "Admin account is inactive.")
                    return
                if bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8')):
                    messagebox.showinfo("Success", f"Login successful!\nRole: {role}")
                    self.clear_all()
                    dashboard = Dashboard(self.root, username=email, role=role)
                    dashboard.show()
                    return
                else:
                    messagebox.showerror("Error", "Invalid credentials.")
                    return
            # 2. Check 'users' table for all other users (including non-admins)
            cursor.execute("SELECT password_hash, role, is_active FROM users WHERE username=%s", (email,))
            row = cursor.fetchone()
            if row:
                password_hash, role, is_active = row
                if not is_active:
                    messagebox.showerror("Error", "Account is inactive.")
                    return
                if bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8')):
                    # Update last_login
                    cursor.execute("UPDATE users SET last_login=NOW() WHERE username=%s", (email,))
                    conn.commit()
                    messagebox.showinfo("Success", f"Login successful!\nRole: {role}")
                    self.clear_all()
                    if role == "user":
                        EmpDashboard(self.root, username=email).show()
                    else:
                        dashboard = Dashboard(self.root, username=email, role=role)
                        dashboard.show()
                else:
                    messagebox.showerror("Error", "Invalid credentials.")
            else:
                messagebox.showerror("Error", "Invalid credentials.")
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

if __name__ == "__main__":
    root = tk.Tk()
    app = PayFlowApp(root)
    root.mainloop() 