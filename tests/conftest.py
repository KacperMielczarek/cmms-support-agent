import sys
from pathlib import Path

# Katalog główny repo, żeby testy mogły importować support_agent i evaluate.
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
