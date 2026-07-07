import pandas as pd
import os

def check_duplicates(file_path, col_name):
    if not os.path.exists(file_path):
        print(f"File {file_path} not found.")
        return
    try:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        # Try to find the image column
        found_col = None
        for col in df.columns:
            if col_name.lower() in col.lower():
                found_col = col
                break
        
        if found_col:
            total = len(df)
            unique = df[found_col].nunique()
            print(f"File: {file_path}")
            print(f"  Total rows: {total}")
            print(f"  Unique URLs in {found_col}: {unique}")
        else:
            print(f"Could not find column like '{col_name}' in {file_path}")
            print(f"Columns: {df.columns.tolist()}")
    except Exception as e:
        print(f"Error reading {file_path}: {e}")

check_duplicates("data/input/Walmart_Image.xlsx", "Image")
check_duplicates("data/input/MS.xlsx", "ImageUrl")
