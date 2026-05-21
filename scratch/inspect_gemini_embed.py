import mem0.embeddings.gemini as gemini_mod
import inspect

print("Attributes of mem0.embeddings.gemini:")
for name, obj in inspect.getmembers(gemini_mod):
    if inspect.isclass(obj):
        print(f"Class: {name}")
    else:
        print(f"Attr: {name}")
