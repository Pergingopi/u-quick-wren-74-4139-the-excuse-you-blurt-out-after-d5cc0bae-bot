#!/usr/bin/env python3
"""One-line excuse blurted out right after wiping production.

Writes a single UTF-8 text line to /output/entry.txt. The house gate
requires 1 to 140 characters of non-whitespace text, so the program
validates the line itself before publishing it.

The file is published atomically: write to a temporary file inside the
output directory, chmod it 0644, then os.replace it into place. The
output directory itself is never removed -- the grader mounts it.

The work is split into two explicit stages: ``Publisher.validate()``
checks the line against the house gate, and ``Publisher.publish()``
writes it out. ``main()`` only wires the stages together, so either
stage can be reasoned about -- and tested -- on its own.
"""

import os
import sys
import tempfile

DEFAULT_OUTPUT_DIR = "/output"
OUTPUT_FILE = "entry.txt"
MAX_CHARS = 140

# The excuse, blurted out in the first second after the wipe.
EXCUSE = (
    "Good news: the migration worked perfectly. "
    "Bad news: staging has been a symlink to prod since March."
)


class Entry:
    """A validated entry line, ready to be published."""

    def __init__(self, line: str) -> None:
        self.line = line
        self.data = line.encode("utf-8")

    def __len__(self) -> int:
        return len(self.line)


class Publisher:
    """Validate an excuse against the house gate, then publish it."""

    def __init__(self, output_dir: str) -> None:
        self.output_dir = output_dir
        self.target = os.path.join(output_dir, OUTPUT_FILE)

    def validate(self, line: str) -> Entry:
        """Enforce the house gate: 1-140 chars, one line, no stray whitespace.

        Returns an :class:`Entry` holding the encoded line, so publish()
        never has to re-derive the bytes from the text.
        """
        if not line:
            raise ValueError("entry is empty")
        if line != line.strip():
            raise ValueError("entry has leading or trailing whitespace")
        if "\n" in line or "\r" in line:
            raise ValueError("entry must be a single line")
        if not line.strip():
            raise ValueError("entry is only whitespace")
        if len(line) > MAX_CHARS:
            raise ValueError(
                "entry is %d chars, over the %d-char limit" % (len(line), MAX_CHARS)
            )
        return Entry(line)

    def publish(self, entry: Entry) -> str:
        """Write the entry atomically and return the path written."""
        os.makedirs(self.output_dir, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            dir=self.output_dir, prefix=".entry-", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(entry.data)
            os.chmod(tmp_path, 0o644)
            os.replace(tmp_path, self.target)
        except BaseException:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
        return self.target


def main() -> int:
    output_dir = os.environ.get("OUTPUT_DIR", DEFAULT_OUTPUT_DIR)
    publisher = Publisher(output_dir)
    entry = publisher.validate(EXCUSE)
    target = publisher.publish(entry)
    print("wrote %s (%d chars)" % (target, len(entry)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
