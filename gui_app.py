#!/usr/bin/env python3
"""
Space Weather Report GUI Application
A tkinter-based interface for the space weather report generator
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import queue
import os
import sys
from datetime import datetime
import json
from pathlib import Path

# Add the current directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.scraper import scrape_all_sources
from modules.formatter import generate_daily_report
from modules.utilities import write_to_obsidian, notify_failure, extract_flare_info
from dotenv import load_dotenv, set_key, find_dotenv

# Load environment variables
load_dotenv()


class SpaceWeatherGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Space Weather Report Generator")
        self.root.geometry("900x700")
        
        # Create a queue for thread communication
        self.queue = queue.Queue()
        
        # Variables
        self.current_data = {}
        self.current_report = ""
        self.processing = False
        
        # Configure style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Create main container
        self.main_container = ttk.Frame(root, padding="10")
        self.main_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.main_container.columnconfigure(0, weight=1)
        self.main_container.rowconfigure(1, weight=1)
        
        # Create header
        self.create_header()
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(self.main_container)
        self.notebook.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        # Create tabs
        self.create_dashboard_tab()
        self.create_report_tab()
        self.create_data_preview_tab()
        self.create_settings_tab()
        self.create_log_tab()
        
        # Start periodic queue check
        self.check_queue()
        
    def create_header(self):
        """Create the header section with title and status"""
        header_frame = ttk.Frame(self.main_container)
        header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Title
        title_label = ttk.Label(header_frame, text="Space Weather Report Generator", 
                               font=('Helvetica', 16, 'bold'))
        title_label.grid(row=0, column=0, sticky=tk.W)
        
        # Status
        self.status_label = ttk.Label(header_frame, text="Ready", 
                                     foreground="green")
        self.status_label.grid(row=0, column=1, sticky=tk.E, padx=(20, 0))
        
        header_frame.columnconfigure(0, weight=1)
        
    def create_dashboard_tab(self):
        """Create the dashboard tab"""
        dashboard_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(dashboard_frame, text="Dashboard")
        
        # Quick actions section
        actions_frame = ttk.LabelFrame(dashboard_frame, text="Quick Actions", padding="10")
        actions_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Generate report button
        self.generate_btn = ttk.Button(actions_frame, text="Generate Report Now",
                                      command=self.generate_report_threaded,
                                      style="Accent.TButton")
        self.generate_btn.grid(row=0, column=0, padx=5)
        
        # Regenerate button
        self.regenerate_btn = ttk.Button(actions_frame, text="Regenerate Report",
                                        command=self.regenerate_report,
                                        state=tk.DISABLED)
        self.regenerate_btn.grid(row=0, column=1, padx=5)
        
        # Save to Obsidian button
        self.save_btn = ttk.Button(actions_frame, text="Save to Obsidian",
                                  command=self.save_to_obsidian,
                                  state=tk.DISABLED)
        self.save_btn.grid(row=0, column=2, padx=5)
        
        # Data sources status
        status_frame = ttk.LabelFrame(dashboard_frame, text="Data Sources Status", padding="10")
        status_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.source_status = {
            "NOAA Discussion": tk.StringVar(value="Not checked"),
            "UK Met Office": tk.StringVar(value="Not checked"),
            "Recent Flares": tk.StringVar(value="Not checked"),
            "Active Regions": tk.StringVar(value="Not checked")
        }
        
        for idx, (source, var) in enumerate(self.source_status.items()):
            ttk.Label(status_frame, text=f"{source}:").grid(row=idx, column=0, sticky=tk.W, pady=2)
            status_label = ttk.Label(status_frame, textvariable=var)
            status_label.grid(row=idx, column=1, sticky=tk.W, padx=(10, 0))
        
        # Progress bar
        self.progress = ttk.Progressbar(dashboard_frame, mode='indeterminate')
        self.progress.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=10)
        
        # Last run info
        info_frame = ttk.LabelFrame(dashboard_frame, text="Information", padding="10")
        info_frame.grid(row=3, column=0, sticky=(tk.W, tk.E))
        
        self.last_run_label = ttk.Label(info_frame, text="Last run: Never")
        self.last_run_label.grid(row=0, column=0, sticky=tk.W)
        
        dashboard_frame.columnconfigure(0, weight=1)
        
    def create_report_tab(self):
        """Create the report preview/edit tab"""
        report_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(report_frame, text="Report")

        # Create a PanedWindow for split view
        paned = ttk.PanedWindow(report_frame, orient=tk.HORIZONTAL)
        paned.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Left pane - Markdown editor
        left_frame = ttk.Frame(paned)

        # Toolbar for left pane
        left_toolbar = ttk.Frame(left_frame)
        left_toolbar.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(left_toolbar, text="Markdown Source:").pack(side=tk.LEFT)

        # Copy button
        ttk.Button(left_toolbar, text="Copy to Clipboard",
                  command=self.copy_report_to_clipboard).pack(side=tk.RIGHT, padx=5)

        # Report text area
        self.report_text = scrolledtext.ScrolledText(left_frame, wrap=tk.WORD, height=20)
        self.report_text.pack(fill=tk.BOTH, expand=True)
        self.report_text.bind('<<Modified>>', self.on_report_modified)

        # Right pane - Rendered preview
        right_frame = ttk.Frame(paned)

        # Toolbar for right pane
        right_toolbar = ttk.Frame(right_frame)
        right_toolbar.pack(fill=tk.X, pady=(0, 5))

        ttk.Label(right_toolbar, text="Rendered Preview:").pack(side=tk.LEFT)

        # Refresh button
        ttk.Button(right_toolbar, text="Refresh Preview",
                  command=self.update_preview).pack(side=tk.RIGHT, padx=5)

        # Try to use HTML rendering if available, otherwise fall back to text widget
        preview_frame = ttk.Frame(right_frame, relief=tk.SUNKEN, borderwidth=1)
        preview_frame.pack(fill=tk.BOTH, expand=True)

        try:
            from tkinterweb import HtmlFrame
            # Try to create the HtmlFrame - this may fail on some systems
            self.html_preview = HtmlFrame(preview_frame, fontscale=1.2)
            self.html_preview.pack(fill=tk.BOTH, expand=True)
            self.preview_text = None  # Not using text widget
            self.use_html_preview = True
            # Note: log method not available yet during init
        except (ImportError, tk.TclError, Exception) as e:
            # Fallback to text widget if HTML preview fails for any reason
            if hasattr(self, 'html_preview'):
                try:
                    self.html_preview.destroy()
                except:
                    pass

            # Note: log method not available yet during init
            self.preview_text = tk.Text(preview_frame, wrap=tk.WORD,
                                       background="white", foreground="black",
                                       padx=20, pady=20,
                                       font=('Georgia', 11))
            preview_scroll = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL,
                                          command=self.preview_text.yview)
            self.preview_text.configure(yscrollcommand=preview_scroll.set)

            self.preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            preview_scroll.pack(side=tk.RIGHT, fill=tk.Y)

            # Configure text tags for markdown rendering
            self.configure_preview_tags()
            self.use_html_preview = False
            self.html_preview = None

        # Add panes
        paned.add(left_frame, weight=1)
        paned.add(right_frame, weight=1)

        report_frame.columnconfigure(0, weight=1)
        report_frame.rowconfigure(0, weight=1)
        
    def create_data_preview_tab(self):
        """Create the data preview tab"""
        data_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(data_frame, text="Raw Data")
        
        # Create a notebook for different data sources
        self.data_notebook = ttk.Notebook(data_frame)
        self.data_notebook.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Create text widgets for each data source
        self.data_texts = {}
        for source in ["NOAA", "UK Met Office", "Flares", "Active Regions"]:
            frame = ttk.Frame(self.data_notebook)
            self.data_notebook.add(frame, text=source)
            
            text_widget = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=20)
            text_widget.pack(fill=tk.BOTH, expand=True)
            self.data_texts[source] = text_widget
        
        data_frame.columnconfigure(0, weight=1)
        data_frame.rowconfigure(0, weight=1)
        
    def create_settings_tab(self):
        """Create the settings tab"""
        settings_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(settings_frame, text="Settings")
        
        # Create scrollable frame
        canvas = tk.Canvas(settings_frame)
        scrollbar = ttk.Scrollbar(settings_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # API Settings
        api_frame = ttk.LabelFrame(scrollable_frame, text="API Settings", padding="10")
        api_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(api_frame, text="OpenAI API Key:").grid(row=0, column=0, sticky=tk.W)
        self.api_key_var = tk.StringVar(value=os.getenv("OPENAI_API_KEY", ""))
        api_key_entry = ttk.Entry(api_frame, textvariable=self.api_key_var, width=50, show="*")
        api_key_entry.grid(row=0, column=1, padx=(10, 0))
        
        # Obsidian Settings
        obsidian_frame = ttk.LabelFrame(scrollable_frame, text="Obsidian Settings", padding="10")
        obsidian_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        ttk.Label(obsidian_frame, text="Vault Path:").grid(row=0, column=0, sticky=tk.W)
        self.vault_path_var = tk.StringVar(value=os.getenv("OBSIDIAN_VAULT_PATH", ""))
        vault_entry = ttk.Entry(obsidian_frame, textvariable=self.vault_path_var, width=40)
        vault_entry.grid(row=0, column=1, padx=(10, 0))
        ttk.Button(obsidian_frame, text="Browse", 
                  command=self.browse_vault_path).grid(row=0, column=2, padx=(5, 0))
        
        # Email Settings
        email_frame = ttk.LabelFrame(scrollable_frame, text="Email Settings (for notifications)", padding="10")
        email_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        email_settings = [
            ("Sender Email:", "EMAIL_SENDER"),
            ("Sender Password:", "EMAIL_PASSWORD"),
            ("Receiver Email:", "EMAIL_RECEIVER"),
            ("SMTP Server:", "SMTP_SERVER"),
            ("SMTP Port:", "SMTP_PORT")
        ]
        
        self.email_vars = {}
        for idx, (label, env_var) in enumerate(email_settings):
            ttk.Label(email_frame, text=label).grid(row=idx, column=0, sticky=tk.W, pady=2)
            var = tk.StringVar(value=os.getenv(env_var, ""))
            self.email_vars[env_var] = var
            show = "*" if "password" in label.lower() else ""
            ttk.Entry(email_frame, textvariable=var, width=30, show=show).grid(row=idx, column=1, padx=(10, 0))
        
        # Save button
        ttk.Button(scrollable_frame, text="Save Settings", 
                  command=self.save_settings).grid(row=3, column=0, pady=10)
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        scrollable_frame.columnconfigure(0, weight=1)
        
    def create_log_tab(self):
        """Create the log tab"""
        log_frame = ttk.Frame(self.notebook, padding="10")
        self.notebook.add(log_frame, text="Logs")
        
        # Log text area
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=20)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Clear log button
        ttk.Button(log_frame, text="Clear Logs", 
                  command=lambda: self.log_text.delete(1.0, tk.END)).grid(row=1, column=0, pady=5)
        
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # Initial log entry
        self.log("Application started")

        # Log preview mode
        if hasattr(self, 'use_html_preview'):
            if self.use_html_preview:
                self.log("Using HTML preview mode for markdown rendering")
            else:
                self.log("Using text preview mode for markdown rendering (HTML unavailable on this system)")
        
    def log(self, message):
        """Add a message to the log"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
    def update_status(self, status, color="black"):
        """Update the status label"""
        self.status_label.config(text=status, foreground=color)
        
    def generate_report_threaded(self):
        """Generate report in a separate thread"""
        if self.processing:
            messagebox.showwarning("Processing", "Already generating a report. Please wait.")
            return
            
        self.processing = True
        self.generate_btn.config(state=tk.DISABLED)
        self.progress.start()
        self.update_status("Generating report...", "blue")
        
        # Start the generation in a new thread
        thread = threading.Thread(target=self.generate_report_worker)
        thread.daemon = True
        thread.start()
        
    def generate_report_worker(self):
        """Worker function for report generation"""
        try:
            # Step 1: Scrape data
            self.queue.put(("log", "Starting data collection..."))
            self.queue.put(("status", ("Collecting data...", "blue")))
            
            data = scrape_all_sources()
            self.current_data = data
            
            # Update data preview tabs
            self.queue.put(("data", data))
            
            # Update source status
            for source, key in [("NOAA Discussion", "noaa_discussion"),
                               ("UK Met Office", "ukmo_forecast"),
                               ("Recent Flares", "recent_flares"),
                               ("Active Regions", "active_regions")]:
                if data.get(key) and not data[key].startswith("Error"):
                    self.queue.put(("source_status", (source, "OK", "green")))
                else:
                    self.queue.put(("source_status", (source, "Failed", "red")))
            
            # Step 2: Generate report
            self.queue.put(("log", "Generating report with AI..."))
            self.queue.put(("status", ("Generating report...", "blue")))
            
            report = generate_daily_report(data)
            self.current_report = report
            
            # Update report tab
            self.queue.put(("report", report))
            
            # Success
            self.queue.put(("log", "Report generated successfully!"))
            self.queue.put(("status", ("Report ready", "green")))
            self.queue.put(("enable_buttons", True))
            self.queue.put(("last_run", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
            
        except Exception as e:
            error_msg = f"Error generating report: {str(e)}"
            self.queue.put(("log", error_msg))
            self.queue.put(("status", ("Error", "red")))
            self.queue.put(("error", error_msg))
            
        finally:
            self.queue.put(("stop_progress", None))
            self.queue.put(("processing", False))
            
    def regenerate_report(self):
        """Regenerate report using existing data"""
        if not self.current_data:
            messagebox.showwarning("No Data", "No data available. Please generate a report first.")
            return
            
        self.processing = True
        self.progress.start()
        self.update_status("Regenerating report...", "blue")
        
        thread = threading.Thread(target=self.regenerate_worker)
        thread.daemon = True
        thread.start()
        
    def regenerate_worker(self):
        """Worker function for report regeneration"""
        try:
            self.queue.put(("log", "Regenerating report with existing data..."))
            
            report = generate_daily_report(self.current_data)
            self.current_report = report
            
            self.queue.put(("report", report))
            self.queue.put(("log", "Report regenerated successfully!"))
            self.queue.put(("status", ("Report ready", "green")))
            
        except Exception as e:
            error_msg = f"Error regenerating report: {str(e)}"
            self.queue.put(("log", error_msg))
            self.queue.put(("error", error_msg))
            
        finally:
            self.queue.put(("stop_progress", None))
            self.queue.put(("processing", False))
            
    def save_to_obsidian(self):
        """Save the current report to Obsidian"""
        if not self.current_report:
            messagebox.showwarning("No Report", "No report to save. Please generate a report first.")
            return
            
        try:
            # Get the report text (might have been edited)
            report_content = self.report_text.get(1.0, tk.END).strip()
            
            # Save to Obsidian
            write_to_obsidian(report_content)
            
            self.log("Report saved to Obsidian vault")
            messagebox.showinfo("Success", "Report saved to Obsidian vault successfully!")
            
        except Exception as e:
            error_msg = f"Error saving to Obsidian: {str(e)}"
            self.log(error_msg)
            messagebox.showerror("Error", error_msg)
            
    def copy_report_to_clipboard(self):
        """Copy the report to clipboard"""
        report_content = self.report_text.get(1.0, tk.END).strip()
        if report_content:
            self.root.clipboard_clear()
            self.root.clipboard_append(report_content)
            self.log("Report copied to clipboard")
            messagebox.showinfo("Copied", "Report copied to clipboard!")
        else:
            messagebox.showwarning("No Report", "No report to copy.")
            
    def browse_vault_path(self):
        """Browse for Obsidian vault path"""
        path = filedialog.askdirectory(title="Select Obsidian Vault Directory")
        if path:
            self.vault_path_var.set(path)
            
    def save_settings(self):
        """Save settings to .env file"""
        try:
            env_file = find_dotenv()
            if not env_file:
                # Create .env file if it doesn't exist
                env_file = os.path.join(os.path.dirname(__file__), '.env')
                Path(env_file).touch()
            
            # Save API key
            if self.api_key_var.get():
                set_key(env_file, "OPENAI_API_KEY", self.api_key_var.get())
            
            # Save Obsidian path
            if self.vault_path_var.get():
                set_key(env_file, "OBSIDIAN_VAULT_PATH", self.vault_path_var.get())
            
            # Save email settings
            for env_var, var in self.email_vars.items():
                if var.get():
                    set_key(env_file, env_var, var.get())
            
            # Reload environment
            load_dotenv(override=True)
            
            self.log("Settings saved successfully")
            messagebox.showinfo("Success", "Settings saved successfully!")
            
        except Exception as e:
            error_msg = f"Error saving settings: {str(e)}"
            self.log(error_msg)
            messagebox.showerror("Error", error_msg)
            
    def check_queue(self):
        """Check the queue for updates from worker threads"""
        try:
            while True:
                msg_type, data = self.queue.get_nowait()
                
                if msg_type == "log":
                    self.log(data)
                elif msg_type == "status":
                    self.update_status(data[0], data[1])
                elif msg_type == "source_status":
                    source, status, color = data
                    self.source_status[source].set(f"{status}")
                elif msg_type == "data":
                    # Update data preview tabs
                    self.data_texts["NOAA"].delete(1.0, tk.END)
                    self.data_texts["NOAA"].insert(1.0, data.get("noaa_discussion", "No data"))
                    
                    self.data_texts["UK Met Office"].delete(1.0, tk.END)
                    self.data_texts["UK Met Office"].insert(1.0, data.get("ukmo_forecast", "No data"))
                    
                    self.data_texts["Flares"].delete(1.0, tk.END)
                    self.data_texts["Flares"].insert(1.0, data.get("recent_flares", "No data"))
                    
                    self.data_texts["Active Regions"].delete(1.0, tk.END)
                    self.data_texts["Active Regions"].insert(1.0, data.get("active_regions", "No data"))
                elif msg_type == "report":
                    self.report_text.delete(1.0, tk.END)
                    self.report_text.insert(1.0, data)
                    # Update the preview after a short delay to ensure text is loaded
                    self.root.after(100, self.update_preview)
                elif msg_type == "enable_buttons":
                    self.regenerate_btn.config(state=tk.NORMAL if data else tk.DISABLED)
                    self.save_btn.config(state=tk.NORMAL if data else tk.DISABLED)
                elif msg_type == "stop_progress":
                    self.progress.stop()
                elif msg_type == "processing":
                    self.processing = data
                    self.generate_btn.config(state=tk.DISABLED if data else tk.NORMAL)
                elif msg_type == "last_run":
                    self.last_run_label.config(text=f"Last run: {data}")
                elif msg_type == "error":
                    messagebox.showerror("Error", data)
                    
        except queue.Empty:
            pass
            
        # Schedule next check
        self.root.after(100, self.check_queue)
        
    def configure_preview_tags(self):
        """Configure text tags for markdown-style rendering"""
        if not self.preview_text:
            return  # Skip if using HTML preview

        # Normal text
        self.preview_text.tag_configure("normal", foreground="black")

        # Headers
        self.preview_text.tag_configure("h1", font=('Georgia', 18, 'bold'),
                                       foreground="black",
                                       spacing1=15, spacing3=10)
        self.preview_text.tag_configure("h2", font=('Georgia', 15, 'bold'),
                                       foreground="black",
                                       spacing1=12, spacing3=8)
        self.preview_text.tag_configure("h3", font=('Georgia', 13, 'bold'),
                                       foreground="black",
                                       spacing1=10, spacing3=6)

        # Text styles
        self.preview_text.tag_configure("bold", font=('Georgia', 11, 'bold'), foreground="black")
        self.preview_text.tag_configure("italic", font=('Georgia', 11, 'italic'), foreground="black")
        self.preview_text.tag_configure("code", font=('Courier', 10),
                                       background="#f0f0f0", foreground="black",
                                       spacing1=2, spacing3=2)

        # Lists
        self.preview_text.tag_configure("bullet", lmargin1=20, lmargin2=40, foreground="black")
        self.preview_text.tag_configure("number", lmargin1=20, lmargin2=40, foreground="black")

        # Table
        self.preview_text.tag_configure("table", font=('Courier', 10), foreground="black")
        self.preview_text.tag_configure("table_header", font=('Courier', 10, 'bold'),
                                       background="#e0e0e0", foreground="black")

        # Links
        self.preview_text.tag_configure("link", foreground="blue", underline=1)

        # Paragraphs
        self.preview_text.tag_configure("paragraph", spacing3=10, foreground="black")
        
    def on_report_modified(self, event=None):
        """Handle modifications to the report text"""
        # Reset the modified flag
        self.report_text.edit_modified(False)
        # Auto-update preview after a short delay
        self.root.after(500, self.update_preview)
        
    def update_preview(self):
        """Update the rendered preview of the markdown report"""
        try:
            # Get the markdown content
            markdown_content = self.report_text.get(1.0, tk.END).strip()

            # Debug: Log that we're updating preview
            if markdown_content:
                self.log(f"Updating preview with {len(markdown_content)} characters of content")

            if not markdown_content:
                if self.use_html_preview:
                    self.html_preview.load_html("<p>No content to preview</p>")
                elif self.preview_text:
                    self.preview_text.configure(state='normal')
                    self.preview_text.delete(1.0, tk.END)
                    self.preview_text.insert(1.0, "No content to preview")
                    self.preview_text.configure(state='disabled')
                return

            if self.use_html_preview:
                # Convert markdown to HTML and display
                try:
                    import markdown2
                    # Convert markdown to HTML with extra features
                    html_content = markdown2.markdown(
                        markdown_content,
                        extras=['tables', 'fenced-code-blocks', 'header-ids', 'strike', 'task_list']
                    )

                    # Add some basic CSS for better styling
                    styled_html = f"""
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <style>
                            body {{
                                font-family: Georgia, serif;
                                line-height: 1.6;
                                padding: 20px;
                                max-width: 800px;
                                margin: 0 auto;
                                background-color: #fafafa;
                            }}
                            h1 {{
                                color: #333;
                                border-bottom: 2px solid #4CAF50;
                                padding-bottom: 10px;
                            }}
                            h2 {{
                                color: #444;
                                margin-top: 25px;
                            }}
                            h3 {{
                                color: #555;
                                margin-top: 20px;
                            }}
                            table {{
                                border-collapse: collapse;
                                width: 100%;
                                margin: 15px 0;
                            }}
                            th, td {{
                                border: 1px solid #ddd;
                                padding: 8px;
                                text-align: left;
                            }}
                            th {{
                                background-color: #f2f2f2;
                                font-weight: bold;
                            }}
                            tr:nth-child(even) {{
                                background-color: #f9f9f9;
                            }}
                            code {{
                                background-color: #f4f4f4;
                                padding: 2px 4px;
                                border-radius: 3px;
                                font-family: 'Courier New', monospace;
                            }}
                            pre {{
                                background-color: #f4f4f4;
                                padding: 10px;
                                border-radius: 5px;
                                overflow-x: auto;
                            }}
                            blockquote {{
                                border-left: 4px solid #ddd;
                                margin: 0;
                                padding-left: 20px;
                                color: #666;
                            }}
                            ul, ol {{
                                margin-left: 20px;
                            }}
                            li {{
                                margin: 5px 0;
                            }}
                            hr {{
                                border: none;
                                height: 1px;
                                background-color: #ddd;
                                margin: 20px 0;
                            }}
                        </style>
                    </head>
                    <body>
                        {html_content}
                    </body>
                    </html>
                    """

                    self.html_preview.load_html(styled_html)

                except ImportError:
                    # Fallback if markdown2 is not available
                    basic_html = markdown_content.replace('\n', '<br>')
                    self.html_preview.load_html(f"<pre>{basic_html}</pre>")
            elif self.preview_text:
                # Use text widget rendering (fallback)
                self.log(f"Preview text widget exists: {self.preview_text}")

                # Clear the preview and enable it for editing
                self.preview_text.configure(state='normal', background='white', foreground='black')
                self.preview_text.delete(1.0, tk.END)

                # For now, just display the markdown content directly
                # This ensures something shows up in the preview
                self.preview_text.insert(1.0, markdown_content, 'normal')

                # Verify content was inserted
                actual_content = self.preview_text.get(1.0, tk.END).strip()
                self.log(f"Text preview updated with {len(actual_content)} chars (expected {len(markdown_content)})")

                # Optionally try to apply some basic formatting
                try:
                    # Apply basic formatting to headers
                    for line_num in range(1, int(self.preview_text.index('end-1c').split('.')[0]) + 1):
                        line_start = f"{line_num}.0"
                        line_end = f"{line_num}.end"
                        line_text = self.preview_text.get(line_start, line_end)

                        if line_text.startswith('# '):
                            self.preview_text.tag_add('h1', line_start, line_end)
                        elif line_text.startswith('## '):
                            self.preview_text.tag_add('h2', line_start, line_end)
                        elif line_text.startswith('### '):
                            self.preview_text.tag_add('h3', line_start, line_end)
                except Exception as format_error:
                    self.log(f"Could not apply formatting: {format_error}")

                # Make preview read-only using binding instead of state
                # This keeps the text visible while preventing edits
                self.preview_text.bind("<Key>", lambda e: "break")
                self.preview_text.bind("<Button-1>", lambda e: self.preview_text.focus_set())

                # Force update
                self.preview_text.update_idletasks()
            else:
                self.log("ERROR: No preview widget available!")

        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            if self.use_html_preview:
                self.html_preview.load_html(f"<p style='color: red;'>Error rendering preview: {str(e)}</p>")
            elif self.preview_text:
                self.preview_text.configure(state='normal')
                self.preview_text.delete(1.0, tk.END)
                self.preview_text.insert(1.0, f"Error rendering preview: {str(e)}\n\n{error_details}")
                self.preview_text.configure(state='disabled')
            self.log(f"Preview error: {str(e)}")
            
    def render_line(self, line, line_idx, all_lines):
        """Render a single line with markdown and HTML support"""
        # Check for markdown headers first
        if line.startswith('### '):
            self.render_text_with_html(line[4:], 'h3')
            self.preview_text.insert(tk.END, '\n')
        elif line.startswith('## '):
            self.render_text_with_html(line[3:], 'h2')
            self.preview_text.insert(tk.END, '\n')
        elif line.startswith('# '):
            self.render_text_with_html(line[2:], 'h1')
            self.preview_text.insert(tk.END, '\n')
        # Table handling
        elif '|' in line and '-' in line and set(line.replace(' ', '')) == {'|', '-'}:
            # Table separator line - skip it
            return
        elif line.strip().startswith('|') and line.strip().endswith('|'):
            # Table row
            cells = [cell.strip() for cell in line.strip().split('|')[1:-1]]
            # Check if it's a header (next line is separator)
            is_header = False
            try:
                if line_idx + 1 < len(all_lines):
                    next_line = all_lines[line_idx + 1]
                    if '|' in next_line and '-' in next_line:
                        is_header = True
            except:
                pass
            
            formatted_row = ' | '.join(cells) + '\n'
            if is_header:
                self.preview_text.insert(tk.END, formatted_row, 'table_header')
            else:
                self.preview_text.insert(tk.END, formatted_row, 'table')
        # Bullet points
        elif line.strip().startswith('- ') or line.strip().startswith('* '):
            self.preview_text.insert(tk.END, '• ', 'bullet')
            self.render_text_with_html(line.strip()[2:], 'bullet')
            self.preview_text.insert(tk.END, '\n')
        # Numbered lists
        elif len(line) > 2 and line[0].isdigit() and line[1] in '.):':
            self.preview_text.insert(tk.END, line.split(' ', 1)[0] + ' ', 'number')
            if ' ' in line:
                self.render_text_with_html(line.split(' ', 1)[1], 'number')
            self.preview_text.insert(tk.END, '\n')
        # Code blocks
        elif line.strip().startswith('```'):
            # Skip code fence markers
            return
        # Regular paragraph or line with potential HTML
        else:
            self.render_text_with_html(line, 'paragraph')
            self.preview_text.insert(tk.END, '\n')
            
    def render_text_with_html(self, text, default_tag='paragraph'):
        """Render text that may contain HTML tags and markdown formatting"""
        from html.parser import HTMLParser
        import re
        
        class HTMLRenderer(HTMLParser):
            def __init__(self, preview_widget, default_tag):
                super().__init__()
                self.preview = preview_widget
                self.default_tag = default_tag
                self.tag_stack = []
                self.current_tags = []
                
            def handle_starttag(self, tag, attrs):
                if tag in ['br']:
                    self.preview.insert(tk.END, '\n')
                elif tag == 'hr':
                    self.preview.insert(tk.END, '\n' + '—' * 40 + '\n', 'paragraph')
                elif tag in ['b', 'strong']:
                    self.tag_stack.append('bold')
                elif tag in ['i', 'em']:
                    self.tag_stack.append('italic')
                elif tag == 'code':
                    self.tag_stack.append('code')
                elif tag in ['h1', 'h2', 'h3']:
                    self.tag_stack.append(tag)
                elif tag == 'p':
                    if self.preview.index(tk.INSERT) != "1.0":
                        self.preview.insert(tk.END, '\n')
                    self.tag_stack.append('paragraph')
                    
            def handle_endtag(self, tag):
                if tag in ['b', 'strong'] and 'bold' in self.tag_stack:
                    self.tag_stack.remove('bold')
                elif tag in ['i', 'em'] and 'italic' in self.tag_stack:
                    self.tag_stack.remove('italic')
                elif tag == 'code' and 'code' in self.tag_stack:
                    self.tag_stack.remove('code')
                elif tag in ['h1', 'h2', 'h3'] and tag in self.tag_stack:
                    self.tag_stack.remove(tag)
                elif tag == 'p' and 'paragraph' in self.tag_stack:
                    self.tag_stack.remove('paragraph')
                    
            def handle_data(self, data):
                # Apply current tag or default
                tag = self.tag_stack[-1] if self.tag_stack else self.default_tag
                
                # Process markdown within the data
                self.process_markdown_in_text(data, tag)
                
            def process_markdown_in_text(self, text, current_tag):
                """Process markdown formatting within text"""
                # Pattern for markdown: bold (**text**), italic (*text*), code (`text`)
                pattern = r'(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)'
                parts = re.split(pattern, text)
                
                for part in parts:
                    if not part:
                        continue
                        
                    if part.startswith('**') and part.endswith('**') and len(part) > 4:
                        # Bold markdown
                        self.preview.insert(tk.END, part[2:-2], 'bold')
                    elif part.startswith('*') and part.endswith('*') and len(part) > 2 and not part.startswith('**'):
                        # Italic markdown
                        self.preview.insert(tk.END, part[1:-1], 'italic')
                    elif part.startswith('`') and part.endswith('`') and len(part) > 2:
                        # Code markdown
                        self.preview.insert(tk.END, part[1:-1], 'code')
                    else:
                        # Regular text with current tag
                        self.preview.insert(tk.END, part, current_tag)
        
        # Create parser and process the text
        parser = HTMLRenderer(self.preview_text, default_tag)
        try:
            parser.feed(text)
        except Exception as e:
            # If HTML parsing fails, fall back to simple text insertion
            self.preview_text.insert(tk.END, text, default_tag)


def main():
    """Main entry point for GUI application"""
    root = tk.Tk()
    app = SpaceWeatherGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()