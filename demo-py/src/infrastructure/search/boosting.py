import re
from typing import List
from src.domain.services import PipelineStep
from src.domain.value_objects import SearchContext

class BoostingStep(PipelineStep):
    @staticmethod
    def _extract_age(query: str) -> List[int]:
        ages = re.findall(r'\b(\d{1,2})\s*(?:year|yr|yo|age)', query.lower())
        if not ages:
            solitary_digits = re.findall(r'\b(\d{1,2})\b', query.lower())
            for d in solitary_digits:
                val = int(d)
                if 1 <= val <= 16:
                    ages.append(d)
        return [int(a) for a in ages]

    @staticmethod
    def _is_age_appropriate(age: int, age_range_str: str) -> bool:
        clean_str = age_range_str.replace(" ", "").lower()
        
        if "+" in clean_str:
            try:
                min_age = int(clean_str.split("+")[0])
                return age >= min_age
            except ValueError:
                pass
                
        range_match = re.match(r'(\d+)\D+(\d+)', clean_str)
        if range_match:
            try:
                min_age = int(range_match.group(1))
                max_age = int(range_match.group(2))
                return min_age <= age <= max_age
            except ValueError:
                pass
                
        digit_match = re.search(r'\d+', clean_str)
        if digit_match:
            try:
                val = int(digit_match.group(0))
                return age >= val
            except ValueError:
                pass
                
        return False

    def execute(self, context: SearchContext) -> SearchContext:
        query_text = context.corrected_query or context.query.raw_query
        
        query_ages = self._extract_age(query_text)
        if query_ages:
            context.log(f"Boosting: Detected target ages in query: {query_ages}")
            
        query_lower = query_text.lower()
        inferred_categories = []
        category_clues = {
            "Board Games & Puzzles": ["board", "game", "monopoly", "chess", "card", "puzzle"],
            "Building & Construction": ["lego", "blocks", "building", "brick", "construct"],
            "Dolls & Action Figures": ["barbie", "doll", "action figure", "hero", "marvel", "disney"],
            "Outdoor & Sports": ["trampoline", "nerf", "gun", "blaster", "slide", "pool", "ball"],
            "Educational & STEM": ["science", "robot", "stem", "code", "microscope", "learn"],
            "Infant & Toddler": ["toddler", "baby", "plush", "rattle", "soft toy", "teddy"],
            "Vehicles & RC": ["car", "truck", "race", "racer", "vehicle", "drift", "monster", "rc", "remote control"]
        }
        
        for cat, clues in category_clues.items():
            for clue in clues:
                if clue in query_lower:
                    inferred_categories.append(cat)
                    break

        if inferred_categories:
            context.log(f"Boosting: Inferred target product categories: {inferred_categories}")

        for res in context.results_registry.values():
            boost = 0.0
            prod = res.product
            
            if prod.rating >= 4.0:
                rating_boost = (prod.rating - 4.0) * 0.2
                boost += rating_boost
                
            if query_ages:
                matched_age = False
                for age in query_ages:
                    if self._is_age_appropriate(age, prod.age_range):
                        matched_age = True
                        break
                if matched_age:
                    boost += 0.4
                    
            if inferred_categories and prod.category in inferred_categories:
                boost += 0.3
                
            tag_matches = 0
            for tag in prod.tags:
                if tag.lower() in query_lower:
                    tag_matches += 1
            if tag_matches > 0:
                boost += min(tag_matches * 0.05, 0.15)

            res.boost_score = boost

        context.log("Boosting: Successfully applied context-aware product scoring boosts.")
        return context
