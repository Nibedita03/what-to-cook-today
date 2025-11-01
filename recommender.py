import pandas as pd

def recommend(pantry, top_k=5):
    df = pd.read_csv("recipes_featured.csv", converters={'ingredients_list': eval, 'tags_list': eval})
    pantry = set([p.lower().strip() for p in pantry])
    df['pantry_match_frac'] = df['ingredients_list'].apply(lambda ings: sum(1 for i in ings if i in pantry)/max(1,len(ings)))
    df['score'] = df['pantry_match_frac'] - 0.01*df['cook_time']
    return df.sort_values('score', ascending=False).head(top_k)[['title','cook_time','pantry_match_frac','score']]

if __name__ == "__main__":
    print(recommend(["onion","tomato","garlic"], top_k=5))
