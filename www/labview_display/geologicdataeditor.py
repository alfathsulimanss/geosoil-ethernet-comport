import sys
import tkinter as tk
from tkinter import ttk, messagebox
import pymysql

# --- DATABASE CONFIGURATION ---
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': '',  
    'database': 'projectdata',
    'charset': 'utf8mb4',
    'cursorclass': pymysql.cursors.DictCursor
}

# Mapping database column sets strictly following your backend schema
TEST_TYPE_COLUMNS = {
    1: ["timestamp", "elapsetime", "Cell Pressure", "Back Pressure", "Volume Change", "Load", "Displacement", "Pore Pressure", "Change of Pore Pressure", "Change in Volume", "Axial Load Change", "Change in Length", "Deviator Stress", "Axial Strain"],
    2: ["timestamp", "elapsetime", "Cell Pressure", "Vertical Load", "Displacement", "Pore Pressure", "Change Pore Pressure", "Axial Load Change", "Change in Length", "Deviator Stress", "Axial Strain"],
    3: ["timestamp", "elapsetime", "Vertical Load", "Vertical Displacement", "Horizontal Load", "Horizontal Displacement", "S Length Change", "Shear Strain", "H Load Change", "Normal Stress", "Shear Stress"],
    4: ["timestamp", "elapsetime", "Cell Pressure", "Back Pressure", "Inlet Volume", "Pore Pressure", "Back Pressure 2", "Outlet Volume", "Inlet Volume Change", "Outlet Volume Change", "Gradient Pressure", "Inlet Flow", "Outlet Flow", "Mean Volume"],
    5: ["timestamp", "elapsetime", "Load", "Displacement", "Vertical Stress", "Height Settlement", "Total Height Settlement"],
    6: ["timestamp", "elapsetime", "Cell Pressure", "Back Pressure", "Volume Change", "Pore Pressure", "B-Value", "Change Pore Pressure", "Change in Volume"],
    7: ["timestamp", "elapsetime", "Cell Pressure", "Pore Water Pressure", "Back Pressure", "Volume Change 1", "Back Pressure 2", "Volume Change 2", "Vertical Load", "Vertical Displacement", "Horizontal Load", "Horizontal Displacement"],
    8: ["timestamp", "elapsetime", "Load", "Displacement", "Vertical Stress", "Load Change", "Change in Length", "Deviator Stress", "Axial Strain"],
    9: ["timestamp", "elapsetime", "Cell Pressure", "Back Pressure", "Volume Change", "Pore Pressure", "Change Pore Pressure", "Change in Volume", "Pore Pressure Dissipation"],
    10: ["timestamp", "elapsetime", "Vertical Load", "Vertical Stress"]
}

# UI-only display labels (backend schema column names remain unchanged)
COLUMN_DISPLAY_NAMES = {
    "timestamp": "Timestamp",
    "elapsetime": "Elapse Time",
    "S Length Change": "Specimen Length Change",
    "H Load Change": "Horizontal Load Change",
}

TEST_TYPE_NAMES = {
    1: "Triaxial Shear",
    2: "Triaxial UU",
    3: "Shearbox",
    4: "Permeability",
    5: "Consolidation (Step Loading)",
    6: "Saturation",
    7: "User Defined Test",
    8: "UCT",
    9: "Isotropic Consolidation",
    10: "Swelling Pressure",
    11: "B-Check",
    12: "Saturation Step",
    13: "Saturation Ramp",
}

