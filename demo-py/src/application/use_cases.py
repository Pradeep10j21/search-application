from src.domain.repositories import IUnitOfWork
from src.domain.services import SearchPipeline
from src.domain.value_objects import SearchQuery, SearchContext
from src.application.dtos import (
    ToySearchRequestDTO, 
    ToySearchResponseDTO, 
    ToyDTO, 
    SearchMatchDTO
)

class SearchToysUseCase:
    def __init__(self, uow: IUnitOfWork, search_pipeline: SearchPipeline):
        self._uow = uow
        self._search_pipeline = search_pipeline

    def execute(self, request: ToySearchRequestDTO) -> ToySearchResponseDTO:
        filters = {}
        if request.category:
            filters["category"] = request.category
        if request.age_range:
            filters["age_range"] = request.age_range
        if request.price_min is not None:
            filters["price_min"] = request.price_min
        if request.price_max is not None:
            filters["price_max"] = request.price_max

        domain_query = SearchQuery(
            raw_query=request.query,
            limit=request.limit,
            filters=filters
        )
        
        context = SearchContext(query=domain_query)
        final_context = self._search_pipeline.execute(context)
        sorted_results = final_context.get_sorted_results()
        limited_results = sorted_results[:request.limit]
        
        results_dto = []
        for res in limited_results:
            results_dto.append(SearchMatchDTO(
                toy=ToyDTO.from_entity(res.product),
                keyword_score=round(res.keyword_score, 4),
                semantic_score=round(res.semantic_score, 4),
                boost_score=round(res.boost_score, 4),
                final_score=round(res.final_score, 4),
                rank=res.rank
            ))
            
        return ToySearchResponseDTO(
            query=request.query,
            corrected_query=final_context.corrected_query,
            spell_corrected=final_context.spell_corrected,
            results=results_dto,
            pipeline_logs=final_context.pipeline_logs
        )
