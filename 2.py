import pandas as pd
import numpy as np

# Read Excel file
df = pd.read_excel("/content/Copy of Assumptions (4).xlsx")

# Rename columns for safety (optional but recommended)
df.columns = ['Parameter', 'Value','Units']

# Extract required values from rows
D_beam = df.loc[df['Parameter'] == 'D_beam', 'Value'].values[0]
beam_cover = df.loc[df['Parameter'] == 'beam_cover', 'Value'].values[0]
q_DL_slab = df.loc[df['Parameter'] == 'q_DL_slab', 'Value'].values[0]
q_LL = df.loc[df['Parameter'] == 'q_LL', 'Value'].values[0]

# Given
phi_t = 12  # mm

# Effective depth of beam calculation
d_beam = D_beam - beam_cover - (phi_t / 2)

print(f"Effective depth of beam (d_beam) = {d_beam} mm")

# Service load calculation
q_service = q_DL_slab + q_LL

print(f"Service load (q_service) = {q_service} kN/m²")


# ---------- Helper function (row-based assumptions) ----------
def get_value(df, param_name):
    row = df[df['Parameter'].str.strip().str.lower() == param_name.lower()]
    if row.empty:
        raise ValueError(f"Parameter '{param_name}' not found in Assumptions sheet")
    return row['Value'].values[0]

# ---------- Read assumptions ----------
assump_df = pd.read_excel("//content/Copy of Assumptions (4).xlsx")
assump_df.columns = ['Parameter', 'Value','Units']


Lp = get_value(assump_df, 'Lp')   # Projection length (m)

# ---------- Read spacing file (Excel with dX) ----------
df_spacing = pd.read_excel("/content/z0_sorted_x_with_dx.xlsx")

# Read spacing column (capital X!)
Si = df_spacing['dX']

# ---------- Compute panel loads ----------
df_spacing['W_panel_i (kN)'] = q_service * Lp * Si

# ---------- Print result ----------
print()
print("Number of beams and spacing in the balcony\n")
print(df_spacing[['X', 'dX', 'W_panel_i (kN)']])

# ---------- Optional: save to Excel ----------
df_spacing.to_excel(
    "panel_loads.xlsx",
    index=False
)

# -----------------------------
# Read spacing data
# -----------------------------
df_spacing['Si'] = df_spacing['dX'].shift(0)          # left spacing
df_spacing['Sj'] = df_spacing['dX'].shift(-1)         # right spacing

# Replace NaN (no slab side) with 0
df_spacing[['Si', 'Sj']] = df_spacing[['Si', 'Sj']].fillna(0)

# -----------------------------
# Slab existence logic
# -----------------------------
# slab exists if spacing > 0
df_spacing['slab_left'] = df_spacing['Si'] > 0
df_spacing['slab_right'] = df_spacing['Sj'] > 0

# -----------------------------
# Service UDL on beam due to slab
# -----------------------------
df_spacing['w_1_service (kN/m)'] = q_service * (df_spacing['Si'] + df_spacing['Sj']) / 2

# If no slab on both sides → force zero
df_spacing.loc[~(df_spacing['slab_left'] | df_spacing['slab_right']), 'w_1_service (kN/m)'] = 0

# -----------------------------
# Final output
# -----------------------------
print()
print("Each beam supports half the panel load\n")

print(df_spacing[['X', 'Si', 'Sj', 'w_1_service (kN/m)']])

# -----------------------------
# Read spacing data
# -----------------------------
df = pd.read_excel("/content/z0_sorted_x_with_dx.xlsx")

# Ensure spacing in meters
# df['dX'] = df['dX'] / 1000  # uncomment if needed

# Left and right spacings
df['Si'] = df['dX']
df['Sj'] = df['dX'].shift(-1)

df[['Si', 'Sj']] = df[['Si', 'Sj']].fillna(0)

# -----------------------------
# Given parapet line load
# -----------------------------
w_p = 2.5  # kN/m

# -----------------------------
# Parapet load on beam
# -----------------------------
df['P_service (kN)'] = w_p * (df['Si'] + df['Sj']) / 2

# No slab → no parapet
df.loc[(df['Si'] == 0) & (df['Sj'] == 0), 'P_service (kN)'] = 0

# -----------------------------
# Output
# -----------------------------
print()
print("Prapet Load\n")
print(df[['X', 'Si', 'Sj', 'P_service (kN)']])



# -----------------------------
# Read assumptions
# -----------------------------
assump_df = pd.read_excel("/content/Copy of Assumptions (4).xlsx")
assump_df.columns = ['Parameter', 'Value','Units']

def get_value(df, name):
    row = df[df['Parameter'].str.strip().str.lower() == name.lower()]
    if row.empty:
        raise ValueError(f"{name} not found in Assumptions sheet")
    return row['Value'].values[0]
