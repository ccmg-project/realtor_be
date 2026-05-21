import os
import sys
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

load_dotenv()

import mem0
import inspect

# Let's inspect mem0 to find the Gemini embedder class
print("mem0 package path:", mem0.__file__)
try:
    from mem0.embeddings.base import EmbeddingBase
    print("Subclasses of EmbeddingBase:")
    for name, obj in inspect.getmembers(sys.modules['mem0.embeddings'], inspect.isclass):
        print(f"- {name}")
except Exception as e:
    print("Error:", e)

# Or look at what files exist in the site-packages/mem0/embeddings directory
import pkgutil
import mem0.embeddings
package = mem0.embeddings
for _, module_name, _ in pkgutil.walk_packages(package.__path__, package.__name__ + '.'):
    print("Found module:", module_name)
