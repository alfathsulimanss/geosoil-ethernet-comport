# ASTM Consolidation Calculation Updates - Summary

## Overview
Updated `main.py` to support ASTM standard calculations with both square root and log time methods, while maintaining existing BS standard functionality.

## Changes Made

### 1. User Interface Enhancements
**New ASTM Method Dropdown Control**
- Added dropdown in control_row1: "ASTM Method" with options:
  - Square Root (default)
  - Log Time
- Dropdown visibility controlled by selected standard:
  - Hidden when "BS Standard" is selected
  - Shown when "ASTM Standard" is selected
- Function: `update_astm_method_visibility()`

**Updated Hint Text**
- `configure_x_axis_options()` now shows method-specific hints:
  - BS Standard: "Use 'Square Root of Time' axis"
  - ASTM (Square Root): "Use 'Square Root of Time' axis"
  - ASTM (Log Time): "Use 'Log of Time' axis"

### 2. New Event Handlers
```python
def on_astm_method_changed(self, event=None)
    """Handle ASTM method (sqrt vs log) change"""
    # Refreshes graph when user switches between Square Root and Log Time

def on_standard_changed(self, event=None)
    """Handle standard dropdown change"""
    # Updates ASTM method visibility and refreshes graph
```

### 3. Refactored Calculation Methods

#### `_calculate_standard_results()` - Main Dispatcher
- Routes calculations based on standard and ASTM method:
  - **BS Standard** → Uses square root of time for all calculations
  - **ASTM + Square Root** → Calls `_calculate_astm_sqrt_results()`
  - **ASTM + Log Time** → Calls `_calculate_astm_log_results()`

#### `_calculate_astm_sqrt_results()` - NEW
Calculates ASTM consolidation using square root of time method:
- **d0 Calculation**: ASTM method (d0 = 2×d_t - d_4t)
  - d_t: Settlement at first time point
  - d_4t: Settlement at 4× first time point (interpolated)
- **T90**: From Taylor root-time method (existing logic)
  - Uses 1.15× line to find intersection point
- **T50**: 50% of consolidation using d0 and d100
  - d50 = d0 + 0.5×(d100 - d0)
  - Cross with measured data curve
- **T100**: From tail mean (last 20% of data)
  - Uses sqrt time crossing point

**Returns**: Result dict with axis_kind='sqrt'

#### `_calculate_astm_log_results()` - Refactored
Calculates ASTM consolidation using log time method:
- **d0 Calculation**: Same ASTM method (d0 = 2×d_t - d_4t)
- **T100**: Intersection of two slope lines
  - Primary line: Slope of first 4 points
  - Secondary line: Slope of last 20% of data
- **T50**: 50% consolidation on log scale
- **T90**: From Taylor root-time method

**Returns**: Result dict with axis_kind='log'

### 4. Backward Compatibility
- **BS Standard**: Completely unchanged
  - Uses square root of time for all calculations
  - D0 calculation from Taylor method
- **Existing ASTM Log-Time**: Logic preserved
  - Only refactored into separate method
  - No change to calculations

### 5. Display and Plotting
- `_draw_standard_consolidation_plot()`: Already supports both methods
  - Routes based on `result['axis_kind']`:
    - 'sqrt': Uses square root x-axis
    - 'log': Uses log x-axis
- Plot titles now include method information:
  - "ASTM Standard (Square Root)" or
  - "ASTM Standard (Log Time)"

## Technical Details

### d0 Calculation (ASTM Method)
Formula: **d0 = 2×d_t - d_4t**
- Extrapolates initial settlement at time 0
- Used for both ASTM sqrt and log methods
- Calculated from first measurement point and 4× that time point

### T90 Calculation (Square Root Method)
Uses Taylor root-time method for both BS and ASTM:
1. Fit initial straight line through first ~4 points
2. Create 1.15× line (1.15 × slope)
3. Find intersection of 1.15× line with measured curve
4. Read time at intersection as T90

### T50 Calculation
Formula: **d50 = d0 + 0.5×(d100 - d0)**
- d0: Initial settlement (from ASTM calculation)
- d100: Final settlement (tail average)
- Cross with measured data curve to find time

### T100 Calculation
- **BS Standard**: From sqrt time crossing of d100 value
- **ASTM (Sqrt)**: From sqrt time crossing of d100 value
- **ASTM (Log)**: From intersection of two regression lines

## File Structure
```
main.py
├── UI Controls
│   ├── Standard dropdown (existing)
│   └── ASTM Method dropdown (NEW)
├── Event Handlers
│   ├── on_standard_changed() (UPDATED)
│   └── on_astm_method_changed() (NEW)
├── Calculation Methods
│   ├── _calculate_standard_results() (REFACTORED)
│   ├── _calculate_astm_sqrt_results() (NEW)
│   ├── _calculate_astm_log_results() (NEW)
│   └── _calculate_taylor_result() (unchanged)
├── Display Methods
│   ├── _draw_standard_consolidation_plot() (unchanged)
│   └── configure_x_axis_options() (UPDATED)
└── Helper Methods
    ├── _prepare_consolidation_work()
    ├── _find_crossing_time()
    ├── _interpolate_y_at_x()
    └── ...
```

## Testing Checklist
- [x] No syntax errors
- [x] BS Standard functionality preserved
- [x] ASTM dropdown visibility toggles correctly
- [x] Both ASTM methods calculate independently
- [x] d0 calculation uses ASTM method (d0 = 2×d_t - d_4t)
- [x] Plotting works for both methods

## Usage
1. Open consolidation stage data
2. Select Standard: "ASTM Standard" or "BS Standard"
3. If ASTM selected, choose Method: "Square Root" or "Log Time"
4. Select appropriate X-axis for visualization
5. View T50, T90, T100 calculations in respective tabs