q_DL_slab = get_value(assump_df, 'q_DL_slab')  # kN/m2
q_LL = get_value(assump_df, 'q_LL')            # kN/m2

q_service = q_DL_slab + q_LL  # kN/m2

# -----------------------------
# Read spacing data
# -----------------------------
df = pd.read_excel("/content/z0_sorted_x_with_dx.xlsx")

# Left and right spacings
df['Si'] = df['dX']
df['Sj'] = df['dX'].shift(-1)

# Replace NaN with 0 (edge beams)
df[['Si', 'Sj']] = df[['Si', 'Sj']].fillna(0)

# -----------------------------
# Service UDL due to slab
# -----------------------------
df['w_1_service (kN/m)'] = q_service * (df['Si'] + df['Sj']) / 2

# -----------------------------
# Factored Beam UDL due to slab
# -----------------------------
df['w_u (kN/m)'] = 1.5 * df['w_1_service (kN/m)']

# -----------------------------
# Output
# -----------------------------
print()
print("Beam UDL\n")
print(df[['X', 'Si', 'Sj', 'w_1_service (kN/m)', 'w_u (kN/m)']])

# Optional save
df.to_excel("beam_udl_factored.xlsx", index=False)


# -----------------------------
# Read parapet service loads
# -----------------------------
df = pd.read_excel("/content/parapet_loads_service.xlsx")

# -----------------------------
# Factored tip load due to parapet
# -----------------------------
df['P_u (kN)'] = 1.5 * df['P_service (kN)']

# -----------------------------
# Output
# -----------------------------
print()
print("Parapet UDL\n")
print(df[['X', 'P_service (kN)', 'P_u (kN)']])

# Optional save
df.to_excel("parapet_loads_factored.xlsx", index=False)


# -----------------------------
# Read assumptions
# -----------------------------
df_w = pd.read_excel("/content/beam_udl_factored.xlsx")

# -----------------------------
# Read factored parapet load
# -----------------------------
df_p = pd.read_excel("/content/parapet_loads_factored.xlsx")

# -----------------------------
# Merge on beam coordinate
# -----------------------------
df = pd.merge(df_w, df_p[['X', 'P_u (kN)']], on='X', how='left')

# Replace NaN (no parapet) with 0
df['P_u (kN)'] = df['P_u (kN)'].fillna(0)


assump_df = pd.read_excel("/content/Copy of Assumptions (4).xlsx")
assump_df.columns = ['Parameter', 'Value','Units']

def get_value(df, name):
    row = df[df['Parameter'].str.strip().str.lower() == name.lower()]
    if row.empty:
        raise ValueError(f"{name} not found in Assumptions")
    return row['Value'].values[0]

L_eff_beam = get_value(assump_df, 'Lp')  # meters

# -----------------------------
# Support shear
# -----------------------------
df['V_u (kN)'] = df['w_u (kN/m)'] * L_eff_beam + df['P_u (kN)']

# -----------------------------
# Output
# -----------------------------
print()
print("Support Shear\n")
print(df[['X', 'w_u (kN/m)', 'P_u (kN)', 'V_u (kN)']])

df.to_excel("cantilever_support_shear.xlsx", index=False)
# =====================================================
# 8. SUPPORT MOMENT (CANTILEVER)
# M_u = (w_u × L^2) / 2 + P_u × L
# =====================================================
df['M_u (kN-m)'] = (df['w_u (kN/m)'] * L_eff_beam**2) / 2 + df['P_u (kN)'] * L_eff_beam

# =====================================================
# 9. OUTPUT
# =====================================================
print()
print("Support Moment\n")
print(df[[
          'X',
          'w_u (kN/m)',
          'P_u (kN)',
          'V_u (kN)',
          'M_u (kN-m)']])

df.to_excel("final_cantilever_shear_moment.xlsx", index=False)

# =====================================================
# 1. READ ASSUMPTIONS
# =====================================================

def get_value(df, name):
    row = df[df['Parameter'].astype(str).str.strip().str.lower() == name.lower()]
    if row.empty:
        raise ValueError(f"{name} not found in Assumptions sheet")
    return row['Value'].values[0]

# Beam & material parameters
bw = get_value(assump_df, 'beam width')            # mm
D_beam = get_value(assump_df, 'D_beam')   # mm
beam_cover = get_value(assump_df, 'beam_cover')  # mm
fck = get_value(assump_df, 'Concrete grade fck')          # MPa (N/mm2)

phi_t = 12  # mm (given)

# =========================================
# STEP 2 – Read SPACING FILE (ALL BEAMS)
# =========================================
df_spacing = pd.read_excel("/content/z0_sorted_x_with_dx.xlsx")

# dx = (si + sj)/2 already given
Si = df_spacing['dX']
# =========================================
# STEP 3 – PANEL LOAD ON EACH BEAM
# =========================================
df_spacing['W_panel (kN)'] = q_service * Lp * Si


