"""The interactive parts of the page: searching documents, the index dots and the cluster."""

import json
from collections import OrderedDict

import js
from jsffi import to_js

import queries


def get(element_id):
    return js.document.getElementById(element_id)


def items(collection):
    """A browser list of elements as a Python list."""
    return [collection.item(i) for i in range(collection.length)]


def escape(text):
    return "".join(["&#%d;" % ord(c) if c in "&<>\"'" else c for c in str(text)])


def doc(*pairs):
    # This Python forgets the order of a plain dict, and documents are shown in order.
    return OrderedDict(pairs)


def users():
    return [
        doc(("_id", 1), ("name", "Ana"), ("age", 34), ("address", doc(("city", "Lisbon"))), ("tags", ["admin", "python"])),
        doc(("_id", 2), ("name", "Ben"), ("age", 27), ("address", doc(("city", "Boston"))), ("tags", ["python"])),
        doc(("_id", 3), ("name", "Chloe"), ("age", 41), ("address", doc(("city", "Lisbon")))),
        doc(("_id", 4), ("name", "Dev"), ("age", 19), ("email", "dev@example.com")),
    ]


def copy(value):
    if isinstance(value, list):
        return [copy(v) for v in value]
    if isinstance(value, dict):
        return OrderedDict([(k, copy(v)) for k, v in value.items()])
    return value


def browser_regex(pattern):
    made, regex = js.attempt(js.Reflect, "construct", js.RegExp, to_js([pattern]))
    if not made:
        raise ValueError(regex)
    return lambda text: regex.test(text)


queries.regex_search = browser_regex


# ---- Part 1: find and change documents

PRESETS = [
    ("Over 30", '{"age": {"$gt": 30}}', '$gt means "greater than".'),
    ("Lives in Lisbon", '{"address.city": "Lisbon"}', "The dot looks inside the nested address."),
    ("Tagged python", '{"tags": "python"}', "A list matches if any one of its items does."),
    ("Has an email", '{"email": {"$exists": true}}', "$exists asks whether a field is there at all."),
    ("Everyone", "{}", "An empty filter matches every document."),
]


def add_year(d):
    d["age"] = d.get("age", 0) + 1


def add_tag(d):
    if "tags" not in d:
        d["tags"] = []
    d["tags"].append("nosql")


def set_active(d):
    d["active"] = True


def remove_address(d):
    if "address" in d:
        del d["address"]


CHANGES = [
    ("Add 1 to age", '{"$inc": {"age": 1}}', add_year),
    ("Add the tag nosql", '{"$push": {"tags": "nosql"}}', add_tag),
    ("Set active to true", '{"$set": {"active": true}}', set_active),
    ("Remove the address", '{"$unset": {"address": ""}}', remove_address),
]


class State:
    docs = users()
    before = None  # the documents as they were before the last change
    filter = PRESETS[0][1]
    user = 42
    nodes = []  # three shards, each with two servers
    last = 30  # the newest order number
    hot = {"shards": [], "nodes": [], "ids": []}  # what is highlighted


class BadJson(Exception):
    pass


def hits():
    # The browser's reader is the strict one (this Python's accepts stray commas), but
    # it would cut large numbers short, so it only checks and Python does the reading.
    valid, problem = js.attempt(js.JSON, "parse", State.filter)
    if not valid:
        raise BadJson(problem)
    query = json.loads(State.filter)
    return [queries.matches(d, query) for d in State.docs]


def pretty(d, old):
    lines = []
    keys = list(d.keys())
    for i, key in enumerate(keys):
        comma = "," if i < len(keys) - 1 else ""
        line = escape('  "%s": %s%s' % (key, json.dumps(d[key]), comma))
        if old is not None and not (key in old and queries.same(old[key], d[key])):
            line = '<span class="new">%s</span>' % line
        lines.append(line)
    return "{\n" + "\n".join(lines) + "\n}"


