import os
import string
import sys

# import pyparsing - available if you need it!
# import lark - available if you need it!

# ASCII only, unlike str.isdigit() and str.isalnum(), which accept e.g. "²" and "é".
DIGITS = set(string.digits)
WORD_CHARS = set(string.ascii_letters + string.digits + "_")

# ANSI escape codes for bold red text, and for going back to normal.
HIGHLIGHT_START = "\033[01;31m"
HIGHLIGHT_END = "\033[m"

# A pattern is parsed into a list of alternatives. Each alternative is a list of
# (node, optional, repeat) items, and a node is one of:
#   ("set", chars, negated)  one character that is in chars, or not in it if negated
#   ("group", alternatives)  a parenthesised sub-pattern
#   ("start",) or ("end",)   the ^ and $ anchors


def parse_pattern(pattern):
    alternatives, i = parse_alternatives(pattern, 0)
    if i < len(pattern):
        raise RuntimeError(f"Unmatched ) in pattern: {pattern}")
    return alternatives


def parse_alternatives(pattern, i):
    """Parse from i up to a closing parenthesis or the end of the pattern.

    Returns the alternatives and the index where parsing stopped.
    """
    items = []
    alternatives = [items]
    while i < len(pattern) and pattern[i] != ")":
        char = pattern[i]
        can_repeat = items and items[-1][0][0] in ("set", "group")
        if char == "|":
            items = []
            alternatives.append(items)
            i += 1
        elif char in "*+?" and can_repeat:
            node, optional, repeat = items[-1]
            items[-1] = (node, optional or char in "*?", repeat or char in "*+")
            i += 1
        elif char == "{" and can_repeat and (interval := parse_interval(pattern, i)):
            low, high, i = interval
            copies = [items[-1]] * low
            extra = ("group", [[items[-1]]])
            if high is None:
                copies.append((extra, True, True))
            else:
                copies += [(extra, True, False)] * (high - low)
            # Group the copies, so that a quantifier after this applies to them all.
            items[-1] = (("group", [copies]), False, False)
        else:
            node, i = parse_node(pattern, i)
            items.append((node, False, False))
    return alternatives, i


def parse_interval(pattern, i):
    """Parse the {n}, {n,} or {n,m} at i.

    Returns the lowest and highest counts and the index just after the interval,
    or None if there isn't a valid one. The highest is None if there is no limit.
    """
    end = pattern.find("}", i)
    low, comma, high = pattern[i + 1 : max(end, i + 1)].partition(",")
    if not low or any(char not in DIGITS for char in low + high):
        return None
    if not comma:
        high = low
    if high and int(high) < int(low):
        raise RuntimeError(f"Interval out of order in pattern: {pattern}")
    return int(low), int(high) if high else None, end + 1


def parse_node(pattern, i):
    """Parse the single node at i. Returns it and the index just after it."""
    char = pattern[i]
    if char == "^":
        return ("start",), i + 1
    if char == "$":
        return ("end",), i + 1
    if char == ".":
        return ("set", {"\n"}, True), i + 1  # anything but a newline
    if char == "(":
        alternatives, end = parse_alternatives(pattern, i + 1)
        if end == len(pattern):
            raise RuntimeError(f"Unclosed ( in pattern: {pattern}")
        return ("group", alternatives), end + 1
    if char == "[":
        negated = pattern[i + 1 : i + 2] == "^"
        start = i + 2 if negated else i + 1
        end = pattern.find("]", start)
        if end <= start:
            raise RuntimeError(f"Empty or unclosed group in pattern: {pattern}")
        return ("set", set(pattern[start:end]), negated), end + 1
    if char == "\\":
        escaped = pattern[i + 1 : i + 2]
        if escaped == "d":
            return ("set", DIGITS, False), i + 2
        if escaped == "w":
            return ("set", WORD_CHARS, False), i + 2
        if escaped and escaped not in WORD_CHARS:
            return ("set", {escaped}, False), i + 2  # e.g. \\ or \[
        raise RuntimeError(f"Unhandled escape in pattern: {pattern}")
    return ("set", {char}, False), i + 1


