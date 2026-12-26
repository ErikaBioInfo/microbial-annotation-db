import pandas as pd

excel_path = 'data/40168_2024_1777_MOESM5_ESM.xlsx'
df = pd.read_excel(excel_path, sheet_name="Genome details")

print(df.head())
print(df.columns.tolist())

iss_df = df[df['Earth_Space'].astype(str).str.strip().str.upper() == 'ISS']
print(iss_df[["Assembly Accession", "Earth_Space"]].to_string(index=False))

cols=['Assembly Accession','Earth_Space','Organism Infraspecific Names Strain','Organism Infraspecific Names Isolate','Isolation source confirmed','Human/flight/other','Assembly Stats Contig N50','Assembly Level', 'ANI (w.r.t EB-247 type strain)']
print(df[cols].to_string(index=False))