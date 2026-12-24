import string
import sys

# import pyparsing - available if you need it!
# import lark - available if you need it!

# ASCII only, unlike str.isdigit() and str.isalnum(), which accept e.g. "²" and "é".
DIGITS = set(string.digits)
WORD_CHARS = set(string.ascii_letters + string.digits + "_")


def parse_pattern(pattern):
    """Split a pattern into (chars, negated) tokens, each matching one character."""
    tokens = []
    i = 0
    while i < len(pattern):
        if pattern[i] == "\\":
            escaped = pattern[i + 1 : i + 2]
            if escaped == "d":
                tokens.append((DIGITS, False))
            elif escaped == "w":
                tokens.append((WORD_CHARS, False))
            elif escaped and escaped not in WORD_CHARS:
                tokens.append(({escaped}, False))  # e.g. \\ or \[
            else:
                raise RuntimeError(f"Unhandled escape in pattern: {pattern}")
            i += 2
        elif pattern[i] == "[":
            negated = pattern[i + 1 : i + 2] == "^"
            start = i + 2 if negated else i + 1
            end = pattern.find("]", start)
            if end <= start:
                raise RuntimeError(f"Empty or unclosed group in pattern: {pattern}")
            tokens.append((set(pattern[start:end]), negated))
            i = end + 1
        else:
            tokens.append(({pattern[i]}, False))
            i += 1
    return tokens


def match_here(input_line, start, tokens):
    """Check whether the tokens match consecutive characters from start."""
    if start + len(tokens) > len(input_line):
        return False
    return all(
        (input_line[start + offset] in chars) != negated
        for offset, (chars, negated) in enumerate(tokens)
    )


def match_pattern(input_line, pattern):
    tokens = parse_pattern(pattern)
    return any(
        match_here(input_line, start, tokens) for start in range(len(input_line) + 1)
    )


def main():
    pattern = sys.argv[2]
    # The line ending isn't part of the line, so [^abc] must not match it.
    input_line = sys.stdin.read().rstrip("\n")

    if sys.argv[1] != "-E":
        print("Expected first argument to be '-E'")
        exit(1)

    # You can use print statements as follows for debugging, they'll be visible when running tests.
    print("Logs from your program will appear here!", file=sys.stderr)

    # TODO: Uncomment the code below to pass the first stage
    if match_pattern(input_line, pattern):
        exit(0)
    else:
        exit(1)


if __name__ == "__main__":
    main()
