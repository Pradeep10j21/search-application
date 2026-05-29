import re
import math
import sys
import time
from typing import List, Dict, Set, Tuple
from src.domain.services import PipelineStep
from src.domain.value_objects import SearchContext
from src.domain.repositories import IUnitOfWork
from src.domain.entities import ToyProduct

_TOKEN_PATTERN = re.compile(r'\b[a-zA-Z0-9]{2,}\b')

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

class SemanticSearchStep(PipelineStep):
    def __init__(self, uow: IUnitOfWork):
        self._uow = uow
        self._vocabulary: List[str] = []
        self._vocab_indices: Dict[str, int] = {}
        self._idf: Dict[str, float] = {}
        self._product_vectors: Dict[str, Dict[int, float]] = {}
        self._inverted_index: Dict[int, List[str]] = {}
        self._all_products: Dict[str, ToyProduct] = {}
        self._product_details: Dict[str, dict] = {}
        self._high_frequency_terms: Set[int] = set()
        self._initialized = False

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        words = _TOKEN_PATTERN.findall(text.lower())
        return [_stem(w) for w in words]

    def _fit_tfidf(self) -> None:
        with self._uow as uow:
            cursor = uow._conn.cursor(dictionary=True)
            cursor.execute("SELECT id, name, description, category, price, age_range, rating, tags FROM toys")
            rows = cursor.fetchall()
            cursor.close()

        self._product_details = {row['id']: row for row in rows}
        num_docs = len(rows)
        if num_docs == 0:
            self._initialized = True
            return

        df_counts: Dict[str, int] = {}
        products_tf: Dict[str, Dict[str, int]] = {}

        for row in rows:
            p_id = row['id']
            p_name = row['name']
            p_description = row['description'] or ""
            p_tags = row['tags'] or ""
            
            text_corpus = (p_name + " ") * 3 + p_description + " " + p_tags
            tokens = self._tokenize(text_corpus)
            if not tokens:
                continue

            tf_counts: Dict[str, int] = {}
            for token in tokens:
                tf_counts[token] = tf_counts.get(token, 0) + 1
            
            products_tf[p_id] = tf_counts
            
            for term in tf_counts.keys():
                df_counts[term] = df_counts.get(term, 0) + 1

        self._vocabulary = sorted(list(df_counts.keys()))
        self._vocab_indices = {term: idx for idx, term in enumerate(self._vocabulary)}
        
        # High-frequency terms (>15% of documents) are treated as corpus-level stopwords
        freq_threshold = 0.15 * num_docs
        
        for term, df in df_counts.items():
            self._idf[term] = math.log(1.0 + (num_docs / (1.0 + df))) + 1.0
            
            term_idx = self._vocab_indices[term]
            if df > freq_threshold:
                self._high_frequency_terms.add(term_idx)

        for p_id, tf_counts in products_tf.items():
            vector_raw: Dict[int, float] = {}
            vector_length_sq = 0.0

            for term, count in tf_counts.items():
                if term in self._vocab_indices:
                    term_idx = self._vocab_indices[term]
                    tfidf_val = count * self._idf[term]
                    vector_raw[term_idx] = tfidf_val
                    vector_length_sq += tfidf_val ** 2

            vector_length = math.sqrt(vector_length_sq)
            if vector_length > 0.0:
                normalized_vector = {idx: val / vector_length for idx, val in vector_raw.items()}
                self._product_vectors[p_id] = normalized_vector
                
                for term_idx in normalized_vector.keys():
                    if term_idx not in self._inverted_index:
                        self._inverted_index[term_idx] = []
                    self._inverted_index[term_idx].append(p_id)

        self._initialized = True

    def _vectorize_query(self, query_text: str) -> Dict[int, float]:
        tokens = self._tokenize(query_text)
        if not tokens:
            return {}

        tf_counts: Dict[str, int] = {}
        for token in tokens:
            tf_counts[token] = tf_counts.get(token, 0) + 1

        vector_raw: Dict[int, float] = {}
        vector_length_sq = 0.0

        for term, count in tf_counts.items():
            if term in self._vocab_indices:
                term_idx = self._vocab_indices[term]
                tfidf_val = count * self._idf[term]
                vector_raw[term_idx] = tfidf_val
                vector_length_sq += tfidf_val ** 2

        vector_length = math.sqrt(vector_length_sq)
        if vector_length > 0.0:
            return {idx: val / vector_length for idx, val in vector_raw.items()}
        return {}

    def _cosine_similarity(self, vec1: Dict[int, float], vec2: Dict[int, float]) -> float:
        similarity = 0.0
        small_vec, large_vec = (vec1, vec2) if len(vec1) < len(vec2) else (vec2, vec1)
        for term_idx, val1 in small_vec.items():
            if term_idx in large_vec:
                similarity += val1 * large_vec[term_idx]
        return similarity

    def execute(self, context: SearchContext) -> SearchContext:
        if not self._initialized:
            context.log("Semantic Search: Fitting TF-IDF vectorizer model on catalog...")
            start_fit = time.time()
            self._fit_tfidf()
            context.log(f"Semantic Search: Fitted TF-IDF model in {time.time() - start_fit:.2f} seconds.")

        query_text = context.corrected_query or context.query.raw_query
        query_vector = self._vectorize_query(query_text)
        
        if not query_vector:
            context.log("Semantic Search: Query vector is empty. Skipping similarity matching.")
            return context

        context.log(f"Semantic Search: Vectorized query successfully. Vocab size: {len(self._vocabulary)}")

        candidate_ids = set()
        has_low_freq_terms = False
        
        for term_idx in query_vector.keys():
            if term_idx not in self._high_frequency_terms:
                has_low_freq_terms = True
                if term_idx in self._inverted_index:
                    candidate_ids.update(self._inverted_index[term_idx])

        if not has_low_freq_terms or not candidate_ids:
            for term_idx in query_vector.keys():
                if term_idx in self._inverted_index:
                    candidate_ids.update(self._inverted_index[term_idx])

        context.log(f"Semantic Search: Inverted index yielded {len(candidate_ids)} candidate documents to scan.")

        matches_found = 0
        for p_id in candidate_ids:
            p_vector = self._product_vectors[p_id]
            sim = self._cosine_similarity(query_vector, p_vector)
            if sim > 0.02:
                product = self._all_products.get(p_id)
                if not product:
                    row = self._product_details.get(p_id)
                    if row:
                        product = ToyProduct.from_dict(row)
                        self._all_products[p_id] = product
                
                if product:
                    res = context.register_product(product)
                    res.semantic_score = sim
                    matches_found += 1

        context.log(f"Semantic Search: Completed Cosine Similarity scans. Recorded {matches_found} vector matches.")
        return context

