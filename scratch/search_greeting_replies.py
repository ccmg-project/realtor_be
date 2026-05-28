import json
import re

log_path = 'logs/app.log'

session_history = {} # session_id -> list of (role, content, intent)

with open(log_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            data = json.loads(line)
            msg = data.get('message', '')
            # Try to capture session orchestrations
            # "[ChatService] Starting orchestration for session X (message snippet: 'Y')"
            start_match = re.search(r"\[ChatService\] Starting orchestration for session (\d+) \(message snippet: '(.*)'\)", msg)
            if start_match:
                sess_id = start_match.group(1)
                snippet = start_match.group(2)
                # We don't have the full query yet, but we will get it in classify_intent_node or llm_with_context_node
                continue
            
            # [classify_intent_node] Starting intent classification for query: 'Y'
            start_classify = re.search(r"\[classify_intent_node\] Starting intent classification for query: '(.*)'", msg)
            if start_classify:
                # find session id from context or just keep track
                # Since log messages are sequential, let's keep the last query
                last_query = start_classify.group(1)
                continue
                
            # [classify_intent_node] Completed in X. Intent: 'Y' (confidence: Z)
            comp_classify = re.search(r"\[classify_intent_node\] Completed in.*Intent: '(.*)'.*confidence: (.*)\), Filters: (.*)", msg)
            if comp_classify:
                last_intent = comp_classify.group(1)
                last_conf = comp_classify.group(2)
                continue
                
            # [llm_greeting_node] Completed in X. Response snippet: 'Y'
            greet_comp = re.search(r"\[llm_greeting_node\] Completed in.*Response snippet: '(.*)'", msg)
            if greet_comp:
                resp = greet_comp.group(1)
                print(f"GREETING_NODE: Query='{last_query}' -> Intent={last_intent} -> Response='{resp}'")
                continue
                
            # [llm_with_context_node] Completed in X. Response snippet: 'Y'
            context_comp = re.search(r"\[llm_with_context_node\] Completed in.*Response snippet: '(.*)'", msg)
            if context_comp:
                resp = context_comp.group(1)
                print(f"CONTEXT_NODE: Query='{last_query}' -> Intent={last_intent} -> Response='{resp}'")
                continue
        except Exception:
            pass
