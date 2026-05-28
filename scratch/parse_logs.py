import json
import re

log_path = 'logs/app.log'

last_query = None

with open(log_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            data = json.loads(line)
            msg = data.get('message', '')
            if '[classify_intent_node] Starting' in msg:
                query = re.search(r"query: '(.*)'", msg)
                if query:
                    last_query = query.group(1)
            elif '[classify_intent_node] Completed' in msg:
                match_info = re.search(r"Intent: '(.*)' \(confidence: (.*)\), Filters: (.*)", msg)
                if match_info:
                    intent = match_info.group(1)
                    confidence = match_info.group(2)
                    filters = match_info.group(3)
                    
                    if last_query:
                        lower_q = last_query.lower()
                        # check if it contains greeting words
                        is_greeting = any(w in lower_q for w in ['chào', 'hello', 'hi', 'cám ơn', 'cảm ơn', 'alo'])
                        # print
                        if is_greeting:
                            print(f"Query: '{last_query}' -> Intent: {intent} (conf: {confidence}), Filters: {filters}")
                        last_query = None
        except Exception as e:
            pass
