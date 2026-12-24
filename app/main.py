import string
import sys

# import pyparsing - available if you need it!
# import lark - available if you need it!

# ASCII only, unlike str.isdigit() and str.isalnum(), which accept e.g. "²" and "é".
DIGITS = set(string.digits)
WORD_CHARS = set(string.ascii_letters + string.digits + "_")


def match_pattern(input_line, pattern):
    if pattern == "\\d":
        return any(char in DIGITS for char in input_line)
    elif pattern == "\\w":
        return any(char in WORD_CHARS for char in input_line)
    elif len(pattern) > 2 and pattern[0] == "[" and pattern[-1] == "]":
        group = set(pattern[1:-1])
        return any(char in group for char in input_line)
    elif len(pattern) == 1:
        return pattern in input_line
    else:
        raise RuntimeError(f"Unhandled pattern: {pattern}")


def main():
    pattern = sys.argv[2]
    input_line = sys.stdin.read()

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
