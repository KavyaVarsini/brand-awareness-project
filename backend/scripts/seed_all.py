import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.seed_admin import seed_admin
from scripts.seed_categories import seed_categories
from scripts.seed_questions import seed_questions
from scripts.seed_responses import seed_responses_if_empty

if __name__ == "__main__":
    seed_admin()
    seed_categories()
    seed_questions()
    seed_responses_if_empty()
    print("All initial database seeds completed.")
