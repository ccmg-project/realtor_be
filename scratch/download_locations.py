import json
import urllib.request
from pathlib import Path

def download_locations():
    url = "https://provinces.open-api.vn/api/?depth=3"
    print(f"Downloading locations from {url}...")
    
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode('utf-8'))
        
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    out_file = data_dir / "vn_locations.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        
    print(f"Successfully saved {len(data)} provinces to {out_file}")

if __name__ == "__main__":
    download_locations()
