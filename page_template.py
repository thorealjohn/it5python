import tkinter as tk
from tkinter import ttk
from sidebar import Sidebar
import mysql.connector
from datetime import datetime

class PageTemplate:
    """
    Standard template for all PayFlow pages to ensure consistency
    """
    def __init__(self, root, username="Admin User", role="user", page_title="Page"):
        self.root = root
        self.username = username
        self.role = role
        self.page_title = page_title
        self.current_page = 1
        self.rows_per_page = 10
        self.search_var = tk.StringVar()
        
        # Main components
        self.sidebar = None
        self.main_canvas = None
        self.main_frame = None
        self.scrollbar = None
        self.header_frame = None
        self.content_frame = None
        
    def connect_db(self):
        """Standard database connection"""
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="",  # Set your MySQL root password here
            database="payroll"
        )
    
    def create_standard_layout(self, active_page="Dashboard"):
        """Create the standard page layout with sidebar and main content area"""
        # Clear all widgets in root
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Create sidebar
        self.sidebar = Sidebar(self.root, self.username, role=self.role, 
                             active_page=active_page, on_logout=self.logout)
        
        # Create main content area with scrollable canvas
        self.main_canvas = tk.Canvas(self.root, bg="#f8f9fa")
        self.main_canvas.place(x=220, y=0, relwidth=0.85, relheight=1, anchor="nw")
        
        # Create scrollbar
        self.scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=self.main_canvas.yview)
        self.scrollbar.place(x=self.root.winfo_width()-20, y=0, relheight=1)
        self.main_canvas.configure(yscrollcommand=self.scrollbar.set)
        
        # Main frame inside canvas
        self.main_frame = tk.Frame(self.main_canvas, bg="#f8f9fa")
        self.main_canvas.create_window((0, 0), window=self.main_frame, anchor="nw")
        
        # Configure scrolling
        def configure_scroll_region(event=None):
            self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
        
        self.main_frame.bind("<Configure>", configure_scroll_region)
        self.main_canvas.bind("<MouseWheel>", lambda e: self.main_canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        return self.main_frame
    
    def create_header(self, title, subtitle="", show_search=True, show_actions=True):
        """Create a standard header for the page"""
        self.header_frame = tk.Frame(self.main_frame, bg="#fff", height=80, relief="solid", bd=1)
        self.header_frame.pack(fill="x", padx=20, pady=20)
        self.header_frame.pack_propagate(False)
        
        # Left side: Title and subtitle
        title_frame = tk.Frame(self.header_frame, bg="#fff")
        title_frame.pack(side="left", padx=30, pady=20)
        
        title_label = tk.Label(title_frame, text=title, font=("Helvetica", 20, "bold"), 
                             bg="#fff", fg="#036407")
        title_label.pack(anchor="w")
        
        if subtitle:
            subtitle_label = tk.Label(title_frame, text=subtitle, font=("Helvetica", 12), 
                                   bg="#fff", fg="#666")
            subtitle_label.pack(anchor="w", pady=(5, 0))
        
        # Right side: Search and actions
        right_frame = tk.Frame(self.header_frame, bg="#fff")
        right_frame.pack(side="right", padx=30, pady=20)
        
        if show_search:
            search_frame = tk.Frame(right_frame, bg="#fff")
            search_frame.pack(side="right", padx=(0, 20))
            
            search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
                                  font=("Helvetica", 12), width=25, relief="solid", bd=1)
            search_entry.pack(side="left", padx=(0, 5))
            
            search_btn = tk.Button(search_frame, text="🔍", font=("Helvetica", 12), 
                                 bg="#036407", fg="#fff", relief="flat", width=3)
            search_btn.pack(side="left")
        
        if show_actions:
            actions_frame = tk.Frame(right_frame, bg="#fff")
            actions_frame.pack(side="right")
            
            # Add new button (can be overridden by subclasses)
            new_btn = tk.Button(actions_frame, text="+ New", font=("Helvetica", 12, "bold"), 
                              bg="#036407", fg="#fff", relief="flat", padx=15, pady=8,
                              command=self.add_new_item)
            new_btn.pack(side="left", padx=(0, 10))
        
        return self.header_frame
    
    def create_content_area(self):
        """Create the main content area"""
        self.content_frame = tk.Frame(self.main_frame, bg="#f8f9fa")
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        return self.content_frame
    
    def create_table_container(self, parent):
        """Create a standard table container with scrollbar"""
        table_container = tk.Frame(parent, bg="#fff", relief="solid", bd=1)
        table_container.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Create canvas and scrollbar for scrollable table
        canvas = tk.Canvas(table_container, bg="#fff")
        scrollbar = ttk.Scrollbar(table_container, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#fff")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Bind mousewheel to canvas
        canvas.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        
        return scrollable_frame, canvas, scrollbar
    
    def create_pagination(self, parent, total_records, current_page, rows_per_page):
        """Create standard pagination controls"""
        pag_frame = tk.Frame(parent, bg="#fff")
        pag_frame.pack(fill="x", padx=20, pady=(0, 10))
        
        max_page = max(1, (total_records - 1) // rows_per_page + 1)
        
        # Previous button
        prev_btn = tk.Button(pag_frame, text="Previous", font=("Helvetica", 11), 
                           command=self.prev_page, state=tk.NORMAL if current_page > 1 else tk.DISABLED)
        prev_btn.pack(side="left")
        
        # Page info
        page_label = tk.Label(pag_frame, text=f"Page {current_page} of {max_page}", 
                            font=("Helvetica", 11), bg="#fff")
        page_label.pack(side="left", padx=10)
        
        # Next button
        next_btn = tk.Button(pag_frame, text="Next", font=("Helvetica", 11), 
                           command=self.next_page, state=tk.NORMAL if current_page < max_page else tk.DISABLED)
        next_btn.pack(side="left")
        
        return pag_frame
    
    def create_metric_card(self, parent, title, value, icon, color="#036407", bg_color="#fff"):
        """Create a styled metric card"""
        card = tk.Frame(parent, bg=bg_color, relief="solid", bd=1, padx=15, pady=10)
        
        # Icon and title
        header_frame = tk.Frame(card, bg=bg_color)
        header_frame.pack(fill="x")
        
        tk.Label(header_frame, text=icon, font=("Helvetica", 16), bg=bg_color).pack(side="left")
        tk.Label(header_frame, text=title, font=("Helvetica", 10), bg=bg_color, fg="#666").pack(side="left", padx=(5, 0))
        
        # Value
        tk.Label(card, text=str(value), font=("Helvetica", 18, "bold"), bg=bg_color, fg=color).pack(anchor="w")
        
        return card
    
    def create_info_panel(self, parent, title, items, bg_color="#fff"):
        """Create an information panel with title and list of items"""
        panel = tk.LabelFrame(parent, text=title, font=("Helvetica", 12, "bold"), 
                            bg=bg_color, fg="#333", relief="solid", bd=1, padx=15, pady=15)
        
        for item in items:
            if isinstance(item, tuple) and len(item) == 2:
                # Icon and text
                item_frame = tk.Frame(panel, bg=bg_color)
                item_frame.pack(fill="x", pady=2)
                tk.Label(item_frame, text=item[0], font=("Helvetica", 12), bg=bg_color).pack(side="left")
                tk.Label(item_frame, text=item[1], font=("Helvetica", 10), bg=bg_color, fg="#666").pack(side="left", padx=(5, 0))
            else:
                # Simple text
                tk.Label(panel, text=f"• {item}", font=("Helvetica", 10), 
                        bg=bg_color, fg="#666", anchor="w").pack(anchor="w", pady=2)
        
        return panel
    
    def create_action_buttons(self, parent, actions):
        """Create a row of action buttons"""
        actions_frame = tk.Frame(parent, bg="#036407", height=50)
        actions_frame.pack(fill="x", padx=20, pady=(0, 20))
        actions_frame.pack_propagate(False)
        
        tk.Label(actions_frame, text="Quick Actions:", font=("Helvetica", 12, "bold"), 
                bg="#036407", fg="#fff").pack(side="left", padx=20, pady=15)
        
        for text, command, color in actions:
            btn = tk.Button(actions_frame, text=text, font=("Helvetica", 11), 
                          bg="#fff", fg=color, relief="flat", padx=15, pady=8, command=command)
            btn.pack(side="left", padx=5, pady=15)
    
    def create_standard_table(self, parent, columns, data, actions=None):
        """Create a standard table with columns and data"""
        table_frame, canvas, scrollbar = self.create_table_container(parent)
        
        # Create table headers
        for i, col in enumerate(columns):
            header = tk.Label(table_frame, text=col, font=("Helvetica", 12, "bold"), 
                            bg="#036407", fg="#fff", relief="solid", bd=1, width=15)
            header.grid(row=0, column=i, sticky="nsew", padx=1, pady=1)
        
        # Create table rows
        for r, row_data in enumerate(data, 1):
            for c, val in enumerate(row_data):
                cell = tk.Label(table_frame, text=str(val), font=("Helvetica", 11), 
                              bg="#fff", relief="solid", bd=1, width=15, anchor="w")
                cell.grid(row=r, column=c, sticky="nsew", padx=1, pady=1)
            
            # Add action buttons if provided
            if actions:
                action_frame = tk.Frame(table_frame, bg="#fff")
                action_frame.grid(row=r, column=len(columns), sticky="nsew", padx=1, pady=1)
                
                for action_text, action_command in actions:
                    btn = tk.Button(action_frame, text=action_text, font=("Helvetica", 10), 
                                  bg="#036407", fg="#fff", relief="flat", padx=5, pady=2,
                                  command=action_command)
                    btn.pack(side="left", padx=2)
        
        return table_frame
    
    def update_scroll_region(self):
        """Update the scroll region for the main canvas"""
        if self.main_canvas:
            self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all"))
    
    # Abstract methods to be implemented by subclasses
    def add_new_item(self):
        """Override this method to implement add new functionality"""
        pass
    
    def prev_page(self):
        """Override this method to implement previous page functionality"""
        pass
    
    def next_page(self):
        """Override this method to implement next page functionality"""
        pass
    
    def logout(self):
        """Standard logout functionality"""
        from payflow_gui import PayFlowApp
        for widget in self.root.winfo_children():
            widget.destroy()
        app = PayFlowApp(self.root)
