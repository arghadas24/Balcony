import pandas as pd
import numpy as np

# =====================================================
# SAFE HELPER FUNCTIONS
# =====================================================
def get_value_safe(df, name, default=0):
    row = df[df['Parameter'].astype(str).str.strip().str.lower() == name.lower()]
    if row.empty:
        return default
    return row['Value'].values[0]

# =====================================================
# 1. READ ASSUMPTIONS (ONLY AVAILABLE DATA)
# =====================================================
assump_df = pd.read_excel("/content/Assumption.xlsx")
assump_df.columns = ['Parameter', 'Value', 'Units']

# Geometry & material
bw = get_value_safe(assump_df, 'beam width')          # mm
D_beam = get_value_safe(assump_df, 'D_beam')          # mm
beam_cover = get_value_safe(assump_df, 'beam_cover')  # mm
fy = get_value_safe(assump_df, 'fy')                  # MPa
fck = get_value_safe(assump_df, 'Concrete grade fck') # MPa
Lp = get_value_safe(assump_df, 'Lp')                  # m
q_LL = get_value_safe(assump_df, 'q_LL')              # kN/m2

phi_t = 12  # mm (given)
d_beam = D_beam - beam_cover - phi_t / 2  # mm

# =====================================================
# 2. SLAB DEAD LOAD (NO EWUDL – DATA NOT AVAILABLE)
# =====================================================
t_slab = get_value_safe(assump_df, 't_slab', 0.15)  # m
SW = 25 * t_slab                                   # kN/m2
finishes = 2.25                                    # kN/m2

q_DL_slab = SW + finishes
q_service = q_DL_slab + q_LL

# =====================================================
# 3. READ BEAM SPACING FILE
# =====================================================
df = pd.read_excel("/content/z0_sorted_x_with_dx (1).xlsx")

df['Si'] = df['dX']
df['Sj'] = df['dX'].shift(-1)
df[['Si', 'Sj']] = df[['Si', 'Sj']].fillna(0)

# =====================================================
# 4. SLAB LOAD ON EACH BEAM
# =====================================================
df['W_panel (kN)'] = q_service * Lp * (df['Si'] + df['Sj']) / 2
df['w_service (kN/m)'] = df['W_panel (kN)'] / Lp
df['w_u (kN/m)'] = 1.5 * df['w_service (kN/m)']

# =====================================================
# 5. PARAPET LOAD
# =====================================================
w_p = 2.5  # kN/m
df['P_service (kN)'] = w_p * (df['Si'] + df['Sj']) / 2
df['P_u (kN)'] = 1.5 * df['P_service (kN)']

# =====================================================
# 6. INTERNAL WALL LOAD (NOT AVAILABLE → ZERO)
# =====================================================
df['IW_service (kN)'] = 0
df['IW_u (kN)'] = 0
a_internal_wall = 0

# =====================================================
# 7. SUPPORT SHEAR & MOMENT
# =====================================================
df['V_u (kN)'] = df['w_u (kN/m)'] * Lp + df['P_u (kN)'] + df['IW_u (kN)']

df['M_u (kN·m)'] = (
    df['w_u (kN/m)'] * Lp**2 / 2
    + df['P_u (kN)'] * Lp
    + df['IW_u (kN)'] * a_internal_wall
)

# =====================================================
# 8. FLEXURAL CHECK
# =====================================================
Mu_lim = 0.138 * fck * bw * d_beam**2 / 1e6
df['Mu_lim (kN·m)'] = Mu_lim

df['Flexural Check'] = np.where(
    df['M_u (kN·m)'] <= Mu_lim,
    "Singly reinforced section ADEQUATE",
    "NOT ADEQUATE – Redesign"
)

# =====================================================
# 9. FLEXURAL STEEL
# =====================================================
df['z (mm)'] = 0.9 * d_beam

df['A_st_req (mm2)'] = (
    df['M_u (kN·m)'] * 1e6
) / (0.87 * fy * df['z (mm)'])

df['A_st_min (mm2)'] = (0.85 / fy) * bw * d_beam
df['A_st_provided (mm2)'] = df[['A_st_req (mm2)', 'A_st_min (mm2)']].max(axis=1)

A_bar = 113  # 12 mm bar
df['No_of_12mm_bars'] = np.ceil(df['A_st_provided (mm2)'] / A_bar).astype(int)
df['A_st_provided (mm2)'] = df['No_of_12mm_bars'] * A_bar

# =====================================================
# 10. SHEAR CHECK
# =====================================================
df['tau_v (N/mm2)'] = (df['V_u (kN)'] * 1e3) / (bw * d_beam)
df['p (%)'] = df['A_st_provided (mm2)'] / (bw * d_beam) * 100

