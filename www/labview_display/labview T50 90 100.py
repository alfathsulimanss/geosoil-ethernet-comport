import sys
import os
import json
import numpy as np
import pandas as pd
from database_handler import DatabaseHandler

VALID_STANDARDS = {"ASTM Standard", "BS Standard"}


def time_to_minutes(time_value):
    try:
        if pd.isna(time_value):
            return np.nan
        parts = list(map(float, str(time_value).split(':')))
        if len(parts) == 3:
            return parts[0] * 60 + parts[1] + parts[2] / 60
    except Exception:
        pass
    return np.nan


def find_crossing_time(x_values, y_values, target_value):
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


def interpolate_y_at_x(x_values, y_values, x_query):
    if len(x_values) < 2:
        return None

    x0 = float(x_values[0])
    x1 = float(x_values[-1])
    if x_query < x0 or x_query > x1:
        return None

    return float(np.interp(x_query, x_values, y_values))


def fit_initial_line(sqrt_minutes, settlement, tangent_pt1=None, tangent_pt2=None):
    if tangent_pt1 and tangent_pt2:
        try:
            idx_a = int(float(tangent_pt1)) - 1
            idx_b = int(float(tangent_pt2)) - 1
        except Exception:
            idx_a = -1
            idx_b = -1

        valid = 0 <= idx_a < len(sqrt_minutes) and 0 <= idx_b < len(sqrt_minutes) and idx_a != idx_b
        if valid:
            idx_a, idx_b = min(idx_a, idx_b), max(idx_a, idx_b)
            x1 = float(sqrt_minutes[idx_a])
            y1 = float(settlement[idx_a])
            x2 = float(sqrt_minutes[idx_b])
            y2 = float(settlement[idx_b])
            if abs(x2 - x1) >= 1e-12:
                slope = (y2 - y1) / (x2 - x1)
                intercept = y1 - (slope * x1)
                return float(slope), float(intercept)

    count = min(4, len(sqrt_minutes))
    if count < 2:
        return None, None

    slope, intercept = np.polyfit(sqrt_minutes[:count], settlement[:count], 1)
    return float(slope), float(intercept)


def calculate_standard_results(work, standard, astm_method='Square Root', tangent_pt1=None, tangent_pt2=None):
    if work is None or len(work) < 5:
        return None

    minutes = work['Minutes'].to_numpy(dtype=float)
    settlement = work['Settlement'].to_numpy(dtype=float)
    sqrt_minutes = work['SqrtMinutes'].to_numpy(dtype=float)
    log_minutes = work['LogMinutes'].to_numpy(dtype=float)

    slope, d0_intercept = fit_initial_line(sqrt_minutes, settlement, tangent_pt1, tangent_pt2)
    if slope is None:
        return None

    x_search = np.linspace(0, float(np.max(sqrt_minutes)), 1000)
    data_interp = np.interp(x_search, sqrt_minutes, settlement)
    line_115 = d0_intercept + (slope / 1.15) * x_search
    idx_90 = int(np.argmin(np.abs(line_115[10:] - data_interp[10:])) + 10)
    sqrt_t90 = float(x_search[idx_90])
    t90 = float(sqrt_t90 ** 2)
    d90 = float(data_interp[idx_90])

    if standard == 'BS Standard':
        tail_count = max(5, int(np.ceil(len(settlement) * 0.2)))
        d100 = float(np.mean(settlement[-tail_count:]))
        sqrt_t100 = find_crossing_time(sqrt_minutes, settlement, d100)
        t100 = float(sqrt_t100 ** 2) if sqrt_t100 is not None and sqrt_t100 > 0 else float(minutes[-1])
        d50 = float(d0_intercept + (0.5 * (d100 - d0_intercept)))
        sqrt_t50 = find_crossing_time(sqrt_minutes, settlement, d50)
        t50 = float(sqrt_t50 ** 2) if sqrt_t50 is not None and sqrt_t50 > 0 else np.nan

        return {
            'standard': standard,
            't50': t50,
            'd50': d50,
            't90': t90,
            'd90': d90,
            't100': t100,
            'd100': d100,
        }

    # ASTM Standard: check method preference
    if astm_method == 'Square Root':
        return calculate_astm_sqrt_results(work, slope, d0_intercept, settlement, minutes, sqrt_minutes, t90, d90, tangent_pt1, tangent_pt2)
    else:
        return calculate_astm_log_results(work, settlement, minutes, log_minutes, t90, d90, tangent_pt1, tangent_pt2)


def calculate_astm_sqrt_results(work, slope, d0_intercept, settlement, minutes, sqrt_minutes, t90, d90, tangent_pt1, tangent_pt2):
    """Calculate ASTM T50, T90, T100 using square root of time method."""
    # Calculate d0 from ASTM method: d0 = 2*d_t - d_4t
    t1 = float(minutes[0])
    d_t1 = float(settlement[0])
    d_4t1 = interpolate_y_at_x(minutes, settlement, 4.0 * t1)
    if d_4t1 is None:
        d0 = float(d0_intercept)
    else:
        d0 = float((2.0 * d_t1) - d_4t1)
    
    # T100 estimation from tail
    tail_count = max(5, int(np.ceil(len(settlement) * 0.2)))
    d100 = float(np.mean(settlement[-tail_count:]))
    
    # T50 calculation: d50 is at 50% of consolidation
    d50 = d0 + (0.5 * (d100 - d0))
    sqrt_t50 = find_crossing_time(sqrt_minutes, settlement, d50)
    t50 = float(sqrt_t50 ** 2) if sqrt_t50 is not None and sqrt_t50 > 0 else np.nan
    
    # T100 from sqrt crossing
    sqrt_t100 = find_crossing_time(sqrt_minutes, settlement, d100)
    t100 = float(sqrt_t100 ** 2) if sqrt_t100 is not None and sqrt_t100 > 0 else float(minutes[-1])
    
    return {
        'standard': 'ASTM Standard',
        'astm_method': 'Square Root',
        't50': t50,
        'd50': d50,
        't90': t90,
        'd90': d90,
        't100': t100,
        'd100': d100,
    }


