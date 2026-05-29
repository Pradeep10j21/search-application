from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from src.domain.entities import ToyProduct

@dataclass(frozen=True)
class SearchQuery:
    raw_query: str
    limit: int = 10
    filters: Dict[str, Any] = field(default_factory=dict)

@dataclass
class SearchResult:
    product: ToyProduct
    keyword_score: float = 0.0
    semantic_score: float = 0.0
    boost_score: float = 0.0
    final_score: float = 0.0
    rank: int = 0

    def calculate_final_score(self, keyword_weight: float = 0.4, semantic_weight: float = 0.6) -> float:
        base_score = (self.keyword_score * keyword_weight) + (self.semantic_score * semantic_weight)
        self.final_score = base_score * (1.0 + self.boost_score)
        return self.final_score

@dataclass
class SearchContext:
    query: SearchQuery
    corrected_query: str = ""
    spell_corrected: bool = False
    results_registry: Dict[str, SearchResult] = field(default_factory=dict)
    pipeline_logs: List[str] = field(default_factory=list)

    def log(self, message: str):
        self.pipeline_logs.append(message)

    def register_product(self, product: ToyProduct) -> SearchResult:
        if product.id not in self.results_registry:
            self.results_registry[product.id] = SearchResult(product=product)
        return self.results_registry[product.id]

    def get_sorted_results(self) -> List[SearchResult]:
        sorted_list = sorted(self.results_registry.values(), key=lambda r: r.final_score, reverse=True)
        for rank, res in enumerate(sorted_list, 1):
            res.rank = rank
        return sorted_list
