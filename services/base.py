from abc import ABC, abstractmethod

class BaseCalculator(ABC):
    @abstractmethod
    def calculate(self, *args, **kwargs):
        pass

    @staticmethod
    def r(x: float) -> int:
        return int(round(x))
