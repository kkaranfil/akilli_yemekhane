from .base import BaseCalculator

class MacroCalculator(BaseCalculator):
    def calculate(self, calorie, goal, weight_kg):
        if goal == "zayifla":
            protein_g = 2.0 * weight_kg
            fat_g = 0.9 * weight_kg
        elif goal in ["koru", "clean"]:
            protein_g = 1.8 * weight_kg
            fat_g = 1.0 * weight_kg
        else:
            protein_g = 1.6 * weight_kg
            fat_g = 1.0 * weight_kg

        remaining = calorie - (protein_g * 4) - (fat_g * 9)
        carb_g = max(0, remaining / 4)

        return {
            "protein": self.r(protein_g),
            "carb": self.r(carb_g),
            "fat": self.r(fat_g),
        }
