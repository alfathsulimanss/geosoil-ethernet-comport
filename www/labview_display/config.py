# Database Configuration
DATABASE_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'projectdata'
}

# Test Type Configuration - Column mappings
# 'columns' contains database column names (must match DB)
# 'display_names' contains custom display headers for table (can be changed without affecting DB)
TEST_TYPE_COLUMNS = {
    1: {
        'name': 'Triaxial Shear',
        'columns': ['Cell Pressure', 'Back Pressure', 'Volume Change', 'Load', 'Displacement', 
                   'Pore Pressure', 'Change of Pore Pressure', 'Change in Volume', 
                   'Axial Load Change', 'Change in Length', 'Deviator Stress', 'Axial Strain', 'Corrected Axial Strain'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Volume', 'Load', 'Displacement', 
                         'Pore Pressure', 'Change of Pore Pressure', 'Change in Volume', 
                         'Axial Load Change', 'Change in Length', 'Deviator Stress', 'Axial Strain', 'Corrected Axial Strain']
    },
    2: {
        'name': 'Triaxial UU',
        'columns': ['Cell Pressure', 'Vertical Load', 'Displacement', 'Pore Pressure', 
                   'Change Pore Pressure', 'Axial Load Change', 'Change in Length', 
                   'Deviator Stress', 'Axial Strain'],
        'display_names': ['Cell Pressure', 'Vertical Load', 'Displacement', 'Pore Pressure', 
                         'Change Pore Pressure', 'Axial Load Change', 'Change in Length', 
                         'Deviator Stress', 'Axial Strain']
    },
    3: {
        'name': 'Shearbox',
        'columns': ['Vertical Load', 'Vertical Displacement', 'Horizontal Load', 
                   'Horizontal Displacement', 'S Length Change', 'Shear Strain', 
                   'H Load Change', 'Normal Stress', 'Shear Stress'],
        'display_names': ['Vertical Load', 'Vertical Displacement', 'Horizontal Load', 
                         'Horizontal Displacement', 'Specimen Length Change', 'Shear Strain', 
                         'Horizontal Load Change', 'Normal Stress', 'Shear Stress']
    },
    4: {
        'name': 'Permeability',
        'columns': ['Cell Pressure', 'Back Pressure', 'Inlet Volume', 'Pore Pressure', 
                   'Back Pressure 2', 'Outlet Volume', 'Inlet Volume Change', 
                   'Outlet Volume Change', 'Gradient Pressure', 'Inlet Flow', 'Outlet Flow', 'Mean Volume'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Inlet Volume', 'Pore Pressure', 
                         'Drain Pressure', 'Outlet Volume', 'Inlet Volume Change', 
                         'Outlet Volume Change', 'Gradient Pressure', 'Inlet Flow', 'Outlet Flow', 'Mean Volume']
    },
    5: {
        'name': 'Consolidation (Step Loading)',
        'columns': ['Load', 'Displacement', 'Vertical Stress', 'Height Settlement', 'Total Height Settlement'],
        'display_names': ['Load', 'Displacement', 'Vertical Stress', 'Height Settlement', 'Total Height Settlement']
    },
    6: {
        'name': 'Saturation',
        'columns': ['Cell Pressure', 'Back Pressure', 'Volume Change', 'Pore Pressure', 'LVDT',
                   'B-Value', 'Change Pore Pressure', 'Change in Volume'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Sample Volume', 'Pore Pressure', 'Sample Volume (LVDT)',
                         'B-Value', 'Pore Pressure Change', 'Sample Volume Change']
    },
    7: {
        'name': 'User Defined Test',
        'columns': ['Cell Pressure', 'Pore Water Pressure', 'Back Pressure', 'Volume Change 1', 
                   'Back Pressure 2', 'Volume Change 2', 'Vertical Load', 'Vertical Displacement', 
                   'Horizontal Load', 'Horizontal Displacement'],
        'display_names': ['Cell Pressure', 'Pore Water Pressure', 'Back Pressure', 'Volume Change 1', 
                         'Back Pressure 2', 'Volume Change 2', 'Vertical Load', 'Vertical Displacement', 
                         'Horizontal Load', 'Horizontal Displacement']
    },
    8: {
        'name': 'UCT',
        'columns': ['Load', 'Displacement', 'Vertical Stress', 'Load Change', 'Change in Length', 'Deviator Stress', 'Axial Strain'],
        'display_names': ['Load', 'Displacement', 'Vertical Stress', 'Load Change', 'Change in Length', 'Deviator Stress', 'Axial Strain']
    },
    9: {
        'name': 'Isotropic Consolidation',
        'columns': ['Cell Pressure', 'Back Pressure', 'Volume Change', 'Pore Pressure', 'LVDT', 
                   'Change Pore Pressure', 'Pore Pressure Dissipation', 'Change in Volume', 'Volumetric Strain'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Sample Volume', 'Pore Pressure', 'LVDT',
                         'Pore Pressure Change', 'Pore Pressure Dissipation', 'Sample Volume Change', 'Volumetric Strain']
    },
    10: {
        'name': 'Swelling Pressure',
        'columns': ['Vertical Load', 'Vertical Stress'],
        'display_names': ['Vertical Load', 'Vertical Stress']
    },
    11: {
        'name': 'B-Check',
        'columns': ['Cell Pressure', 'Back Pressure', 'Pore Pressure', 'B-Value', 'Change Pore Pressure'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Pore Pressure', 'B-Value', 'Pore Pressure Change']
    },
    12: {
        'name': 'Saturation Step',
        'columns': ['Cell Pressure', 'Back Pressure', 'Volume Change', 'Pore Pressure', 'LVDT', 'Change Pore Pressure', 'Change in Volume'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Sample Volume', 'Pore Pressure', 'LVDT', 'Pore Pressure Change', 'Sample Volume Change']
    },
    13: {
        'name': 'Saturation Ramp',
        'columns': ['Cell Pressure', 'Back Pressure', 'Volume Change', 'Pore Pressure', 'LVDT', 'Change Pore Pressure', 'Change in Volume'],
        'display_names': ['Cell Pressure', 'Back Pressure', 'Sample Volume', 'Pore Pressure', 'LVDT', 'Pore Pressure Change', 'Sample Volume Change']
    }
}
