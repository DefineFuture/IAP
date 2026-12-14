"""One finding of a check on an IAP file: which rule was broken, and where."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Problem:
    """A rule an IAP file breaks.

    ``rule`` is the number the specifications give the rule (``S1``..``S9``, ``V1``..``V6``, ``X1``..``X3``,
    ``C1``..``C3``, ``K1``..``K5``), ``schema`` for a structural error, or a short word for a rule without a
    number. ``where`` is a JSON-pointer-like path when one is known.
    """

    rule: str
    message: str
    where: str = ""

    def __str__(self) -> str:
        return f"{self.rule}: {self.message}" + (f" (at {self.where})" if self.where else "")

    def as_dict(self) -> dict[str, str]:
        out = {"rule": self.rule, "message": self.message}
        if self.where:
            out["where"] = self.where
        return out


def rules(problems: list[Problem]) -> list[str]:
    """The distinct rule ids in a list of problems, in first-seen order."""
    seen: list[str] = []
    for p in problems:
        if p.rule not in seen:
            seen.append(p.rule)
    return seen
