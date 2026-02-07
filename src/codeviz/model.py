"""Data models for codeviz."""

from dataclasses import dataclass, field


@dataclass
class MemberInit:
    """Represents a member initialization in a constructor."""

    member_name: str
    init_expression: str
    dependencies: set[str] = field(default_factory=set)


@dataclass
class ConstructorInfo:
    """Information about a constructor and its member initializations."""

    class_name: str
    signature: str
    location: str
    member_inits: list[MemberInit] = field(default_factory=list)
