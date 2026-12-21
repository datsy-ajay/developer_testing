from dataclasses import asdict, dataclass
from typing import Any, Optional


MOCK_PEOPLE = ("Ajay", "Giri", "Rohith", "Logesh", "Akaash")
MOCK_CATEGORIES = ("Things", "Breakfast", "Lunch", "Dinner", "Cigarette", "Egg", "Pups")

@dataclass
class Expense:
    id: Optional[int]
    title: str
    amount: float
    category: str
    date: str
    description: str = ""
    person: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
