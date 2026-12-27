
import pandas as pd

df = pd.read_csv("data/postings.csv", nrows=5000)

print("\nDATASET SHAPE:")
print(df.shape)

print("\nCOLUMN NAMES:")
print(df.columns.tolist())

print("\nFIRST RECORD:")
print(df.head(1).T)

print("\nMISSING VALUES:")
print(df.isnull().sum())