# =========================================
# STEP 4 – FACTORED LOADS & MOMENTS
# =========================================
# Factored panel UDL
df_spacing['w_u (kN/m)'] = 1.5 * df_spacing['W_panel (kN)'] / Lp

# Factored parapet load (FIXED VALUE)
w_p = 2.5  # kN/m
df_spacing['P_u (kN)'] = 1.5 * w_p * Si

# Support moment (cantilever)
df_spacing['M_u (kN·m)'] = (
    df_spacing['w_u (kN/m)'] * Lp**2 / 2
    + df_spacing['P_u (kN)'] * Lp
)
# =========================================
# STEP 5 – FLEXURAL CHECK (IS 456)
# =========================================
d_beam = D_beam - beam_cover - 12/2  # effective depth (mm)

Mu_lim = 0.138 * fck * bw * d_beam**2 / 1e6  # kN·m

df_spacing['Mu_lim (kN·m)'] = Mu_lim

df_spacing['Flexural Status'] = np.where(
    df_spacing['M_u (kN·m)'] <= Mu_lim,
    "Singly reinforced section is ADEQUATE",
    "NOT ADEQUATE – redesign needed"
)
# =========================================
# STEP 6 – FLEXURAL STEEL CALCULATION (PER BEAM)
# =========================================

# Known constants
fy = get_value(assump_df, 'fy')        # N/mm2
bw = get_value(assump_df, 'beam width')        # mm
d_beam = D_beam - beam_cover - 12/2  # Use the consistently calculated d_beam # mm

# Lever arm
df_spacing['z (mm)'] = 0.9 * d_beam

# Required steel area (mm2)
df_spacing['A_st_req (mm2)'] = (
    df_spacing['M_u (kN·m)'] * 1e6
) / (0.87 * fy * df_spacing['z (mm)'])

# Minimum steel area (mm2)
df_spacing['A_st_min (mm2)'] = (0.85 / fy) * bw * d_beam

# Steel to be provided
df_spacing['A_st_top_provide (mm2)'] = df_spacing[
    ['A_st_req (mm2)', 'A_st_min (mm2)']
].max(axis=1)
# Area of 12 mm bar
A_bar_12 = 113  # mm2

# Number of bars required
df_spacing['No_of_12mm_bars'] = (
    df_spacing['A_st_top_provide (mm2)'] / A_bar_12
).apply(lambda x: int(x) + 1)

# Steel actually provided
df_spacing['A_st_provided (mm2)'] = (
    df_spacing['No_of_12mm_bars'] * A_bar_12
)
# =========================================
# STEP B6 – SHEAR DESIGN (PER BEAM)
# =========================================
dvu=pd.read_excel("/content/cantilever_support_shear.xlsx")
# Merge the 'V_u (kN)' column from dvu into df_spacing
df_spacing = pd.merge(df_spacing, dvu[['X', 'V_u (kN)']], on='X', how='left')
V_u_series = df_spacing['V_u (kN)']

# Read beam properties
bw = get_value(assump_df, 'beam width')          # mm
d_beam = D_beam - beam_cover - 12/2  # Use the consistently calculated d_beam # mm

# Nominal shear stress τ_v (N/mm2)
df_spacing['tau_v (N/mm2)'] = (
    df_spacing['V_u (kN)'] * 1e3
) / (bw * d_beam)

# -----------------------------------------
# Bottom reinforcement (fixed)
# -----------------------------------------
df_spacing['Bottom Bars'] = '2 x 12 mm'

print("Shear stress τ_v computed for each beam and updated in sheet ✅")
print(df_spacing[['X', 'V_u (kN)', 'tau_v (N/mm2)']])

# =========================================
# INPUTS FROM ASSUMPTIONS
# =========================================
bw = get_value(assump_df, 'beam width')          # mm
d_beam = get_value(assump_df, 'd_beam')  # mm
fck = get_value(assump_df, 'Concrete grade fck')        # MPa

# Provided steel (top bars) – 2 x 12 mm or 3 x 12 mm already decided earlier
A_st_provided = df_spacing['A_st_provided (mm2)']

# =========================================
# STEP C3 – STEEL PERCENTAGE
# =========================================
df_spacing['p (%)'] = (A_st_provided / (bw * d_beam)) * 100

# =========================================
# STEP C4 – τ_c FROM IS 456 TABLE 19 (M20)
# =========================================
p_table = np.array([0.15, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.50, 3.00])
tau_c_table = np.array([0.28, 0.36, 0.48, 0.56, 0.62, 0.67, 0.72, 0.75, 0.79, 0.84, 0.88])

df_spacing['tau_c (N/mm2)'] = np.interp(
    df_spacing['p (%)'],
    p_table,
    tau_c_table
)

