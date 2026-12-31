"""How How NoSQL works is built, explained in plain words.

    python how_its_built.py

Each step names the files it talks about. The script stops if one has gone
missing, so the explanation can't quietly fall out of date.
"""

import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent

IDEA = """
An interactive page for learning what a document database is, simulated
entirely in the browser.
"""

# (what this step is, the files that do it, how it works)
STEPS = [
    ('The page',
     ['index.html'],
     'The explanation, the styles and the controls.'),
    ('Running Python in the browser',
     ['boot.js', 'vendor/micropython/micropython.wasm'],
     'Browsers only run JavaScript by themselves. boot.js loads MicroPython, a small Python built to run in web pages, hands it the .py files and imports them.'),
    ('Searching and changing documents',
     ['queries.py', 'nosql.py'],
     'Sample records are searched with filters such as {"age": {"$gt": 30}}. matches() decides whether one document fits a filter, and updates change the ones that do.'),
    ('Indexes',
     ['nosql.py'],
     "10,000 dots stand for entries. Without an index all are read to find one user's; with an index only that user's 100 are."),
    ('A cluster',
     ['nosql.py'],
     'Orders are split between three shards by a hash of their number. Each shard keeps copies on more than one server. Switch servers off to watch a replica take over, or fall out of date.'),
]


def main():
    print("How How NoSQL works is built")
    print()
    print(textwrap.fill(" ".join(IDEA.split()), 78))
    for number, (title, files, explanation) in enumerate(STEPS, 1):
        missing = [f for f in files if not (HERE / f).exists()]
        if missing:
            sys.exit(f"This explanation is out of date. Missing: {', '.join(missing)}")
        print(f"\n{number}. {title}")
        print(f"   Files: {', '.join(files)}")
        print(textwrap.fill(explanation, 78, initial_indent="   ", subsequent_indent="   "))


if __name__ == "__main__":
    main()
