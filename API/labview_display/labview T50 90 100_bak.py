import sys
import os
import json
import numpy as np
import pandas as pd
from database_handler import DatabaseHandler

def calculate_from_db(fileid, stage_name, tangent_pt1=None, tangent_pt2=None):
    """
    Fetches consolidation data directly from the database using fileid and stage_name,
    calculates T50, T90, and T100 along with their corresponding Y-axis settlement values,
    and returns a JSON string for LabVIEW.
    """
    db = DatabaseHandler()
    try:
        # --- SILENCE DATABASE PRINT STATEMENTS ---
        # Temporarily redirect stdout to suppress any prints coming from the DB module
        old_stdout = sys.stdout
        sys.stdout = open(os.devnull, 'w')
        
        # 1. Connect to Database
        if not db.connect():
            sys.stdout = old_stdout # Restore stdout before returning
            return json.dumps({"error": "Database Connection Failed. Check MySQL status."})
        
        # 2. Fetch Stage Data
        data, columns_info = db.get_stage_data(fileid, stage_name)
        db.disconnect()
        
        # --- RESTORE PRINT STATEMENTS ---
        sys.stdout = old_stdout
        
        if data is None or len(data) == 0:
            return json.dumps({"error": f"No data found for File ID: {fileid}, Stage: {stage_name}"})
            
        df = pd.DataFrame(data)
        if 'elapsetime' not in df.columns:
            return json.dumps({"error": "Missing 'elapsetime' column in the retrieved data."})
            
        # 3. Identify the Settlement/Target Column
        test_name = columns_info.get('name') if columns_info else ""
        target_col = None
        
        if "Isotropic Consolidation" in test_name and 'Volume Change' in df.columns:
            target_col = 'Volume Change'
        elif "Consolidation Step Loading" in test_name and 'Height Settlement' in df.columns:
            target_col = 'Height Settlement'
        elif len(columns_info.get('columns', [])) > 3:
            fallback = columns_info['columns'][3]
            if fallback in df.columns:
                target_col = fallback
                
        if not target_col:
            for col in ['Pore Pressure', 'Height Settlement', 'Volume Change']:
                if col in df.columns:
                    target_col = col
                    break
            else:
                return json.dumps({"error": "Could not automatically identify the settlement column."})

        # 4. Data Pre-processing (Convert HH:MM:SS to minutes)
        def time_to_minutes(time_value):
            try:
                if pd.isna(time_value): return np.nan
                parts = list(map(float, str(time_value).split(':')))
                if len(parts) == 3:
                    return parts[0] * 60 + parts[1] + parts[2] / 60
            except: pass
            return np.nan

        work = df[['elapsetime', target_col]].copy()
        work[target_col] = pd.to_numeric(work[target_col], errors='coerce')
        work['Minutes'] = work['elapsetime'].apply(time_to_minutes)
        work = work.dropna(subset=['Minutes', target_col])
        work = work[work['Minutes'] > 0].sort_values('Minutes')
        
        # Drop duplicates at time=0 so curve fit calculations aren't thrown off
        work = work.drop_duplicates(subset=['Minutes'], keep='first').copy()
        
        if len(work) < 5:
            return json.dumps({"error": "Insufficient unique data points in database stage (minimum 5 required)."})

        minutes = work['Minutes'].to_numpy()
        settlement = work[target_col].to_numpy()
        sqrt_minutes = np.sqrt(minutes)
        
        # 5. --- T90 Calculation ---
        if tangent_pt1 and tangent_pt2:
            idx_a = int(tangent_pt1) - 1
            idx_b = int(tangent_pt2) - 1
            if 0 <= idx_a < len(minutes) and 0 <= idx_b < len(minutes) and idx_a != idx_b:
                x1, y1 = sqrt_minutes[idx_a], settlement[idx_a]
                x2, y2 = sqrt_minutes[idx_b], settlement[idx_b]
                slope = (y2 - y1) / (x2 - x1)
                d0_intercept = y1 - (slope * x1)
            else:
                slope, d0_intercept = np.polyfit(sqrt_minutes[:4], settlement[:4], 1)
        else:
            slope, d0_intercept = np.polyfit(sqrt_minutes[:4], settlement[:4], 1)
        
        x_search = np.linspace(0, sqrt_minutes.max(), 1000)
        data_interp = np.interp(x_search, sqrt_minutes, settlement)
        line_115 = d0_intercept + (slope / 1.15) * x_search
        
        idx_90 = np.argmin(np.abs(line_115[10:] - data_interp[10:])) + 10
        t90 = float(x_search[idx_90] ** 2)
        y90 = float(data_interp[idx_90])
        
        # 6. --- T50 Calculation ---
        y50 = float(d0_intercept + (50.0 / 90.0) * (y90 - d0_intercept))
        
        t50 = float(minutes[-1]) 
        for i in range(1, len(settlement)):
            y0, y1 = settlement[i - 1], settlement[i]
            x0, x1 = minutes[i - 1], minutes[i]
            if (y0 <= y50 <= y1) or (y0 >= y50 >= y1):
                if abs(y1 - y0) > 1e-9:
                    t50 = float(x0 + ((y50 - y0) / (y1 - y0)) * (x1 - x0))
                else:
                    t50 = float(x1)
                break

        # 7. --- T100 Calculation ---
        tail_count = max(5, int(np.ceil(len(settlement) * 0.2)))
        final_settlement = float(np.mean(settlement[-tail_count:]))
        initial_settlement = float(settlement[0])
        threshold_settlement = initial_settlement + (0.99 * (final_settlement - initial_settlement))
        
        t100 = float(minutes[-1])
        y100 = float(settlement[-1])
        
        for i in range(1, len(settlement)):
            y0, y1 = settlement[i - 1], settlement[i]
            x0, x1 = minutes[i - 1], minutes[i]
            if (y0 <= threshold_settlement <= y1) or (y0 >= threshold_settlement >= y1):
                if abs(y1 - y0) > 1e-9:
                    fraction = (threshold_settlement - y0) / (y1 - y0)
                    t100 = float(x0 + (fraction * (x1 - x0)))
                    y100 = float(threshold_settlement)
                else:
                    t100 = float(x1)
                    y100 = float(y1)
                break
        
        # 8. Package and Return Results
        return json.dumps({
            "t50_x_minutes": round(t50, 3),
            "t50_y_value": round(y50, 5),
            "t90_x_minutes": round(t90, 3),
            "t90_y_value": round(y90, 5),
            "t100_x_minutes": round(t100, 3),
            "t100_y_value": round(y100, 5),
            "target_column": target_col,
            "test_type": test_name,
            "error": ""
        })
        
    except Exception as e:
        # Emergency catch-all to ensure stdout is restored if a crash happens
        try: sys.stdout = old_stdout
        except: pass
        return json.dumps({"error": f"Python Error: {str(e)}"})

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(json.dumps({"error": "Usage: python script.py <fileid> <stage_name> [pt1] [pt2]"}))
        sys.exit(1)
        
    fid = sys.argv[1]
    stage = sys.argv[2]
    pt1 = sys.argv[3] if len(sys.argv) > 3 else None
    pt2 = sys.argv[4] if len(sys.argv) > 4 else None
    
    # This will be the ONLY string pushed to standard output
    print(calculate_from_db(fid, stage, pt1, pt2))