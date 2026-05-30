import json
import pandas as pd
import warnings

def main():
    json_path = 'reference/crawl-data.json'
    excel_path = 'reference/crawl-data.xlsx'
    
    mini_json_path = 'reference/crawl-data-mini.json'
    mini_excel_path = 'reference/crawl-data-mini.xlsx'
    
    # 1. Minify JSON
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    mini_data = data[:15] # Take only 15 records
    
    with open(mini_json_path, 'w', encoding='utf-8') as f:
        json.dump(mini_data, f, ensure_ascii=False, indent=2)
        
    # 2. Minify Excel
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            df = pd.read_excel(excel_path)
        
        df_mini = df.head(15)
        df_mini.to_excel(mini_excel_path, index=False)
        print("Successfully created mini versions of JSON and Excel (15 records each).")
        
    except Exception as e:
        print(f"Error processing Excel: {e}")

if __name__ == "__main__":
    main()
