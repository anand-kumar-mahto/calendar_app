import tkinter as tk
import tkinter.ttk as ttk
import calendar
import datetime
import tkinter.filedialog as filedialog
import csv
import tkinter.messagebox as mb
from dateutil.relativedelta import relativedelta
import uuid
import json
import winsound
import os
from tkinter import colorchooser
import threading
import time
from collections import defaultdict

# Try to import plyer for notifications, but handle if not available
# Note: This will show a warning in linters if plyer is not installed, but that's okay
# Users can install it with: pip install plyer
try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    notification = None


class EnhancedCalendarApp:
    def __init__(self, root):
        self.root = root
        self.root.title(" Calendar and Reminder Application")
        self.root.geometry("1200x700")
        self.root.minsize(1000, 600)

        # Theme setup
        self.current_theme = 'light'
        self.setup_themes()

        # Configure root window for better resizing
        self.root.grid_columnconfigure(0, weight=0)  # Sidebar
        self.root.grid_columnconfigure(1, weight=1)  # Calendar
        self.root.grid_columnconfigure(2, weight=1)  # Reminders
        self.root.grid_rowconfigure(0, weight=1)

        # Data structures
        self.year = datetime.datetime.now().year
        self.month = datetime.datetime.now().month
        self.reminders = {}
        self.current_date = datetime.datetime.now().strftime("%Y-%m-%d")
        self.editing_reminder_id = None

        # Create UI components
        self.create_sidebar()
        self.create_calendar_section()
        self.create_reminder_section()
        self.create_menu()
        self.create_status_bar()
        
        # Bind keyboard shortcuts
        self.bind_keyboard_shortcuts()

        # Load data and initialize
        self.load_reminders()
        self.update_sidebar()
        self.update_calendar()
        self.display_reminders(self.current_date)
        self.update_statistics()
        self.check_reminders()
        
        # Start automatic backup
        self.start_auto_backup()

    def setup_themes(self):
        style = ttk.Style()
        
        # Light theme
        style.theme_create('enhanced_light', parent='clam', settings={
            '.': {
                'configure': {
                    'background': '#f8f9fa',
                    'foreground': '#212529',
                    'font': ('Segoe UI', 10)
                }
            },
            'TButton': {
                'configure': {
                    'background': '#007bff',
                    'foreground': 'white',
                    'padding': 8,
                    'relief': 'flat',
                    'borderwidth': 0,
                    'focuscolor': 'none'
                },
                'map': {
                    'background': [('active', '#0056b3')],
                }
            },
            'TLabel': {
                'configure': {
                    'background': '#f8f9fa',
                    'foreground': '#212529',
                }
            },
            'TFrame': {
                'configure': {
                    'background': '#f8f9fa',
                }
            },
            'TEntry': {
                'configure': {
                    'fieldbackground': 'white',
                    'foreground': '#212529',
                    'borderwidth': 1,
                }
            },
            'TCombobox': {
                'configure': {
                    'fieldbackground': 'white',
                    'foreground': '#212529',
                    'borderwidth': 1,
                }
            }
        })

        # Dark theme
        style.theme_create('enhanced_dark', parent='clam', settings={
            '.': {
                'configure': {
                    'background': '#212529',
                    'foreground': '#f8f9fa',
                    'font': ('Segoe UI', 10)
                }
            },
            'TButton': {
                'configure': {
                    'background': '#343a40',
                    'foreground': '#f8f9fa',
                    'padding': 8,
                    'relief': 'flat',
                    'borderwidth': 0,
                    'focuscolor': 'none'
                },
                'map': {
                    'background': [('active', '#495057')],
                }
            },
            'TLabel': {
                'configure': {
                    'background': '#212529',
                    'foreground': '#f8f9fa',
                }
            },
            'TFrame': {
                'configure': {
                    'background': '#212529',
                }
            },
            'TEntry': {
                'configure': {
                    'fieldbackground': '#343a40',
                    'foreground': '#f8f9fa',
                    'borderwidth': 1,
                }
            },
            'TCombobox': {
                'configure': {
                    'fieldbackground': '#343a40',
                    'foreground': '#f8f9fa',
                    'borderwidth': 1,
                }
            }
        })

        style.theme_use('enhanced_light')

    def toggle_theme(self):
        style = ttk.Style()
        if self.current_theme == 'light':
            style.theme_use('enhanced_dark')
            self.current_theme = 'dark'
        else:
            style.theme_use('enhanced_light')
            self.current_theme = 'light'

    def create_sidebar(self):
        # Sidebar frame
        self.sidebar_frame = ttk.Frame(self.root, padding=10)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        self.sidebar_frame.grid_propagate(False)
        self.sidebar_frame.config(width=250)

        # Today's date header
        today = datetime.date.today().strftime("%A, %B %d, %Y")
        ttk.Label(self.sidebar_frame, text=today, font=('Segoe UI', 12, 'bold')).pack(pady=(0, 15))

        # Search section
        ttk.Label(self.sidebar_frame, text="🔍 Search Reminders", font=('Segoe UI', 11, 'bold')).pack(anchor="w", pady=(0, 5))
        
        # Search entry
        self.search_var = tk.StringVar()
        self.search_var.trace_add('write', lambda *args: self.update_search_results())
        search_entry = ttk.Entry(self.sidebar_frame, textvariable=self.search_var)
        search_entry.pack(fill=tk.X, padx=2, pady=(0, 5))
        
        # Advanced search filters
        filter_frame = ttk.Frame(self.sidebar_frame)
        filter_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Priority filter
        ttk.Label(filter_frame, text="Priority:").pack(anchor="w")
        self.priority_filter_var = tk.StringVar(value="All")
        priority_filter = ttk.Combobox(filter_frame, textvariable=self.priority_filter_var, 
                                      values=["All", "Low", "Medium", "High", "Urgent"], width=10)
        priority_filter.pack(anchor="w", pady=(0, 5))
        priority_filter.bind('<<ComboboxSelected>>', lambda e: self.update_search_results())
        
        # Category filter
        ttk.Label(filter_frame, text="Category:").pack(anchor="w")
        self.category_filter_var = tk.StringVar(value="All")
        category_filter = ttk.Combobox(filter_frame, textvariable=self.category_filter_var, 
                                      values=["All", "Personal", "Work", "Health", "Finance", "Other"], width=10)
        category_filter.pack(anchor="w", pady=(0, 5))
        category_filter.bind('<<ComboboxSelected>>', lambda e: self.update_search_results())
        
        # Date range filter
        ttk.Label(filter_frame, text="Date Range:").pack(anchor="w")
        date_filter_frame = ttk.Frame(filter_frame)
        date_filter_frame.pack(fill=tk.X)
        
        ttk.Label(date_filter_frame, text="From:").pack(side=tk.LEFT)
        self.date_from_var = tk.StringVar()
        date_from_entry = ttk.Entry(date_filter_frame, textvariable=self.date_from_var, width=8)
        date_from_entry.pack(side=tk.LEFT, padx=(2, 5))
        
        ttk.Label(date_filter_frame, text="To:").pack(side=tk.LEFT)
        self.date_to_var = tk.StringVar()
        date_to_entry = ttk.Entry(date_filter_frame, textvariable=self.date_to_var, width=8)
        date_to_entry.pack(side=tk.LEFT, padx=(2, 0))
        
        # Filter button
        filter_btn = ttk.Button(filter_frame, text="Apply Filters", command=self.update_search_results)
        filter_btn.pack(pady=(5, 0))

        # Search results frame
        ttk.Label(self.sidebar_frame, text="Search Results", font=('Segoe UI', 10, 'bold')).pack(anchor="w", pady=(0, 5))
        
        self.search_results_frame = ttk.Frame(self.sidebar_frame)
        self.search_results_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        # Canvas and scrollbar for search results
        self.search_canvas = tk.Canvas(self.search_results_frame, highlightthickness=0)
        self.search_scrollbar = ttk.Scrollbar(self.search_results_frame, orient="vertical", command=self.search_canvas.yview)
        self.search_frame = ttk.Frame(self.search_canvas)
        
        self.search_canvas.configure(yscrollcommand=self.search_scrollbar.set)
        self.search_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.search_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.search_canvas.create_window((0, 0), window=self.search_frame, anchor="nw")
        self.search_frame.bind("<Configure>", lambda e: self.search_canvas.configure(scrollregion=self.search_canvas.bbox("all")))

        # Statistics section
        ttk.Label(self.sidebar_frame, text="📊 Statistics", font=('Segoe UI', 11, 'bold')).pack(anchor="w", pady=(0, 5))
        
        self.stats_frame = ttk.Frame(self.sidebar_frame)
        self.stats_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.stats_labels = {}
        stats_container = ttk.Frame(self.stats_frame)
        stats_container.pack(fill=tk.X)
        
        # Priority stats
        priority_frame = ttk.Frame(stats_container)
        priority_frame.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Label(priority_frame, text="Priority:", font=('Segoe UI', 9, 'bold')).pack(anchor="w")
        self.stats_labels['priority'] = ttk.Label(priority_frame, text="Loading...", font=('Segoe UI', 9))
        self.stats_labels['priority'].pack(anchor="w")
        
        # Category stats
        category_frame = ttk.Frame(stats_container)
        category_frame.pack(side=tk.LEFT)
        ttk.Label(category_frame, text="Categories:", font=('Segoe UI', 9, 'bold')).pack(anchor="w")
        self.stats_labels['category'] = ttk.Label(category_frame, text="Loading...", font=('Segoe UI', 9))
        self.stats_labels['category'].pack(anchor="w")
        
        # Today's reminders section
        ttk.Label(self.sidebar_frame, text="⏰ Today's Reminders", font=('Segoe UI', 11, 'bold')).pack(anchor="w", pady=(0, 5))
        
        self.today_reminders_frame = ttk.Frame(self.sidebar_frame)
        self.today_reminders_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas and scrollbar for today's reminders
        self.today_canvas = tk.Canvas(self.today_reminders_frame, highlightthickness=0)
        self.today_scrollbar = ttk.Scrollbar(self.today_reminders_frame, orient="vertical", command=self.today_canvas.yview)
        self.today_frame = ttk.Frame(self.today_canvas)
        
        self.today_canvas.configure(yscrollcommand=self.today_scrollbar.set)
        self.today_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.today_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.today_canvas.create_window((0, 0), window=self.today_frame, anchor="nw")
        self.today_frame.bind("<Configure>", lambda e: self.today_canvas.configure(scrollregion=self.today_canvas.bbox("all")))

    def update_search_results(self):
        # Clear previous search results
        for widget in self.search_frame.winfo_children():
            widget.destroy()
            
        query = self.search_var.get().strip().lower()
        priority_filter = self.priority_filter_var.get()
        category_filter = self.category_filter_var.get()
        date_from = self.date_from_var.get().strip()
        date_to = self.date_to_var.get().strip()
        
        # If no search criteria, don't show results
        if not query and priority_filter == "All" and category_filter == "All" and not date_from and not date_to:
            return
            
        results = []
        for date, reminders in self.reminders.items():
            # Date range filtering
            if date_from:
                try:
                    if datetime.datetime.strptime(date, "%Y-%m-%d") < datetime.datetime.strptime(date_from, "%Y-%m-%d"):
                        continue
                except ValueError:
                    pass  # Invalid date format
            if date_to:
                try:
                    if datetime.datetime.strptime(date, "%Y-%m-%d") > datetime.datetime.strptime(date_to, "%Y-%m-%d"):
                        continue
                except ValueError:
                    pass  # Invalid date format
                    
            for reminder in reminders:
                # Text search
                if query and not (query in reminder.get('title', '').lower() or 
                                query in reminder.get('desc', '').lower() or
                                query in ' '.join(reminder.get('tags', [])).lower()):
                    continue
                
                # Priority filter
                if priority_filter != "All" and reminder.get('priority', 'Medium') != priority_filter:
                    continue
                    
                # Category filter
                if category_filter != "All" and reminder.get('category', 'Personal') != category_filter:
                    continue
                    
                results.append((date, reminder))
        
        if results:
            for date, reminder in sorted(results, key=lambda x: (x[0], x[1].get('time', ''))):
                # Color indicator based on priority
                priority = reminder.get('priority', 'Medium')
                priority_colors = {'Low': '#6c757d', 'Medium': '#007bff', 'High': '#ffc107', 'Urgent': '#dc3545'}
                color = priority_colors.get(priority, '#007bff')
                
                text = f"{date} {reminder.get('time', 'N/A')}\n{reminder.get('title', '')}"
                btn = tk.Button(self.search_frame, text=text, width=30, 
                               bg=color, fg='white', font=('Segoe UI', 9),
                               command=lambda d=date: self.jump_to_date(d))
                btn.pack(anchor="w", pady=2, fill=tk.X)
        else:
            ttk.Label(self.search_frame, text="No results found", font=('Segoe UI', 9, 'italic')).pack(anchor="w")

    def jump_to_date(self, date):
        try:
            dt = datetime.datetime.strptime(date, "%Y-%m-%d")
            self.year = dt.year
            self.month = dt.month
            self.current_date = date
            self.update_calendar()
            self.display_reminders(date)
            self.date_entry.delete(0, tk.END)
            self.date_entry.insert(0, date)
        except Exception as e:
            mb.showerror("Error", f"Error jumping to date: {e}")

    def update_sidebar(self):
        # Clear previous widgets
        for widget in self.today_frame.winfo_children():
            widget.destroy()
            
        today = datetime.date.today().strftime("%Y-%m-%d")
        reminders = self.reminders.get(today, [])
        
        if reminders:
            reminders_sorted = sorted(reminders, key=lambda r: r.get('time', ''))
            for reminder in reminders_sorted:
                # Create a frame for each reminder
                reminder_frame = ttk.Frame(self.today_frame)
                reminder_frame.pack(fill=tk.X, pady=2)
                
                # Color indicator
                color = reminder.get('color', '#007bff')
                color_indicator = tk.Canvas(reminder_frame, width=5, height=30, bg=color, highlightthickness=0)
                color_indicator.pack(side=tk.LEFT, padx=(0, 5))
                
                # Reminder details
                details_frame = ttk.Frame(reminder_frame)
                details_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)
                
                text = f"{reminder.get('time', 'N/A')} - {reminder.get('title', 'N/A')}\n{reminder.get('desc', '')}"
                ttk.Label(details_frame, text=text, justify=tk.LEFT, wraplength=190).pack(anchor="w")
        else:
            ttk.Label(self.today_frame, text="No reminders for today", font=('Segoe UI', 9, 'italic')).pack(anchor="w")

    def update_statistics(self):
        # Calculate statistics
        total_reminders = sum(len(reminders) for reminders in self.reminders.values())
        
        # Priority statistics
        priority_counts = defaultdict(int)
        category_counts = defaultdict(int)
        
        for date, reminders in self.reminders.items():
            for reminder in reminders:
                priority = reminder.get('priority', 'Medium')
                category = reminder.get('category', 'Personal')
                priority_counts[priority] += 1
                category_counts[category] += 1
        
        # Update priority stats
        priority_text = ""
        for priority, count in priority_counts.items():
            if count > 0:
                priority_text += f"{priority}: {count}  "
        if not priority_text:
            priority_text = "No data"
        self.stats_labels['priority'].config(text=priority_text)
        
        # Update category stats
        category_text = ""
        for category, count in category_counts.items():
            if count > 0:
                category_text += f"{category}: {count}  "
        if not category_text:
            category_text = "No data"
        self.stats_labels['category'].config(text=category_text)

    def create_calendar_section(self):
        # Calendar frame
        self.calendar_frame = ttk.Frame(self.root, padding=10)
        self.calendar_frame.grid(row=0, column=1, sticky="nsew", padx=5, pady=5)
        
        # Calendar header
        header_frame = ttk.Frame(self.calendar_frame)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Navigation buttons
        prev_btn = ttk.Button(header_frame, text="◀ Previous", command=self.prev_month)
        prev_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        self.month_year_label = ttk.Label(header_frame, text="", font=('Segoe UI', 16, 'bold'))
        self.month_year_label.pack(side=tk.LEFT, padx=10)
        
        next_btn = ttk.Button(header_frame, text="Next ▶", command=self.next_month)
        next_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        # Calendar display
        self.calendar_text = tk.Text(self.calendar_frame, height=20, width=40, state='disabled', 
                                   font=('Courier', 12), wrap=tk.NONE)
        self.calendar_text.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Scrollbars for calendar
        calendar_v_scrollbar = ttk.Scrollbar(self.calendar_frame, orient="vertical", command=self.calendar_text.yview)
        calendar_h_scrollbar = ttk.Scrollbar(self.calendar_frame, orient="horizontal", command=self.calendar_text.xview)
        self.calendar_text.configure(yscrollcommand=calendar_v_scrollbar.set, xscrollcommand=calendar_h_scrollbar.set)
        
        calendar_v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        calendar_h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Bind click event to calendar
        self.calendar_text.bind("<Button-1>", self.date_selected)

    def create_reminder_section(self):
        # Reminder frame
        self.reminder_frame = ttk.Frame(self.root, padding=10)
        self.reminder_frame.grid(row=0, column=2, sticky="nsew", padx=5, pady=5)
        
        # Reminder header
        ttk.Label(self.reminder_frame, text="📝 Reminder Management", font=('Segoe UI', 14, 'bold')).pack(pady=(0, 15))
        
        # Reminder input form
        form_frame = ttk.Frame(self.reminder_frame)
        form_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Grid configuration for form
        form_frame.grid_columnconfigure(1, weight=1)
        
        # Date
        ttk.Label(form_frame, text="📅 Date (YYYY-MM-DD):").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        self.date_entry = ttk.Entry(form_frame)
        self.date_entry.grid(row=0, column=1, sticky="ew", pady=5)
        
        # Time
        ttk.Label(form_frame, text="⏰ Time (HH:MM):").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        self.time_entry = ttk.Entry(form_frame)
        self.time_entry.grid(row=1, column=1, sticky="ew", pady=5)
        
        # Title
        ttk.Label(form_frame, text="🎉 Title:").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        self.title_entry = ttk.Entry(form_frame)
        self.title_entry.grid(row=2, column=1, sticky="ew", pady=5)
        
        # Description
        ttk.Label(form_frame, text="📝 Description:").grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        self.desc_entry = ttk.Entry(form_frame)
        self.desc_entry.grid(row=3, column=1, sticky="ew", pady=5)
        
        # Priority
        ttk.Label(form_frame, text="⚡ Priority:").grid(row=4, column=0, sticky="w", padx=(0, 10), pady=5)
        self.priority_var = tk.StringVar()
        priority_combo = ttk.Combobox(form_frame, textvariable=self.priority_var, 
                                      values=["Low", "Medium", "High", "Urgent"])
        priority_combo.grid(row=4, column=1, sticky="ew", pady=5)
        priority_combo.set("Medium")
        
        # Category
        ttk.Label(form_frame, text="📂 Category:").grid(row=5, column=0, sticky="w", padx=(0, 10), pady=5)
        self.category_var = tk.StringVar()
        self.category_combo = ttk.Combobox(form_frame, textvariable=self.category_var, 
                                          values=["Personal", "Work", "Health", "Finance", "Other"])
        self.category_combo.grid(row=5, column=1, sticky="ew", pady=5)
        self.category_combo.set("Personal")
        
        # Color
        ttk.Label(form_frame, text="🎨 Color:").grid(row=6, column=0, sticky="w", padx=(0, 10), pady=5)
        self.color_button = ttk.Button(form_frame, text="Choose Color", command=self.choose_color)
        self.color_button.grid(row=6, column=1, sticky="w", pady=5)
        self.color_var = tk.StringVar(value="#4a90e2")
        self.color_preview = tk.Canvas(form_frame, width=30, height=20, bg=self.color_var.get())
        self.color_preview.grid(row=6, column=1, sticky="e", pady=5)
        
        # Recurrence
        ttk.Label(form_frame, text="🔁 Recurrence:").grid(row=7, column=0, sticky="w", padx=(0, 10), pady=5)
        self.recurrence_var = tk.StringVar()
        recurrence_combo = ttk.Combobox(form_frame, textvariable=self.recurrence_var, 
                                      values=["None", "Daily", "Weekly", "Monthly"])
        recurrence_combo.grid(row=7, column=1, sticky="ew", pady=5)
        recurrence_combo.set("None")
        
        # End Date
        ttk.Label(form_frame, text="🏁 End Date (YYYY-MM-DD):").grid(row=8, column=0, sticky="w", padx=(0, 10), pady=5)
        self.end_date_entry = ttk.Entry(form_frame)
        self.end_date_entry.grid(row=8, column=1, sticky="ew", pady=5)
        
        # Tags
        ttk.Label(form_frame, text="🏷️ Tags (comma-separated):").grid(row=9, column=0, sticky="w", padx=(0, 10), pady=5)
        self.tags_entry = ttk.Entry(form_frame)
        self.tags_entry.grid(row=9, column=1, sticky="ew", pady=5)
        
        # Action buttons
        button_frame = ttk.Frame(self.reminder_frame)
        button_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.add_reminder_button = ttk.Button(button_frame, text="➕ Add Reminder", command=self.add_reminder)
        self.add_reminder_button.pack(side=tk.LEFT, padx=(0, 5))
        
        self.clear_button = ttk.Button(button_frame, text="🧹 Clear Form", command=self.clear_form)
        self.clear_button.pack(side=tk.LEFT, padx=(5, 0))
        
        # Reminders display
        ttk.Label(self.reminder_frame, text="📋 Reminders for Selected Date", font=('Segoe UI', 12, 'bold')).pack(anchor="w", pady=(0, 10))
        
        # Reminders display area with scrollbars
        self.reminders_display_frame = ttk.Frame(self.reminder_frame)
        self.reminders_display_frame.pack(fill=tk.BOTH, expand=True)
        
        self.reminders_canvas = tk.Canvas(self.reminders_display_frame, highlightthickness=0)
        self.reminders_scrollbar = ttk.Scrollbar(self.reminders_display_frame, orient="vertical", command=self.reminders_canvas.yview)
        self.reminders_inner_frame = ttk.Frame(self.reminders_canvas)
        
        self.reminders_canvas.configure(yscrollcommand=self.reminders_scrollbar.set)
        self.reminders_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.reminders_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.reminders_canvas.create_window((0, 0), window=self.reminders_inner_frame, anchor="nw")
        self.reminders_inner_frame.bind("<Configure>", lambda e: self.reminders_canvas.configure(scrollregion=self.reminders_canvas.bbox("all")))

    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Export Reminders", command=self.export_reminders)
        file_menu.add_command(label="Import Reminders", command=self.import_reminders)
        file_menu.add_separator()
        file_menu.add_command(label="Backup Data", command=self.backup_data)
        file_menu.add_command(label="Restore Data", command=self.restore_data)
        file_menu.add_separator()
        file_menu.add_command(label="Sync with Google Calendar", command=self.sync_with_google_calendar)
        file_menu.add_command(label="Sync with Outlook", command=self.sync_with_outlook)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Toggle Theme", command=self.toggle_theme)
        view_menu.add_command(label="Today", command=self.go_to_today)
        view_menu.add_separator()
        view_menu.add_command(label="Show Statistics", command=self.show_statistics_window)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self.show_about)

    def create_status_bar(self):
        self.status_var = tk.StringVar()
        self.status_var.set("Enhanced Calendar App ready. Select a date to view reminders. Press F1 for help.")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.grid(row=1, column=0, columnspan=3, sticky="ew")

    def bind_keyboard_shortcuts(self):
        # Global shortcuts
        self.root.bind('<Control-n>', lambda e: self.clear_form())
        self.root.bind('<Control-s>', lambda e: self.add_reminder())
        self.root.bind('<Control-t>', lambda e: self.toggle_theme())
        self.root.bind('<Control-f>', lambda e: self.search_var.set(''))
        self.root.bind('<F1>', lambda e: self.show_help())
        self.root.bind('<F5>', lambda e: self.refresh_all())
        self.root.bind('<Escape>', lambda e: self.clear_form())
        
        # Focus on search entry when typing starts
        self.root.bind('<Key>', self.on_key_press)
        
        # Calendar navigation
        self.root.bind('<Left>', lambda e: self.prev_month())
        self.root.bind('<Right>', lambda e: self.next_month())
        self.root.bind('<Up>', lambda e: self.go_to_today())
        
        # Focus management
        self.date_entry.bind('<Return>', lambda e: self.time_entry.focus())
        self.time_entry.bind('<Return>', lambda e: self.title_entry.focus())
        self.title_entry.bind('<Return>', lambda e: self.desc_entry.focus())
        self.desc_entry.bind('<Return>', lambda e: self.add_reminder())
        
    def on_key_press(self, event):
        # Focus on search entry when typing starts (except for special keys)
        if event.widget == self.root and event.char and event.char.isprintable():
            self.search_var.set(self.search_var.get() + event.char)
            # Focus on search entry after a short delay
            self.root.after(10, lambda: self.search_frame.focus_set())
            
    def show_help(self):
        help_text = """
Keyboard Shortcuts:
- Ctrl+N: New reminder
- Ctrl+S: Save reminder
- Ctrl+T: Toggle theme
- Ctrl+F: Focus search
- F1: Show help
- F5: Refresh
- Escape: Clear form
- Left/Right: Navigate months
- Up: Go to today

Navigation:
- Click on calendar dates to select
- Use Tab to navigate between fields
        """
        mb.showinfo("Help", help_text)
        
    def refresh_all(self):
        self.load_reminders()
        self.update_sidebar()
        self.update_calendar()
        self.update_statistics()
        self.display_reminders(self.current_date)
        self.update_search_results()
        self.status_var.set("Refreshed all data")

    def update_calendar(self):
        # Update month/year label
        self.month_year_label.config(text=f"{calendar.month_name[self.month]} {self.year}")
        
        # Generate calendar text
        cal = calendar.month(self.year, self.month)
        
        # Enable text widget for editing
        self.calendar_text.config(state='normal')
        self.calendar_text.delete(1.0, tk.END)
        self.calendar_text.insert(tk.END, cal)
        
        # Highlight dates with reminders
        self.highlight_calendar_dates()
        
        # Add day headers with better styling
        self.calendar_text.tag_configure("header", font=('Courier', 12, 'bold'))
        self.calendar_text.tag_add("header", "1.0", "2.0")
        
        # Disable text widget
        self.calendar_text.config(state='disabled')

    def highlight_calendar_dates(self):
        # Configure tags for highlighting
        self.calendar_text.tag_configure("weekday", foreground="black")
        self.calendar_text.tag_configure("weekend", foreground="red")
        self.calendar_text.tag_configure("selected", background="yellow", foreground="black")
        self.calendar_text.tag_configure("reminder_date", background="lightblue")
        self.calendar_text.tag_configure("high_priority_date", background="#ff6b6b", foreground="white")
        self.calendar_text.tag_configure("urgent_date", background="#ff0000", foreground="white")
        
        # Get calendar content
        cal_content = self.calendar_text.get(1.0, tk.END)
        cal_lines = cal_content.split('\n')
        
        # Skip header lines
        if len(cal_lines) > 2:
            # Tag days in the grid
            for line_num in range(3, len(cal_lines)):
                week_line = cal_lines[line_num-1]
                day_start_index = 0
                
                for i in range(7):  # 7 days in a week
                    # Extract day number
                    day_str = week_line[day_start_index:day_start_index+3].strip()
                    try:
                        day = int(day_str)
                        current_date_str = f"{self.year}-{self.month:02d}-{day:02d}"
                        
                        # Check if this date has reminders
                        if current_date_str in self.reminders and self.reminders[current_date_str]:
                            # Check for high priority or urgent reminders
                            has_high_priority = any(r.get('priority') in ['High', 'Urgent'] for r in self.reminders[current_date_str])
                            has_urgent = any(r.get('priority') == 'Urgent' for r in self.reminders[current_date_str])
                            
                            if has_urgent:
                                self.calendar_text.tag_add("urgent_date", f"{line_num}.{day_start_index}", 
                                                         f"{line_num}.{day_start_index+len(day_str)}")
                            elif has_high_priority:
                                self.calendar_text.tag_add("high_priority_date", f"{line_num}.{day_start_index}", 
                                                         f"{line_num}.{day_start_index+len(day_str)}")
                            else:
                                self.calendar_text.tag_add("reminder_date", f"{line_num}.{day_start_index}", 
                                                         f"{line_num}.{day_start_index+len(day_str)}")
                        
                        # Check if this is the selected date
                        if self.current_date == current_date_str:
                            self.calendar_text.tag_add("selected", f"{line_num}.{day_start_index}", 
                                                     f"{line_num}.{day_start_index+len(day_str)}")
                        
                        # Weekend highlighting
                        if i >= 5:  # Saturday or Sunday
                            self.calendar_text.tag_add("weekend", f"{line_num}.{day_start_index}", 
                                                     f"{line_num}.{day_start_index+len(day_str)}")
                        else:  # Weekday
                            self.calendar_text.tag_add("weekday", f"{line_num}.{day_start_index}", 
                                                     f"{line_num}.{day_start_index+len(day_str)}")
                            
                    except ValueError:
                        pass  # Not a valid day number
                    
                    day_start_index += 3

    def prev_month(self):
        self.month -= 1
        if self.month < 1:
            self.month = 12
            self.year -= 1
        self.update_calendar()

    def next_month(self):
        self.month += 1
        if self.month > 12:
            self.month = 1
            self.year += 1
        self.update_calendar()

    def go_to_today(self):
        today = datetime.datetime.now()
        self.year = today.year
        self.month = today.month
        self.current_date = today.strftime("%Y-%m-%d")
        self.update_calendar()
        self.display_reminders(self.current_date)
        self.date_entry.delete(0, tk.END)
        self.date_entry.insert(0, self.current_date)

    def date_selected(self, event):
        try:
            index = self.calendar_text.index(f"@{event.x},{event.y}")
            line, col = map(int, index.split("."))
            
            # Extract the day number
            day_str = self.calendar_text.get(f"{line}.{col}", f"{line}.{col+2}").strip()
            try:
                day = int(day_str)
                selected_date_str = f"{self.year}-{self.month:02d}-{day:02d}"
                
                # Validate the date
                datetime.datetime.strptime(selected_date_str, "%Y-%m-%d")
                self.current_date = selected_date_str
                self.display_reminders(self.current_date)
                self.date_entry.delete(0, tk.END)
                self.date_entry.insert(0, self.current_date)
                self.update_calendar()
                
            except ValueError:
                pass  # Not a valid day
        except tk.TclError:
            pass  # Click outside text area

    def display_reminders(self, date):
        # Clear the current display
        for widget in self.reminders_inner_frame.winfo_children():
            widget.destroy()
            
        # Ensure date is not None
        if date is not None:
            ttk.Label(self.reminders_inner_frame, text=f"Reminders for {date}", 
                     font=('Segoe UI', 11, 'bold')).pack(anchor="w", pady=(0, 10))
            
            if date in self.reminders and self.reminders[date]:
                reminders_list = sorted(self.reminders[date], key=lambda r: r.get('time', ''))
                
                for reminder in reminders_list:
                    # Create frame for each reminder
                    reminder_frame = ttk.Frame(self.reminders_inner_frame, relief=tk.RAISED, borderwidth=1)
                    reminder_frame.pack(fill=tk.X, pady=5, padx=5)
                    
                    # Reminder details
                    details_frame = ttk.Frame(reminder_frame)
                    details_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10, pady=5)
                    
                    title_label = ttk.Label(details_frame, text=reminder.get('title', 'N/A'), 
                                           font=('Segoe UI', 10, 'bold'))
                    title_label.pack(anchor="w")
                    
                    time_label = ttk.Label(details_frame, text=f"Time: {reminder.get('time', 'N/A')}")
                    time_label.pack(anchor="w")
                    
                    desc_label = ttk.Label(details_frame, text=reminder.get('desc', 'N/A'), 
                                          wraplength=300, justify=tk.LEFT)
                    desc_label.pack(anchor="w", pady=(0, 5))
                    
                    # Additional info
                    info_text = ""
                    priority = reminder.get('priority', 'Medium')
                    priority_symbols = {'Low': '🔽', 'Medium': '🔸', 'High': '🔺', 'Urgent': '🔴'}
                    info_text += f"{priority_symbols.get(priority, '🔸')} {priority}"
                    
                    category = reminder.get('category', 'Personal')
                    info_text += f" | 📂 {category}"
                    
                    if reminder.get('recurrence', 'None') != 'None':
                        info_text += f" | 🔁 Recurrence: {reminder.get('recurrence', 'None')}"
                    if reminder.get('end_date', ''):
                        info_text += f" | 🏁 End: {reminder.get('end_date', '')}"
                    if reminder.get('tags', []):
                        info_text += f" | 🏷️ Tags: {', '.join(reminder.get('tags', []))}"
                    
                    if info_text:
                        info_label = ttk.Label(details_frame, text=info_text, font=('Segoe UI', 9))
                        info_label.pack(anchor="w")
                    
                    # Completed status
                    completed = reminder.get('completed', False)
                    status_text = "✅ Completed" if completed else "⏳ Pending"
                    status_label = ttk.Label(details_frame, text=status_text, font=('Segoe UI', 9, 'bold'))
                    status_label.pack(anchor="w")
                    
                    # Action buttons
                    button_frame = ttk.Frame(reminder_frame)
                    button_frame.pack(side=tk.RIGHT, padx=10, pady=5)
                    
                    # Status toggle button
                    completed = reminder.get('completed', False)
                    status_btn_text = "↩️ Reopen" if completed else "✅ Complete"
                    status_btn = ttk.Button(button_frame, text=status_btn_text, width=8,
                                          command=lambda r_id=reminder['id']: self.toggle_reminder_status(date, r_id))
                    status_btn.pack(side=tk.TOP, pady=(0, 5))
                    
                    edit_btn = ttk.Button(button_frame, text="✏️ Edit", width=8,
                                        command=lambda r_id=reminder['id']: self.edit_reminder(date, r_id))
                    edit_btn.pack(side=tk.TOP, pady=(0, 5))
                    
                    delete_btn = ttk.Button(button_frame, text="🗑️ Delete", width=8,
                                          command=lambda r_id=reminder['id']: self.delete_reminder(date, r_id))
                    delete_btn.pack(side=tk.TOP)
            else:
                ttk.Label(self.reminders_inner_frame, text="No reminders for this date", 
                         font=('Segoe UI', 10, 'italic')).pack(pady=20)

    def add_reminder(self):
        # Get form values
        date = self.date_entry.get().strip()
        time = self.time_entry.get().strip()
        title = self.title_entry.get().strip()
        desc = self.desc_entry.get().strip()
        priority = self.priority_var.get()
        category = self.category_var.get()
        color = self.color_var.get()
        recurrence = self.recurrence_var.get()
        end_date = self.end_date_entry.get().strip()
        tags = [t.strip() for t in self.tags_entry.get().split(',') if t.strip()]
        
        # Validation
        if not date or not title:
            mb.showerror("Input Error", "Date and Title are required.")
            return
            
        try:
            datetime.datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            mb.showerror("Input Error", "Invalid date format. Please use YYYY-MM-DD.")
            return
            
        if time:
            try:
                datetime.datetime.strptime(time, "%H:%M")
            except ValueError:
                mb.showerror("Input Error", "Invalid time format. Please use HH:MM.")
                return
                
        if end_date:
            try:
                datetime.datetime.strptime(end_date, "%Y-%m-%d")
            except ValueError:
                mb.showerror("Input Error", "Invalid end date format. Please use YYYY-MM-DD.")
                return
                
        # Validate that end date is after start date for recurring reminders
        if recurrence != "None" and end_date:
            try:
                start_date_obj = datetime.datetime.strptime(date, "%Y-%m-%d")
                end_date_obj = datetime.datetime.strptime(end_date, "%Y-%m-%d")
                if end_date_obj < start_date_obj:
                    mb.showerror("Input Error", "End date must be after the start date for recurring reminders.")
                    return
            except ValueError:
                pass  # Already validated above
                
        # Process recurrence
        if recurrence == "None":
            recurrence = ""
        else:
            recurrence = recurrence.lower()
            
        # Handle editing vs adding
        if self.editing_reminder_id:
            # Find and update existing reminder
            found_reminder = None
            original_date = None
            
            for d, reminders_list in list(self.reminders.items()):
                for reminder in reminders_list:
                    if reminder['id'] == self.editing_reminder_id:
                        found_reminder = reminder
                        original_date = d
                        break
                if found_reminder:
                    break
                    
            if found_reminder:
                # If date changed, move reminder to new date
                if original_date is not None and original_date != date:
                    self.reminders[original_date] = [r for r in self.reminders.get(original_date, []) 
                                                   if r['id'] != self.editing_reminder_id]
                    if not self.reminders.get(original_date, []):
                        if original_date in self.reminders:
                            del self.reminders[original_date]
                        
                    if date not in self.reminders:
                        self.reminders[date] = []
                    self.reminders[date].append(found_reminder)
                
                # Update reminder details
                found_reminder.update({
                    'date': date,
                    'time': time,
                    'title': title,
                    'desc': desc,
                    'priority': priority,
                    'category': category,
                    'color': color,
                    'recurrence': recurrence,
                    'end_date': end_date,
                    'tags': tags,
                    'completed': found_reminder.get('completed', False)
                })
                
                mb.showinfo("Success", "Reminder updated successfully.")
                self.editing_reminder_id = None
                self.add_reminder_button.config(text="➕ Add Reminder")
            else:
                mb.showerror("Error", "Could not find reminder to update.")
        else:
            # Create new reminder
            new_reminder = {
                'id': str(uuid.uuid4()),
                'date': date,
                'time': time,
                'title': title,
                'desc': desc,
                'priority': priority,
                'category': category,
                'color': color,
                'recurrence': recurrence,
                'end_date': end_date,
                'tags': tags,
                'completed': False
            }
            
            if date not in self.reminders:
                self.reminders[date] = []
            self.reminders[date].append(new_reminder)
            mb.showinfo("Success", "Reminder added successfully.")
        
        # Save and update UI
        self.save_reminders()
        self.update_sidebar()
        self.update_search_results()
        self.current_date = date
        self.display_reminders(self.current_date)
        self.update_calendar()
        self.clear_form()

    def edit_reminder(self, date, reminder_id):
        # Ensure date is not None
        if date is not None and date in self.reminders:
            for reminder in self.reminders[date]:
                if reminder['id'] == reminder_id:
                    # Populate form with reminder data
                    self.date_entry.delete(0, tk.END)
                    self.date_entry.insert(0, reminder.get('date', ''))
                    
                    self.time_entry.delete(0, tk.END)
                    self.time_entry.insert(0, reminder.get('time', ''))
                    
                    self.title_entry.delete(0, tk.END)
                    self.title_entry.insert(0, reminder.get('title', ''))
                    
                    self.desc_entry.delete(0, tk.END)
                    self.desc_entry.insert(0, reminder.get('desc', ''))
                    
                    priority = reminder.get('priority', 'Medium')
                    self.priority_var.set(priority)
                    
                    category = reminder.get('category', 'Personal')
                    self.category_var.set(category)
                    
                    color = reminder.get('color', '#4a90e2')
                    self.color_var.set(color)
                    self.color_preview.configure(bg=color)
                    
                    recurrence = reminder.get('recurrence', '')
                    if recurrence:
                        self.recurrence_var.set(recurrence.capitalize())
                    else:
                        self.recurrence_var.set("None")
                    
                    self.end_date_entry.delete(0, tk.END)
                    self.end_date_entry.insert(0, reminder.get('end_date', ''))
                    
                    self.tags_entry.delete(0, tk.END)
                    self.tags_entry.insert(0, ', '.join(reminder.get('tags', [])))
                    
                    self.editing_reminder_id = reminder_id
                    self.add_reminder_button.config(text="✏️ Update Reminder")
                    break

    def delete_reminder(self, date, reminder_id):
        # Ensure date is not None
        if date is not None and date in self.reminders:
            # Find and remove the reminder
            index_to_delete = -1
            for i, reminder in enumerate(self.reminders[date]):
                if reminder['id'] == reminder_id:
                    index_to_delete = i
                    break
                    
            if index_to_delete != -1:
                del self.reminders[date][index_to_delete]
                if not self.reminders[date]:
                    del self.reminders[date]
                    
                self.save_reminders()
                self.update_sidebar()
                self.update_search_results()
                self.display_reminders(self.current_date)
                self.update_calendar()
                mb.showinfo("Success", "Reminder deleted successfully.")
            else:
                mb.showerror("Error", "Could not find reminder to delete.")

    def clear_form(self):
        self.date_entry.delete(0, tk.END)
        self.time_entry.delete(0, tk.END)
        self.title_entry.delete(0, tk.END)
        self.desc_entry.delete(0, tk.END)
        self.priority_var.set("Medium")
        self.category_var.set("Personal")
        self.color_var.set("#4a90e2")
        self.color_preview.configure(bg="#4a90e2")
        self.recurrence_var.set("None")
        self.end_date_entry.delete(0, tk.END)
        self.tags_entry.delete(0, tk.END)
        self.editing_reminder_id = None
        self.add_reminder_button.config(text="➕ Add Reminder")

    def toggle_reminder_status(self, date, reminder_id):
        # Ensure date is not None
        if date is not None and date in self.reminders:
            for reminder in self.reminders[date]:
                if reminder['id'] == reminder_id:
                    # Toggle the completed status
                    reminder['completed'] = not reminder.get('completed', False)
                    self.save_reminders()
                    self.display_reminders(self.current_date)
                    self.update_sidebar()
                    break

    def choose_color(self):
        color = colorchooser.askcolor(initialcolor=self.color_var.get())[1]
        if color:
            self.color_var.set(color)
            self.color_preview.configure(bg=color)

    def calculate_next_occurrence(self, original_date_str, recurrence, current_date):
        try:
            original_date = datetime.datetime.strptime(original_date_str, "%Y-%m-%d").date()
        except ValueError:
            return None
            
        if recurrence == "daily":
            if original_date <= current_date:
                return current_date + datetime.timedelta(days=1)
            else:
                return original_date
        elif recurrence == "weekly":
            days_difference = (original_date.weekday() - current_date.weekday() + 7) % 7
            if days_difference == 0 and original_date <= current_date:
                days_difference = 7
            elif days_difference == 0 and original_date > current_date:
                days_difference = 0
            return current_date + datetime.timedelta(days=days_difference)
        elif recurrence == "monthly":
            next_date = current_date
            while next_date.day != original_date.day or next_date < original_date:
                next_date += relativedelta(months=1)
            if next_date < current_date:
                next_date += relativedelta(months=1)
            return next_date
        else:
            return None

    def check_reminders(self):
        now = datetime.datetime.now()
        current_date = now.date()
        current_time_str = now.strftime("%H:%M")
        current_date_str = current_date.strftime("%Y-%m-%d")
        
        # Check for regular reminders
        if current_date_str in self.reminders:
            reminders_today = self.reminders[current_date_str]
            for reminder in reminders_today:
                if reminder.get('recurrence', '') == "" and reminder.get('time', '') == current_time_str:
                    # Play sound and show notification
                    self.show_reminder_notification(reminder)
        
        # Check for recurring reminders
        for date, reminders_list in self.reminders.items():
            for reminder in reminders_list:
                recurrence = reminder.get('recurrence', '')
                if recurrence in ["daily", "weekly", "monthly"]:
                    end_date_str = reminder.get('end_date', '')
                    if end_date_str:
                        try:
                            end_date = datetime.datetime.strptime(end_date_str, "%Y-%m-%d").date()
                        except ValueError:
                            end_date = None
                    else:
                        end_date = None
                        
                    next_occurrence_date = self.calculate_next_occurrence(
                        reminder.get('date', ''), recurrence, current_date)
                    
                    # Trigger if it's the right date and time
                    if (next_occurrence_date and 
                        next_occurrence_date == current_date and 
                        reminder.get('time', '') == current_time_str):
                        if not end_date or current_date <= end_date:
                            self.show_recurring_notification(reminder)
        
        # Schedule next check
        self.root.after(60000, self.check_reminders)
        
    def show_reminder_notification(self, reminder):
        # Play sound
        try:
            winsound.Beep(1000, 500)
        except:
            pass  # Sound might not work on all systems
            
        # Show desktop notification if available
        if PLYER_AVAILABLE and notification:
            try:
                notification.notify(
                    title="Reminder",
                    message=f"{reminder.get('title', 'N/A')}\nTime: {reminder.get('time', 'N/A')}",
                    timeout=10
                )
            except:
                pass  # Notification might not work on all systems
        
        # Show messagebox
        mb.showinfo("Reminder", f"Reminder: {reminder.get('title', 'N/A')}\nTime: {reminder.get('time', 'N/A')}")
        
    def show_recurring_notification(self, reminder):
        # Play sound
        try:
            winsound.Beep(1200, 500)
        except:
            pass  # Sound might not work on all systems
            
        # Show desktop notification if available
        if PLYER_AVAILABLE and notification:
            try:
                notification.notify(
                    title="Recurring Reminder",
                    message=f"{reminder.get('title', 'N/A')}\nTime: {reminder.get('time', 'N/A')}\nOriginally on: {reminder.get('date', 'N/A')}",
                    timeout=10
                )
            except:
                pass  # Notification might not work on all systems
        
        # Show messagebox
        mb.showinfo("Recurring Reminder", 
                  f"Recurring Reminder: {reminder.get('title', 'N/A')}\n"
                  f"Time: {reminder.get('time', 'N/A')}\n"
                  f"Originally on: {reminder.get('date', 'N/A')}")

    def export_reminders(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
            
        try:
            if file_path.endswith('.csv'):
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Date", "Time", "Title", "Description", "Recurrence", "End Date", "Tags"])
                    
                    for date, reminders_list in self.reminders.items():
                        # Ensure date is not None
                        if date is not None:
                            date_str = str(date)
                            for reminder in reminders_list:
                                writer.writerow([
                                    reminder.get('id', ''),
                                    date_str,  # Use the date from the loop variable
                                    reminder.get('time', ''),
                                    reminder.get('title', ''),
                                    reminder.get('desc', ''),
                                    reminder.get('recurrence', ''),
                                    reminder.get('end_date', ''),
                                    ', '.join(reminder.get('tags', []))
                                ])
            else:  # JSON format
                with open(file_path, 'w', encoding='utf-8') as f:
                    # Create a new dictionary with non-None keys
                    safe_reminders = {str(k): v for k, v in self.reminders.items() if k is not None}
                    json.dump(safe_reminders, f, indent=2, ensure_ascii=False)
                    
            mb.showinfo("Success", f"Reminders exported to {file_path}")
            self.status_var.set(f"Reminders exported to {file_path}")
        except Exception as e:
            mb.showerror("Error", f"Error exporting reminders: {e}")
            self.status_var.set("Error exporting reminders")

    def import_reminders(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("CSV files", "*.csv"), ("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
            
        try:
            imported_count = 0
            if file_path.endswith('.csv'):
                with open(file_path, 'r', newline='', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    header = next(reader)
                    
                    for row in reader:
                        if len(row) >= 8:
                            reminder_id = row[0] if row[0] else str(uuid.uuid4())
                            
                            # Validate date
                            try:
                                datetime.datetime.strptime(row[1], "%Y-%m-%d")
                            except ValueError:
                                continue
                                
                            # Validate time if present
                            if row[2]:
                                try:
                                    datetime.datetime.strptime(row[2], "%H:%M")
                                except ValueError:
                                    continue
                                    
                            new_reminder = {
                                'id': reminder_id,
                                'date': row[1],
                                'time': row[2],
                                'title': row[3],
                                'desc': row[4],
                                'priority': 'Medium',
                                'category': 'Personal',
                                'color': '#4a90e2',
                                'recurrence': row[5],
                                'end_date': row[6],
                                'tags': [t.strip() for t in row[7].split(',') if t.strip()],
                                'completed': False
                            }
                            
                            # Add to reminders - ensure date is not None or empty
                            date_key = row[1] if row[1] else datetime.datetime.now().strftime("%Y-%m-%d")
                            if date_key not in self.reminders:
                                self.reminders[date_key] = []
                            self.reminders[date_key].append(new_reminder)
                            imported_count += 1
            else:  # JSON format
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for date, reminders_list in data.items():
                        # Ensure date is not None
                        if date is not None:
                            date_key = str(date)
                            if date_key not in self.reminders:
                                self.reminders[date_key] = []
                            for reminder in reminders_list:
                                # Ensure reminder has an ID
                                if 'id' not in reminder:
                                    reminder['id'] = str(uuid.uuid4())
                                self.reminders[date_key].append(reminder)
                                imported_count += 1
                            
            self.save_reminders()
            self.update_sidebar()
            self.update_search_results()
            self.update_calendar()
            self.display_reminders(self.current_date)
            
            mb.showinfo("Success", f"Successfully imported {imported_count} reminders from {file_path}")
            self.status_var.set(f"Imported {imported_count} reminders")
        except Exception as e:
            mb.showerror("Error", f"Error importing reminders: {e}")
            self.status_var.set("Error importing reminders")

    def save_reminders(self):
        try:
            with open("reminders.json", "w", encoding="utf-8") as f:
                json.dump(self.reminders, f, indent=2, ensure_ascii=False)
            # Trigger auto backup after manual save
            self.auto_backup()
        except Exception as e:
            mb.showerror("Error", f"Error saving reminders: {e}")
            
    def backup_data(self):
        # Create a timestamped backup file
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"reminders_backup_{timestamp}.json"
        
        try:
            with open(backup_filename, "w", encoding="utf-8") as f:
                json.dump(self.reminders, f, indent=2, ensure_ascii=False)
            mb.showinfo("Backup Success", f"Data backed up to {backup_filename}")
            self.status_var.set(f"Data backed up to {backup_filename}")
        except Exception as e:
            mb.showerror("Backup Error", f"Error backing up data: {e}")
            self.status_var.set("Error backing up data")
            
    def restore_data(self):
        # Ask user to select a backup file
        file_path = filedialog.askopenfilename(
            title="Select Backup File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if not file_path:
            return
            
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Ensure all keys are strings and not None
                self.reminders = {str(k) if k is not None else datetime.datetime.now().strftime("%Y-%m-%d"): v 
                                for k, v in data.items()}
            
            self.save_reminders()
            self.update_sidebar()
            self.update_calendar()
            self.update_statistics()
            self.display_reminders(self.current_date)
            self.update_search_results()
            
            mb.showinfo("Restore Success", f"Data restored from {file_path}")
            self.status_var.set(f"Data restored from {file_path}")
        except Exception as e:
            mb.showerror("Restore Error", f"Error restoring data: {e}")
            self.status_var.set("Error restoring data")
            
    def sync_with_google_calendar(self):
        # Placeholder for Google Calendar synchronization
        mb.showinfo("Sync with Google Calendar", 
                  "This feature would sync your reminders with Google Calendar.\n\n"
                  "To implement this feature, you would need to:\n"
                  "1. Install the Google Calendar API client library\n"
                  "2. Set up OAuth2 authentication\n"
                  "3. Implement the synchronization logic\n\n"
                  "This is a placeholder for demonstration purposes.")
        self.status_var.set("Google Calendar sync feature is a placeholder")
        
    def sync_with_outlook(self):
        # Placeholder for Outlook synchronization
        mb.showinfo("Sync with Outlook", 
                  "This feature would sync your reminders with Outlook Calendar.\n\n"
                  "To implement this feature, you would need to:\n"
                  "1. Install the Microsoft Graph API client library\n"
                  "2. Set up OAuth2 authentication\n"
                  "3. Implement the synchronization logic\n\n"
                  "This is a placeholder for demonstration purposes.")
        self.status_var.set("Outlook sync feature is a placeholder")

    def load_reminders(self):
        try:
            if os.path.exists("reminders.json"):
                with open("reminders.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Ensure all keys are strings and not None
                    self.reminders = {str(k) if k is not None else datetime.datetime.now().strftime("%Y-%m-%d"): v 
                                    for k, v in data.items()}
            else:
                self.reminders = {}
        except Exception as e:
            mb.showerror("Error", f"Error loading reminders: {e}")
            self.reminders = {}
            
    def start_auto_backup(self):
        # Create automatic backup every 5 minutes
        self.auto_backup()
        self.root.after(300000, self.start_auto_backup)  # 5 minutes = 300000 ms
        
    def auto_backup(self):
        # Create a timestamped backup file
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"backups/reminders_auto_{timestamp}.json"
        
        # Create backups directory if it doesn't exist
        if not os.path.exists("backups"):
            try:
                os.makedirs("backups")
            except:
                pass  # Directory creation failed, will save to current directory
        
        try:
            # Save to backups directory
            with open(backup_filename, "w", encoding="utf-8") as f:
                json.dump(self.reminders, f, indent=2, ensure_ascii=False)
        except:
            # If backup directory fails, save to current directory
            try:
                fallback_filename = f"reminders_auto_{timestamp}.json"
                with open(fallback_filename, "w", encoding="utf-8") as f:
                    json.dump(self.reminders, f, indent=2, ensure_ascii=False)
            except Exception as e:
                pass  # Failed to create backup, but don't interrupt the application

    def show_about(self):
        about_text = """
Enhanced Calendar and Reminder Application
Version 2.0

Features:
- Monthly calendar view with reminder highlighting
- Create, edit, and delete reminders
- Recurring reminders (daily, weekly, monthly)
- Search functionality
- Import/Export reminders (CSV/JSON)
- Light/Dark theme toggle
- Sound notifications
- Responsive design
- Data visualization
- Advanced filtering
- Keyboard shortcuts

Developed with Python and Tkinter
        """
        mb.showinfo("About", about_text)
        
    def show_statistics_window(self):
        # Create a new window for statistics
        stats_window = tk.Toplevel(self.root)
        stats_window.title("Statistics")
        stats_window.geometry("600x400")
        stats_window.minsize(400, 300)
        
        # Create notebook for tabs
        notebook = ttk.Notebook(stats_window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Priority tab
        priority_frame = ttk.Frame(notebook)
        notebook.add(priority_frame, text="Priority Distribution")
        self.create_priority_chart(priority_frame)
        
        # Category tab
        category_frame = ttk.Frame(notebook)
        notebook.add(category_frame, text="Category Distribution")
        self.create_category_chart(category_frame)
        
        # Monthly tab
        monthly_frame = ttk.Frame(notebook)
        notebook.add(monthly_frame, text="Monthly Overview")
        self.create_monthly_chart(monthly_frame)
        
    def create_priority_chart(self, parent):
        # Create a simple bar chart for priority distribution
        chart_frame = ttk.Frame(parent)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Calculate priority distribution
        priority_counts = defaultdict(int)
        for date, reminders in self.reminders.items():
            for reminder in reminders:
                priority = reminder.get('priority', 'Medium')
                priority_counts[priority] += 1
        
        # Create bar chart
        canvas = tk.Canvas(chart_frame, bg='white')
        canvas.pack(fill=tk.BOTH, expand=True)
        
        if priority_counts:
            # Draw bars
            max_count = max(priority_counts.values())
            priorities = ['Low', 'Medium', 'High', 'Urgent']
            colors = {'Low': '#6c757d', 'Medium': '#007bff', 'High': '#ffc107', 'Urgent': '#dc3545'}
            
            bar_width = 60
            spacing = 30
            start_x = 50
            
            for i, priority in enumerate(priorities):
                count = priority_counts.get(priority, 0)
                if max_count > 0:
                    bar_height = (count / max_count) * 200
                else:
                    bar_height = 0
                
                x1 = start_x + i * (bar_width + spacing)
                y1 = 250 - bar_height
                x2 = x1 + bar_width
                y2 = 250
                
                # Draw bar
                canvas.create_rectangle(x1, y1, x2, y2, fill=colors.get(priority, '#007bff'), outline='')
                
                # Draw label
                canvas.create_text(x1 + bar_width/2, 270, text=priority, font=('Segoe UI', 10))
                
                # Draw count
                canvas.create_text(x1 + bar_width/2, y1 - 10, text=str(count), font=('Segoe UI', 10, 'bold'))
                
            # Draw axes
            canvas.create_line(30, 250, 350, 250, width=2)  # X-axis
            canvas.create_line(30, 30, 30, 250, width=2)    # Y-axis
            
            # Title
            canvas.create_text(200, 20, text="Reminder Priority Distribution", font=('Segoe UI', 12, 'bold'))
        else:
            canvas.create_text(200, 150, text="No data available", font=('Segoe UI', 12))
            
    def create_category_chart(self, parent):
        # Create a simple bar chart for category distribution
        chart_frame = ttk.Frame(parent)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Calculate category distribution
        category_counts = defaultdict(int)
        for date, reminders in self.reminders.items():
            for reminder in reminders:
                category = reminder.get('category', 'Personal')
                category_counts[category] += 1
        
        # Create bar chart
        canvas = tk.Canvas(chart_frame, bg='white')
        canvas.pack(fill=tk.BOTH, expand=True)
        
        if category_counts:
            # Draw bars
            max_count = max(category_counts.values())
            categories = list(category_counts.keys())
            colors = ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1', '#20c997']
            
            bar_width = 50
            spacing = 20
            start_x = 50
            
            for i, category in enumerate(categories):
                count = category_counts.get(category, 0)
                if max_count > 0:
                    bar_height = (count / max_count) * 200
                else:
                    bar_height = 0
                
                x1 = start_x + i * (bar_width + spacing)
                y1 = 250 - bar_height
                x2 = x1 + bar_width
                y2 = 250
                
                # Draw bar
                canvas.create_rectangle(x1, y1, x2, y2, fill=colors[i % len(colors)], outline='')
                
                # Draw label (truncated if too long)
                label = category if len(category) <= 10 else category[:7] + '...'
                canvas.create_text(x1 + bar_width/2, 270, text=label, font=('Segoe UI', 9))
                
                # Draw count
                canvas.create_text(x1 + bar_width/2, y1 - 10, text=str(count), font=('Segoe UI', 10, 'bold'))
                
            # Draw axes
            canvas.create_line(30, 250, 400, 250, width=2)  # X-axis
            canvas.create_line(30, 30, 30, 250, width=2)    # Y-axis
            
            # Title
            canvas.create_text(200, 20, text="Reminder Category Distribution", font=('Segoe UI', 12, 'bold'))
        else:
            canvas.create_text(200, 150, text="No data available", font=('Segoe UI', 12))
            
    def create_monthly_chart(self, parent):
        # Create a simple line chart for monthly reminders
        chart_frame = ttk.Frame(parent)
        chart_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Calculate monthly distribution for current year
        monthly_counts = defaultdict(int)
        current_year = datetime.datetime.now().year
        
        for date, reminders in self.reminders.items():
            try:
                date_obj = datetime.datetime.strptime(date, "%Y-%m-%d")
                if date_obj.year == current_year:
                    month_key = date_obj.strftime("%Y-%m")
                    monthly_counts[month_key] += len(reminders)
            except ValueError:
                pass  # Invalid date format
        
        # Create line chart
        canvas = tk.Canvas(chart_frame, bg='white')
        canvas.pack(fill=tk.BOTH, expand=True)
        
        if monthly_counts:
            # Sort by month
            sorted_months = sorted(monthly_counts.keys())
            counts = [monthly_counts[month] for month in sorted_months]
            
            # Draw line chart
            max_count = max(counts) if counts else 1
            
            # Points for the line
            points = []
            margin = 40
            chart_width = 500 - 2 * margin
            chart_height = 250 - 2 * margin
            
            for i, (month, count) in enumerate(zip(sorted_months, counts)):
                x = margin + (i / (len(sorted_months) - 1 if len(sorted_months) > 1 else 1)) * chart_width
                y = margin + chart_height - (count / max_count) * chart_height
                points.append((x, y))
                
            # Draw line
            for i in range(len(points) - 1):
                canvas.create_line(points[i], points[i+1], fill='#007bff', width=2)
                
            # Draw points
            for i, (x, y) in enumerate(points):
                canvas.create_oval(x-3, y-3, x+3, y+3, fill='#007bff', outline='')
                # Month label
                month_name = sorted_months[i][-2:]  # Get month number
                canvas.create_text(x, 280, text=month_name, font=('Segoe UI', 9))
                # Count label
                canvas.create_text(x, y-15, text=str(counts[i]), font=('Segoe UI', 9))
                
            # Draw axes
            canvas.create_line(margin, margin + chart_height, margin + chart_width, margin + chart_height, width=2)  # X-axis
            canvas.create_line(margin, margin, margin, margin + chart_height, width=2)  # Y-axis
            
            # Title
            canvas.create_text(250, 20, text=f"Monthly Reminder Count ({current_year})", font=('Segoe UI', 12, 'bold'))
        else:
            canvas.create_text(250, 150, text="No data available", font=('Segoe UI', 12))


if __name__ == '__main__':
    root = tk.Tk()
    app = EnhancedCalendarApp(root)
    root.mainloop()