class DatabaseEditorApp(tk.Tk):
    def __init__(self, file_id):
        super().__init__()
        self.file_id_str = str(file_id).strip()
        
        self.title(f"GeoLogic Data Editor")
        self.geometry("1100x650")
        self.configure(bg="white")
        
        # Configure global styles for cleaner look
        style = ttk.Style()
        style.configure("TNotebook", background="white")
        style.configure("TNotebook.Tab", background="#f0f0f0", padding=[10, 4])
        style.map("TNotebook.Tab", background=[("selected", "white")])
        style.configure("TFrame", background="white")
        
        self.details_widgets = {}
        self.specimen_details_entry = None
        self.specimen_details_cols = []
        self.history_tables = {}  
        self.history_original_data = {} 
        self.history_column_mappings = {}
        self.pagination_state = {}  # Track pagination state per tab
        self.rows_per_page = 50  # Display 50 rows at a time
        
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill='both', expand=True, padx=15, pady=15)
        
        self.btn_frame = ttk.Frame(self)
        self.btn_frame.pack(fill='x', padx=15, pady=5)
        self.btn_save = ttk.Button(self.btn_frame, text="Upload Edited Data to Database", command=self.save_data, state='disabled')
        self.btn_save.pack(side='right', pady=5)
        
        self.load_data()

    def connect_db(self):
        return pymysql.connect(**DB_CONFIG)

    def load_data(self):
        try:
            conn = self.connect_db()
            with conn.cursor() as cursor:
                try:
                    file_id_int = int(self.file_id_str)
                except ValueError:
                    messagebox.showerror("Data Type Error", f"Cannot convert '{self.file_id_str}' to an integer.")
                    self.destroy()
                    return

                # 1. Fetch Master entry details
                query1 = "SELECT * FROM testfile WHERE id = %s"
                cursor.execute(query1, (file_id_int,))
                detail_data = cursor.fetchone()
                
                # 2a. Fetch testtype from historydata table
                test_type_id = 5 
                query_testtype = "SELECT testtype FROM historydata WHERE fileid = %s LIMIT 1"
                cursor.execute(query_testtype, (self.file_id_str,))
                testtype_result = cursor.fetchone()
                if testtype_result and 'testtype' in testtype_result and testtype_result['testtype']:
                    try:
                        test_type_id = int(testtype_result['testtype'])
                    except ValueError:
                        pass
                
                target_columns = TEST_TYPE_COLUMNS.get(test_type_id, TEST_TYPE_COLUMNS[5])
                
                # 2b. Inspect available testfile schema columns
                cursor.execute("SHOW COLUMNS FROM testfile")
                testfile_cols = [row['Field'] for row in cursor.fetchall()]
                self.build_details_tab(detail_data if detail_data else {}, testfile_cols, test_type_id)
                
                # 3. Fetch unique sheet names
                query2 = "SELECT DISTINCT testname FROM historydata WHERE fileid = %s"
                cursor.execute(query2, (self.file_id_str,))
                sheets = cursor.fetchall()
                
                if not detail_data and not sheets:
                    messagebox.showwarning("No Data", f"No records found in database for ID: {self.file_id_str}")
                    self.destroy()
                    return
                
                # 4. Fetch specific schema rows for each test tab
                select_cols_str = ", ".join([f"`{c}`" for c in (["id"] + target_columns)])
                for sheet in sheets:
                    test_name = sheet['testname']
                    
                    query3 = f"""
                        SELECT {select_cols_str} FROM historydata 
                        WHERE fileid = %s AND testname = %s 
                        ORDER BY id ASC
                    """
                    cursor.execute(query3, (self.file_id_str, test_name))
                    rows = cursor.fetchall()
                    self.build_history_tab(test_name, target_columns, rows)
                    
            conn.close()
            self.btn_save.config(state='normal')
            
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to fetch matching columns:\n{str(e)}")
            self.destroy()

    def build_details_tab(self, data, table_columns, test_type_id=None):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Details")
        
        fields_to_map = [
            ("JOB NUMBER :", ["jobno", "jobnumber", "job_number"]),
            ("JOB DESCRIPTION :", ["jobdesc", "jobdescription", "job_description", "description"]),
            ("SPECIMEN NUMBER :", ["specimentno", "specimenno", "specimennumber", "specimen_number", "specimen_no"]),
            ("SPECIMEN DETAILS (Depth/Height/Diameter/Weight) :", ["specimendetails", "specimen_details", "details"]),
            ("TEST TYPE :", ["testtype", "test_type", "type"])
        ]
        
        # Fixed the padding issue here by switching to standard padx/pady
        grid_frame = tk.Frame(tab, bg="white")
        grid_frame.pack(anchor='w', fill='both', expand=True, padx=20, pady=20)
        
        def format_detail_num(value):
            if value is None or str(value).strip() == "":
                return "0.00"
            try:
                return f"{float(value):.2f}"
            except (ValueError, TypeError):
                return str(value)

        specimen_part_cols = ["depth", "height", "diameter", "weight"]
        has_specimen_parts = all(col in table_columns for col in specimen_part_cols)

        for i, (label_text, variations) in enumerate(fields_to_map):
            lbl = tk.Label(grid_frame, text=label_text, font=('Arial', 10, 'bold'), bg="white", anchor='w')
            lbl.grid(row=i, column=0, sticky='w', pady=8, padx=5)
            
            ent = tk.Entry(grid_frame, width=50, bd=1, relief="solid", font=('Arial', 10))
            ent.grid(row=i, column=1, sticky='w', pady=8, padx=5)
            
            db_col_found = None
            for var in variations:
                if var in table_columns:
                    db_col_found = var
                    break
            
            if db_col_found:
                val = data.get(db_col_found, "")
                ent.insert(0, str(val if val is not None else ""))
                self.details_widgets[db_col_found] = ent
            elif label_text.startswith("SPECIMEN DETAILS") and has_specimen_parts:
                formatted_parts = [format_detail_num(data.get(col)) for col in specimen_part_cols]
                ent.insert(0, "/".join(formatted_parts))
                self.specimen_details_entry = ent
                self.specimen_details_cols = specimen_part_cols
            elif label_text == "TEST TYPE :":
                test_type_name = TEST_TYPE_NAMES.get(test_type_id, str(test_type_id or ""))
                ent.insert(0, test_type_name)
                ent.config(state='readonly')

    def build_history_tab(self, test_name, columns, rows):
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text=test_name)
        
        self.history_original_data[test_name] = rows
        self.history_tables[test_name] = {}
        self.history_column_mappings[test_name] = columns
        self.pagination_state[test_name] = {'current_page': 0, 'total_rows': len(rows)}
        
        # Top navigation frame
        nav_frame = ttk.Frame(tab)
        nav_frame.pack(fill='x', padx=10, pady=5)
        
        info_label = ttk.Label(nav_frame, text=f"Total rows: {len(rows)}")
        info_label.pack(side='left', padx=5)
        
        prev_btn = ttk.Button(nav_frame, text="< Previous", command=lambda: self.paginate_tab(test_name, -1))
        prev_btn.pack(side='left', padx=2)
        
        page_label = ttk.Label(nav_frame, text=f"Page 1 of {(len(rows) + self.rows_per_page - 1) // self.rows_per_page}")
        page_label.pack(side='left', padx=10)
        self.pagination_state[test_name]['page_label'] = page_label
        
        next_btn = ttk.Button(nav_frame, text="Next >", command=lambda: self.paginate_tab(test_name, 1))
        next_btn.pack(side='left', padx=2)
        
        # Data frame with scrollbar
        canvas = tk.Canvas(tab, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        self.pagination_state[test_name]['scrollable_frame'] = scrollable_frame
        self.pagination_state[test_name]['prev_btn'] = prev_btn
        self.pagination_state[test_name]['next_btn'] = next_btn
        
        # Load first page
        self.paginate_tab(test_name, 0)
    
    def paginate_tab(self, test_name, direction):
        state = self.pagination_state[test_name]
        total_rows = state['total_rows']
        max_page = (total_rows + self.rows_per_page - 1) // self.rows_per_page
        
        state['current_page'] += direction
        state['current_page'] = max(0, min(state['current_page'], max_page - 1))
        
        # Clear scrollable frame
        for widget in self.pagination_state[test_name]['scrollable_frame'].winfo_children():
            widget.destroy()
        
        rows = self.history_original_data[test_name]
        columns = self.history_column_mappings[test_name]
        start_idx = state['current_page'] * self.rows_per_page
        end_idx = min(start_idx + self.rows_per_page, total_rows)
        page_rows = rows[start_idx:end_idx]
        
        scrollable_frame = self.pagination_state[test_name]['scrollable_frame']
        self.history_tables[test_name] = {}
        
        # Render headers
        for col_idx, db_field in enumerate(columns):
            display_title = COLUMN_DISPLAY_NAMES.get(
                db_field,
                db_field if db_field in ["timestamp", "elapsetime"] else db_field.replace("_", " ").title()
            )
            lbl = tk.Label(
                scrollable_frame, 
                text=display_title, 
                font=('Arial', 10, 'bold'), 
                bg="white", 
                fg="#333333", 
                anchor="w", 
                padx=10, 
                pady=8,
                relief="flat",
                bd=0
            )
            lbl.grid(row=0, column=col_idx, sticky="w")
        
        # Render rows
        for row_idx, row_data in enumerate(page_rows, start=1):
            actual_idx = start_idx + row_idx - 1
            self.history_tables[test_name][actual_idx] = {}
            for col_idx, db_field in enumerate(columns):
                ent = tk.Entry(
                    scrollable_frame, 
                    width=20, 
                    bd=0, 
                    bg="white", 
                    fg="black",
                    font=('Arial', 10),
                    insertbackground="black"
                )
                ent.grid(row=row_idx, column=col_idx, padx=10, pady=4, sticky="w")
                
                val = row_data.get(db_field, "")
                ent.insert(0, str(val if val is not None else ""))
                self.history_tables[test_name][actual_idx][db_field] = ent
        
        # Update navigation buttons
        state['page_label'].config(text=f"Page {state['current_page'] + 1} of {max_page} (rows {start_idx + 1}-{end_idx})")
        state['prev_btn'].config(state='normal' if state['current_page'] > 0 else 'disabled')
        state['next_btn'].config(state='normal' if state['current_page'] < max_page - 1 else 'disabled')

    def save_data(self):
        if not messagebox.askyesno("Confirm Upload", "Are you sure you want to write the changes back to the live database?"):
            return
            
        try:
            file_id_int = int(self.file_id_str)
            conn = self.connect_db()
            with conn.cursor() as cursor:
                # 1. Save changes to details testfile master table
                if self.details_widgets or self.specimen_details_entry:
                    set_clauses = []
                    params = []
                    for col_name, entry_widget in self.details_widgets.items():
                        set_clauses.append(f"`{col_name}`=%s")
                        params.append(entry_widget.get())

                    if self.specimen_details_entry and self.specimen_details_cols:
                        raw_details = self.specimen_details_entry.get().strip()
                        parts = [p.strip() for p in raw_details.split("/")]
                        if len(parts) != len(self.specimen_details_cols):
                            conn.close()
                            messagebox.showerror(
                                "Validation Error",
                                "SPECIMEN DETAILS must have 4 values separated by '/': Depth/Height/Diameter/Weight"
                            )
                            return
                        for col_name, val in zip(self.specimen_details_cols, parts):
                            set_clauses.append(f"`{col_name}`=%s")
                            params.append(val)
                    
                    if set_clauses:
                        params.append(file_id_int)
                        details_sql = f"UPDATE testfile SET {', '.join(set_clauses)} WHERE id=%s"
                        cursor.execute(details_sql, tuple(params))
                
                # 2. Save active data entries back to historydata rows safely
                for test_name, row_dict in self.history_tables.items():
                    original_rows = self.history_original_data[test_name]
                    columns = self.history_column_mappings[test_name]
                    
                    for row_idx, cols in row_dict.items():
                        row_id = original_rows[row_idx]['id']
                        
                        h_clauses = []
                        h_params = []
                        for db_field in columns:
                            h_clauses.append(f"`{db_field}`=%s")
                            h_params.append(cols[db_field].get())
                            
                        h_params.append(row_id)
                        history_sql = f"UPDATE historydata SET {', '.join(h_clauses)} WHERE id=%s"
                        cursor.execute(history_sql, tuple(h_params))
                        
            conn.commit()
            conn.close()
            messagebox.showinfo("Success", "All fields successfully updated on database backend!")
            
        except Exception as e:
            messagebox.showerror("Error Saving", f"An error occurred while execution writing transaction:\n{str(e)}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        target_file_id = sys.argv[1]
        app = DatabaseEditorApp(file_id=target_file_id)
        app.mainloop()
    else:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Execution Error", "No File ID argument provided.")
        root.destroy()