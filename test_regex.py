import re
from pathlib import Path

def extract_movie_name(path):
    movie_name_raw = path.name
    match = re.search(r"^(.*?)\s\(\d{4}-\d{2}-\d{2}\)", movie_name_raw)
    if match:
        return match.group(1)
    else:
        return path.stem

# Test cases
test_cases = [
    "Interstellar (2025-10-24).md",
    "The Godfather (1972-03-24).md",
    "Some Movie Name With Spaces (2020-01-01).md",
    "No Date File.md",
]

for tc in test_cases:
    path = Path(tc)
    movie_name = extract_movie_name(path)
    print(f"File: {tc} -> Movie Name: {movie_name}")
    tag = f"Cinema Personified {movie_name}"
    print(f"Tag: {tag}")
    print("-" * 20)
