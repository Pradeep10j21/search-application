from abc import ABC, abstractmethod
from typing import List
from src.domain.value_objects import SearchContext

class PipelineStep(ABC):
    @abstractmethod
    def execute(self, context: SearchContext) -> SearchContext:
        pass

class SearchPipeline:
    def __init__(self, steps: List[PipelineStep] = None):
        self._steps: List[PipelineStep] = steps or []

    def add_step(self, step: PipelineStep) -> "SearchPipeline":
        self._steps.append(step)
        return self

    def execute(self, context: SearchContext) -> SearchContext:
        context.log("Initiating composable search pipeline...")
        for i, step in enumerate(self._steps, 1):
            step_name = step.__class__.__name__
            context.log(f"[{i}/{len(self._steps)}] Executing: {step_name}")
            try:
                context = step.execute(context)
            except Exception as e:
                context.log(f"Error in step {step_name}: {str(e)}")
                raise e
        context.log("Pipeline completed successfully!")
        return context
