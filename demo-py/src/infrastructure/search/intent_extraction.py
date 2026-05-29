import re
from src.domain.services import PipelineStep
from src.domain.value_objects import SearchContext, SearchQuery

class IntentExtractionStep(PipelineStep):
    """
    Extracts structured intent from the natural language query, such as max price.
    """
    def execute(self, context: SearchContext) -> SearchContext:
        raw_query = context.query.raw_query
        
        # Look for patterns like "under 5", "under $5", "under 5$"
        match = re.search(r'\bunder\s+\$?(\d+(?:\.\d+)?)\$?(?!\w)', raw_query, re.IGNORECASE)
        
        if match:
            price_max = float(match.group(1))
            
            # Remove the price intent from the query string
            new_raw_query = raw_query[:match.start()] + raw_query[match.end():]
            new_raw_query = new_raw_query.strip()
            
            # Create a new query object because SearchQuery is frozen
            new_filters = dict(context.query.filters)
            new_filters["price_max"] = price_max
            
            new_query = SearchQuery(
                raw_query=new_raw_query,
                limit=context.query.limit,
                filters=new_filters
            )
            
            context.query = new_query
            context.log(f"Intent Extraction: Extracted max price constraint '{price_max}'. Query updated to '{new_raw_query}'.")
            
        return context