p_table = np.array([0.15,0.25,0.5,0.75,1,1.25,1.5,1.75,2,2.5,3])
tau_c_table = np.array([0.28,0.36,0.48,0.56,0.62,0.67,0.72,0.75,0.79,0.84,0.88])

df['tau_c (N/mm2)'] = np.interp(df['p (%)'], p_table, tau_c_table)

tau_c_max = {20:2.8,25:3.1,30:3.5,35:3.7,40:4.0}[int(fck)]
df['tau_c_max (N/mm2)'] = tau_c_max

def shear_check(row):
    if row['tau_v (N/mm2)'] <= row['tau_c (N/mm2)']:
        return "Concrete shear adequate – Min stirrups"
    elif row['tau_v (N/mm2)'] <= row['tau_c_max (N/mm2)']:
        return "Provide shear reinforcement"
    else:
        return "Redesign beam"

df['Shear Check'] = df.apply(shear_check, axis=1)

# =====================================================
# 11. DEFLECTION CHECK
# =====================================================
df['L/d_actual'] = (Lp * 1000) / d_beam
df['k_t'] = 1.0
df['L/d_allowable'] = 7 * df['k_t']

df['Deflection Check'] = np.where(
    df['L/d_actual'] <= df['L/d_allowable'],
    "Deflection OK",
    "Increase depth"
)

# =====================================================
# 12. DEVELOPMENT LENGTH CHECK
# =====================================================
tau_bd_plain = {20:1.2,25:1.4,30:1.5}[int(fck)]
tau_bd = 1.6 * tau_bd_plain

Ld = (phi_t * 0.87 * fy) / (4 * tau_bd)
df['Ld_required (mm)'] = round(Ld, 1)

column_width = bw
df['L_available (mm)'] = column_width / 2 - beam_cover

df['Anchorage Check'] = np.where(
    df['L_available (mm)'] >= df['Ld_required (mm)'],
    "Anchorage OK",
    "Provide hook / increase anchorage"
)

# =====================================================
# 13. DOCUMENT ASSUMPTIONS
# =====================================================
df['Internal Wall Considered'] = "NO"
df['EWUDL Considered'] = "NO"

# =====================================================
# 14. EXPORT FINAL REPORT
# =====================================================
df.to_excel(
    "balcony_beam_design_final.xlsx",
    index=False
)

print("✅ FINAL balcony beam design Excel generated successfully")
import pandas as pd
import numpy as np

# =====================================================
# 1. READ ASSUMPTIONS
# =====================================================
assump_df = pd.read_excel("/content/Assumption.xlsx")
assump_df.columns = ['Parameter', 'Value', 'Units']

def get_value(name):
    row = assump_df[assump_df['Parameter'].astype(str).str.strip().str.lower() == name.lower()]
    if row.empty:
        raise ValueError(f"{name} not found in Assumptions sheet")
    return row['Value'].values[0]

# Material & geometry
Lp = get_value('Lp')                     # m
bw = get_value('beam width')             # mm
D_beam = get_value('D_beam')             # mm
beam_cover = get_value('beam_cover')     # mm
fy = get_value('fy')                     # MPa
fck = get_value('Concrete grade fck')    # MPa
q_LL = get_value('q_LL')                 # kN/m2

phi = 12  # mm
d_beam = D_beam - beam_cover - phi/2     # mm

# =====================================================
# 2. SLAB LOAD CALCULATION
# =====================================================
t_slab = 0.15           # m
gamma_c = 25            # kN/m3
SW = gamma_c * t_slab   # kN/m2

SDL = 2.25              # kN/m2 (finishes)
q_DL_slab = SW + SDL
q_service = q_DL_slab + q_LL

# =====================================================
# 3. INTERNAL WALL LOAD (FIXED – NO ASSUMPTION FILE)
# =====================================================
w_IW = 6.9      # kN/m
a_IW = 1.5      # m from fixed edge

# =====================================================
# 4. READ SPACING FILE
# =====================================================
design_df = pd.read_excel("/content/z0_sorted_x_with_dx (1).xlsx")

design_df['Si'] = design_df['dX']
design_df['Sj'] = design_df['dX'].shift(-1)
design_df[['Si', 'Sj']] = design_df[['Si', 'Sj']].fillna(0)

# =====================================================
# 5. SLAB LOAD ON BEAMS
# =====================================================
design_df['w_svc (kN/m)'] = q_service * (design_df['Si'] + design_df['Sj']) / 2
design_df['w_u (kN/m)'] = 1.5 * design_df['w_svc (kN/m)']

