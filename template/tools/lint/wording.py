"""Finds text that starts with a question word but asks nothing.

  wording.py <file>...

CLAUDE.md, "Say it directly": headings, labels, comments, doc summaries,
messages and sentences name the thing or state the fact. A text starts at the
start of a line (after comment or markup characters), after the end of a
sentence, in a table cell, after a colon, and in code also with a string or
between two tags. A real question, with its question mark, is fine.

Examples in quotes are fine in Markdown, reStructuredText and comments. Any
other line that needs the words says so itself: "wording: allow".
"""

import re
import sys
from pathlib import Path

WORD = re.compile(r"\b(?:What|How|Why|Who|Whose|Which|Where|Whether)\b")
PROSE = (".md", ".rst")
ALLOW = "wording: allow"

# The characters before the word that make it the start of a text.
LINE_START = re.compile(r"[\s#*\-/!|>.({\[+%;_]*")
TEXT_START = re.compile(r"(?:[.:;!?|]\s+|(?:#|//[/!]?|/\*\*?)\s+|\*\*|(?<![-=])>)[*_]*$")
STRING_START = re.compile(r"[\"'`]$")
DOCSTRING_START = re.compile(r"(?:\"\"\"|''')$")
COMMENT = re.compile(r"\s*(?:#|//|/\*|\*|--)")

# The characters after it: more text, or the end of a label in prose. A lone
# word in code is a name or a list entry.
MORE_TEXT = re.compile(r"\s+[\w`\"'*({$]|\s*$")
LABEL_END = re.compile(r"[*_]*(?::|\s*\||\*\*)")

SENTENCE_END = re.compile(r"[.?!](?=[\s\"'`)*<\]|,;]|$)")
LINES_PER_SENTENCE = 5


def starts_text(before, prose):
    """True when a text starts right after before, the line's part up to the word."""
    if LINE_START.fullmatch(before) or TEXT_START.search(before) or DOCSTRING_START.search(before):
        return True
    return not prose and bool(STRING_START.search(before))


def is_question(lines, index, start, before, prose):
    """True when the sentence at lines[index][start:] ends with a question mark."""
    text = lines[index][start:]
    if not prose and STRING_START.search(before) and not DOCSTRING_START.search(before):
        closing = text.find(before[-1])
        if closing >= 0:
            text = text[:closing]
    heading = prose and lines[index].startswith("#")
    if not heading and not SENTENCE_END.search(text):
        for line in lines[index + 1 : index + LINES_PER_SENTENCE]:
            if not line.strip():
                break
            text += "\n" + line
    end = SENTENCE_END.search(text)
    return bool(end) and end.group() == "?"


def findings(text, suffix):
    """The (line number, line) of each text in a file with this suffix that breaks the rule."""
    found = []
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if ALLOW in line:
            continue
        prose = suffix in PROSE or bool(COMMENT.match(line))
        for match in WORD.finditer(line):
            before, after = line[: match.start()], line[match.end() :]
            more = MORE_TEXT.match(after) or (prose and LABEL_END.match(after))
            if more and starts_text(before, prose) and not is_question(lines, index, match.start(), before, prose):
                found.append((index + 1, line.strip()))
                break
    return found


def main(paths):
    """Prints the findings in the files; returns 1 if there are any, else 0."""
    failed = 0
    for path in paths:
        for number, line in findings(Path(path).read_text(encoding="utf-8"), Path(path).suffix):
            print(f"{path}:{number}: starts with a question word but asks nothing: {line[:120]}")
            failed = 1
    if failed:
        print('\nName the thing or state the fact (CLAUDE.md, "Say it directly").')
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
