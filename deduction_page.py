import tkinter as tk
from tkinter import messagebox, ttk
import mysql.connector
from sidebar import Sidebar

class DeductionPage:
    def __init__(self, root, username="Admin User", role="user"):
        self.root = root
        self.username = username
        self.role = role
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
        Sidebar(self.root, self.username, role=self.role, active_page="Deduction")
        main_frame = tk.Frame(self.root, bg="#ededed")
        main_frame.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        header = tk.Frame(main_frame, bg="#fff", height=60)
        header.pack(fill="x")
        tk.Label(header, text="Home > Deduction", font=("Helvetica", 13), bg="#fff").pack(side="left", padx=30)
        tk.Label(header, text=self.username, font=("Helvetica", 13), bg="#fff").pack(side="right", padx=30)
        controls = tk.Frame(main_frame, bg="#fff")
        controls.pack(fill="x", padx=30, pady=(20, 0))
        new_btn = tk.Button(controls, text="+ New", font=("Helvetica", 13, "bold"), bg="#036407", fg="#fff", relief="flat", padx=20, pady=5, command=self.add_deduction_popup)
        new_btn.pack(side="left", padx=(0, 10))
        # Search bar
        tk.Label(controls, text="Search:", font=("Helvetica", 12), bg="#fff").pack(side="left", padx=(10, 2))
        search_entry = tk.Entry(controls, textvariable=self.search_var, font=("Helvetica", 12), width=20)
        search_entry.pack(side="left", padx=(0, 10))
        self.search_var.trace_add('write', lambda *args: self._on_search())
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
        records = self._get_filtered_deductions()
        max_page = max(1, (len(records) - 1) // self.rows_per_page + 1)
        if self.current_page < max_page:
            self.current_page += 1
            self.refresh_table()

    def _get_filtered_deductions(self):
        records = self.fetch_deductions()
        query = self.search_var.get().lower()
        if query:
            records = [r for r in records if query in str(r[1]).lower()]
        return records

    def refresh_table(self):
        for widget in self.table_frame.winfo_children():
            widget.destroy()
        columns = ["ID", "Name", "Percentage", "Description", "Tools"]
        for i, col in enumerate(columns):
            tk.Label(self.table_frame, text=col, font=("Helvetica", 13, "bold"), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=0, column=i, sticky="nsew")
        records = self._get_filtered_deductions()
        start = (self.current_page - 1) * self.rows_per_page
        end = start + self.rows_per_page
        page_records = records[start:end]
        for r, d in enumerate(page_records, 1):
            for c, val in enumerate(d):
                tk.Label(self.table_frame, text=val, font=("Helvetica", 12), bg="#fff", borderwidth=1, relief="solid", width=16).grid(row=r, column=c, sticky="nsew")
            btn_frame = tk.Frame(self.table_frame, bg="#fff")
            btn_frame.grid(row=r, column=4, sticky="nsew", padx=(0, 5), pady=2)
            edit_btn = tk.Button(btn_frame, text="🖉", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", relief="flat", width=3, command=lambda d=d: self.edit_deduction_popup(d))
            edit_btn.pack(side="left", padx=(0, 5))
            self._add_tooltip(edit_btn, "Edit")
            del_btn = tk.Button(btn_frame, text="✖", font=("Helvetica", 12, "bold"), bg="#f44336", fg="#fff", relief="flat", width=3, command=lambda d=d: self.delete_deduction(d[0]))
            del_btn.pack(side="left")
            self._add_tooltip(del_btn, "Delete")
        # Update pagination label
        total = len(records)
        max_page = max(1, (total - 1) // self.rows_per_page + 1)
        self.page_label.config(text=f"Page {self.current_page} of {max_page}")
        self.prev_btn.config(state=tk.NORMAL if self.current_page > 1 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if self.current_page < max_page else tk.DISABLED)

    def fetch_deductions(self):
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT deduction_id, name, percentage, description FROM deduction")
            deductions = cursor.fetchall()
            return deductions
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
            return []
        finally:
            if 'conn' in locals():
                conn.close()

    def add_deduction_popup(self):
        popup = tk.Toplevel(self.root)
        popup.title("Add Deduction")
        popup.geometry("350x300")
        tk.Label(popup, text="Name", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        name_entry = tk.Entry(popup, font=("Helvetica", 12))
        name_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Percentage (%)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        perc_entry = tk.Entry(popup, font=("Helvetica", 12))
        perc_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Description", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        desc_entry = tk.Entry(popup, font=("Helvetica", 12))
        desc_entry.pack(fill="x", padx=20)
        def submit():
            name = name_entry.get()
            perc = perc_entry.get()
            desc = desc_entry.get()
            if not name or not perc:
                messagebox.showerror("Error", "Name and Percentage are required.", parent=popup)
                return
            # Duplicate validation
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM deduction WHERE name=%s", (name,))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Error", "A deduction with this name already exists.", parent=popup)
                    conn.close()
                    return
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
                return
            try:
                perc_val = float(perc)
            except ValueError:
                messagebox.showerror("Error", "Percentage must be a number.", parent=popup)
                return
            try:
                cursor.execute("INSERT INTO deduction (name, percentage, description) VALUES (%s, %s, %s)", (name, perc_val, desc))
                conn.commit()
                messagebox.showinfo("Success", "Deduction added successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Add", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def edit_deduction_popup(self, deduction):
        popup = tk.Toplevel(self.root)
        popup.title("Edit Deduction")
        popup.geometry("350x300")
        tk.Label(popup, text="Name", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(20, 0))
        name_entry = tk.Entry(popup, font=("Helvetica", 12))
        name_entry.insert(0, deduction[1])
        name_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Percentage (%)", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        perc_entry = tk.Entry(popup, font=("Helvetica", 12))
        perc_entry.insert(0, str(deduction[2]))
        perc_entry.pack(fill="x", padx=20)
        tk.Label(popup, text="Description", font=("Helvetica", 12)).pack(anchor="w", padx=20, pady=(10, 0))
        desc_entry = tk.Entry(popup, font=("Helvetica", 12))
        desc_entry.insert(0, deduction[3])
        desc_entry.pack(fill="x", padx=20)
        def submit():
            name = name_entry.get()
            perc = perc_entry.get()
            desc = desc_entry.get()
            if not name or not perc:
                messagebox.showerror("Error", "Name and Percentage are required.", parent=popup)
                return
            # Duplicate validation (exclude current id)
            try:
                conn = self.connect_db()
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM deduction WHERE name=%s AND deduction_id!=%s", (name, deduction[0]))
                if cursor.fetchone()[0] > 0:
                    messagebox.showerror("Error", "A deduction with this name already exists.", parent=popup)
                    conn.close()
                    return
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
                return
            try:
                perc_val = float(perc)
            except ValueError:
                messagebox.showerror("Error", "Percentage must be a number.", parent=popup)
                return
            try:
                cursor.execute("UPDATE deduction SET name=%s, percentage=%s, description=%s WHERE deduction_id=%s", (name, perc_val, desc, deduction[0]))
                conn.commit()
                messagebox.showinfo("Success", "Deduction updated successfully!", parent=popup)
                popup.destroy()
                self.refresh_table()
            except Exception as e:
                messagebox.showerror("Database Error", str(e), parent=popup)
            finally:
                if 'conn' in locals():
                    conn.close()
        tk.Button(popup, text="Save", font=("Helvetica", 12, "bold"), bg="#036407", fg="#fff", command=submit).pack(pady=20)

    def delete_deduction(self, deduction_id):
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this deduction?"):
            return
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM deduction WHERE deduction_id=%s", (deduction_id,))
            conn.commit()
            messagebox.showinfo("Success", "Deduction deleted successfully!")
            self.refresh_table()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))
        finally:
            if 'conn' in locals():
                conn.close()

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