# =====================================================
# 6. PARAPET LOAD
# =====================================================
w_p = 2.5
design_df['P_p_svc (kN)'] = w_p * (design_df['Si'] + design_df['Sj']) / 2
design_df['P_p_u (kN)'] = 1.5 * design_df['P_p_svc (kN)']

# =====================================================
# 7. INTERNAL WALL LOAD PER BEAM
# =====================================================
design_df['IW_service (kN)'] = w_IW * (design_df['Si'] + design_df['Sj']) / 2
design_df['IW_u (kN)'] = 1.5 * design_df['IW_service (kN)']

# =====================================================
# 8. SUPPORT SHEAR & MOMENT
# =====================================================
design_df['V_u (kN)'] = (
    design_df['w_u (kN/m)'] * Lp
    + design_df['P_p_u (kN)']
    + design_df['IW_u (kN)']
)

design_df['M_u (kN-m)'] = (
    design_df['w_u (kN/m)'] * Lp**2 / 2
    + design_df['P_p_u (kN)'] * Lp
    + design_df['IW_u (kN)'] * a_IW
)

# =====================================================
# 9. FLEXURAL DESIGN
# =====================================================
Mu_lim = 0.138 * fck * bw * d_beam**2 / 1e6
design_df['Mu_lim'] = Mu_lim

design_df['z'] = 0.9 * d_beam
design_df['A_st_req'] = (design_df['M_u (kN-m)'] * 1e6) / (0.87 * fy * design_df['z'])
design_df['A_st_min'] = (0.85 / fy) * bw * d_beam
design_df['A_st_final'] = design_df[['A_st_req', 'A_st_min']].max(axis=1)

A_bar = 113
design_df['No_of_bars'] = (design_df['A_st_final'] / A_bar).apply(lambda x: int(x) + 1)
design_df['A_st_provided'] = design_df['No_of_bars'] * A_bar

# =====================================================
# 10. RECTANGLE LOAD OUTPUT SHEET
# =====================================================
rect_df = pd.DataFrame({
    "Y": 3.6,
    "Rectangle No": [f"Rectangle {i+1}" for i in range(len(design_df))],
    "lx": "",
    "ly": "",
    "Effective depth": d_beam,
    "SW": SW,
    "EWUDL": 0,
    "SDL": SDL,
    "LL": q_LL,
    "wp": w_p,
    "ww": w_IW,
    "a": a_IW,
    "q_svc": q_service,
    "w_u": design_df['w_u (kN/m)'],
    "P_p,u": design_df['P_p_u (kN)'],
    "P_w,u": design_df['IW_u (kN)']
})

# =====================================================
# 11. BAR PASS – RECTANGULAR BARE PASS 1
# =====================================================
bar_locations = [
    "A. Bottom main",
    "B. Distribution bottom fixed edge",
    "C1. Top distribution left side beam",
    "C2. Top distribution right side beam",
    "D. Running beam main top",
    "E1. perp_top_fixed edge",
    "E2. perp_top_left_side_beam",
    "E3. perp_top_right_side_beam"
]

rows = []
for i, row in design_df.iterrows():
    for loc in bar_locations:
        rows.append({
            "Y": 3.6,
            "Rectangle No": f"Rectangle {i+1}",
            "barlocation": loc,
            "Mu": row['M_u (kN-m)'],
            "As": row['A_st_provided'],
            "as min": row['A_st_min'],
            "as required_final": row['A_st_final'],
            "no of bars": row['No_of_bars'],
            "bar diameter": 12,
            "spacing": "",
            "full length per bar": "",
            "cut length of alternate bar": "",
            "addnl anchorage length side 1 (per bar)": "",
            "addnl anchorage legnth side 2 (per bar)": "",
            "total addnl anchorage legnth": "",
            "bars_count_panel": "",
            "edge_last_gap_mm": "",
            "full_bars_count": "",
            "curtailed_bars_count": "",
            "total_full_len_mm": "",
            "total_curtail_len_mm": "",
            "total_len_mm": ""
        })

bar_df = pd.DataFrame(rows)

# =====================================================
# 12. WRITE FINAL EXCEL
# =====================================================
with pd.ExcelWriter(
    "/content/balcony_slab_design_report_final.xlsx",
    engine="openpyxl"
) as writer:
    rect_df.to_excel(writer, sheet_name="Data per rectangle", index=False)
    bar_df.to_excel(writer, sheet_name="Rectangula bare pass 1", index=False)

print("✅ FINAL DESIGN FILE CREATED SUCCESSFULLY")

