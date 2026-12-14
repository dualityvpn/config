"""One string template: its placeholders in both notations, and how values go into them."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Mapping, Optional

# What replaces a `%@` / `%N$@`: called with the position (None for a bare `%@`) and the placeholder as written.
PercentHandler = Callable[[Optional[str], str], str]
# What replaces a top-level `{name}`: called with the name and the placeholder as written.
NameHandler = Callable[[str, str], str]


@dataclass(frozen=True)
class Template:
    """
    A template's placeholders are `%@` and `%1$@` (iOS style) or a top-level `{name}` (ICU style).
    An ICU plural/select block such as `{count, plural, one {day} other {days}}` is not a
    placeholder: the whole balanced block, the `{day}` inside it included, stays as written for the
    client's ICU runtime. Values go in in one pass: a value is never scanned for placeholders, so a
    value that holds `{name}` or `%@` cannot pull another value in.

    js/index.mjs implements the same rules; tests/test_parity.py holds the two to identical output.

    Attributes:
        text: The template as written
        parameter_names: The declared name of each `%N$@` by position (`parameters[].name`); None
            where a parameter has no name. A placeholder without a name is `arg<N>`.
    """

    text: str
    parameter_names: tuple[Optional[str], ...] = ()

    PERCENT = re.compile(r"%(?:(\d+)\$)?@")
    NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    NUMBER = re.compile(r"\d+(?:\.\d+)*")

    @staticmethod
    def written(value: object) -> str:
        """How a value is written into a string (as JavaScript's String() writes it)."""
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        return str(value)

    def rebuild(self, on_percent: PercentHandler, on_name: NameHandler) -> str:
        """The template with each placeholder replaced by what its handler returns.

        Other balanced `{...}` blocks and unbalanced braces are copied.
        """
        text = self.text
        out: list[str] = []
        plain: list[str] = []

        def flush() -> None:
            if plain:
                out.append(self.PERCENT.sub(lambda m: on_percent(m.group(1), m.group(0)), "".join(plain)))
                plain.clear()

        i, n = 0, len(text)
        while i < n:
            if text[i] == "{":
                depth, j = 0, i
                while j < n:
                    if text[j] == "{":
                        depth += 1
                    elif text[j] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                if j < n:
                    block = text[i:j + 1]
                    flush()
                    out.append(on_name(block[1:-1], block) if self.NAME.fullmatch(block[1:-1]) else block)
                    i = j + 1
                    continue
            plain.append(text[i])
            i += 1
        flush()
        return "".join(out)

    def _name_at(self, index: int) -> str:
        """The name of the placeholder at a 0-based position."""
        if index < len(self.parameter_names) and self.parameter_names[index]:
            return self.parameter_names[index]
        return f"arg{index + 1}"

    def _substitute(self, values: Mapping[str, object], seen: Optional[list[str]] = None) -> str:
        bare = 0

        def fill(name: str, original: str) -> str:
            if seen is not None and name not in seen:
                seen.append(name)
            return self.written(values[name]) if name in values else original

        def on_percent(position: Optional[str], original: str) -> str:
            nonlocal bare
            if position is not None:
                return fill(self._name_at(int(position) - 1), original)
            bare += 1
            return fill(self._name_at(bare - 1), original)

        return self.rebuild(on_percent, fill)

    def placeholder_names(self) -> list[str]:
        """The names of the placeholders, in order of first appearance.

        `%N$@` is named by the N-th parameter name, the k-th bare `%@` by the k-th; without one the
        name is `argN`.
        """
        names: list[str] = []
        self._substitute({}, names)
        return names

    def render(self, values: Mapping[str, object]) -> str:
        """The template with the placeholders named in `values` filled; the others as written."""
        return self._substitute(values)

    def fill_named(self, values: Mapping[str, str]) -> str:
        """The `{name}` placeholders named in `values` filled; `%@` placeholders and the others as written."""
        return self.rebuild(lambda position, original: original, lambda name, original: values.get(name, original))

    def literal_numbers(self) -> list[str]:
        """The numbers the template holds outside its placeholders ("5", "1.0.7"), in order."""
        return self.NUMBER.findall(self.rebuild(lambda position, original: "", lambda name, original: ""))

    def has_literal_digit(self) -> bool:
        return bool(self.literal_numbers())
