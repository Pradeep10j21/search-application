from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

@dataclass
class ToyDTO:
    id: str
    name: str
    description: str
    category: str
    price: float
    age_range: str
    rating: float
    tags: List[str]

    @classmethod
    def from_entity(cls, entity) -> "ToyDTO":
        return cls(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            category=entity.category,
            price=entity.price,
            age_range=entity.age_range,
            rating=entity.rating,
            tags=entity.tags
        )

@dataclass
class ToySearchRequestDTO:
    query: str
    limit: int = 10
    category: Optional[str] = None
    age_range: Optional[str] = None
    price_min: Optional[float] = None
    price_max: Optional[float] = None

@dataclass
class SearchMatchDTO:
    toy: ToyDTO
    keyword_score: float
    semantic_score: float
    boost_score: float
    final_score: float
    rank: int

@dataclass
class ToySearchResponseDTO:
    query: str
    corrected_query: str
    spell_corrected: bool
    results: List[SearchMatchDTO] = field(default_factory=list)
    pipeline_logs: List[str] = field(default_factory=list)
