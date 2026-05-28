import json
import re

log_path = 'logs/app.log'

starts = []
with open(log_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            data = json.loads(line)
            msg = data.get('message', '')
            if '[classify_intent_node] Starting' in msg:
                query = re.search(r"query: '(.*)'", msg)
                if query:
                    starts.append(query.group(1))
            elif '[classify_intent_node] Completed' in msg:
                match_info = re.search(r"Intent: '(.*)' \(confidence: (.*)\), Filters: (.*)", msg)
                if match_info and starts:
                    intent = match_info.group(1)
                    confidence = match_info.group(2)
                    filters = match_info.group(3)
                    q = starts.pop(0)
                    
                    q_lower = q.lower()
                    # Use regex with word boundaries for greeting words
                    is_greeting = any(re.search(rf"\b{w}\b", q_lower) for w in ['chào', 'hello', 'hi', 'hey', 'cám ơn', 'cảm ơn', 'alo'])
                    if is_greeting and intent != 'greeting':
                        print(f"MISCLASSIFIED GREETING: Query='{q}' -> Intent={intent} (conf={confidence}), Filters={filters}")
        except Exception:
            pass
