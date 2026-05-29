import re
from typing import List, Set, Dict, Tuple
from src.domain.services import PipelineStep
from src.domain.value_objects import SearchContext
from src.domain.repositories import IUnitOfWork

class SpellCorrectionStep(PipelineStep):
    def __init__(self, uow: IUnitOfWork):
        self._uow = uow
        self._vocabulary: Set[str] = set()
        self._initialized = False

    def _build_vocabulary(self) -> None:
        try:
            with self._uow as uow:
                cursor = uow._conn.cursor(dictionary=True)
                cursor.execute("SELECT name, tags FROM toys")
                rows = cursor.fetchall()
                cursor.close()
                
            words: Set[str] = set()
            for row in rows:
                name_words = re.findall(r'\b[a-zA-Z]{2,}\b', row['name'].lower())
                words.update(name_words)
                
                tags_str = row['tags'] or ""
                if tags_str:
                    tag_words = re.findall(r'\b[a-zA-Z]{2,}\b', tags_str.lower())
                    words.update(tag_words)
                    
            self._vocabulary = words
            self._initialized = True
        except Exception:
            self._vocabulary = {"lego", "barbie", "nerf", "puzzle", "board", "game", "robot", "doll", "blocks"}
            self._initialized = True

    @staticmethod
    def _levenshtein_distance(s1: str, s2: str) -> int:
        if len(s1) < len(s2):
            return SpellCorrectionStep._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (0 if c1 == c2 else 1)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def _correct_word(self, word: str) -> str:
        word = word.lower()
        
        skip_words = {
            "for", "year", "years", "old", "new", "with", "and", "the", "toy", "toys", 
            "kid", "kids", "boy", "boys", "girl", "girls", "age", "ages", "from", "under", "over",
            "car", "set", "truck", "race", "doll", "ball", "train", "bike", "kit", "box", "pack",
            "mini", "big", "red", "blue", "green", "pink", "baby", "play", "fun", "best", "top"
        }
        
        if word in skip_words or word in self._vocabulary or len(word) <= 2:
            return word

        best_word = word
        min_distance = 3

        for vocab_word in self._vocabulary:
            if abs(len(vocab_word) - len(word)) >= min_distance:
                continue
                
            dist = self._levenshtein_distance(word, vocab_word)
            if dist < min_distance:
                min_distance = dist
                best_word = vocab_word

        return best_word

    def execute(self, context: SearchContext) -> SearchContext:
        if not self._initialized:
            self._build_vocabulary()

        raw_query = context.query.raw_query.strip()
        if not raw_query:
            context.corrected_query = ""
            return context

        words = re.findall(r'\b\w+\b|\s+|[^\w\s]', raw_query)
        corrected_words = []
        corrections_made = 0
        
        for part in words:
            if part.isalpha():
                corrected = self._correct_word(part)
                if corrected != part.lower():
                    if part.isupper():
                        corrected = corrected.upper()
                    elif part[0].isupper():
                        corrected = corrected.capitalize()
                    corrections_made += 1
                corrected_words.append(corrected)
            else:
                corrected_words.append(part)

        corrected_query = "".join(corrected_words)
        context.corrected_query = corrected_query
        
        if corrections_made > 0:
            context.spell_corrected = True
            context.log(f"Spell Correction: Spell checked query. Suggestion: '{corrected_query}' (corrections: {corrections_made})")
        else:
            context.spell_corrected = False
            context.log("Spell Correction: Query terms are correct. No changes made.")

        return context
