import string
import sys

# import pyparsing - available if you need it!
# import lark - available if you need it!

# ASCII only, unlike str.isdigit() and str.isalnum(), which accept e.g. "²" and "é".
DIGITS = set(string.digits)
WORD_CHARS = set(string.ascii_letters + string.digits + "_")


def parse_pattern(pattern):
    """Split a pattern into (chars, negated, low, high) tokens.

    Each token matches between low and high characters; high is None if unlimited.
    Also returns whether the pattern ends with an unescaped $ anchor.
    """
    tokens = []
    at_end = False
    i = 0
    while i < len(pattern):
        if pattern[i] == "\\":
            escaped = pattern[i + 1 : i + 2]
            if escaped == "d":
                tokens.append((DIGITS, False, 1, 1))
            elif escaped == "w":
                tokens.append((WORD_CHARS, False, 1, 1))
            elif escaped and escaped not in WORD_CHARS:
                tokens.append(({escaped}, False, 1, 1))  # e.g. \\ or \[
            else:
                raise RuntimeError(f"Unhandled escape in pattern: {pattern}")
            i += 2
        elif pattern[i] == "[":
            negated = pattern[i + 1 : i + 2] == "^"
            start = i + 2 if negated else i + 1
            end = pattern.find("]", start)
            if end <= start:
                raise RuntimeError(f"Empty or unclosed group in pattern: {pattern}")
            tokens.append((set(pattern[start:end]), negated, 1, 1))
            i = end + 1
        elif pattern[i] == ".":
            tokens.append(({"\n"}, True, 1, 1))  # anything but a newline
            i += 1
        elif pattern[i] == "+" and tokens:
            chars, negated, low, _ = tokens[-1]
            tokens[-1] = (chars, negated, low, None)
            i += 1
        elif pattern[i] == "?" and tokens:
            chars, negated, _, high = tokens[-1]
            tokens[-1] = (chars, negated, 0, high)
            i += 1
        elif pattern[i] == "$" and i == len(pattern) - 1:
            at_end = True
            i += 1
        else:
            tokens.append(({pattern[i]}, False, 1, 1))
            i += 1
    return tokens, at_end


def match_here(input_line, start, tokens, at_end):
    """Check whether the tokens match the input from start.

    If at_end is set, the match must also finish at the end of the input.
    """
    if not tokens:
        return not at_end or start == len(input_line)

    chars, negated, low, high = tokens[0]
    limit = len(input_line) if high is None else min(start + high, len(input_line))
    end = start
    while end < limit and (input_line[end] in chars) != negated:
        end += 1

    # Greedy: try the longest run first, then give back one character at a time.
    return any(
        match_here(input_line, stop, tokens[1:], at_end)
        for stop in range(end, start + low - 1, -1)
    )


def match_pattern(input_line, pattern):
    at_start = pattern.startswith("^")
    tokens, at_end = parse_pattern(pattern[1:] if at_start else pattern)
    starts = [0] if at_start else range(len(input_line) + 1)
    return any(match_here(input_line, start, tokens, at_end) for start in starts)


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
