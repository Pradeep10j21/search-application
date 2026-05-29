import uuid
from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class ToyProduct:
    name: str
    description: str
    category: str
    price: float
    age_range: str
    rating: float
    tags: List[str] = field(default_factory=list)
    id: Optional[str] = None

    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid.uuid4())
        
        self.price = float(self.price)
        self.rating = float(self.rating)
        
        if isinstance(self.tags, str):
            self.tags = [t.strip() for t in self.tags.split(",") if t.strip()]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "price": self.price,
            "age_range": self.age_range,
            "rating": self.rating,
            "tags": self.tags
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ToyProduct":
        tags_raw = data.get("tags", [])
        if isinstance(tags_raw, str):
            tags = [t.strip() for t in tags_raw.split(",") if t.strip()]
        else:
            tags = list(tags_raw)

        return cls(
            id=str(data["id"]),
            name=data["name"],
            description=data["description"],
            category=data["category"],
            price=float(data["price"]),
            age_range=data["age_range"],
            rating=float(data["rating"]),
            tags=tags
        )
