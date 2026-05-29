import re
from typing import List, Set
from src.domain.services import PipelineStep
from src.domain.value_objects import SearchContext
from src.domain.repositories import IUnitOfWork

def _stem(word: str) -> str:
    w = word.lower()
    if len(w) <= 2:
        return w
    
    # Plural endings & basic suffix stemming rules
    if w.endswith('s'):
        if w.endswith('ies'):
            return w[:-3] + 'y'
        if w.endswith('heroes'):
            return w[:-2]  # heroes -> hero
        if w.endswith('es'):
            if w.endswith('sses'):
                return w[:-2]  # princesses -> princess
            return w[:-2]
        if not w.endswith('ss') and not w.endswith('us') and not w.endswith('is') and not w.endswith('as'):
            return w[:-1]
    return w

class KeywordSearchStep(PipelineStep):
    def __init__(self, uow: IUnitOfWork):
        self._uow = uow

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        words = re.findall(r'\b[a-zA-Z0-9]{2,}\b', text.lower())
        return [_stem(w) for w in words]

    def execute(self, context: SearchContext) -> SearchContext:
        query_text = context.corrected_query or context.query.raw_query
        query_tokens = self._tokenize(query_text)
        
        if not query_tokens:
            context.log("Keyword Search: No searchable keywords found in query.")
            return context

        context.log(f"Keyword Search: Query tokens: {query_tokens}")
        
        with self._uow as uow:
            matched_products = uow.toys.search_by_keywords(query_tokens)
            
        context.log(f"Keyword Search: Fetched {len(matched_products)} potential lexical matches from database.")
        
        if not matched_products:
            return context

        query_token_set = set(query_tokens)
        query_token_list = list(query_token_set)
        num_query_tokens = len(query_token_list)
        
        per_token_raw_scores = {token: {} for token in query_token_list}
        
        for product in matched_products:
            name_tokens = self._tokenize(product.name)
            desc_tokens = self._tokenize(product.description)
            tag_tokens = []
            for tag in product.tags:
                tag_tokens.extend(self._tokenize(tag))
                
            for token in query_token_list:
                name_count = name_tokens.count(token)
                desc_count = desc_tokens.count(token)
                tag_count = tag_tokens.count(token)
                
                token_score = (name_count * 1.5) + (tag_count * 0.8) + (desc_count * 0.3)
                
                if product.name.lower().startswith(token):
                    token_score += 0.5
                    
                per_token_raw_scores[token][product.id] = token_score

        per_token_max = {}
        for token in query_token_list:
            scores = per_token_raw_scores[token].values()
            per_token_max[token] = max(scores) if scores else 1.0

        temp_scores = {}
        
        for product in matched_products:
            token_contributions = []
            for token in query_token_list:
                raw = per_token_raw_scores[token].get(product.id, 0.0)
                norm = (raw / per_token_max[token]) if per_token_max[token] > 0 else 0.0
                token_contributions.append(norm)
            
            avg_score = sum(token_contributions) / num_query_tokens if num_query_tokens > 0 else 0.0
            temp_scores[product.id] = avg_score

        for product in matched_products:
            res = context.register_product(product)
            raw_score = temp_scores.get(product.id, 0.0)
            res.keyword_score = raw_score

        context.log(f"Keyword Search: Registered {len(matched_products)} products with normalized keyword relevance.")
        return context

