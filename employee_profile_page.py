import tkinter as tk
from tkinter import font, messagebox
import mysql.connector

class EmployeeProfilePage:
    def __init__(self, root, username=None):
        self.root = root
        self.username = username
        self.root.title("Employee Profile - PayFlow")
        self.root.geometry("400x480")
        self.title_font = font.Font(family="Helvetica", size=18, weight="bold")
        self.label_font = font.Font(family="Helvetica", size=12, weight="bold")
        self.value_font = font.Font(family="Helvetica", size=11)
        self.profile = self.load_user_profile()
        self.create_widgets()

    def connect_db(self):
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )

    def load_user_profile(self):
        """Load user profile data from database"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Get employee information
            cursor.execute("""
                SELECT e.first_name, e.last_name, e.email, e.phone, jp.title
                FROM employee e
                LEFT JOIN user u ON e.user_id = u.user_id
                LEFT JOIN job_position jp ON e.position_id = jp.position_id
                WHERE u.username = %s
            """, (self.username,))
            
            result = cursor.fetchone()
            if result:
                first_name, last_name, email, phone, position = result
                return {
                    "first_name": first_name or "",
                    "last_name": last_name or "",
                    "email": email or self.username,
                    "phone": phone or "",
                    "position": position or "Not assigned"
                }
            else:
                # Fallback if no employee record found
                return {
                    "first_name": "",
                    "last_name": "",
                    "email": self.username,
                    "phone": "",
                    "position": "Not assigned"
                }
        except Exception as e:
            print(f"Error loading profile: {e}")
            return {
                "first_name": "",
                "last_name": "",
                "email": self.username,
                "phone": "",
                "position": "Not assigned"
            }
        finally:
            if 'conn' in locals():
                conn.close()

    def create_widgets(self):

        # Title
        title = tk.Label(self.root, text="Profile", font=self.title_font, bg="#f5f5f5", fg="#036407")
        title.pack(pady=(18, 8))

        # Personal Info Frame
        info_frame = tk.LabelFrame(self.root, text="Personal Info", font=self.label_font, padx=10, pady=12)
        info_frame.pack(padx=24, pady=(10, 8), anchor="n")

        # First Name
        tk.Label(info_frame, text="First Name:", font=self.label_font).grid(row=0, column=0, sticky="w")
        self.first_name_var = tk.StringVar(value=self.profile["first_name"])
        first_name_entry = tk.Entry(info_frame, textvariable=self.first_name_var, font=self.value_font)
        first_name_entry.grid(row=0, column=1, pady=4, sticky="ew")

        # Last Name
        tk.Label(info_frame, text="Last Name:", font=self.label_font).grid(row=1, column=0, sticky="w")
        self.last_name_var = tk.StringVar(value=self.profile["last_name"])
        last_name_entry = tk.Entry(info_frame, textvariable=self.last_name_var, font=self.value_font)
        last_name_entry.grid(row=1, column=1, pady=4, sticky="ew")

        # Email
        tk.Label(info_frame, text="Email:", font=self.label_font).grid(row=2, column=0, sticky="w")
        self.email_var = tk.StringVar(value=self.profile["email"])
        email_entry = tk.Entry(info_frame, textvariable=self.email_var, font=self.value_font)
        email_entry.grid(row=2, column=1, pady=4, sticky="ew")

        # Phone
        tk.Label(info_frame, text="Phone:", font=self.label_font).grid(row=3, column=0, sticky="w")
        self.phone_var = tk.StringVar(value=self.profile["phone"])
        phone_entry = tk.Entry(info_frame, textvariable=self.phone_var, font=self.value_font)
        phone_entry.grid(row=3, column=1, pady=4, sticky="ew")

        # Password
        tk.Label(info_frame, text="New Password:", font=self.label_font).grid(row=4, column=0, sticky="w")
        self.password_var = tk.StringVar()
        password_entry = tk.Entry(info_frame, textvariable=self.password_var, font=self.value_font, show="*")
        password_entry.grid(row=4, column=1, pady=4, sticky="ew")

        tk.Label(info_frame, text="Confirm Password:", font=self.label_font).grid(row=5, column=0, sticky="w")
        self.confirm_password_var = tk.StringVar()
        confirm_password_entry = tk.Entry(info_frame, textvariable=self.confirm_password_var, font=self.value_font, show="*")
        confirm_password_entry.grid(row=5, column=1, pady=4, sticky="ew")

        # Update Button
        update_btn = tk.Button(info_frame, text="Update Info", font=self.label_font, bg="#036407", fg="#fff", command=self.update_info)
        update_btn.grid(row=6, column=0, columnspan=2, pady=(10, 0))

        # Employment Details Frame
        emp_frame = tk.LabelFrame(self.root, text="Employment Details", font=self.label_font, padx=16, pady=12)
        emp_frame.pack(padx=24, pady=(10, 8), anchor="n")

        tk.Label(emp_frame, text="Position:", font=self.label_font).grid(row=0, column=0, sticky="w")
        tk.Label(emp_frame, text=self.profile["position"], font=self.value_font, fg="#222").grid(row=0, column=1, sticky="w")

    def update_info(self):
        first_name = self.first_name_var.get().strip()
        last_name = self.last_name_var.get().strip()
        email = self.email_var.get().strip()
        phone = self.phone_var.get().strip()
        password = self.password_var.get()
        confirm_password = self.confirm_password_var.get()
        
        if not all([first_name, last_name, email, phone]):
            messagebox.showerror("Error", "All fields are required.")
            return
            
        if password or confirm_password:
            if password != confirm_password:
                messagebox.showerror("Error", "Passwords do not match.")
                return
            if len(password) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters.")
                return
        
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Update employee information
            cursor.execute("""
                UPDATE employee e
                JOIN user u ON e.user_id = u.user_id
                SET e.first_name = %s, e.last_name = %s, e.email = %s, e.phone = %s
                WHERE u.username = %s
            """, (first_name, last_name, email, phone, self.username))
            
            # Update password if provided
            if password:
                import bcrypt
                hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
                cursor.execute("""
                    UPDATE users SET password_hash = %s WHERE username = %s
                """, (hashed.decode('utf-8'), self.username))
                cursor.execute("""
                    UPDATE user SET password_hash = %s WHERE username = %s
                """, (hashed.decode('utf-8'), self.username))
            
            conn.commit()
            messagebox.showinfo("Success", "Profile updated successfully!")
            self.password_var.set("")
            self.confirm_password_var.set("")
            
            # Update local profile
            self.profile["first_name"] = first_name
            self.profile["last_name"] = last_name
            self.profile["email"] = email
            self.profile["phone"] = phone
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to update profile: {str(e)}")
        finally:
            if 'conn' in locals():
                conn.close()

if __name__ == "__main__":
    root = tk.Tk()
    app = EmployeeProfilePage(root)
    root.mainloop() 