import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector
from datetime import datetime
import bcrypt
import re

class UserPage:
    def __init__(self, root, username):
        self.root = root
        self.username = username
        self.create_page()

    def create_page(self):
        # Main container
        self.container = tk.Frame(self.root, bg="#f0f0f0")
        self.container.place(x=220, y=0, relwidth=0.85, relheight=1)

        # Header
        header = tk.Frame(self.container, bg="#fff", height=60)
        header.pack(fill="x", padx=20, pady=20)
        
        title = tk.Label(
            header,
            text="User Management",
            font=("Helvetica", 24, "bold"),
            bg="#fff"
        )
        title.pack(side="left", padx=20)

        # Add User Button
        add_btn = tk.Button(
            header,
            text="Add User",
            font=("Helvetica", 12, "bold"),
            bg="#036407",
            fg="#fff",
            relief="flat",
            padx=20,
            command=self.show_add_user_dialog
        )
        add_btn.pack(side="right", padx=20)

        # Users Table
        self.create_users_table()

    def create_users_table(self):
        # Table Frame
        table_frame = tk.Frame(self.container, bg="#fff")
        table_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Create Treeview
        columns = ("ID", "Username", "Role", "Created At", "Last Login", "Active")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        
        # Set column headings
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120)

        # Add scrollbar
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack elements
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Load users
        self.load_users()

    def load_users(self):
        try:
            conn = mysql.connector.connect(
                host="localhost",
                user="root",
                password="",
                database="payroll"
            )
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, username, role, created_at, last_login, is_active 
                FROM users 
                ORDER BY id DESC
            """)
            
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Insert new data
            for row in cursor.fetchall():
                display_row = list(row)
                display_row[5] = "Yes" if display_row[5] else "No"
                self.tree.insert("", "end", values=display_row)
                
        except mysql.connector.Error as err:
            messagebox.showerror("Error", f"Failed to load users: {err}")
        finally:
            if 'conn' in locals():
                conn.close()

    def show_add_user_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add New User")
        dialog.geometry("400x350")
        dialog.configure(bg="#fff")
        
        # Center the dialog
        dialog.transient(self.root)
        dialog.grab_set()
        
        # Form fields
        tk.Label(dialog, text="Username (Email):", bg="#fff").pack(pady=(20,5))
        username_entry = tk.Entry(dialog, width=30)
        username_entry.pack()
        
        tk.Label(dialog, text="Password:", bg="#fff").pack(pady=(10,5))
        password_entry = tk.Entry(dialog, width=30, show="*")
        password_entry.pack()
        
        tk.Label(dialog, text="Role:", bg="#fff").pack(pady=(10,5))
        role_var = tk.StringVar(value="user")
        role_frame = tk.Frame(dialog, bg="#fff")
        role_frame.pack()
        # Role radio buttons
        roles = [("Admin", "admin"), ("Staff", "staff"), ("User", "user")]
        for text, value in roles:
            tk.Radiobutton(
                role_frame,
                text=text,
                variable=role_var,
                value=value,
                bg="#fff"
            ).pack(side="left", padx=10)
        
        is_active_var = tk.BooleanVar(value=True)
        tk.Checkbutton(dialog, text="Active", variable=is_active_var, bg="#fff").pack(pady=(10,5))
        
        # Show/Hide password toggle
        show_password_var = tk.BooleanVar(value=False)
        def toggle_password():
            password_entry.config(show="" if show_password_var.get() else "*")
        tk.Checkbutton(dialog, text="Show Password", variable=show_password_var, command=toggle_password, bg="#fff").pack()
        
        def save_user():
            username = username_entry.get().strip()
            password = password_entry.get()
            role = role_var.get()
            is_active = is_active_var.get()
            if not username or not password:
                messagebox.showerror("Error", "Please fill in all fields")
                return
            if not re.match(r"[^@]+@[^@]+\.[^@]+", username):
                messagebox.showerror("Error", "Invalid email address.")
                return
            try:
                conn = mysql.connector.connect(
                    host="localhost",
                    user="root",
                    password="",
                    database="payroll"
                )
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM users WHERE username=%s", (username,))
                if cursor.fetchone():
                    messagebox.showerror("Error", "User already exists.")
                    return
                hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
                cursor.execute(
                    "INSERT INTO users (username, password_hash, role, is_active, created_at) VALUES (%s, %s, %s, %s, NOW())",
                    (username, hashed.decode('utf-8'), role, is_active)
                )
                conn.commit()
                messagebox.showinfo("Success", "User added successfully")
                dialog.destroy()
                self.load_users()
                
            except mysql.connector.Error as err:
                messagebox.showerror("Error", f"Failed to add user: {err}")
            finally:
                if 'conn' in locals():
                    conn.close()
        
        # Save button
        save_btn = tk.Button(
            dialog,
            text="Save",
            font=("Helvetica", 12, "bold"),
            bg="#036407",
            fg="#fff",
            relief="flat",
            padx=20,
            command=save_user
        )
        save_btn.pack(pady=20)

    def show(self):
        self.container.lift() 