
import pandas as pd

files = {
    "COMPANIES": "data/companies/companies.csv",
    "SKILLS": "data/mappings/skills.csv",
    "JOB SKILLS": "data/jobs/job_skills.csv"
}

for name, path in files.items():

    print("\n" + "=" * 50)
    print(name)
    print("=" * 50)

    df = pd.read_csv(path, nrows=5)

    print("\nCOLUMNS:")
    print(df.columns.tolist())

    print("\nSAMPLE RECORDS:")
    print(df.head(3).to_string(index=False))

    print("\nMISSING VALUES IN FIRST 5 ROWS:")
    print(df.isnull().sum())
