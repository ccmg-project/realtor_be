import json
import re
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from app.core.logger import logger

class LocationMapper:
    def __init__(self, json_path: str | Path = "data/vn_locations.json"):
        self.data_path = Path(json_path)
        self.provinces: list[dict] = []
        self.fuzzy_cache: dict[str, dict | None] = {}
        self._load_data()

    def _load_data(self):
        if not self.data_path.exists():
            logger.warning("[LocationMapper] Location data file not found at %s", self.data_path)
            return
        
        with open(self.data_path, "r", encoding="utf-8") as f:
            self.provinces = json.load(f)

    def _normalize(self, text: str | None) -> str:
        if not text:
            return ""
        # Remove accents
        text = str(text)
        text = unicodedata.normalize("NFD", text)
        text = "".join(c for c in text if unicodedata.category(c) != "Mn")
        text = text.replace("đ", "d").replace("Đ", "D")
        text = text.lower().strip()
        
        # Remove prefixes
        prefixes = [
            r"^thanh pho\s+", r"^tp\s+", r"^tp\.\s*", r"^tinh\s+",
            r"^quan\s+", r"^huyen\s+", r"^thi xa\s+", r"^tx\.\s*", r"^tx\s+", r"^q\.\s*", r"^q\s+(?=\d)", r"^q(?=\d)",
            r"^phuong\s+", r"^xa\s+", r"^thi tran\s+", r"^p\.\s*", r"^p\s+(?=\d)", r"^p(?=\d)"
        ]
        for prefix in prefixes:
            text = re.sub(prefix, "", text)
        text = text.strip()
        
        # Hardcoded aliases
        aliases = {
            "hcm": "ho chi minh",
            "hn": "ha noi",
            "sg": "ho chi minh",
            "saigon": "ho chi minh",
            "sai gon": "ho chi minh"
        }
        return aliases.get(text, text)

    def _fuzzy_match(self, query: str, candidates: list[dict], threshold: float = 0.8) -> dict | None:
        if not query or not candidates:
            return None

        # Build a unique cache key based on query and candidates scope (using first candidate's code as scope hint)
        scope_hint = str(candidates[0].get("code", "unknown")) if candidates else "empty"
        cache_key = f"{query}_{scope_hint}_{len(candidates)}"
        
        if cache_key in self.fuzzy_cache:
            return self.fuzzy_cache[cache_key]

        best_match = None
        best_ratio = 0.0

        # Exact match first
        for candidate in candidates:
            norm_name = self._normalize(candidate.get("name"))
            if query == norm_name:
                self.fuzzy_cache[cache_key] = candidate
                return candidate
            
            # Fuzzy match
            ratio = SequenceMatcher(None, query, norm_name).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_match = candidate
                
        result = best_match if best_ratio >= threshold else None
        self.fuzzy_cache[cache_key] = result
        return result

    def match_location(self, p_str: str | None, d_str: str | None, w_str: str | None) -> dict:
        """Returns dict with province_code, province_name, district_code, district_name, ward_code, ward_name. 
        Returns an empty dict if it fails to map the requested levels."""
        result = {}
        
        if not p_str:
            return result
            
        norm_p = self._normalize(p_str)
        matched_p = self._fuzzy_match(norm_p, self.provinces)
        
        if not matched_p:
            return {} # Failed at province level
            
        result["province_code"] = str(matched_p["code"])
        result["province_name"] = matched_p["name"]
        
        if d_str:
            norm_d = self._normalize(d_str)
            districts = matched_p.get("districts", [])
            matched_d = self._fuzzy_match(norm_d, districts)
            
            if not matched_d:
                return {} # Failed at district level
                
            result["district_code"] = str(matched_d["code"])
            result["district_name"] = matched_d["name"]
            
            if w_str:
                norm_w = self._normalize(w_str)
                wards = matched_d.get("wards", [])
                matched_w = self._fuzzy_match(norm_w, wards)
                
                if not matched_w:
                    return {} # Failed at ward level
                    
                result["ward_code"] = str(matched_w["code"])
                result["ward_name"] = matched_w["name"]
                            
        return result

location_mapper = LocationMapper()
