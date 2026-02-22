from dataclasses import dataclass
from typing import List, Optional


@dataclass
class Node:
    id: str
    name: str
    type: str


@dataclass
class SequenceFlow:
    id: str
    source_id: str
    target_id: str
    name: Optional[str] = None


@dataclass
class ProcessModel:
    nodes: List[Node]
    flows: List[SequenceFlow]
