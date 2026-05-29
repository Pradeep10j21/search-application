from src.domain.services import PipelineStep
from src.domain.value_objects import SearchContext

class RankingStep(PipelineStep):
    def __init__(self, keyword_weight: float = 0.55, semantic_weight: float = 0.45):
        self._keyword_weight = keyword_weight
        self._semantic_weight = semantic_weight

    def execute(self, context: SearchContext) -> SearchContext:
        filters = context.query.filters
        context.log(f"Ranking: Consolidating scores. Filters present: {list(filters.keys())}")

        keys_to_remove = []

        for p_id, res in context.results_registry.items():
            prod = res.product
            
            if "category" in filters and filters["category"]:
                target_cat = filters["category"].lower()
                if prod.category.lower() != target_cat:
                    keys_to_remove.append(p_id)
                    continue
                    
            if "price_min" in filters and filters["price_min"] is not None:
                if prod.price < float(filters["price_min"]):
                    keys_to_remove.append(p_id)
                    continue
                    
            if "price_max" in filters and filters["price_max"] is not None:
                if prod.price > float(filters["price_max"]):
                    keys_to_remove.append(p_id)
                    continue
            
            res.calculate_final_score(
                keyword_weight=self._keyword_weight,
                semantic_weight=self._semantic_weight
            )

        for key in keys_to_remove:
            del context.results_registry[key]

        if keys_to_remove:
            context.log(f"Ranking: Excluded {len(keys_to_remove)} products that failed strict filter parameters.")

        sorted_results = context.get_sorted_results()
        
        context.log(f"Ranking: Ranked {len(sorted_results)} matching products.")
        if sorted_results:
            top_match = sorted_results[0]
            context.log(f"Ranking: Top Result: '{top_match.product.name}' (Final Score: {top_match.final_score:.4f})")
            
        return context
