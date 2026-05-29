from src.infrastructure.database.connection import MySQLConnectionProvider
from src.infrastructure.database.mysql_repo import MySQLUnitOfWork
from src.infrastructure.search.spell_correction import SpellCorrectionStep
from src.infrastructure.search.keyword_search import KeywordSearchStep
from src.infrastructure.search.semantic_search import SemanticSearchStep
from src.infrastructure.search.boosting import BoostingStep
from src.infrastructure.search.ranking import RankingStep
from src.infrastructure.search.intent_extraction import IntentExtractionStep
from src.domain.services import SearchPipeline
from src.application.use_cases import SearchToysUseCase
from src.presentation.cli import SearchConsoleApp

class Container:
    def __init__(self):
        self.db_provider = MySQLConnectionProvider()
        self.uow = MySQLUnitOfWork(self.db_provider)

        self.intent_step = IntentExtractionStep()
        self.spell_step = SpellCorrectionStep(self.uow)
        self.keyword_step = KeywordSearchStep(self.uow)
        self.semantic_step = SemanticSearchStep(self.uow)
        self.boosting_step = BoostingStep()
        self.ranking_step = RankingStep(keyword_weight=0.4, semantic_weight=0.6)

        self.search_pipeline = SearchPipeline()
        self.search_pipeline.add_step(self.intent_step)
        self.search_pipeline.add_step(self.spell_step)
        self.search_pipeline.add_step(self.keyword_step)
        self.search_pipeline.add_step(self.semantic_step)
        self.search_pipeline.add_step(self.boosting_step)
        self.search_pipeline.add_step(self.ranking_step)

        self.search_use_case = SearchToysUseCase(
            uow=self.uow, 
            search_pipeline=self.search_pipeline
        )

        self.cli_app = SearchConsoleApp(
            search_use_case=self.search_use_case
        )
