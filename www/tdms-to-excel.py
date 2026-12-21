import os
import sys
from nptdms import TdmsFile
import pandas as pd

# Get TDMS file path and output Excel path from command-line arguments
# Strip any stray single or double quotes
tdms_file_path = sys.argv[1].strip("'\"")
output_file_path = sys.argv[2].strip("'\"")

# Check if the TDMS file exists
if not os.path.exists(tdms_file_path):
    print(f"TDMS file '{tdms_file_path}' not found.")
    sys.exit(1)

# Read the TDMS file
tdms_file = TdmsFile.read(tdms_file_path)

# Convert groups to a mutable list
groups = list(tdms_file.groups())

# Locate the indexes of "PWP Stabilization" and "Consolidation"
pwp_idx = None
consolidation_idx = None

for i, group in enumerate(groups):
    name_lower = group.name.lower()
    if "pwp stabilization" in name_lower and pwp_idx is None:
        pwp_idx = i
    if "consolidation" in name_lower and consolidation_idx is None:
        consolidation_idx = i

# Move "PWP Stabilization" directly before "Consolidation"
if pwp_idx is not None and consolidation_idx is not None:
    pwp_group = groups.pop(pwp_idx)
    # Recalculate consolidation index in case popping shifted its position
    for i, group in enumerate(groups):
        if "consolidation" in group.name.lower():
            groups.insert(i, pwp_group)
            break

# Create an Excel writer object
with pd.ExcelWriter(output_file_path, engine="openpyxl") as writer:
    for group in groups:
        group_name = group.name

        # Create a DataFrame to store group data
        group_data = pd.DataFrame()

        # Loop over each channel in the group
        for channel in group.channels():
            group_data[channel.name] = channel.data

        # Write to sheet (Excel sheets follow the order in groups)
        group_data.to_excel(writer, sheet_name=group_name, index=False)

print(
    f"TDMS file '{tdms_file_path}' successfully converted to '{output_file_path}'."
)