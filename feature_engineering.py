import pandas as pd
from pathlib import Path

INPUT = Path("recipes_clean.csv")
OUTPUT = Path("recipes_featured.csv")

def pantry_match_score(ingredient_list, pantry):
    pantry = set([p.lower().strip() for p in pantry])
    return sum(1 for i in ingredient_list if i in pantry) / max(1, len(ingredient_list))

if __name__ == "__main__":
    df = pd.read_csv(INPUT, converters={'ingredients_list': eval, 'tags_list': eval})
    pantry = []
    df['pantry_match_frac'] = df['ingredients_list'].apply(lambda ings: pantry_match_score(ings, pantry))
    df.to_csv(OUTPUT, index=False)
    print("✅ Featured CSV saved:", OUTPUT)