# The match functions take every position a match could have reached so far, and
# return every position it could reach next. An empty set means no match.


def match_alternatives(input_line, starts, alternatives):
    ends = set()
    for items in alternatives:
        positions = starts
        for item in items:
            positions = match_item(input_line, positions, item)
        ends |= positions
    return ends


def match_item(input_line, starts, item):
    node, optional, repeat = item
    reached = match_node(input_line, starts, node)
    ends = reached | starts if optional else reached
    while repeat and reached:
        reached = match_node(input_line, reached, node) - ends
        ends = ends | reached
    return ends


def match_node(input_line, starts, node):
    kind = node[0]
    if kind == "start":
        return starts & {0}
    if kind == "end":
        return starts & {len(input_line)}
    if kind == "group":
        return match_alternatives(input_line, starts, node[1])
    _, chars, negated = node
    return {
        pos + 1
        for pos in starts
        if pos < len(input_line) and (input_line[pos] in chars) != negated
    }


def match_line(input_line, alternatives):
    # A match can start anywhere, so begin with every position.
    starts = set(range(len(input_line) + 1))
    return bool(match_alternatives(input_line, starts, alternatives))


def find_matches(input_line, alternatives):
    """Yield the (start, end) of each non-overlapping match from left to right,
    skipping empty ones.

    Where several matches start at the same position, the longest one wins.
    """
    start = 0
    while start < len(input_line):
        end = max(match_alternatives(input_line, {start}, alternatives), default=start)
        if end > start:
            yield start, end
            start = end
        else:
            start += 1


def highlight(text):
    return HIGHLIGHT_START + text + HIGHLIGHT_END


def highlight_matches(input_line, alternatives):
    result = ""
    copied = 0
    for start, end in find_matches(input_line, alternatives):
        result += input_line[copied:start] + highlight(input_line[start:end])
        copied = end
    return result + input_line[copied:]


def find_files(directory):
    """Yield the path of every regular file under directory, skipping symlinks."""
    for folder, subfolders, names in os.walk(directory):
        subfolders.sort()
        for name in sorted(names):
            path = os.path.join(folder, name)
            if os.path.isfile(path) and not os.path.islink(path):
                yield path


def read_lines(name):
    """Return the lines of the named file, or of standard input if name is None."""
    if name is None:
        # Empty input counts as one blank line, so that "a?" can match it.
        text = sys.stdin.read() or "\n"
    else:
        # Don't stop at binary files, which a recursive search can easily reach.
        with open(name, errors="replace") as file:
            text = file.read()
    # The final newline ends the last line rather than starting another one.
    return text.removesuffix("\n").split("\n") if text else []


def main():
    args = sys.argv[1:]
    if "-E" not in args[:-1]:
        print("Expected a pattern after '-E'", file=sys.stderr)
        exit(1)
    i = args.index("-E")
    pattern = args[i + 1]
    options = args[:i] + args[i + 2 :]
    only_matching = "-o" in options
    use_color = "--color=always" in options or (
        "--color=auto" in options and sys.stdout.isatty()
    )

    files = [arg for arg in options if not arg.startswith("-")]
    show_names = len(files) > 1
    if "-r" in options:
        paths, files = files, []
        for path in paths:
            if os.path.isdir(path):
                files.extend(find_files(path))
                show_names = True
            else:
                files.append(path)
        if paths and not files:
            exit(1)  # Only empty directories, so don't fall back to standard input

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    alternatives = parse_pattern(pattern)
    found = False
    for name in files or [None]:
        prefix = f"{name}:" if show_names else ""
        for line in read_lines(name):
            if not match_line(line, alternatives):
                continue
            found = True
            if only_matching:
                for start, end in find_matches(line, alternatives):
                    text = line[start:end]
                    print(prefix + (highlight(text) if use_color else text))
            elif use_color:
                print(prefix + highlight_matches(line, alternatives))
            else:
                print(prefix + line)
    exit(0 if found else 1)


if __name__ == "__main__":
    main()
