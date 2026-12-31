"""The rules a document database uses to decide whether a document fits a filter.

Nothing here touches the web page, so the same file runs in the browser and in
ordinary Python.
"""


def regex_search(pattern):
    """A function that says whether a piece of text contains the pattern.
    The web page swaps in the browser's own patterns."""
    import re

    compiled = re.compile(pattern)
    return lambda text: compiled.search(text) is not None


def is_number(v):
    # True and False are not numbers in a database, though Python counts them as 1 and 0.
    return type(v) in (int, float)


def truthy(v):
    """An empty list or object still counts as "yes", as it does in MongoDB's shell."""
    return not (v is None or v is False or (is_number(v) and v == 0) or v == "")


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if is_number(a) and is_number(b):
        return a == b
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all([same(x, y) for x, y in zip(a, b)])
    if isinstance(a, dict):
        return isinstance(b, dict) and len(a) == len(b) and all([k in b and same(a[k], b[k]) for k in a])
    return type(a) == type(b) and a == b


def values(doc, path):
    """Every value found at a dotted path such as "address.city"."""
    found = [doc]
    for key in path.split("."):
        following = []
        for v in found:
            if isinstance(v, dict):
                if key in v:
                    following.append(v[key])
            elif isinstance(v, list):
                if key.isdigit() and int(key) < len(v):
                    following.append(v[int(key)])
                for item in v:
                    if isinstance(item, dict) and key in item:
                        following.append(item[key])
        found = following
    return found


def has(found, wanted):
    if not found:
        return wanted is None
    return any([same(v, wanted) for v in found])


def ordered(test):
    """$gt and friends only compare numbers with numbers and text with text."""

    def run(found, wanted):
        for v in found:
            if (is_number(v) and is_number(wanted)) or (isinstance(v, str) and isinstance(wanted, str)):
                if test(v, wanted):
                    return True
        return False

    return run


def a_list(name, value):
    if not isinstance(value, list):
        raise ValueError(name + " needs a list")
    return value


def in_list(found, wanted):
    return any([has(found, a) for a in a_list("$in", wanted)])


def not_in_list(found, wanted):
    return not any([has(found, a) for a in a_list("$nin", wanted)])


def like(found, pattern):
    if not isinstance(pattern, str):
        raise ValueError("$regex needs text")
    test = regex_search(pattern)
    return any([isinstance(s, str) and test(s) for s in found])


OPERATORS = {
    "$eq": has,
    "$ne": lambda found, wanted: not has(found, wanted),
    "$gt": ordered(lambda a, b: a > b),
    "$gte": ordered(lambda a, b: a >= b),
    "$lt": ordered(lambda a, b: a < b),
    "$lte": ordered(lambda a, b: a <= b),
    "$in": in_list,
    "$nin": not_in_list,
    "$regex": like,
}


def matches(doc, query):
    """Does this document fit this filter?"""
    if not isinstance(query, dict):
        raise ValueError('a filter must be an object, such as {"age": 34}')
    results = []
    for key, condition in query.items():
        if key == "$and":
            results.append(all([matches(doc, q) for q in a_list(key, condition)]))
        elif key == "$or":
            results.append(any([matches(doc, q) for q in a_list(key, condition)]))
        elif key.startswith("$"):
            raise ValueError("unknown operator " + key)
        else:
            results.append(field(doc, key, condition))
    return all(results)


def field(doc, path, condition):
    found = values(doc, path)
    # A list matches if the list itself or any one of its items does.
    spread = list(found)
    for v in found:
        if isinstance(v, list):
            spread.extend(v)
    if not isinstance(condition, dict) or not any([k.startswith("$") for k in condition]):
        return has(spread, condition)
    results = []
    for name, wanted in condition.items():
        if name == "$exists":
            results.append(bool(found) == truthy(wanted))
        elif name == "$not":
            results.append(not field(doc, path, wanted))
        elif name not in OPERATORS:
            raise ValueError("unknown operator " + name)
        else:
            results.append(OPERATORS[name](spread, wanted))
    return all(results)
