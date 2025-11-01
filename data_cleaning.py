import pandas as pd, re
from ast import literal_eval
from pathlib import Path

INPUT_CSV = Path("indian_state_recipes_utf8.csv")
OUTPUT_CSV = Path("recipes_clean.csv")

def normalize_text(s):
    if pd.isna(s): return ''
    s = str(s).lower().strip()
    s = re.sub(r'[^a-z0-9, /()-]', ' ', s)
    s = re.sub(r'\s+', ' ', s)
    return s

def parse_ingredients(ings):
    if pd.isna(ings): return []
    try:
        parsed = literal_eval(ings)
        if isinstance(parsed, (list, tuple)):
            items = parsed
        else:
            items = re.split(r',|;', ings)
    except Exception:
        items = re.split(r',|;', ings)
    return [normalize_text(i).strip() for i in items if i.strip()]

def load_and_clean(path=INPUT_CSV):
    df = pd.read_csv(path)
    df['ingredients_list'] = df['ingredients'].apply(parse_ingredients)
    df['cook_time'] = df['cook_minutes']
    df['tags_list'] = df['state'].fillna('').apply(lambda s: [s.strip().lower()] if s else [])
    df['main_ingredient'] = df['ingredients_list'].apply(lambda ings: ings[0] if ings else '')
    return df

if __name__ == "__main__":
    df = load_and_clean()
    df.to_csv(OUTPUT_CSV, index=False)
    print("✅ Cleaned CSV saved:", OUTPUT_CSV)