def draw_docs():
    found = [False] * len(State.docs)
    bad = False
    try:
        found = hits()
        note = "".join([p[2] for p in PRESETS if p[1] == State.filter])
        get("found").textContent = "Checked %d documents and found %d. %s" % (len(State.docs), sum([1 for h in found if h]), note)
    except BadJson:
        bad = True
        get("found").textContent = "This isn't a complete filter yet. Check the brackets, and put double quotes around names and text."
    except Exception as error:
        bad = True
        get("found").textContent = "Problem with the filter: " + str(error)
    cards = []
    for i, d in enumerate(State.docs):
        old = State.before[i] if State.before else None
        cards.append('<pre class="%s"><b>%s</b>%s</pre>' % ("hit" if found[i] else "", "Match" if found[i] else "No match", pretty(d, old)))
    get("docs").innerHTML = "".join(cards)
    for i, button in enumerate(items(get("presets").children)):
        button.setAttribute("aria-pressed", "true" if PRESETS[i][1] == State.filter else "false")
    for i, button in enumerate(items(get("changes").children)):
        button.disabled = i < len(CHANGES) and (bad or not any(found))


def choose_preset(i):
    def click(event):
        State.filter = get("filter").value = PRESETS[i][1]
        State.before = None
        draw_docs()

    return click


def typed_filter(event):
    State.filter = get("filter").value
    State.before = None
    draw_docs()


def change(i):
    def click(event):
        if i == len(CHANGES):
            State.docs = users()
            State.before = None
            get("changed").textContent = "The four users are back to how they started."
        else:
            found = hits()
            State.before = copy(State.docs)
            for d, hit in zip(State.docs, found):
                if hit:
                    CHANGES[i][2](d)
            n = sum([1 for h in found if h])
            now = sum([1 for h in hits() if h])
            message = "Sent %s and updated %d %s." % (CHANGES[i][1], n, "document" if n == 1 else "documents")
            if now != n:
                message += " The filter now matches %d, because the data changed." % now
            get("changed").textContent = message
        draw_docs()

    return click


# ---- Part 2: index. Entry i belongs to user i % 100

# POS scatters the entries (a fixed shuffle) so that one user's are easy to see.
def shuffled():
    positions = list(range(10000))
    seed = 7
    for i in range(9999, 0, -1):
        seed = seed * 16807 % 2147483647
        j = seed % (i + 1)
        positions[i], positions[j] = positions[j], positions[i]
    return positions


POS = shuffled()