def calculate_astm_log_results(work, settlement, minutes, log_minutes, t90, d90, tangent_pt1, tangent_pt2):
    """Calculate ASTM T50, T90, T100 using log time method."""
    tail_count = max(5, int(np.ceil(len(settlement) * 0.2)))
    primary_count = min(4, len(settlement))
    if primary_count < 2:
        return None

    primary_slope, primary_intercept = np.polyfit(log_minutes[:primary_count], settlement[:primary_count], 1)
    secondary_slope, secondary_intercept = np.polyfit(log_minutes[-tail_count:], settlement[-tail_count:], 1)

    if abs(primary_slope - secondary_slope) < 1e-12:
        return None

    log_t100 = (secondary_intercept - primary_intercept) / (primary_slope - secondary_slope)
    d100 = float(primary_slope * log_t100 + primary_intercept)
    log_t100_curve = find_crossing_time(log_minutes, settlement, d100)
    if log_t100_curve is not None:
        t100 = float(10.0 ** float(log_t100_curve))
    else:
        t100 = float(10.0 ** float(log_t100))

    # ASTM log-time method: d0 from points at t and 4t (d0 = 2*d_t - d_4t).
    t1 = float(minutes[0])
    d_t1 = float(settlement[0])
    d_4t1 = interpolate_y_at_x(minutes, settlement, 4.0 * t1)
    if d_4t1 is None:
        d0 = float(primary_intercept)
    else:
        d0 = float((2.0 * d_t1) - d_4t1)

    d50 = float(d0 + (0.5 * (d100 - d0)))
    log_t50 = find_crossing_time(log_minutes, settlement, d50)
    t50 = float(10.0 ** float(log_t50)) if log_t50 is not None else np.nan

    return {
        'standard': 'ASTM Standard',
        'astm_method': 'Log Time',
        't50': t50,
        'd50': d50,
        't90': t90,
        'd90': d90,
        't100': t100,
        'd100': d100,
    }


def calculate_from_db(fileid, stage_name, tangent_pt1=None, tangent_pt2=None, standard='BS Standard', astm_method='Square Root'):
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

        if standard not in VALID_STANDARDS:
            standard = 'BS Standard'

        # 4. Data Pre-processing (Convert HH:MM:SS to minutes)
        work = df[['elapsetime', target_col]].copy()
        work['Settlement'] = pd.to_numeric(work[target_col], errors='coerce')
        work['Minutes'] = work['elapsetime'].apply(time_to_minutes)
        work = work.dropna(subset=['Minutes', 'Settlement'])
        work = work[work['Minutes'] > 0].sort_values('Minutes')
        work = work.drop_duplicates(subset=['Minutes'], keep='first').copy()

        if len(work) < 5:
            return json.dumps({"error": "Insufficient unique data points in database stage (minimum 5 required)."})

        work['SqrtMinutes'] = np.sqrt(work['Minutes'])
        work['LogMinutes'] = np.log10(work['Minutes'])

        result = calculate_standard_results(work, standard, astm_method=astm_method, tangent_pt1=tangent_pt1, tangent_pt2=tangent_pt2)
        if result is None:
            return json.dumps({"error": "Unable to calculate T50/T90/T100 from the current data."})
        
        # 8. Package and Return Results
        return json.dumps({
            "standard": standard,
            "astm_method": astm_method,
            "t50_x_minutes": round(float(result['t50']), 3) if np.isfinite(result['t50']) else None,
            "t50_y_value": round(float(result['d50']), 5),
            "t90_x_minutes": round(float(result['t90']), 3) if np.isfinite(result['t90']) else None,
            "t90_y_value": round(float(result['d90']), 5),
            "t100_x_minutes": round(float(result['t100']), 3) if np.isfinite(result['t100']) else None,
            "t100_y_value": round(float(result['d100']), 5),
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
        print(json.dumps({"error": "Usage: python script.py <fileid> <stage_name> [pt1] [pt2] [BS Standard|ASTM Standard] [Square Root|Log Time]"}))
        sys.exit(1)

    fid = sys.argv[1]
    stage = sys.argv[2]

    extra_args = sys.argv[3:]
    standard = 'BS Standard'
    astm_method = 'Square Root'
    filtered_args = []
    
    for token in extra_args:
        if token in VALID_STANDARDS:
            standard = token
        elif token in {'Square Root', 'Log Time'}:
            astm_method = token
        else:
            filtered_args.append(token)

    pt1 = filtered_args[0] if len(filtered_args) > 0 else None
    pt2 = filtered_args[1] if len(filtered_args) > 1 else None
    
    # This will be the ONLY string pushed to standard output
    print(calculate_from_db(fid, stage, pt1, pt2, standard=standard, astm_method=astm_method))