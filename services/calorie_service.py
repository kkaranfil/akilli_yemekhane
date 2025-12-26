from .base import BaseCalculator

class CalorieCalculator(BaseCalculator):
    ACTIVITY = {
        "sedanter": 1.2,
        "az": 1.375,
        "orta": 1.55,
        "cok": 1.725,
        "asiri": 1.9
    }

    GOAL_ADJUST = {
        "zayifla": -400,
        "koru": 0,
        "clean": 250,
        "dirty": 500
    }

    def bmr(self, gender, age, height_cm, weight_kg):
        base = 10 * weight_kg + 6.25 * height_cm - 5 * age
        return base + 5 if gender == "erkek" else base - 161

    def calculate(self, gender, age, height_cm, weight_kg, activity, goal):
        bmr_val = self.bmr(gender, age, height_cm, weight_kg)
        tdee_val = bmr_val * self.ACTIVITY[activity]
        cal_val = tdee_val + self.GOAL_ADJUST[goal]

        return {
            "bmr": self.r(bmr_val),
            "tdee": self.r(tdee_val),
            "calorie": self.r(cal_val),
        }
