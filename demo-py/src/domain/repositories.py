from abc import ABC, abstractmethod
from typing import List, Optional
from src.domain.entities import ToyProduct

class IToyRepository(ABC):
    @abstractmethod
    def save(self, product: ToyProduct) -> None:
        pass

    @abstractmethod
    def find_by_id(self, product_id: str) -> Optional[ToyProduct]:
        pass

    @abstractmethod
    def search_by_keywords(self, tokens: List[str]) -> List[ToyProduct]:
        pass

    @abstractmethod
    def get_all(self) -> List[ToyProduct]:
        pass

    @abstractmethod
    def save_all(self, products: List[ToyProduct]) -> None:
        pass

    @abstractmethod
    def clear_all(self) -> None:
        pass

class IUnitOfWork(ABC):
    toys: IToyRepository

    @abstractmethod
    def __enter__(self) -> "IUnitOfWork":
        pass

    @abstractmethod
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        pass

    @abstractmethod
    def commit(self) -> None:
        pass

    @abstractmethod
    def rollback(self) -> None:
        pass
