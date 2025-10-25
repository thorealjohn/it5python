import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from sidebar import Sidebar

class PositionPage:
    def __init__(self, root, username="Admin User", role="user", on_position_added=None):
        self.root = root
        self.username = username
        self.role = role
        self.on_position_added = on_position_added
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
        sidebar = Sidebar(self.root, self.username, role=self.role, active_page="Position", on_logout=self.logout)
        # Main content
        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        # Header
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Position", font=("Helvetica", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Helvetica", 13), bg="#fff").pack(side="right", padx=30)
        # Controls
        controls = tk.Frame(main_frame, bg="#fff")
        controls.pack(fill="x", padx=30, pady=(20, 0))
        new_btn = tk.Button(controls, text="+ New", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=self.add_position_popup)
        new_btn.pack(side="left", padx=(0, 10))
        # Search bar
        tk.Label(controls, text="Search:", font=("Helvetica", 12), bg="#fff").pack(side="left", padx=(10, 2))
        search_entry = tk.Entry(controls, textvariable=self.search_var, font=("Helvetica", 12), width=20)
        search_entry.pack(side="left", padx=(0, 10))
        self.search_var.trace_add('write', lambda *args: self._on_search())
        # Table
        self.table_frame = tk.Frame(main_frame, bg="#fff")
        self.table_frame.pack(fill="both", expand=True, padx=30, pady=20)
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

    def _on_search(self):
        self.current_page = 1
        self.refresh_table()

    def prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.refresh_table()

    def next_page(self):
        records = self._get_filtered_positions()
        max_page = max(1, (len(records) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_positions(self):
        records = self.fetch_positions()
        query = self.search_var.get().lower()
        if query:
            records = [r for r in records if query in str(r[1]).lower()]
        return records

    def refresh_table(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        columns = ["ID", "Title", "Base Salary", "Tools"]
        for i, col in enumerate(columns):
            tk.Label(self.table_frame, text=col, font=("Helvetica", 13, "bold"), bg="#fff", borderwidth=1, relief="solid", width=18).grid(row=0, column=i, sticky="nsew")
        records = self._get_filtered_positions()
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_records = records[start:end]
        for r, pos in enumerate(page_records, 1):
            for c, val in enumerate(pos):
                tk.Label(self.table_frame, text=val, font=("Helvetica", 12), bg="#fff", borderwidth=1, relief="solid", width=18).grid(row=r, column=c, sticky="nsew")
            btn_frame = tk.Frame(self.table_frame, bg="#fff")
            btn_frame.grid(row=r, column=3, sticky="nsew", padx=(0, 5), pady=2)
            edit_btn = tk.Button(btn_frame, text="🖉", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", relief="flat", width=3, command=lambda p=pos: self.edit_position_popup(p))
            edit_btn.pack(side="left", padx=(0, 5))
            self._add_tooltip(edit_btn, "Edit")
            del_btn = tk.Button(btn_frame, text="✖", font=("Helvetica", 12, "bold"), bg="#f44336", fg="#fff", relief="flat", width=3, command=lambda p=pos: self.delete_position(p[0]))
            del_btn.pack(side="left")
            self._add_tooltip(del_btn, "Delete")
        # Update pagination label
        total = len(records)
        max_page = max(1, (total - 1) // self.rows_per_page + 1)
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def fetch_positions(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT position_id, title, base_salary FROM job_position")
            positions = cursor.fetchall()
            return positions
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def add_position_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Add Position")
        popup.geometry("350x250")
        tk.Label(popup, text="Title", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        title_entry = tk.Entry(popup, font=("Helvetica", 12))
        title_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Base Salary", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        salary_entry = tk.Entry(popup, font=("Helvetica", 12))
        salary_entry.pack(fill="x", padx=20)
        def submit():
            title = title_entry.get()
            salary = salary_entry.get()
            if not title or not salary:
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return
            # Duplicate validation
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM job_position WHERE title=%s", (title,))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Error", "A position with this title already exists.", parent=popup)
                    conn.close()
                    return
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
                return
            try:
                salary_val = float(salary)
            except ValueError:
                messagebox.showerror("Error", "Base Salary must be a number.", parent=popup)
                return
            try:
                cursor.execute("INSERT INTO job_position (title, base_salary) VALUES (%s, %s)", (title, salary_val))
                conn.commit()
                messagebox.showinfo("Success", "Position added successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
                if self.on_position_added:
                    self.on_position_added()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Add", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def edit_position_popup(self, pos):
        popup = tk.Toplevel(self.root)
        popup.title("Edit Position")
        popup.geometry("350x250")
        tk.Label(popup, text="Title", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        title_entry = tk.Entry(popup, font=("Helvetica", 12))
        title_entry.insert(0, pos[1])
        title_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Base Salary", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        salary_entry = tk.Entry(popup, font=("Helvetica", 12))
        salary_entry.insert(0, str(pos[2]))
        salary_entry.pack(fill="x", padx=20)
        def submit():
            title = title_entry.get()
            salary = salary_entry.get()
            if not title or not salary:
                messagebox.showerror("Error", "All fields are required.", parent=popup)
                return
            # Duplicate validation (exclude current id)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM job_position WHERE title=%s AND position_id!=%s", (title, pos[0]))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Error", "A position with this title already exists.", parent=popup)
                    conn.close()
                    return
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
                return
            try:
                salary_val = float(salary)
            except ValueError:
                messagebox.showerror("Error", "Base Salary must be a number.", parent=popup)
                return
            try:
                cursor.execute("UPDATE job_position SET title=%s, base_salary=%s WHERE position_id=%s", (title, salary_val, pos[0]))
                conn.commit()
                messagebox.showinfo("Success", "Position updated successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
                if self.on_position_added:
                    self.on_position_added()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Save", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def delete_position(self, position_id):
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this position?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM job_position WHERE position_id=%s", (position_id,))
            conn.commit()
            messagebox.showinfo("Success", "Position deleted successfully!")
            self.refresh_table()
            if self.on_position_added:
                self.on_position_added()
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
            x = widget.winfo_rootx() + 30
            y = widget.winfo_rooty() + 20
            tooltip.geometry(f"+{x}+{y}")
            tooltip.deiconify()
        def leave(event):
            tooltip.withdraw()
        widget.bind("<Enter>", enter)
        widget.bind("<Leave>", leave) 