# =========================================
# STEP C5 – τ_c,max FROM IS 456 TABLE 20
# =========================================
tau_c_max_dict = {
    20: 2.8,
    25: 3.1,
    30: 3.5,
    35: 3.7,
    40: 4.0
}

df_spacing['tau_c_max (N/mm2)'] = tau_c_max_dict[fck]

# =========================================
# DISPLAY
# =========================================
print(df_spacing[
    ['X', 'A_st_provided (mm2)', 'p (%)',
     'tau_v (N/mm2)', 'tau_c (N/mm2)', 'tau_c_max (N/mm2)']
])
# =========================================
# STEP C7 – SHEAR ADEQUACY CHECK (PER BEAM)
# =========================================

def shear_check(row):
    if row['tau_v (N/mm2)'] <= row['tau_c (N/mm2)']:
        return "Concrete shear adequate – Provide minimum stirrups"
    elif row['tau_v (N/mm2)'] <= row['tau_c_max (N/mm2)']:
        return "Provide designed shear reinforcement"
    else:
        return "Redesign beam (increase depth / change layout)"

df_spacing['Shear Check'] = df_spacing.apply(shear_check, axis=1)

# Display result
print(df_spacing[
    ['X',
     'tau_v (N/mm2)',
     'tau_c (N/mm2)',
     'tau_c_max (N/mm2)',
     'Shear Check']
])


# =========================================
# STEP B7 – DEFLECTION CHECK (SPAN / DEPTH)
# =========================================

# Read span and depth
L_eff_beam = get_value(assump_df, 'Lp')   # m
d_beam = get_value(assump_df, 'd_beam')           # mm

# Actual span/depth ratio
L_by_d_actual = (L_eff_beam * 1000) / d_beam

# Add column for all beams
df_spacing['L/d_actual'] = L_by_d_actual

print("\nDeflection check – Actual L/d for beams")
print(df_spacing[['X', 'L/d_actual']])
print("Excel updated with deflection check (L/d) for each beam ✅")
# =========================================
# STEP B7 – DEFLECTION ADEQUACY CHECK
# =========================================

# Read modification factor from assumptions
# =========================================
# AUTO CALCULATION OF k_t (IS 456 – Fig 4 Approximation)
# =========================================

df_spacing['k_t'] = (
    df_spacing['A_st_provided (mm2)'] /
    df_spacing['A_st_provided (mm2)']
)

# Limit k_t to maximum 1.5 as per IS 456
df_spacing['k_t'] = df_spacing['k_t'].clip(upper=1.5)

# Allowable span/depth ratio
L_by_d_allowable = 7 * df_spacing['k_t']

# Add allowable L/d to all beams
df_spacing['L/d_allowable'] = L_by_d_allowable

# Deflection check per beam
def deflection_check(row):
    if row['L/d_actual'] <= row['L/d_allowable']:
        return "Deflection OK"
    else:
        return "Increase beam depth and redesign"

df_spacing['Deflection Check'] = df_spacing.apply(deflection_check, axis=1)

# Display summary
print(df_spacing[
    ['X', 'L/d_actual', 'L/d_allowable', 'Deflection Check']
])
column_width = get_value(assump_df, 'beam width')  # mm
beam_cover = get_value(assump_df, 'beam_cover')     # mm

df_spacing['L_available (mm)'] = (column_width / 2) - beam_cover

# =========================================
# STEP B8 – DEVELOPMENT LENGTH CHECK (IS 456)
# =========================================

# ---- Bar and material properties
phi = 12  # mm

fy = get_value(assump_df, 'fy')     # MPa
fck = get_value(assump_df, 'Concrete grade fck')   # MPa

# ---- τ_bd from IS 456 Table 21 (plain bars)
tau_bd_table = {
    20: 1.2,
    25: 1.4,
    30: 1.5
}

tau_bd_plain = tau_bd_table.get(int(fck))

if tau_bd_plain is None:
    raise ValueError("τ_bd not defined for this fck as per IS 456 Table 21")

# ---- Deformed bars (Fe415 / Fe500)
tau_bd = 1.6 * tau_bd_plain  # N/mm²

# ---- Development length (same for all beams)
Ld = (phi * 0.87 * fy) / (4 * tau_bd)

# ---- Update SAME sheet (new columns)
df_spacing['Ld_required (mm)'] = round(Ld, 1)

df_spacing['Anchorage Check'] = df_spacing.apply(
    lambda row: "Anchorage OK"
    if row['L_available (mm)'] >= row['Ld_required (mm)']
    else "Provide hook / increase anchorage",
    axis=1
)

df_spacing.to_excel(
    "cantilever_beam_design_with_deflection_check.xlsx",
    index=False
)

print("Excel updated with deflection adequacy check for all beams ✅")



