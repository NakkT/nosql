# How NoSQL works: https://nakkt.github.io/nosql/

An interactive page for learning what a NoSQL document database is. Visitors search and
change sample records, compare a search with and without an index, and crash simulated
servers to see replicas take over. Written in Python, which runs in the browser through
[MicroPython](https://micropython.org) (`vendor/micropython/`). `boot.js` is the one
small piece of JavaScript: it starts Python.

To try it on your computer, run `python -m http.server` in this folder and open
http://localhost:8000.

## How it's built

`python how_its_built.py` explains the project piece by piece.
