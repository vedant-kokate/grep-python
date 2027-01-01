# grep in Python

A small `grep` written from scratch in Python, in about 300 lines, using only the standard library. The regex engine is its own: it doesn't use Python's `re` module. It searches files, directories or standard input, and supports groups, alternation, quantifiers, anchors and backreferences.

It was built for the CodeCrafters [Build Your Own grep](https://app.codecrafters.io/courses/grep/overview) challenge.

```console
$ ./your_program.sh -E 'berry \d+$' garden/fruits.txt
strawberry 7
blueberry 205
$ ./your_program.sh -r -E '(\w+) \1|^c.*y' garden
garden/shed/vegetables.txt:red red pepper
garden/shed/vegetables.txt:celery 30
$ ./your_program.sh -r -o -E '\d{2,}' garden
garden/fruits.txt:12
garden/fruits.txt:205
garden/shed/vegetables.txt:30
```

(The program also prints one log line to stderr on each run, left out here.)

## Options

| Option | What it does |
| --- | --- |
| `-E pattern` | The pattern to search for. Required |
| `-o` | Prints only the matching text, one match per line |
| `-r` | Searches every file under the directories given |
| `--color=always` | Shows matches in bold red |
| `--color=auto` | The same, but only when the output is a terminal |

With no file names, it reads standard input. With several files, or with `-r` on a directory, each line starts with the file's path. The exit code is 0 if anything matched and 1 if nothing did.

## Pattern syntax

| Syntax | Matches |
| --- | --- |
| `\d`, `\w` | A digit; a letter, digit or underscore (ASCII only) |
| `.` | Any character except a newline |
| `[abc]`, `[^abc]` | One character in the list; one character not in it |
| `^`, `$` | The start and end of the line |
| `*`, `+`, `?` | Zero or more, one or more, zero or one |
| `{n}`, `{n,}`, `{n,m}` | Exactly `n`, at least `n`, between `n` and `m` |
| `(cat\|dog)` | Either alternative |
| `\1` to `\9` | The same text that group matched |
| `\.`, `\\`, `\[` | The symbol itself |

## Code layout

Everything is in [`app/main.py`](app/main.py):

| Function | What it does |
| --- | --- |
| `parse_pattern`, `parse_alternatives`, `parse_node` | Turn the pattern into a tree |
| `parse_interval`, `parse_escape` | Read `{n,m}` counts, and escapes like `\d` and `\1` |
| `match_alternatives`, `match_item`, `match_node` | Work out where each part of the tree can match |
| `match_line`, `find_matches` | Test a whole line, and find each match in it |
| `highlight_matches` | Adds the colour codes around matches |
| `find_files`, `read_lines` | Walk directories, and read a file or standard input |
| `main` | Reads the command line, runs the search and prints the results |

## How it works

**Parsing.** A recursive-descent parser turns the pattern into a list of alternatives. Each alternative is a list of items, and an item is a node plus two flags: whether it can be skipped and whether it can repeat. `*`, `+` and `?` only set those flags. Counts are expanded instead: `a{2,4}` becomes two copies of `a` and two optional ones, wrapped in a group. The matcher never has to know about counts.

**Matching.** The matcher doesn't try one path and back up when it fails. It keeps the set of every position a match could have reached so far, and moves the whole set through the pattern one item at a time. Two paths that reach the same position become one. That keeps patterns like `(a+)+$` fast: on 3,000 `a`s followed by a `b`, it finds there's no match in a few milliseconds. A backtracking engine can take exponentially long on the same input.

**Backreferences.** To match `\1`, a position isn't enough. The matcher also has to know what the group captured on the way there. So each state is a position plus the captured text, and paths with different captures stay separate. That costs more, so a group only captures if the pattern refers back to it.

**Finding matches.** For `-o` and `--color`, it tries each position from left to right and takes the longest match that starts there, as `grep` does. `(cat|catdog)` on `catdog` gives `catdog`, where Python's `re` would stop at `cat`. The search then carries on from the end of that match, so matches never overlap.

## Limitations

- **No ranges in brackets.** `[a-z]` means `a`, `-` or `z`.
- **No other escapes.** `\s`, `\b` and similar stop with an error.
- **Errors aren't friendly.** An invalid pattern or a missing file ends with a Python traceback and exit code 1, where `grep` uses 2.
- **`-r` needs a path.** Without one it reads standard input, where `grep` searches the current directory.
- **Options can't be combined.** `-r -o -E` works, but `-roE` doesn't.
- **Backreferences can be slow.** `(\w+) and \1` tries every possible capture, so a line with 1,000 letters in a row takes about two seconds.
- **Binary files are searched as text.** `grep` only reports that they match.

## Running it

Requires [`uv`](https://docs.astral.sh/uv/) and Python 3.14 or newer.

```sh
echo 'cat and cat' | ./your_program.sh -E '(cat|dog) and \1'
```

There's no test suite in the repo. The program was tested against CodeCrafters' tester with `codecrafters submit`, and its matching was compared with Python's `re` on random patterns.

[![progress-banner](https://backend.codecrafters.io/progress/grep/e3bf0a70-ee89-44c0-b668-fff45a8e4ad5)](https://app.codecrafters.io/users/vedant-kokate?r=2qF)
