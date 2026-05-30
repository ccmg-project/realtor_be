import json
import re
import pandas as pd
import warnings

# Use regex to strip emojis
# This regex covers most emoji ranges
emoji_pattern = re.compile(
    "["
    u"\U0001f600-\U0001f64f"  # emoticons
    u"\U0001f300-\U0001f5ff"  # symbols & pictographs
    u"\U0001f680-\U0001f6ff"  # transport & map symbols
    u"\U0001f1e0-\U0001f1ff"  # flags (iOS)
    u"\u2702-\u27b0"          # Dingbats
    u"\u24C2-\U0001F251"      # Enclosed characters
    "]+", flags=re.UNICODE)

def remove_emoji(text):
    if not isinstance(text, str):
        return text
    return emoji_pattern.sub(r'', text)

def clean_dict(d):
    if isinstance(d, dict):
        return {k: clean_dict(v) for k, v in d.items()}
    elif isinstance(d, list):
        return [clean_dict(v) for v in d]
    elif isinstance(d, str):
        return remove_emoji(d)
    return d

def main():
    json_path = 'reference/crawl-data.json'
    excel_path = 'reference/crawl-data.xlsx'
    
    print("Reading JSON...")
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    print("Cleaning emojis from JSON...")
    cleaned_data = clean_dict(data)
    
    print("Writing cleaned JSON...")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
        
    print("Reading Excel...")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            df = pd.read_excel(excel_path)
        
        print("Cleaning emojis from Excel...")
        for col in df.select_dtypes(include=['object']):
            df[col] = df[col].apply(remove_emoji)
            
        print("Writing cleaned Excel...")
        df.to_excel(excel_path, index=False)
        print("Successfully cleaned emojis from both JSON and Excel.")
        
    except Exception as e:
        print(f"Error processing Excel: {e}")

if __name__ == "__main__":
    main()
