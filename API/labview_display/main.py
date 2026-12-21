import sys
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MultipleLocator, FormatStrFormatter, MaxNLocator
import threading
from database_handler import DatabaseHandler
from config import TEST_TYPE_COLUMNS
from shutdown_manager import ShutdownManager

class DataDisplayApp:
    def __init__(self, root, fileid, stage_name):
        self.root = root
        self.fileid = fileid
        self.stage_name = stage_name
        self.db = DatabaseHandler()
        self.data = None
        self.columns_info = None
        self.selected_x_axis = None
        self.selected_y_axis = None
        self.stop_condition = None
        self.is_consolidation_test = False
        self.is_t90_t100_test = False
        
        # Configure window
        self.root.title(f"Test Data Viewer - File ID: {fileid} | Stage: {stage_name}")
        self.root.geometry("900x600")
        
        # Create main frame
        main_frame = ttk.Frame(root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Top control frame
        control_frame = ttk.LabelFrame(main_frame, text="Controls", padding=5)
        control_frame.pack(fill=tk.X, padx=5, pady=5)

        control_row1 = ttk.Frame(control_frame)
        control_row1.pack(fill=tk.X, pady=(0, 4))

        control_row2 = ttk.Frame(control_frame)
        control_row2.pack(fill=tk.X, pady=(0, 4))

        control_row3 = ttk.Frame(control_frame)
        control_row3.pack(fill=tk.X)
        
        # X-axis selection dropdown
        ttk.Label(control_row1, text="Select X-Axis:").pack(side=tk.LEFT, padx=5)
        self.x_axis_var = tk.StringVar()
        self.x_axis_dropdown = ttk.Combobox(control_row1, textvariable=self.x_axis_var, state='readonly', width=30)
        self.x_axis_dropdown['values'] = ['Elapsed Time', 'Square Root of Time', 'Log of Time']
        self.x_axis_dropdown.current(0)
        self.selected_x_axis = self.x_axis_dropdown.get()
        self.x_axis_dropdown.pack(side=tk.LEFT, padx=5)
        self.x_axis_dropdown.bind('<<ComboboxSelected>>', self.on_x_axis_changed)

        # Y-axis selection dropdown
        ttk.Label(control_row1, text="Select Y-Axis:").pack(side=tk.LEFT, padx=5)
        self.y_axis_var = tk.StringVar()
        self.y_axis_dropdown = ttk.Combobox(control_row1, textvariable=self.y_axis_var, state='readonly', width=30)
        self.y_axis_dropdown.pack(side=tk.LEFT, padx=5)
        self.y_axis_dropdown.bind('<<ComboboxSelected>>', self.on_y_axis_changed)

         # Refresh button (Row 3)
        ttk.Button(control_row1, text="Refresh Graph", command=self.refresh_graph).pack(side=tk.LEFT, padx=5)

        # Optional tangent point inputs for T90 (1-based point numbers)
        ttk.Label(control_row2, text="Tangent Pt1:").pack(side=tk.LEFT, padx=(5, 2))
        self.tangent_pt1_var = tk.StringVar()
        self.tangent_pt1_entry = ttk.Entry(control_row2, textvariable=self.tangent_pt1_var, width=6)
        self.tangent_pt1_entry.pack(side=tk.LEFT, padx=2)

        ttk.Label(control_row2, text="Pt2:").pack(side=tk.LEFT, padx=(8, 2))
        self.tangent_pt2_var = tk.StringVar()
        self.tangent_pt2_entry = ttk.Entry(control_row2, textvariable=self.tangent_pt2_var, width=6)
        self.tangent_pt2_entry.pack(side=tk.LEFT, padx=2)
        
        # Select Standard dropdown (Row 3)
        ttk.Label(control_row3, text="Select Standard:").pack(side=tk.LEFT, padx=(5, 5))
        self.standard_var = tk.StringVar()
        self.standard_dropdown = ttk.Combobox(control_row3, textvariable=self.standard_var, state='readonly', width=15)
        self.standard_dropdown['values'] = ['ASTM Standard', 'BS Standard']
        self.standard_dropdown.current(1)  # Default to BS
        self.standard_dropdown.pack(side=tk.LEFT, padx=5)
        self.standard_dropdown.bind('<<ComboboxSelected>>', self.on_standard_changed)
        
        # ASTM time method selection (only visible when ASTM is selected)
        ttk.Label(control_row3, text="ASTM Method:").pack(side=tk.LEFT, padx=(15, 5))
        self.astm_method_var = tk.StringVar()
        self.astm_method_dropdown = ttk.Combobox(control_row3, textvariable=self.astm_method_var, state='readonly', width=12)
        self.astm_method_dropdown['values'] = ['Square Root', 'Log Time']
        self.astm_method_dropdown.current(0)  # Default to Square Root
        self.astm_method_dropdown.pack(side=tk.LEFT, padx=5)
        self.astm_method_dropdown.bind('<<ComboboxSelected>>', self.on_astm_method_changed)
        self.astm_method_dropdown_label = control_row3.winfo_children()[-2]  # Get label widget
        
        # Hide ASTM method controls initially (BS Standard is default)
        self.astm_method_dropdown.pack_forget()
        self.astm_method_dropdown_label.pack_forget()
        
        # Info frame (below controls for test info)
        info_frame = ttk.LabelFrame(main_frame, text="Test Information", padding=5)
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        # Status label for test type and records
        self.status_label = ttk.Label(info_frame, text="Loading data...", foreground="blue")
        self.status_label.pack(anchor=tk.W, padx=5, pady=2)
        
        self.x_axis_hint_label = ttk.Label(info_frame, text="", foreground="darkblue", wraplength=800)
        self.x_axis_hint_label.pack(anchor=tk.W, padx=5, pady=2)

        # Stop condition label
        self.stop_condition_label = ttk.Label(info_frame, text="", foreground="darkgreen", wraplength=800)
        self.stop_condition_label.pack(anchor=tk.W, padx=5, pady=2)
        
        # Create notebook (tabs)
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Table tab
        table_frame = ttk.Frame(self.notebook)
        self.notebook.add(table_frame, text="Data Table")
        
        # Create Treeview for table display
        tree_scroll_y = ttk.Scrollbar(table_frame, orient=tk.VERTICAL)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        tree_scroll_x = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL)
        tree_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.tree = ttk.Treeview(
            table_frame,
            yscrollcommand=tree_scroll_y.set,
            xscrollcommand=tree_scroll_x.set
        )
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        tree_scroll_y.config(command=self.tree.yview)
        tree_scroll_x.config(command=self.tree.xview)
        
        # Graph tab
        graph_frame = ttk.Frame(self.notebook)
        self.notebook.add(graph_frame, text="Graph")
        self.graph_frame = graph_frame

        # T50 tab
        t50_frame = ttk.Frame(self.notebook)
        self.notebook.add(t50_frame, text="T50")
        self.t50_frame = t50_frame

        # T90 tab
        t90_frame = ttk.Frame(self.notebook)
        self.notebook.add(t90_frame, text="T90")
        self.t90_frame = t90_frame

        # T100 tab
        t100_frame = ttk.Frame(self.notebook)
        self.notebook.add(t100_frame, text="T100")
        self.t100_frame = t100_frame

        self.t50_status_label = ttk.Label(t50_frame, text="Load a consolidation stage to view T50.", foreground="darkblue")
        self.t50_status_label.pack(anchor=tk.W, padx=5, pady=5)
        self.t90_status_label = ttk.Label(t90_frame, text="Load a consolidation stage to view T90.", foreground="darkblue")
        self.t90_status_label.pack(anchor=tk.W, padx=5, pady=5)
        self.t100_status_label = ttk.Label(t100_frame, text="Load a consolidation stage to view T100.", foreground="darkblue")
        self.t100_status_label.pack(anchor=tk.W, padx=5, pady=5)

        # T50/T90/T100 tabs are only visible for test types 5 and 9.
        self.notebook.tab(self.t50_frame, state='hidden')
        self.notebook.tab(self.t90_frame, state='hidden')
        self.notebook.tab(self.t100_frame, state='hidden')
        
        # Load data asynchronously
        loading_thread = threading.Thread(target=self.load_data, daemon=True)
        loading_thread.start()
        
        # Start monitoring for shutdown signal
        self.start_shutdown_monitoring()
    
    def start_shutdown_monitoring(self):
        """Start monitoring for shutdown signal from LabVIEW"""
        self.check_shutdown_signal()
    
    def check_shutdown_signal(self):
        """Periodically check if shutdown signal is active"""
        if ShutdownManager.is_shutdown_signal_active():
            print("[SHUTDOWN] Shutdown signal detected - closing window")
            self.graceful_shutdown()
        else:
            # Check again in 500ms
            self.root.after(500, self.check_shutdown_signal)
    
    def graceful_shutdown(self):
        """Gracefully close the application"""
        try:
            # Close matplotlib figures to free resources
            plt.close('all')
        except:
            pass
        
        # Clear shutdown signal
        ShutdownManager.clear_shutdown_signal()
        
        # Close the window
        self.root.quit()
        self.root.destroy()
    
    def load_data(self):
        """Load data from database"""
        try:
            print(f"Loading data for: fileid={self.fileid}, stage_name={self.stage_name}")
            
            if not self.db.connect():
                self.show_error("Database Connection Failed", 
                              "Could not connect to database.\n\n"
                              "Check:\n"
                              "- MySQL is running\n"
                              "- config.py has correct credentials\n"
                              "- Database 'projectdata' exists")
                return
            
            print("Database connected")
            
            # Get available stages for debugging
            available_stages = self.db.get_available_stages(self.fileid)
            print(f"Available stages: {available_stages}")
            
            if self.stage_name not in available_stages:
                stages_str = "\n".join([f"  - {s}" for s in available_stages]) if available_stages else "  (None found)"
                self.show_error("Stage Not Found", 
                              f"Stage '{self.stage_name}' not found.\n\n"
                              f"Available stages for File ID {self.fileid}:\n{stages_str}\n\n"
                              "Check:\n"
                              "- Stage name spelling (case-sensitive)\n"
                              "- File ID exists\n"
                              "- Data exists in database")
                return
            
            self.data, self.columns_info = self.db.get_stage_data(self.fileid, self.stage_name)
            
            # Get stop condition for this stage
            self.stop_condition = self.db.get_stop_condition(self.fileid, self.stage_name)
            
            self.db.disconnect()
            
            if self.data is None:
                self.show_error("Data Not Found", 
                              f"No data found for File ID: {self.fileid}, Stage: {self.stage_name}\n\n"
                              "Check:\n"
                              "- File ID and stage name are correct\n"
                              "- Data exists in historydata table\n"
                              "- Test type is properly configured")
                return
            
            if len(self.data) == 0:
                self.show_error("Empty Result", 
                              f"No records found in the database for this stage.\n\n"
                              "File ID: {self.fileid}\n"
                              "Stage: {self.stage_name}")
                return
            
            print(f"Data loaded successfully: {len(self.data)} records")
            
            # Update UI in main thread
            self.root.after(0, self.display_data)
            
        except Exception as e:
            print(f"Exception occurred: {e}")
            import traceback
            traceback.print_exc()
            self.show_error("Error", f"An error occurred:\n\n{str(e)}")

    
    def display_data(self):
        """Display loaded data in table and update dropdowns"""
        try:
            if not self.data:
                return
            
            # Update test type and records label
            status_text = f"Test Type: {self.columns_info['name']} | Records: {len(self.data)}"
            self.status_label.config(text=status_text, foreground="green")
            self.is_consolidation_test = "Consolidation" in self.columns_info['name']
            self.is_t90_t100_test = self.columns_info['name'] in {
                TEST_TYPE_COLUMNS.get(5, {}).get('name'),
                TEST_TYPE_COLUMNS.get(9, {}).get('name'),
            }
            
            # Update stop condition label
            if self.stop_condition:
                # Handle list of stop conditions
                if isinstance(self.stop_condition, list):
                    stop_text = "Stop Conditions:\n"
                    for i, condition in enumerate(self.stop_condition, 1):
                        stop_text += f"  {i}. {condition}\n"
                    self.stop_condition_label.config(text=stop_text.rstrip())
                else:
                    self.stop_condition_label.config(text=f"Stop Condition: {self.stop_condition}")
            else:
                self.stop_condition_label.config(text="")
            
            # Convert to DataFrame for easier handling
            df = pd.DataFrame(self.data)
            
            # Display table
            self.display_table(df)
            
            # Update Y-axis dropdown with available columns
            available_columns = self.columns_info['columns']
            self.y_axis_dropdown['values'] = available_columns
            if available_columns:
                self.y_axis_dropdown.current(0)
                self.selected_y_axis = available_columns[0]

            self.configure_x_axis_options()
            self.update_astm_method_visibility()
            self.update_t90_t100_tabs_visibility()
            
            # Display initial graph
            self.refresh_graph()

            # Populate T90 and T100 tabs
            if self.is_t90_t100_test:
                self.refresh_t50_tab()
                self.refresh_t90_tab()
                self.refresh_t100_tab()
            
        except Exception as e:
            self.show_error("Display Error", f"Error displaying data: {str(e)}")
    
    def display_table(self, df):
        """Display data in treeview table"""
        try:
            # Clear existing data
            for item in self.tree.get_children():
                self.tree.delete(item)
            
            # Set columns
            self.tree['columns'] = list(df.columns)
            self.tree.column('#0', width=0, stretch=tk.NO)
            
            # Configure column headings and widths
            for col in df.columns:
                self.tree.column(col, anchor=tk.W, width=100)
                self.tree.heading(col, text=col, anchor=tk.W)
            
            # Add data rows
            for idx, row in df.iterrows():
                values = [row[col] for col in df.columns]
                self.tree.insert('', tk.END, values=values)
            
        except Exception as e:
            print(f"Table display error: {e}")
    
    def on_y_axis_changed(self, event=None):
        """Handle Y-axis dropdown change"""
        self.selected_y_axis = self.y_axis_var.get()
        self.refresh_graph()

    def on_x_axis_changed(self, event=None):
        """Handle X-axis dropdown change"""
        self.selected_x_axis = self.x_axis_var.get()
        self.refresh_graph()

    def on_standard_changed(self, event=None):
        """Handle standard dropdown change"""
        self.configure_x_axis_options()
        self.update_astm_method_visibility()
        self.refresh_graph()

    def on_astm_method_changed(self, event=None):
        """Handle ASTM method (sqrt vs log) change"""
        self.refresh_graph()

    def _get_selected_standard(self):
        """Return the currently selected consolidation standard."""
        standard = self.standard_var.get().strip()
        if standard in {'ASTM Standard', 'BS Standard'}:
            return standard
        return 'ASTM Standard'

    def _get_standard_x_axis(self):
        """Return the x-axis name implied by the selected standard."""
        return 'Square Root of Time' if self._get_selected_standard() == 'BS Standard' else 'Log of Time'

    def _format_minutes_value(self, value):
        """Format a time value for display in minutes."""
        if value is None:
            return 'N/A'
        try:
            if not np.isfinite(value):
                return 'N/A'
        except Exception:
            return 'N/A'
        return f"{value:.2f} min"

    def _format_y_value(self, value):
        """Format a settlement/Y-axis value for display."""
        if value is None:
            return 'N/A'
        try:
            if not np.isfinite(value):
                return 'N/A'
        except Exception:
            return 'N/A'
        return f"{value:.3f}"

    def _prepare_consolidation_work(self, df, target_col):
        """Normalize elapsed-time and settlement data for consolidation calculations."""
        work = df[['elapsetime', target_col]].copy()
        work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
        work['Minutes'] = work['elapsetime'].apply(self._time_to_minutes)
        work = work.dropna(subset=['Minutes', target_col])
        work = work[work['Minutes'] > 0].copy()
        work = work.drop_duplicates(subset=['Minutes'], keep='first').copy()

        if len(work) == 0:
            return None

        work['SqrtMinutes'] = np.sqrt(work['Minutes'])
        work['LogMinutes'] = np.log10(work['Minutes'])
        return work

    def _find_crossing_time(self, x_values, y_values, target_value):
        """Find the x value where the monotonic curve crosses the target settlement."""
        if len(x_values) < 2:
            return None

        for idx in range(1, len(y_values)):
            y0 = float(y_values[idx - 1])
            y1 = float(y_values[idx])
            x0 = float(x_values[idx - 1])
            x1 = float(x_values[idx])

            crossed = (y0 <= target_value <= y1) or (y0 >= target_value >= y1)
            if not crossed:
                continue

            if abs(y1 - y0) < 1e-12:
                return x1

            fraction = (target_value - y0) / (y1 - y0)
            return x0 + (fraction * (x1 - x0))

        return None

    def _interpolate_y_at_x(self, x_values, y_values, x_query):
        """Linearly interpolate y at x_query on sorted x_values."""
        if len(x_values) < 2:
            return None

        x0 = float(x_values[0])
        x1 = float(x_values[-1])
        if x_query < x0 or x_query > x1:
            return None

        return float(np.interp(x_query, x_values, y_values))

    def _fit_initial_line(self, x_values, y_values):
        """Fit the initial straight line used by the consolidation methods."""
        if len(x_values) < 2:
            return None

        tangent_indices = self._get_tangent_indices(len(x_values))
        if tangent_indices is not None:
            idx_a, idx_b = tangent_indices
            x1 = float(x_values[idx_a])
            y1 = float(y_values[idx_a])
            x2 = float(x_values[idx_b])
            y2 = float(y_values[idx_b])
            if abs(x2 - x1) < 1e-12:
                return None
            slope = (y2 - y1) / (x2 - x1)
            intercept = y1 - (slope * x1)
            mode_label = f"Manual (pts {idx_a + 1} & {idx_b + 1})"
            return slope, intercept, mode_label

        count = min(4, len(x_values))
        if count < 2:
            return None

        slope, intercept = np.polyfit(x_values[:count], y_values[:count], 1)
        return float(slope), float(intercept), "Auto (first 4 pts)"

    def _calculate_taylor_result(self, work, target_col):
        """Calculate T90 from the square-root-of-time method."""
        if work is None or len(work) < 5:
            return None

        fit = self._fit_initial_line(work['SqrtMinutes'].to_numpy(dtype=float), work[target_col].to_numpy(dtype=float))
        if fit is None:
            return None

        slope, d0_intercept, mode_label = fit
        x_search = np.linspace(0, float(work['SqrtMinutes'].max()), 1000)
        data_interp = np.interp(
            x_search,
            work['SqrtMinutes'].to_numpy(dtype=float),
            work[target_col].to_numpy(dtype=float),
        )
        line_115 = d0_intercept + (slope / 1.15) * x_search

        idx = np.argmin(np.abs(line_115[10:] - data_interp[10:])) + 10
        sqrt_t90 = float(x_search[idx])
        t90 = sqrt_t90 ** 2
        d90 = float(data_interp[idx])

        return {
            'work': work,
            'slope': float(slope),
            'd0_intercept': float(d0_intercept),
            'sqrt_t90': sqrt_t90,
            't90': float(t90),
            'd90': d90,
            'mode_label': mode_label,
        }

    def _calculate_standard_results(self, df, target_col):
        """Calculate T50, T90, and T100 according to the selected standard."""
        work = self._prepare_consolidation_work(df, target_col)
        if work is None or len(work) < 5:
            return None

        standard = self._get_selected_standard()
        taylor_result = self._calculate_taylor_result(work, target_col)
        if taylor_result is None:
            return None

        settlement = work[target_col].to_numpy(dtype=float)
        minutes = work['Minutes'].to_numpy(dtype=float)

        if standard == 'BS Standard':
            # BS Standard: uses square root of time for all calculations
            x_values = work['SqrtMinutes'].to_numpy(dtype=float)
            tail_count = max(5, int(np.ceil(len(work) * 0.2)))
            d100 = float(np.mean(settlement[-tail_count:]))
            sqrt_t100 = self._find_crossing_time(x_values, settlement, d100)
            t100 = float(sqrt_t100 ** 2) if sqrt_t100 is not None and sqrt_t100 > 0 else float(minutes[-1])
            d50 = taylor_result['d0_intercept'] + (0.5 * (d100 - taylor_result['d0_intercept']))
            sqrt_t50 = self._find_crossing_time(x_values, settlement, d50)
            t50 = float(sqrt_t50 ** 2) if sqrt_t50 is not None and sqrt_t50 > 0 else np.nan

            return {
                'standard': standard,
                'axis_kind': 'sqrt',
                'axis_label': 'Square Root of Time (sqrt(min))',
                'axis_title': 'Square Root of Time',
                'work': work,
                'taylor': taylor_result,
                'd0': float(taylor_result['d0_intercept']),
                'd50': float(d50),
                't50': t50,
                'd90': float(taylor_result['d90']),
                't90': float(taylor_result['t90']),
                'd100': d100,
                't100': t100,
                'sqrt_t100': float(np.sqrt(t100)) if np.isfinite(t100) and t100 > 0 else None,
                'mode_label': taylor_result['mode_label'],
            }

        # ASTM Standard: check user's method preference
        astm_method = self.astm_method_var.get()
        
        if astm_method == 'Square Root':
            # ASTM with square root of time
            return self._calculate_astm_sqrt_results(work, taylor_result, settlement, minutes, target_col)
        else:
            # ASTM with log time (existing implementation)
            return self._calculate_astm_log_results(work, taylor_result, settlement, minutes, target_col)

    def _calculate_astm_sqrt_results(self, work, taylor_result, settlement, minutes, target_col):
        """Calculate ASTM T50, T90, T100 using square root of time method."""
        x_values = work['SqrtMinutes'].to_numpy(dtype=float)
        
        # Calculate d0 from ASTM method: d0 = 2*d_t - d_4t
        t1 = float(minutes[0])
        d_t1 = float(settlement[0])
        d_4t1 = self._interpolate_y_at_x(minutes, settlement, 4.0 * t1)
        if d_4t1 is None:
            d0 = float(taylor_result['d0_intercept'])
        else:
            d0 = float((2.0 * d_t1) - d_4t1)
        
        # T90 from Taylor root-time method
        t90 = float(taylor_result['t90'])
        d90 = float(taylor_result['d90'])
        
        # T100 estimation from tail
        tail_count = max(5, int(np.ceil(len(work) * 0.2)))
        d100 = float(np.mean(settlement[-tail_count:]))
        
        # T50 calculation: d50 is at 50% of consolidation
        d50 = d0 + (0.5 * (d100 - d0))
        sqrt_t50 = self._find_crossing_time(x_values, settlement, d50)
        t50 = float(sqrt_t50 ** 2) if sqrt_t50 is not None and sqrt_t50 > 0 else np.nan
        
        # T100 from sqrt crossing
        sqrt_t100 = self._find_crossing_time(x_values, settlement, d100)
        t100 = float(sqrt_t100 ** 2) if sqrt_t100 is not None and sqrt_t100 > 0 else float(minutes[-1])
        
        return {
            'standard': 'ASTM Standard',
            'astm_method': 'Square Root',
            'axis_kind': 'sqrt',
            'axis_label': 'Square Root of Time (sqrt(min))',
            'axis_title': 'Square Root of Time',
            'work': work,
            'taylor': taylor_result,
            'd0': d0,
            'd50': float(d50),
            't50': t50,
            'd90': d90,
            't90': t90,
            'd100': d100,
            't100': t100,
            'sqrt_t100': float(np.sqrt(t100)) if np.isfinite(t100) and t100 > 0 else None,
            'mode_label': taylor_result['mode_label'],
        }

    def _calculate_astm_log_results(self, work, taylor_result, settlement, minutes, target_col):
        """Calculate ASTM T50, T90, T100 using log time method."""
        x_values = work['LogMinutes'].to_numpy(dtype=float)
        tail_count = max(5, int(np.ceil(len(work) * 0.2)))
        primary_count = min(4, len(work))
        if primary_count < 2:
            return None

        primary_slope, primary_intercept = np.polyfit(x_values[:primary_count], settlement[:primary_count], 1)
        secondary_slope, secondary_intercept = np.polyfit(x_values[-tail_count:], settlement[-tail_count:], 1)

        if abs(primary_slope - secondary_slope) < 1e-12:
            return None

        log_t100 = (secondary_intercept - primary_intercept) / (primary_slope - secondary_slope)
        d100 = primary_slope * log_t100 + primary_intercept
        log_t100_curve = self._find_crossing_time(x_values, settlement, d100)
        if log_t100_curve is not None:
            log_t100_plot = float(log_t100_curve)
            t100 = float(10.0 ** log_t100_plot)
        else:
            log_t100_plot = float(log_t100)
            t100 = float(10.0 ** log_t100)

        # ASTM log-time method: d0 from points at t and 4t (d0 = 2*d_t - d_4t).
        t1 = float(minutes[0])
        d_t1 = float(settlement[0])
        d_4t1 = self._interpolate_y_at_x(minutes, settlement, 4.0 * t1)
        if d_4t1 is None:
            d0 = float(primary_intercept)
        else:
            d0 = float((2.0 * d_t1) - d_4t1)

        d50 = d0 + (0.5 * (d100 - d0))
        log_t50 = self._find_crossing_time(x_values, settlement, d50)
        t50 = float(10.0 ** log_t50) if log_t50 is not None else np.nan

        return {
            'standard': 'ASTM Standard',
            'astm_method': 'Log Time',
            'axis_kind': 'log',
            'axis_label': 'Log10(Time, min)',
            'axis_title': 'Log Time',
            'work': work,
            'taylor': taylor_result,
            'd0': d0,
            'd50': float(d50),
            't50': t50,
            'd90': float(taylor_result['d90']),
            't90': float(taylor_result['t90']),
            'd100': float(d100),
            't100': t100,
            'log_t100': log_t100_plot,
            'log_t100_theoretical': float(log_t100),
            'mode_label': 'ASTM log-time',
            'primary_line': (float(primary_slope), float(primary_intercept)),
            'secondary_line': (float(secondary_slope), float(secondary_intercept)),
        }

    def _draw_standard_consolidation_plot(self, ax, result, target_col, focus='all'):
        """Draw the standard-specific consolidation plot with optional focus on T50/T90/T100."""
        work = result['work']
        settlement = pd.to_numeric(work[target_col], errors='coerce').to_numpy(dtype=float)

        if result['axis_kind'] == 'sqrt':
            x_values = work['SqrtMinutes'].to_numpy(dtype=float)
            t100_sqrt = result.get('sqrt_t100')
            if t100_sqrt is None and np.isfinite(result.get('t100', np.nan)) and result['t100'] > 0:
                t100_sqrt = float(np.sqrt(result['t100']))
            x_limit = max(1.0, float(x_values.max()) * 1.05, float(t100_sqrt) * 1.05 if t100_sqrt is not None else 0.0)
            ax.set_xlim(0, x_limit)

            x_line_range = np.array([0.0, float(x_values[min(7, len(x_values) - 1)])])
            ax.plot(x_line_range, result['taylor']['d0_intercept'] + result['taylor']['slope'] * x_line_range, 'r--', label='Initial Tangent', alpha=0.7)
            ax.plot(x_line_range, result['taylor']['d0_intercept'] + (result['taylor']['slope'] / 1.15) * x_line_range, 'g--', label='1.15 Line', alpha=0.7)
            ax.plot(x_values, settlement, color='blue', marker='o', linestyle='-', linewidth=2.0, markersize=5, markerfacecolor='white', markeredgewidth=1.0, label='Measured Data', zorder=10)

            ax.invert_yaxis()
            top_limit_frame = ax.get_ylim()[1]
            if focus in ('all', 't90') and np.isfinite(result['t90']):
                ax.plot(result['taylor']['sqrt_t90'], result['d90'], 'ro', markersize=8, zorder=5)
                ax.vlines(x=result['taylor']['sqrt_t90'], ymin=top_limit_frame, ymax=result['d90'], colors='black', linestyles=':', linewidth=1.2)
                ax.hlines(y=result['d90'], xmin=0, xmax=result['taylor']['sqrt_t90'], colors='black', linestyles=':', linewidth=1.2)
                ax.annotate(f"T90 = {result['t90']:.2f} min", (result['taylor']['sqrt_t90'], result['d90']), xytext=(10, 10), textcoords="offset points", color='red', fontweight='bold')

            if focus in ('all', 't50') and np.isfinite(result['t50']):
                sqrt_t50 = np.sqrt(result['t50'])
                ax.plot(sqrt_t50, result['d50'], 'mo', markersize=7, zorder=5)
                ax.vlines(x=sqrt_t50, ymin=top_limit_frame, ymax=result['d50'], colors='black', linestyles=':', linewidth=1.2)
                ax.hlines(y=result['d50'], xmin=0, xmax=sqrt_t50, colors='black', linestyles=':', linewidth=1.2)
                ax.annotate(f"T50 = {result['t50']:.2f} min", (sqrt_t50, result['d50']), xytext=(10, -18), textcoords="offset points", color='magenta', fontweight='bold')

            if focus in ('all', 't100') and np.isfinite(result['t100']):
                sqrt_t100 = result.get('sqrt_t100')
                if sqrt_t100 is None:
                    sqrt_t100 = float(np.sqrt(result['t100']))
                ax.plot(sqrt_t100, result['d100'], 'co', markersize=7, zorder=5)
                ax.vlines(x=sqrt_t100, ymin=top_limit_frame, ymax=result['d100'], colors='black', linestyles=':', linewidth=1.2)
                ax.hlines(y=result['d100'], xmin=0, xmax=sqrt_t100, colors='black', linestyles=':', linewidth=1.2)
                ax.annotate(f"T100 = {result['t100']:.2f} min", (sqrt_t100, result['d100']), xytext=(10, 8), textcoords="offset points", color='teal', fontweight='bold')

            ax.plot(0, result['d0'], 'rs', markersize=5)
            ax.annotate(f"d0 = {result['d0']:.3f}", (0, result['d0']), xytext=(8, 0), textcoords="offset points", color='red', fontweight='bold', va='center')
            ax.set_title(f'{result["standard"]} Consolidation (Square Root Time) - {target_col} [{result["mode_label"]}]')
            ax.set_xlabel(result['axis_label'])
            ax.set_ylabel(target_col)
            ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
            ax.yaxis.set_major_formatter(FormatStrFormatter('%.3f'))
            ax.yaxis.set_minor_locator(MaxNLocator(nbins=12))
            ax.grid(True, which='both', linestyle=':', alpha=0.5)
            ax.legend(loc='upper right')
            return

        x_values = work['LogMinutes'].to_numpy(dtype=float)
        ax.plot(x_values, settlement, color='blue', marker='o', linestyle='-', linewidth=2.0, markersize=5, markerfacecolor='white', markeredgewidth=1.0, label='Measured Data', zorder=10)

        x_min = float(np.nanmin(x_values))
        x_max = float(np.nanmax(x_values))
        if np.isfinite(result.get('log_t100', np.nan)):
            x_min = min(x_min, float(result['log_t100']))
            x_max = max(x_max, float(result['log_t100']))
        if np.isfinite(result.get('t50', np.nan)) and result['t50'] > 0:
            t50_log = float(np.log10(result['t50']))
            x_min = min(x_min, t50_log)
            x_max = max(x_max, t50_log)
        if x_max <= x_min:
            x_max = x_min + 1.0
        margin = max(0.05, (x_max - x_min) * 0.05)
        ax.set_xlim(min(0.0, x_min) - margin, x_max + margin)

        if 'primary_line' in result and 'secondary_line' in result:
            m1, c1 = result['primary_line']
            m2, c2 = result['secondary_line']
            x_line = np.array([x_min, x_max])
            ax.plot(x_line, m1 * x_line + c1, 'r--', label='Primary Line', alpha=0.7)
            ax.plot(x_line, m2 * x_line + c2, 'g--', label='Secondary Line', alpha=0.7)

        ax.invert_yaxis()

        if focus in ('all', 't50') and np.isfinite(result['t50']):
            log_t50 = np.log10(result['t50'])
            ax.axhline(result['d50'], color='orange', linestyle=':', linewidth=1.2, label='T50 Level')
            ax.vlines(x=log_t50, ymin=ax.get_ylim()[0], ymax=result['d50'], colors='black', linestyles=':', linewidth=1.2)
            ax.plot(log_t50, result['d50'], 'mo', markersize=7, zorder=5)
            ax.annotate(f"T50 = {result['t50']:.2f} min", (log_t50, result['d50']), xytext=(10, 10), textcoords="offset points", color='magenta', fontweight='bold')

        if focus in ('all', 't100') and np.isfinite(result['t100']):
            ax.axhline(result['d100'], color='teal', linestyle=':', linewidth=1.2, label='T100 Level')
            ax.vlines(x=result['log_t100'], ymin=ax.get_ylim()[0], ymax=result['d100'], colors='black', linestyles=':', linewidth=1.2)
            ax.plot(result['log_t100'], result['d100'], 'co', markersize=7, zorder=5)
            ax.annotate(f"T100 = {result['t100']:.2f} min", (result['log_t100'], result['d100']), xytext=(10, -18), textcoords="offset points", color='teal', fontweight='bold')

        if focus in ('all', 't90') and np.isfinite(result['t90']):
            log_t90 = np.log10(result['t90'])
            ax.axhline(result['d90'], color='red', linestyle=':', linewidth=1.2, label='T90 Level')
            ax.vlines(x=log_t90, ymin=ax.get_ylim()[0], ymax=result['d90'], colors='black', linestyles=':', linewidth=1.2)
            ax.plot(log_t90, result['d90'], 'ro', markersize=7, zorder=5)
            ax.annotate(f"T90 = {result['t90']:.2f} min", (log_t90, result['d90']), xytext=(10, 10), textcoords="offset points", color='red', fontweight='bold')
        ax.set_title(f'{result["standard"]} Consolidation (Log Time) - {target_col} [{result["mode_label"]}]')
        ax.set_xlabel(result['axis_label'])
        ax.set_ylabel(target_col)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
        ax.yaxis.set_major_formatter(FormatStrFormatter('%.3f'))
        ax.yaxis.set_minor_locator(MaxNLocator(nbins=12))
        ax.grid(True, which='both', linestyle=':', alpha=0.5)
        ax.legend(loc='upper right')

    def configure_x_axis_options(self):
        """Set x-axis options based on the current test type."""
        # Start with time-based options
        options = ['Elapsed Time', 'Square Root of Time', 'Log of Time']
        
        # Add all data columns
        configured_columns = self.columns_info.get('columns', []) if self.columns_info else []
        for column_name in configured_columns:
            if column_name not in options:
                options.append(column_name)

        # For consolidation tests, provide hint about standard axis
        if self.is_t90_t100_test:
            standard = self._get_selected_standard()
            astm_method = self.astm_method_var.get() if standard == 'ASTM Standard' else None
            if standard == 'BS Standard':
                hint_text = "For BS Standard: Use 'Square Root of Time' axis"
            elif astm_method == 'Square Root':
                hint_text = "For ASTM Standard (Square Root): Use 'Square Root of Time' axis"
            else:
                hint_text = "For ASTM Standard (Log Time): Use 'Log of Time' axis"
        else:
            hint_text = ""

        self.x_axis_dropdown['values'] = options

        current_value = self.x_axis_var.get()
        if current_value not in options:
            self.x_axis_dropdown.current(0)
            self.selected_x_axis = options[0]
        else:
            self.selected_x_axis = current_value

        self.x_axis_hint_label.config(text=hint_text)

    def update_astm_method_visibility(self):
        """Show/hide ASTM method dropdown based on selected standard."""
        standard = self._get_selected_standard()
        # Find the label and dropdown widgets for ASTM method
        parent = self.astm_method_dropdown.master
        children = parent.winfo_children()
        
        # Find the label (should be before the dropdown)
        label_widget = None
        dropdown_widget = None
        for idx, child in enumerate(children):
            if child == self.astm_method_dropdown:
                dropdown_widget = child
                # Look backwards for the label
                for j in range(idx - 1, -1, -1):
                    if hasattr(children[j], 'cget'):
                        try:
                            if 'ASTM Method' in str(children[j].cget('text')):
                                label_widget = children[j]
                                break
                        except:
                            pass
                break
        
        if standard == 'ASTM Standard':
            # Show the ASTM method controls
            if label_widget is not None:
                label_widget.pack(side=tk.LEFT, padx=(15, 5))
            if dropdown_widget is not None:
                dropdown_widget.pack(side=tk.LEFT, padx=5)
        else:
            # Hide the ASTM method controls
            if label_widget is not None:
                label_widget.pack_forget()
            if dropdown_widget is not None:
                dropdown_widget.pack_forget()

    def update_t90_t100_tabs_visibility(self):
        """Show T50/T90/T100 tabs only for test types 5 and 9."""
        if self.is_t90_t100_test:
            self.notebook.tab(self.t50_frame, state='normal')
            self.notebook.tab(self.t90_frame, state='normal')
            self.notebook.tab(self.t100_frame, state='normal')
        else:
            self.notebook.tab(self.t50_frame, state='hidden')
            self.notebook.tab(self.t90_frame, state='hidden')
            self.notebook.tab(self.t100_frame, state='hidden')
    
    def refresh_graph(self):
        """Refresh the graph with selected X-axis and Y-axis"""
        try:
            if not self.data or not self.selected_x_axis or not self.selected_y_axis:
                return
            
            # Clear previous graph
            for widget in self.graph_frame.winfo_children():
                widget.destroy()
            
            # Convert to DataFrame
            df = pd.DataFrame(self.data)
            
            # Create figure
            fig = Figure(figsize=(10, 5), dpi=100)
            ax = fig.add_subplot(111)
            
            # Convert elapsetime from TIME format (HH:MM:SS) to numeric seconds
            def time_to_seconds(time_str):
                """Convert HH:MM:SS to total seconds"""
                if pd.isna(time_str):
                    return None
                try:
                    time_str = str(time_str).strip()
                    parts = time_str.split(':')
                    if len(parts) == 3:
                        hours, minutes, seconds = map(float, parts)
                        return hours * 3600 + minutes * 60 + seconds
                    else:
                        # Try to convert directly if already numeric
                        return float(time_str)
                except:
                    return None
            
            # Apply conversion
            elapsed_seconds = df['elapsetime'].apply(time_to_seconds)
            elapsed_minutes = elapsed_seconds / 60.0
            y_data = pd.to_numeric(df[self.selected_y_axis], errors='coerce')

            if self.selected_x_axis == 'Elapsed Time':
                x_data = elapsed_seconds
                x_label = 'Elapsed Time (HH:MM:SS)'
                x_title = 'Time'
            elif self.selected_x_axis == 'Square Root of Time':
                x_data = elapsed_minutes.apply(lambda value: np.sqrt(value) if pd.notna(value) and value >= 0 else np.nan)
                x_label = 'Square Root of Time (sqrt(min))'
                x_title = 'Root Time'
            elif self.selected_x_axis == 'Log of Time':
                x_data = elapsed_minutes.apply(lambda value: np.log10(value) if pd.notna(value) and value > 0 else np.nan)
                x_label = 'Log10(Time, min)'
                x_title = 'Log Time'
            elif self.selected_x_axis in df.columns:
                x_data = pd.to_numeric(df[self.selected_x_axis], errors='coerce')
                x_label = self.selected_x_axis
                x_title = self.selected_x_axis
            else:
                x_data = elapsed_seconds
                x_label = 'Elapsed Time (HH:MM:SS)'
                x_title = 'Time'
            
            # Remove NaN values
            mask = ~(pd.isna(x_data) | pd.isna(y_data))
            x_data = x_data[mask]
            y_data = y_data[mask]
            elapsed_seconds = elapsed_seconds[mask]
            
            # Debug output
            print(f"\n[GRAPH] Plotting graph:")
            print(f"  X-axis ({self.selected_x_axis}) - min: {x_data.min():.4f}, max: {x_data.max():.4f}")
            print(f"  Y-axis ({self.selected_y_axis}) - min: {y_data.min():.4f}, max: {y_data.max():.4f}")
            print(f"  Data points: {len(x_data)}")
            
            if len(x_data) == 0:
                print(f"  [ERROR] No valid data points to plot!")
                error_label = ttk.Label(self.graph_frame, text="No valid data to plot", foreground="red")
                error_label.pack(padx=10, pady=10)
                return
            
            # Plot
            ax.plot(x_data, y_data, 'b-', linewidth=1.5, marker='o', markersize=3)
            
            if self.selected_x_axis == 'Elapsed Time':
                # Format x-axis to display time as HH:MM:SS (30-minute intervals)
                def seconds_to_time_str(seconds, pos):
                    """Convert seconds to HH:MM:SS format"""
                    total_seconds = int(seconds)
                    hours = total_seconds // 3600
                    minutes = (total_seconds % 3600) // 60
                    secs = 0  # Always show 00 for seconds on major grid
                    return f"{hours:02d}:{minutes:02d}:{secs:02d}"

                formatter = FuncFormatter(seconds_to_time_str)
                ax.xaxis.set_major_formatter(formatter)

                # Auto-determine interval based on total time range
                total_time = elapsed_seconds.max() - elapsed_seconds.min()
                if total_time <= 3600:  # <= 1 hour: use 10-minute intervals
                    interval = 600  # 10 minutes
                elif total_time <= 10800:  # <= 3 hours: use 30-minute intervals
                    interval = 1800  # 30 minutes
                else:  # > 3 hours: use 1-hour intervals
                    interval = 3600  # 1 hour

                ax.xaxis.set_major_locator(MultipleLocator(interval))

            ax.set_xlabel(x_label, fontsize=10)
            ax.set_ylabel(self.selected_y_axis, fontsize=10)
            standard_suffix = f" [{self._get_selected_standard()}]" if self.is_t90_t100_test else ""
            ax.set_title(f"{self.columns_info['name']}{standard_suffix} - {self.selected_y_axis} vs {x_title}", fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3)
            
            fig.tight_layout()
            
            # Embed in tkinter
            canvas = FigureCanvasTkAgg(fig, master=self.graph_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            
            # Add hover tooltip
            self._add_hover_tooltip(canvas, fig, ax, x_data, y_data, elapsed_seconds)

            # Keep T50/T90/T100 tabs in sync with latest control selections.
            if self.is_t90_t100_test:
                self.refresh_t50_tab()
                self.refresh_t90_tab()
                self.refresh_t100_tab()
            
            print(f"[OK] Graph rendered successfully")
            
        except Exception as e:
            print(f"[ERROR] Graph error: {e}")
            import traceback
            traceback.print_exc()
            error_label = ttk.Label(self.graph_frame, text=f"Error displaying graph: {str(e)}", foreground="red")
            error_label.pack(padx=10, pady=10)

    def refresh_t50_tab(self):
        """Render the consolidation T50 tab."""
        try:
            for widget in self.t50_frame.winfo_children():
                widget.destroy()

            if not self.data or not self.columns_info:
                self.t50_status_label = ttk.Label(self.t50_frame, text="No data loaded.", foreground="darkblue")
                self.t50_status_label.pack(anchor=tk.W, padx=5, pady=5)
                return

            if not self.is_t90_t100_test:
                self.t50_status_label = ttk.Label(self.t50_frame, text="T50 is available for consolidation tests only.", foreground="darkblue")
                self.t50_status_label.pack(anchor=tk.W, padx=5, pady=5)
                return

            standard = self._get_selected_standard()
            self.t50_status_label = ttk.Label(
                self.t50_frame,
                text=f"{standard} consolidation results for T50.",
                foreground="darkblue",
                wraplength=800,
            )
            self.t50_status_label.pack(anchor=tk.W, padx=5, pady=5)

            df = pd.DataFrame(self.data).copy()
            if 'elapsetime' not in df.columns:
                ttk.Label(self.t50_frame, text="Missing elapsetime column.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            target_col = self._get_consolidation_target_column(df)
            if not target_col:
                ttk.Label(self.t50_frame, text="No settlement column found for T50/T90/T100.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            result = self._calculate_standard_results(df, target_col)
            if result is None:
                ttk.Label(self.t50_frame, text="Unable to calculate T50/T90/T100 from the current data.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            ttk.Label(
                self.t50_frame,
                text=f"T50 = {self._format_minutes_value(result['t50'])} | {self._format_y_value(result['d50'])}",
                foreground="darkgreen",
            ).pack(anchor=tk.W, padx=5, pady=2)

            fig = Figure(figsize=(10, 5), dpi=100)
            ax_t50 = fig.add_subplot(111)
            self._draw_standard_consolidation_plot(ax_t50, result, target_col, focus='t50')

            fig.tight_layout()

            canvas = FigureCanvasTkAgg(fig, master=self.t50_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        except Exception as e:
            print(f"[ERROR] T50 tab error: {e}")
            import traceback
            traceback.print_exc()
            ttk.Label(self.t50_frame, text=f"Error displaying T50: {str(e)}", foreground="red").pack(anchor=tk.W, padx=5, pady=5)

    def refresh_t90_tab(self):
        """Render the consolidation T90 tab."""
        try:
            for widget in self.t90_frame.winfo_children():
                widget.destroy()

            if not self.data or not self.columns_info:
                self.t90_status_label = ttk.Label(self.t90_frame, text="No data loaded.", foreground="darkblue")
                self.t90_status_label.pack(anchor=tk.W, padx=5, pady=5)
                return

            if not self.is_t90_t100_test:
                self.t90_status_label = ttk.Label(self.t90_frame, text="T90 is available for consolidation tests only.", foreground="darkblue")
                self.t90_status_label.pack(anchor=tk.W, padx=5, pady=5)
                return

            standard = self._get_selected_standard()
            self.t90_status_label = ttk.Label(
                self.t90_frame,
                text=f"{standard} consolidation results for T90.",
                foreground="darkblue",
                wraplength=800,
            )
            self.t90_status_label.pack(anchor=tk.W, padx=5, pady=5)

            df = pd.DataFrame(self.data).copy()
            if 'elapsetime' not in df.columns:
                ttk.Label(self.t90_frame, text="Missing elapsetime column.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            target_col = self._get_consolidation_target_column(df)
            if not target_col:
                ttk.Label(self.t90_frame, text="No settlement column found for T90/T100.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            result = self._calculate_standard_results(df, target_col)
            if result is None:
                ttk.Label(self.t90_frame, text="Unable to calculate T50/T90/T100 from the current data.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            ttk.Label(
                self.t90_frame,
                text=f"T90 = {self._format_minutes_value(result['t90'])} | {self._format_y_value(result['d90'])}",
                foreground="darkgreen",
            ).pack(anchor=tk.W, padx=5, pady=2)

            fig = Figure(figsize=(10, 5), dpi=100)
            ax_t90 = fig.add_subplot(111)

            self._draw_standard_consolidation_plot(ax_t90, result, target_col, focus='t90')

            fig.tight_layout()

            canvas = FigureCanvasTkAgg(fig, master=self.t90_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        except Exception as e:
            print(f"[ERROR] T90 tab error: {e}")
            import traceback
            traceback.print_exc()
            ttk.Label(self.t90_frame, text=f"Error displaying T90: {str(e)}", foreground="red").pack(anchor=tk.W, padx=5, pady=5)

    def refresh_t100_tab(self):
        """Render the consolidation T100 tab."""
        try:
            for widget in self.t100_frame.winfo_children():
                widget.destroy()

            if not self.data or not self.columns_info:
                self.t100_status_label = ttk.Label(self.t100_frame, text="No data loaded.", foreground="darkblue")
                self.t100_status_label.pack(anchor=tk.W, padx=5, pady=5)
                return

            if not self.is_t90_t100_test:
                self.t100_status_label = ttk.Label(self.t100_frame, text="T100 is available for consolidation tests only.", foreground="darkblue")
                self.t100_status_label.pack(anchor=tk.W, padx=5, pady=5)
                return

            standard = self._get_selected_standard()
            self.t100_status_label = ttk.Label(
                self.t100_frame,
                text=f"{standard} consolidation results for T100.",
                foreground="darkblue",
                wraplength=800,
            )
            self.t100_status_label.pack(anchor=tk.W, padx=5, pady=5)

            df = pd.DataFrame(self.data).copy()
            if 'elapsetime' not in df.columns:
                ttk.Label(self.t100_frame, text="Missing elapsetime column.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            target_col = self._get_consolidation_target_column(df)
            if not target_col:
                ttk.Label(self.t100_frame, text="No settlement column found for T100.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            result = self._calculate_standard_results(df, target_col)
            if result is None:
                ttk.Label(self.t100_frame, text="Unable to calculate T50/T90/T100 from the current data.", foreground="red").pack(anchor=tk.W, padx=5, pady=5)
                return

            ttk.Label(
                self.t100_frame,
                text=f"T100 = {self._format_minutes_value(result['t100'])} | {self._format_y_value(result['d100'])}",
                foreground="darkgreen",
            ).pack(anchor=tk.W, padx=5, pady=2)

            fig = Figure(figsize=(10, 5), dpi=100)
            ax_t100 = fig.add_subplot(111)
            self._draw_standard_consolidation_plot(ax_t100, result, target_col, focus='t100')

            fig.tight_layout()

            canvas = FigureCanvasTkAgg(fig, master=self.t100_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        except Exception as e:
            print(f"[ERROR] T100 tab error: {e}")
            import traceback
            traceback.print_exc()
            ttk.Label(self.t100_frame, text=f"Error displaying T100: {str(e)}", foreground="red").pack(anchor=tk.W, padx=5, pady=5)

    def _get_consolidation_target_column(self, df):
        """Pick target column for consolidation plots using config index 3 (zero-based)."""
        test_name = self.columns_info.get('name') if self.columns_info else None

        # Explicit user mapping:
        # - Test type 9 (Isotropic Consolidation) -> Volume Change
        # - Test type 5 (Consolidation Step Loading) -> Height Settlement
        if test_name == TEST_TYPE_COLUMNS.get(9, {}).get('name') and 'Volume Change' in df.columns:
            return 'Volume Change'

        if test_name == TEST_TYPE_COLUMNS.get(5, {}).get('name') and 'Height Settlement' in df.columns:
            return 'Height Settlement'

        # Fallback for other consolidation-like cases.
        if self.columns_info and isinstance(self.columns_info, dict):
            configured_columns = self.columns_info.get('columns', [])
            if len(configured_columns) > 3:
                configured_target = configured_columns[3]
                if configured_target in df.columns:
                    return configured_target

        if 'Pore Pressure' in df.columns:
            return 'Pore Pressure'

        if self.selected_y_axis and self.selected_y_axis in df.columns:
            return self.selected_y_axis

        return None

    def _time_to_minutes(self, time_value):
        """Convert HH:MM:SS elapsed time to minutes."""
        try:
            if pd.isna(time_value):
                return np.nan
            parts = list(map(float, str(time_value).split(':')))
            if len(parts) == 3:
                return parts[0] * 60 + parts[1] + parts[2] / 60
        except Exception:
            pass
        return np.nan

    def _calculate_t90(self, df, target_col):
        """Calculate T90 using Taylor root-time method."""
        work = df[['elapsetime', target_col]].copy()
        work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
        work['Minutes'] = work['elapsetime'].apply(self._time_to_minutes)
        work = work.dropna(subset=['Minutes', target_col])
        work = work[work['Minutes'] > 0].sort_values('Minutes')
        if len(work) < 5:
            return None

        work['SqrtMinutes'] = np.sqrt(work['Minutes'])
        work = work.drop_duplicates(subset=['SqrtMinutes'], keep='first').copy()
        if len(work) < 5:
            return None

        tangent_indices = self._get_tangent_indices(len(work))
        if tangent_indices is not None:
            idx_a, idx_b = tangent_indices
            x1 = float(work['SqrtMinutes'].iloc[idx_a])
            y1 = float(work[target_col].iloc[idx_a])
            x2 = float(work['SqrtMinutes'].iloc[idx_b])
            y2 = float(work[target_col].iloc[idx_b])

            if abs(x2 - x1) < 1e-12:
                return None

            slope = (y2 - y1) / (x2 - x1)
            d0_intercept = y1 - (slope * x1)
            mode_label = f"Manual (pts {idx_a + 1} & {idx_b + 1})"
        else:
            init_df = work.head(4)
            slope, d0_intercept = np.polyfit(init_df['SqrtMinutes'], init_df[target_col], 1)
            mode_label = "Auto (first 4 pts)"

        x_search = np.linspace(0, work['SqrtMinutes'].max(), 1000)
        data_interp = np.interp(x_search, work['SqrtMinutes'].to_numpy(dtype=float), work[target_col].to_numpy(dtype=float))
        line_115 = d0_intercept + (slope / 1.15) * x_search

        idx = np.argmin(np.abs(line_115[10:] - data_interp[10:])) + 10
        sqrt_t90 = x_search[idx]
        t90 = sqrt_t90 ** 2
        d90 = data_interp[idx]

        return {
            'work': work,
            'slope': slope,
            'd0_intercept': d0_intercept,
            'sqrt_t90': sqrt_t90,
            't90': t90,
            'd90': d90,
            'mode_label': mode_label,
        }

    def _get_tangent_indices(self, row_count):
        """Get optional user-defined tangent point indices (0-based), else None."""
        pt1 = self.tangent_pt1_var.get().strip()
        pt2 = self.tangent_pt2_var.get().strip()

        if not pt1 and not pt2:
            return None

        try:
            idx_a = int(float(pt1)) - 1
            idx_b = int(float(pt2)) - 1
        except Exception:
            return None

        if idx_a < 0 or idx_b < 0 or idx_a >= row_count or idx_b >= row_count or idx_a == idx_b:
            return None

        return (min(idx_a, idx_b), max(idx_a, idx_b))

    def _calculate_t100(self, df, target_col):
        """Estimate T100 from the late-time plateau."""
        work = df[['elapsetime', target_col]].copy()
        work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
        work['Minutes'] = work['elapsetime'].apply(self._time_to_minutes)
        work = work.dropna(subset=['Minutes', target_col])
        work = work[work['Minutes'] > 0].sort_values('Minutes')
        if len(work) < 5:
            return None

        tail_count = max(5, int(np.ceil(len(work) * 0.2)))
        final_settlement = float(work[target_col].tail(tail_count).mean())
        initial_settlement = float(work[target_col].iloc[0])
        threshold_settlement = initial_settlement + (0.99 * (final_settlement - initial_settlement))

        minutes = work['Minutes'].to_numpy(dtype=float)
        settlement = work[target_col].to_numpy(dtype=float)
        t100_minutes = float(minutes[-1])

        for idx in range(1, len(work)):
            y0 = settlement[idx - 1]
            y1 = settlement[idx]
            x0 = minutes[idx - 1]
            x1 = minutes[idx]
            crossed = (y0 <= threshold_settlement <= y1) or (y0 >= threshold_settlement >= y1)
            if not crossed:
                continue
            if abs(y1 - y0) < 1e-9:
                t100_minutes = float(x1)
            else:
                fraction = (threshold_settlement - y0) / (y1 - y0)
                t100_minutes = float(x0 + (fraction * (x1 - x0)))
            break

        return {
            'final_settlement': final_settlement,
            'threshold_settlement': threshold_settlement,
            't100_minutes': t100_minutes,
            'log_t100': float(np.log10(t100_minutes)) if t100_minutes > 0 else None,
            'tail_count': tail_count,
        }

    def _draw_t90_plot(self, ax, result, target_col):
        """Draw the Taylor root-time T90 plot."""
        work = result['work']
        work = work.copy()
        work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
        x_max = float(work['SqrtMinutes'].max()) if len(work) > 0 else 1.0
        ax.set_xlim(0, max(1.0, x_max * 1.05))

        x_limit = work['SqrtMinutes'].iloc[min(7, len(work) - 1)]
        x_line_range = np.array([0, x_limit])
        ax.plot(x_line_range, result['d0_intercept'] + result['slope'] * x_line_range, 'r--', label='Initial Tangent', alpha=0.7)
        ax.plot(x_line_range, result['d0_intercept'] + (result['slope'] / 1.15) * x_line_range, 'g--', label='1.15 Line', alpha=0.7)

        # Draw the measured data last so it stays visible above the construction lines.
        ax.plot(
            work['SqrtMinutes'],
            work[target_col],
            color='blue',
            marker='o',
            linestyle='-',
            linewidth=2.0,
            markersize=5,
            markerfacecolor='white',
            markeredgewidth=1.0,
            label='Measured Data',
            zorder=10,
        )

        ax.invert_yaxis()

        top_limit_frame = ax.get_ylim()[1]
        ax.plot(result['sqrt_t90'], result['d90'], 'ro', markersize=8, zorder=5)
        ax.vlines(x=result['sqrt_t90'], ymin=top_limit_frame, ymax=result['d90'], colors='black', linestyles=':', linewidth=1.2)
        ax.hlines(y=result['d90'], xmin=0, xmax=result['sqrt_t90'], colors='black', linestyles=':', linewidth=1.2)
        ax.plot(0, result['d0_intercept'], 'rs', markersize=5)
        ax.annotate(f"d0 = {result['d0_intercept']:.3f}", (0, result['d0_intercept']), xytext=(8, 0), textcoords="offset points", color='red', fontweight='bold', va='center')
        ax.annotate(f"T90 = {result['t90']:.2f} min", (result['sqrt_t90'], result['d90']), xytext=(10, 10), textcoords="offset points", color='red', fontweight='bold')
        mode_suffix = result.get('mode_label', 'Auto')
        ax.set_title(f'Taylor Root-Time Consolidation (T90) - {target_col} [{mode_suffix}]')
        ax.set_xlabel(r'Square Root of Time ($\sqrt{min}$)')
        ax.set_ylabel(target_col)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
        ax.yaxis.set_major_formatter(FormatStrFormatter('%.3f'))
        ax.yaxis.set_minor_locator(MaxNLocator(nbins=12))
        ax.grid(True, which='both', linestyle=':', alpha=0.5)
        ax.legend(loc='lower right')

    def _draw_t100_plot(self, ax, df, target_col, result):
        """Draw the log-time T100 estimate plot."""
        work = df[['elapsetime', target_col]].copy()
        work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
        work['Minutes'] = work['elapsetime'].apply(self._time_to_minutes)
        work = work.dropna(subset=['Minutes', target_col])
        work = work[work['Minutes'] > 0].sort_values('Minutes')
        if len(work) < 5:
            ax.text(0.5, 0.5, 'Not enough data for T100', ha='center', va='center', transform=ax.transAxes)
            ax.set_axis_off()
            return

        log_minutes = np.log10(work['Minutes'].to_numpy(dtype=float))
        settlement = work[target_col].to_numpy(dtype=float)
        x_min = float(np.nanmin(log_minutes))
        x_max = float(np.nanmax(log_minutes))
        if x_max <= x_min:
            x_max = x_min + 1.0
        margin = max(0.05, (x_max - x_min) * 0.05)
        ax.set_xlim(min(0.0, x_min) - margin, x_max + margin)

        if result is not None:
            ax.axhline(result['threshold_settlement'], color='orange', linestyle='--', linewidth=1.2, label='Estimated 99% of d100')
            if result['log_t100'] is not None:
                ax.vlines(x=result['log_t100'], ymin=ax.get_ylim()[0], ymax=result['threshold_settlement'], colors='black', linestyles=':', linewidth=1.2)
                ax.plot(result['log_t100'], result['threshold_settlement'], 'ro', markersize=8, zorder=5)
                ax.annotate(f"T100 = {result['t100_minutes']:.2f} min", (result['log_t100'], result['threshold_settlement']), xytext=(10, 10), textcoords="offset points", color='red', fontweight='bold')
            ax.annotate(f"d100 = {result['final_settlement']:.3f}", (log_minutes[-1], result['final_settlement']), xytext=(10, -15), textcoords="offset points", color='orange', fontweight='bold')

        # Draw the measured data last so it stays visible above the estimate line.
        ax.plot(
            log_minutes,
            settlement,
            color='blue',
            marker='o',
            linestyle='-',
            linewidth=2.0,
            markersize=5,
            markerfacecolor='white',
            markeredgewidth=1.0,
            label='Measured Data',
            zorder=10,
        )

        ax.invert_yaxis()

        ax.set_title(f'Log-Time Consolidation (T100 estimate) - {target_col}')
        ax.set_xlabel(r'Log$_{10}$(Time, min)')
        ax.set_ylabel(target_col)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6))
        ax.yaxis.set_major_formatter(FormatStrFormatter('%.3f'))
        ax.yaxis.set_minor_locator(MaxNLocator(nbins=12))
        ax.grid(True, which='both', linestyle=':', alpha=0.5)
        ax.legend(loc='lower right')
    
    
    def _add_hover_tooltip(self, canvas, fig, ax, x_data, y_data, elapsed_seconds):
        """Add hover tooltip to graph showing X,Y values"""
        # Create annotation (initially hidden)
        annot = ax.annotate("", xy=(0, 0), xytext=(10, 10),
                           textcoords="offset points",
                           bbox=dict(boxstyle="round,pad=0.7", facecolor="gray", edgecolor="black", linewidth=1),
                           arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=0", color="black"),
                           fontsize=8,
                           color="white")
        annot.set_visible(False)
        
        # Store data as numpy arrays for distance calculation
        x_array = np.array(x_data.values)
        y_array = np.array(y_data.values)
        time_array = np.array(elapsed_seconds.values)
        
        def on_hover(event):
            """Handle mouse hover event"""
            if event.inaxes != ax or event.xdata is None or event.ydata is None:
                annot.set_visible(False)
                fig.canvas.draw_idle()
                return
            
            try:
                # Get axis limits for normalization
                x_range = ax.get_xlim()[1] - ax.get_xlim()[0]
                y_range = ax.get_ylim()[1] - ax.get_ylim()[0]
                
                # Calculate normalized distance to each point
                x_dist = (x_array - event.xdata) / x_range
                y_dist = (y_array - event.ydata) / y_range
                dist = np.sqrt(x_dist**2 + y_dist**2)
                
                # Find nearest point
                closest_idx = np.argmin(dist)
                
                # Threshold for showing tooltip
                if dist[closest_idx] < 0.05:
                    x_val = x_array[closest_idx]
                    y_val = y_array[closest_idx]
                    time_val = time_array[closest_idx]
                    
                    # Convert seconds back to HH:MM:SS
                    hours = int(time_val) // 3600
                    minutes = (int(time_val) % 3600) // 60
                    seconds = int(time_val) % 60
                    time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
                    
                    # Smart positioning to keep tooltip inside plot area
                    offset_x = 10
                    offset_y = 10
                    
                    # If point is in upper half, move tooltip down (inside)
                    if y_val > (ax.get_ylim()[0] + ax.get_ylim()[1]) / 2:
                        offset_y = -40
                    
                    # If point is in right half, move tooltip left (inside)
                    if x_val > (ax.get_xlim()[0] + ax.get_xlim()[1]) / 2:
                        offset_x = -100
                    
                    annot.xytext = (offset_x, offset_y)
                    
                    # Update annotation
                    annot.xy = (x_val, y_val)
                    annot.set_text(f"Elapsed Time: {time_str}\nX: {x_val:.4f}\n{self.selected_y_axis}: {y_val:.4f}")
                    annot.set_visible(True)
                else:
                    annot.set_visible(False)
            except Exception as e:
                print(f"[ERROR] Hover tooltip error: {e}")
                annot.set_visible(False)
            
            fig.canvas.draw_idle()
        
        # Connect hover event
        canvas.mpl_connect("motion_notify_event", on_hover)
    
    def show_error(self, title, message):
        """Show error message"""
        print(f"[ERROR] {title}: {message}")
        self.root.after(0, lambda: messagebox.showerror(title, message))

def main():
    """Main entry point"""
    # Clear any old shutdown signal from previous sessions
    ShutdownManager.clear_shutdown_signal()
    
    if len(sys.argv) < 3:
        messagebox.showerror("Error", "Usage: python main.py <fileid> <stage_name>\n\nExample: python main.py 1 'Stage 1'")
        return
    
    fileid = sys.argv[1]
    stage_name = sys.argv[2]
    
    root = tk.Tk()
    app = DataDisplayApp(root, fileid, stage_name)
    root.mainloop()

if __name__ == '__main__':
    main()
