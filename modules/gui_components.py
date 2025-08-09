"""
Reusable GUI components for the Space Weather Report application
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime


class StatusIndicator(ttk.Frame):
    """A status indicator widget with colored dot and text"""
    
    def __init__(self, parent, text="Status", **kwargs):
        super().__init__(parent, **kwargs)
        
        # Create canvas for colored dot
        self.canvas = tk.Canvas(self, width=16, height=16, highlightthickness=0)
        self.canvas.pack(side=tk.LEFT, padx=(0, 5))
        
        # Create status dot
        self.dot = self.canvas.create_oval(3, 3, 13, 13, fill="gray", outline="")
        
        # Create label
        self.label = ttk.Label(self, text=text)
        self.label.pack(side=tk.LEFT)
        
        # Status colors
        self.colors = {
            "ready": "#4CAF50",      # Green
            "working": "#2196F3",    # Blue
            "error": "#F44336",      # Red
            "warning": "#FF9800",    # Orange
            "inactive": "#9E9E9E"    # Gray
        }
        
    def set_status(self, status, text=None):
        """Set the status indicator color and optionally update text"""
        color = self.colors.get(status, self.colors["inactive"])
        self.canvas.itemconfig(self.dot, fill=color)
        
        if text is not None:
            self.label.config(text=text)


class ProgressDialog(tk.Toplevel):
    """A progress dialog for long-running operations"""
    
    def __init__(self, parent, title="Processing", message="Please wait..."):
        super().__init__(parent)
        
        self.title(title)
        self.transient(parent)
        self.grab_set()
        
        # Make dialog modal and center it
        self.geometry("400x150")
        self.center_window()
        
        # Disable close button
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        
        # Create content
        frame = ttk.Frame(self, padding="20")
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Message label
        self.message_label = ttk.Label(frame, text=message)
        self.message_label.pack(pady=(0, 10))
        
        # Progress bar
        self.progress = ttk.Progressbar(frame, mode='indeterminate', length=300)
        self.progress.pack(pady=(0, 10))
        self.progress.start()
        
        # Details label
        self.details_label = ttk.Label(frame, text="", foreground="gray")
        self.details_label.pack()
        
    def center_window(self):
        """Center the dialog on screen"""
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
        
    def update_message(self, message):
        """Update the main message"""
        self.message_label.config(text=message)
        self.update()
        
    def update_details(self, details):
        """Update the details text"""
        self.details_label.config(text=details)
        self.update()
        
    def close(self):
        """Close the dialog"""
        self.progress.stop()
        self.destroy()


class CollapsibleFrame(ttk.Frame):
    """A frame that can be collapsed/expanded"""
    
    def __init__(self, parent, text="", **kwargs):
        super().__init__(parent, **kwargs)
        
        self.show = tk.BooleanVar(value=True)
        
        # Header frame
        self.header_frame = ttk.Frame(self)
        self.header_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Toggle button
        self.toggle_button = ttk.Label(self.header_frame, text="▼", cursor="hand2")
        self.toggle_button.pack(side=tk.LEFT)
        self.toggle_button.bind("<Button-1>", self.toggle)
        
        # Title label
        self.title_label = ttk.Label(self.header_frame, text=text, font=("", 10, "bold"))
        self.title_label.pack(side=tk.LEFT, padx=(5, 0))
        self.title_label.bind("<Button-1>", self.toggle)
        
        # Content frame
        self.content_frame = ttk.Frame(self)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
        
    def toggle(self, event=None):
        """Toggle the frame's visibility"""
        if self.show.get():
            self.content_frame.pack_forget()
            self.toggle_button.config(text="▶")
            self.show.set(False)
        else:
            self.content_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=(0, 5))
            self.toggle_button.config(text="▼")
            self.show.set(True)
            
    def get_content_frame(self):
        """Get the frame where content should be placed"""
        return self.content_frame