def draw_dots(*_):
    get("uname").textContent = "user%d" % State.user
    ink = js.getComputedStyle(get("c0")).color
    probe = js.document.createElement("span")
    probe.style.color = "var(--line)"
    js.document.body.append(probe)
    pale = js.getComputedStyle(probe).color
    probe.style.color = "var(--mark)"
    mark = js.getComputedStyle(probe).color
    probe.remove()
    for element_id, indexed in (("c0", False), ("c1", True)):
        canvas = get(element_id)
        ratio = js.devicePixelRatio or 1
        width = canvas.width = canvas.clientWidth * ratio
        height = canvas.height = canvas.clientHeight * ratio
        paint = canvas.getContext("2d")
        sx = width / 200
        sy = height / 50
        # The entries that don't match: all read without an index, all skipped with one.
        paint.fillStyle = pale if indexed else ink
        fill = paint.fillRect
        dot_w, dot_h = sx * 0.55, sy * 0.55
        for i in range(10000):
            if i % 100 == State.user:
                continue
            p = POS[i]
            fill((p % 200 + 0.2) * sx, (p // 200 + 0.2) * sy, dot_w, dot_h)
        paint.fillStyle = ink if indexed else mark
        for i in range(State.user, 10000, 100):
            p = POS[i]
            paint.fillRect((p % 200 - 0.2) * sx, (p // 200 - 0.2) * sy, sx * 1.6, sy * 1.6)


def chose_user(event):
    State.user = int(get("user").value)
    draw_dots()


# ---- Part 3: cluster. SHARD[id] is md5(id) mod 3, worked out ahead of time

SHARD = "01012000220222200112210112221022202002001"
MAX = 40
NAMES = ["a", "b"]


def shard_of(order):
    return int(SHARD[order])


def primary(s):
    """The first server of the shard that is online, or -1 if neither is."""
    for n, node in enumerate(State.nodes[s]):
        if node["on"]:
            return n
    return -1


def name_of(s, n):
    return "shard%d-%s" % (s, NAMES[n])


def online(s):
    return [n for n in (0, 1) if State.nodes[s][n]["on"]]


def write(s, edit):
    for node in State.nodes[s]:
        if node["on"]:
            edit(node["docs"])
            node["v"] += 1


def insert(order):
    def add(docs):
        docs[order] = {"total": order * 10}

    write(shard_of(order), add)


def say(command, text, shards=(), nodes=(), ids=()):
    get("cmd").textContent = command
    get("what").textContent = text
    State.hot = {"shards": list(shards), "nodes": list(nodes), "ids": list(ids)}
    draw_cluster()


def draw_cluster():
    hot = State.hot
    for s, pair in enumerate(State.nodes):
        for n, node in enumerate(pair):
            box = get("n%d%d" % (s, n))
            lit = (s, n) in hot["nodes"]
            box.className = "node" + ("" if node["on"] else " down") + (" hot" if lit else "")
            box.querySelector("span").textContent = "Offline" if not node["on"] else "Primary" if primary(s) == n else "Replica"
            chips = []
            for order in sorted(node["docs"]):
                classes = ("ship " if node["docs"][order].get("shipped") else "") + ("sel" if lit and order in hot["ids"] else "")
                chips.append('<i class="%s">%d</i>' % (classes, order))
            box.querySelector(".chips").innerHTML = "".join(chips)
            button = box.querySelector("button")
            button.textContent = "Crash" if node["on"] else "Recover"
            button.setAttribute("aria-label", button.textContent + " " + name_of(s, n))
    for s, wire in enumerate(items(js.document.querySelectorAll("#wires path"))):
        wire.setAttribute("class", "hot" if s in hot["shards"] else "")
    get("add").disabled = State.last >= MAX


def pick():
    """The order number typed in the box, or 0 if it isn't one."""
    try:
        number = float(get("num").value)
    except ValueError:
        number = 0
    if number != int(number) or number < 1 or number > State.last:
        say("", "Type an order number from 1 to %d." % State.last)
        return 0
    return int(number)


def down(command, s):
    say(command, "shard%d is down: both of its servers are offline, so the database can't answer. Recover one of them to continue." % s, shards=[s])


def find_one(event=None):
    order = pick()
    if not order:
        return
    s = shard_of(order)
    p = primary(s)
    command = 'cluster.find("orders", {"_id": %d})' % order
    if p < 0:
        return down(command, s)
    d = State.nodes[s][p]["docs"][order]
    text = "Hashing %d gives shard%d, so only that shard is asked. Its primary, %s, returns order %d: total %d%s." % (
        order, s, name_of(s, p), order, d["total"], ", shipped" if d.get("shipped") else "")
    if p == 1:
        text += " It answers because %s is offline." % name_of(s, 0)
    say(command, text, shards=[s], nodes=[(s, p)], ids=[order])


def typed_number(event):
    if event.key == "Enter":
        find_one()


def ship(event):
    order = pick()
    if not order:
        return
    s = shard_of(order)
    command = 'cluster.update_many("orders", {"_id": %d}, {"$set": {"status": "shipped"}})' % order
    if primary(s) < 0:
        return down(command, s)

    def mark_shipped(docs):
        docs[order]["shipped"] = True

    write(s, mark_shipped)
    on = online(s)
    missed = [n for n in (0, 1) if not State.nodes[s][n]["on"]]
    text = "Order %d is now shipped on %s." % (order, " and ".join([name_of(s, n) for n in on]))
    if missed:
        text += " %s is offline and missed the change, so its copy is out of date." % name_of(s, missed[0])
    else:
        text += " The primary took the write and the replica copied it."
    say(command, text, shards=[s], nodes=[(s, n) for n in on], ids=[order])


def find_all(event):
    command = 'cluster.find("orders", {"total": {"$gt": 250}})'
    for s in (0, 1, 2):
        if primary(s) < 0:
            return down(command, s)
    ids = []
    for s in (0, 1, 2):
        docs = State.nodes[s][primary(s)]["docs"]
        ids.extend([order for order in sorted(docs) if docs[order]["total"] > 250])
    say(command, "The hash works on _id, not on totals, so the database can't tell which shard to ask. It asks all three and joins the %d results. That is more work than finding one order by its _id." % len(ids),
        shards=[0, 1, 2], nodes=[(s, primary(s)) for s in (0, 1, 2)], ids=ids)


def add_order(event):
    order = State.last + 1
    s = shard_of(order)
    command = 'cluster.insert_one("orders", {"_id": %d, "total": %d})' % (order, order * 10)
    if primary(s) < 0:
        return down(command, s)
    State.last = order
    insert(order)
    on = online(s)
    text = "Hashing %d gives shard%d. The new order is stored on %s." % (order, s, " and copied to ".join([name_of(s, n) for n in on]))
    if order == MAX:
        text += " That's the last one: this page stops at %d orders." % MAX
    say(command, text, shards=[s], nodes=[(s, n) for n in on], ids=[order])


def power(s, n):
    def click(event):
        node = State.nodes[s][n]
        other = State.nodes[s][1 - n]
        name = name_of(s, n)
        was = primary(s)
        if node["on"]:
            node["on"] = False
            p = primary(s)
            if p < 0:
                text = "%s crashed, and it was the last server of shard%d. Its orders can't be reached until one comes back." % (name, s)
            elif was == n:
                text = "%s crashed. %s has the same orders, so it becomes the primary. This is a failover, and no data is lost." % (name, name_of(s, p))
            else:
                text = "%s crashed. It was only the replica, so %s carries on. But there is no spare copy now." % (name, name_of(s, p))
            return say('cluster.fail("%s")' % name, text, nodes=[] if p < 0 else [(s, p)])
        command = 'cluster.recover("%s")' % name
        behind = node["v"] < other["v"]
        if behind and not other["on"]:
            return say(command, "%s has old data, because it missed changes while it was offline. Recover %s first, since it has the newest copy." % (name, name_of(s, 1 - n)))
        missed = other["v"] - node["v"]
        if behind:
            node["docs"] = {order: dict(d) for order, d in other["docs"].items()}
            node["v"] = other["v"]
        node["on"] = True
        if behind:
            text = "%s is back. It missed %d %s, so it copied the current data from %s. Both servers agree again." % (name, missed, "write" if missed == 1 else "writes", name_of(s, 1 - n))
        else:
            text = "%s is back. Nothing changed while it was away, so its data is already up to date." % name
        say(command, text, nodes=[(s, n)])

    return click


def start_cluster():
    State.nodes = [[{"on": True, "v": 0, "docs": {}} for _ in (0, 1)] for _ in (0, 1, 2)]
    State.last = 30
    for order in range(1, 31):
        insert(order)


def start_over(event):
    start_cluster()
    get("num").value = 7
    find_one()


# ---- Wire up the page

get("presets").innerHTML = "".join(["<button>%s</button>" % escape(p[0]) for p in PRESETS])
for i, button in enumerate(items(get("presets").children)):
    button.onclick = choose_preset(i)
get("filter").oninput = typed_filter
get("changes").innerHTML = "".join(["<button>%s</button>" % escape(c[0]) for c in CHANGES]) + "<button>Undo all changes</button>"
for i, button in enumerate(items(get("changes").children)):
    button.onclick = change(i)
get("user").oninput = chose_user

boxes = []
for s in (0, 1, 2):
    nodes = "".join(['<div class="node" id="n%d%d"><header><b>%s</b><span></span></header><div class="chips"></div><button></button></div>' % (s, n, name_of(s, n)) for n in (0, 1)])
    boxes.append("<div><h3>shard%d</h3>%s</div>" % (s, nodes))
get("shards").innerHTML = "".join(boxes)
get("find").onclick = find_one
get("num").onkeydown = typed_number
get("ship").onclick = ship
get("all").onclick = find_all
get("add").onclick = add_order
get("reset").onclick = start_over
for s in (0, 1, 2):
    for n in (0, 1):
        get("n%d%d" % (s, n)).querySelector("button").onclick = power(s, n)

get("filter").value = State.filter
get("user").value = State.user
draw_docs()
start_cluster()
find_one()
draw_dots()

# Redraw the dots when their size or the colours change.
js.ResizeObserver.new(draw_dots).observe(get("c0"))
js.MutationObserver.new(draw_dots).observe(js.document.documentElement, to_js({"attributes": True, "attributeFilter": ["data-theme"]}))
js.matchMedia("(prefers-color-scheme:dark)").addEventListener("change", draw_dots)
