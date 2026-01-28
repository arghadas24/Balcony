import pandas as pd

# Read dataset
df = pd.read_csv("/Datadata (2).csv")

# Take first four columns: Node, X, Y, Z
df_first_four = df.iloc[:, :4]

# Filter Z = 0
df_z0 = df_first_four[df_first_four['Z'] == 0]

# Select required columns
df_z0_x = df_z0[['X', 'Z']].copy()

# Sort by X in ascending order
df_z0_x = df_z0_x.sort_values(by='X').reset_index(drop=True)

# Difference of X from immediate preceding X
df_z0_x['dX'] = df_z0_x['X'].diff().fillna(0)

# Add new column based on Z value
df_z0_x['Balcony_Type'] = df_z0_x['Z'].apply(
    lambda z: "Back Balcony" if z == 0 else ""
)

# Save to Excel (single sheet)
df_z0_x.to_excel(
    "z0_sorted_x_with_dx_balcony.xlsx",
    sheet_name="Z0_Sorted_X",
    index=False
)

# Print to verify
print(df_z0_x)