class DataSourceCard(ttk.Frame):
    """A card widget for displaying data source status"""
    
    def __init__(self, parent, source_name, **kwargs):
        super().__init__(parent, relief=tk.RAISED, borderwidth=1, **kwargs)
        
        # Configure padding
        self.configure(padding="10")
        
        # Source name
        self.name_label = ttk.Label(self, text=source_name, font=("", 11, "bold"))
        self.name_label.grid(row=0, column=0, sticky=tk.W)
        
        # Status indicator
        self.status_indicator = StatusIndicator(self)
        self.status_indicator.grid(row=0, column=1, sticky=tk.E, padx=(10, 0))
        
        # Last update time
        self.time_label = ttk.Label(self, text="Never", foreground="gray")
        self.time_label.grid(row=1, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        # Data preview
        self.preview_label = ttk.Label(self, text="No data", foreground="gray")
        self.preview_label.grid(row=2, column=0, columnspan=2, sticky=tk.W, pady=(5, 0))
        
        # Configure grid
        self.columnconfigure(0, weight=1)
        
    def update_status(self, status, timestamp=None, preview=None):
        """Update the card's status"""
        # Map status to indicator state
        if status == "OK":
            self.status_indicator.set_status("ready", "Active")
        elif status == "Failed":
            self.status_indicator.set_status("error", "Failed")
        else:
            self.status_indicator.set_status("inactive", "Not checked")
            
        # Update timestamp
        if timestamp:
            self.time_label.config(text=f"Updated: {timestamp}")
        
        # Update preview
        if preview:
            # Truncate preview if too long
            if len(preview) > 50:
                preview = preview[:47] + "..."
            self.preview_label.config(text=preview)


class SettingsEntry(ttk.Frame):
    """A settings entry widget with label and input field"""
    
    def __init__(self, parent, label, value="", show_chars=False, browse_button=False, **kwargs):
        super().__init__(parent, **kwargs)
        
        # Variable for the value
        self.var = tk.StringVar(value=value)
        
        # Label
        label_widget = ttk.Label(self, text=label)
        label_widget.grid(row=0, column=0, sticky=tk.W, pady=2)
        
        # Entry
        show = "" if show_chars else "*"
        self.entry = ttk.Entry(self, textvariable=self.var, show=show, width=40)
        self.entry.grid(row=0, column=1, padx=(10, 0), sticky=(tk.W, tk.E))
        
        # Browse button (optional)
        if browse_button:
            self.browse_btn = ttk.Button(self, text="Browse", width=10)
            self.browse_btn.grid(row=0, column=2, padx=(5, 0))
            
        # Configure grid
        self.columnconfigure(1, weight=1)
        
    def get(self):
        """Get the current value"""
        return self.var.get()
        
    def set(self, value):
        """Set the value"""
        self.var.set(value)


class LogViewer(ttk.Frame):
    """A log viewer widget with filtering and search"""
    
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        
        # Toolbar
        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        
        # Filter by level
        ttk.Label(toolbar, text="Filter:").pack(side=tk.LEFT)
        self.filter_var = tk.StringVar(value="All")
        filter_combo = ttk.Combobox(toolbar, textvariable=self.filter_var, 
                                   values=["All", "Info", "Warning", "Error"],
                                   state="readonly", width=10)
        filter_combo.pack(side=tk.LEFT, padx=(5, 10))
        filter_combo.bind("<<ComboboxSelected>>", self.apply_filter)
        
        # Search
        ttk.Label(toolbar, text="Search:").pack(side=tk.LEFT)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(toolbar, textvariable=self.search_var, width=20)
        search_entry.pack(side=tk.LEFT, padx=(5, 5))
        search_entry.bind("<Return>", self.search)
        
        ttk.Button(toolbar, text="Find", command=self.search).pack(side=tk.LEFT)
        
        # Clear button
        ttk.Button(toolbar, text="Clear", command=self.clear).pack(side=tk.RIGHT)
        
        # Text widget with scrollbar
        text_frame = ttk.Frame(self)
        text_frame.pack(fill=tk.BOTH, expand=True)
        
        self.text = tk.Text(text_frame, wrap=tk.WORD)
        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Configure tags for different log levels
        self.text.tag_configure("INFO", foreground="black")
        self.text.tag_configure("WARNING", foreground="orange")
        self.text.tag_configure("ERROR", foreground="red", font=("", 10, "bold"))
        self.text.tag_configure("highlight", background="yellow")
        
        # Store all log entries
        self.entries = []
        
    def log(self, message, level="INFO"):
        """Add a log entry"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = f"[{timestamp}] [{level}] {message}\n"
        
        # Store entry
        self.entries.append((entry, level))
        
        # Add to text widget if it passes filter
        if self.filter_var.get() == "All" or self.filter_var.get() == level:
            self.text.insert(tk.END, entry, level)
            self.text.see(tk.END)
            
    def apply_filter(self, event=None):
        """Apply the selected filter"""
        self.text.delete(1.0, tk.END)
        
        filter_level = self.filter_var.get()
        for entry, level in self.entries:
            if filter_level == "All" or filter_level == level:
                self.text.insert(tk.END, entry, level)
                
    def search(self, event=None):
        """Search for text in the log"""
        # Remove previous highlights
        self.text.tag_remove("highlight", 1.0, tk.END)
        
        search_text = self.search_var.get()
        if not search_text:
            return
            
        # Search and highlight
        start = 1.0
        while True:
            pos = self.text.search(search_text, start, tk.END, nocase=True)
            if not pos:
                break
                
            end = f"{pos}+{len(search_text)}c"
            self.text.tag_add("highlight", pos, end)
            start = end
            
        # Move to first match
        first_match = self.text.search(search_text, 1.0, tk.END, nocase=True)
        if first_match:
            self.text.see(first_match)
            
    def clear(self):
        """Clear the log"""
        self.text.delete(1.0, tk.END)
        self.entries.clear()