import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.seed_admin import seed_admin
from scripts.seed_categories import seed_categories
from scripts.seed_questions import seed_questions

if __name__ == "__main__":
    seed_admin()
    seed_categories()
    seed_questions()
    print("All initial database seeds completed.")
