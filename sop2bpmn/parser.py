import re
from dataclasses import dataclass
from typing import List, Tuple, Optional


@dataclass
class Step:
    kind: str
    text: str
    meta: Optional[dict] = None


def normalize(line: str) -> str:
    s = line.strip()
    s = re.sub(r"^\d+\.|^[\-\u2022]\s+", "", s).strip()
    return s


def detect_decision(line: str) -> Optional[str]:
    if re.match(r"^(if|check if)\b", line, re.IGNORECASE):
        q = re.sub(r"^check if\s+", "", line, flags=re.IGNORECASE)
        q = re.sub(r"^if\s+", "", q, flags=re.IGNORECASE)
        q = q.rstrip(".")
        if not q.endswith("?"):
            q = q + "?"
        return q.strip()
    if line.endswith("?") and len(line.split()) <= 8:
        return line
    return None


def tokenize(lines: List[str]) -> List[Step]:
    steps: List[Step] = []
    i = 0
    while i < len(lines):
        line = normalize(lines[i])
        if not line:
            i += 1
            continue
        decision = detect_decision(line)
        if decision:
            yes_text: Optional[str] = None
            no_text: Optional[str] = None
            j = i + 1
            while j < len(lines) and (yes_text is None or no_text is None):
                l = normalize(lines[j])
                if re.match(r"^(if\s+)?yes\b", l, re.IGNORECASE):
                    t = re.sub(r"^(if\s+)?yes[:,]?\s*", "", l, flags=re.IGNORECASE)
                    if not t and j + 1 < len(lines):
                        t = normalize(lines[j + 1])
                        j += 1
                    yes_text = t or "Yes path"
                elif re.match(r"^(if\s+)?no\b", l, re.IGNORECASE):
                    t = re.sub(r"^(if\s+)?no[:,]?\s*", "", l, flags=re.IGNORECASE)
                    if not t and j + 1 < len(lines):
                        t = normalize(lines[j + 1])
                        j += 1
                    no_text = t or "No path"
                else:
                    pass
                j += 1
            steps.append(Step("decision", decision, {"yes": yes_text, "no": no_text}))
            i = j
            continue
        steps.append(Step("task", line))
        i += 1
    return steps


def parse_sop(lines: List[str]) -> List[Step]:
    return tokenize(lines)
