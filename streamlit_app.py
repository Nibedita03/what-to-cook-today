# streamlit_app.py — "handmade" look for Nibedita
import streamlit as st
import pandas as pd
import subprocess, sys
from pathlib import Path
from textwrap import shorten

# ---------------- CONFIG ----------------
PROJECT_ROOT = Path(__file__).parent
FEATURE_CSV = PROJECT_ROOT / "recipes_featured.csv"
RAW_CSV = PROJECT_ROOT / "indian_state_recipes_utf8.csv"  # your CSV already uploaded

# ------- App look & feel (CSS + fonts) -------
st.set_page_config(page_title="Nibedita's Kitchen — What to Cook", layout="wide")

st.markdown("""
<link href="https://fonts.googleapis.com/css2?family=Kalam:wght@400;700&family=Inter:wght@300;400;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#fffaf3;
  --card:#ffffff;
  --muted:#6b6b6b;
  --accent:#e76f51;
  --accent-2:#f4a261;
  --glass: rgba(255,255,255,0.6);
  --shadow: 0 6px 18px rgba(33,33,33,0.08);
}
body { background: linear-gradient(180deg,var(--bg), #fffefc); }
section.main > div.block-container { padding-top: 18px; padding-left: 22px; padding-right:22px; }
h1 { font-family: 'Kalam', cursive; color:#b53f2a; font-size:42px; margin:0; }
h2,h3,h4 { font-family: 'Inter', sans-serif; color:#333; margin:0; }
.small { font-size:14px; color:var(--muted); font-family: 'Inter', sans-serif; }
.toolbox { display:flex; gap:8px; padding:10px; background:linear-gradient(90deg, #fff8f3, #fffaf0); border-radius:12px; box-shadow: var(--shadow); }
.pill { background:transparent; border:1px solid #f0d6cf; padding:6px 10px; border-radius:999px; cursor:pointer; color:#b53f2a; font-weight:600; }
.control { padding:8px 10px; border-radius:8px; background:var(--card); box-shadow: var(--shadow); }
.card { background:var(--card); padding:14px; border-radius:12px; box-shadow: var(--shadow); margin-bottom:12px; }
.meta { color:var(--muted); font-size:13px; }
.badge { display:inline-block; padding:4px 8px; border-radius:8px; background: #fff2ed; color:#b53f2a; font-weight:600; font-size:12px; }
.footer { color:var(--muted); font-family: 'Inter', sans-serif; font-size:13px; margin-top:18px; }
.download-btn { background: linear-gradient(90deg,var(--accent),var(--accent-2)); color:#fff; border-radius:10px; padding:8px 12px; }
</style>
""", unsafe_allow_html=True)

# ---------------- Helpers ----------------
def try_create_featured():
    """Run cleaning + feature scripts if featured missing and RAW_CSV exists."""
    if FEATURE_CSV.exists():
        return True, "Featured ready"
    if not RAW_CSV.exists():
        return False, "Raw CSV not found in project folder."
    try:
        subprocess.run([sys.executable, str(PROJECT_ROOT / "data_cleaning.py")], cwd=str(PROJECT_ROOT), check=True)
        subprocess.run([sys.executable, str(PROJECT_ROOT / "feature_engineering.py")], cwd=str(PROJECT_ROOT), check=True)
        return FEATURE_CSV.exists(), "Created featured dataset"
    except Exception as e:
        return False, f"Error running scripts: {e}"

def load_recipes():
    """Load featured if possible, otherwise minimally parse raw CSV."""
    if FEATURE_CSV.exists():
        df = pd.read_csv(FEATURE_CSV, converters={'ingredients_list': eval, 'tags_list': eval})
        return df, "featured"
    ok, msg = try_create_featured()
    if ok:
        df = pd.read_csv(FEATURE_CSV, converters={'ingredients_list': eval, 'tags_list': eval})
        return df, "created"
    # fallback: raw
    if RAW_CSV.exists():
        df = pd.read_csv(RAW_CSV)
        if 'ingredients' in df.columns:
            df['ingredients_list'] = df['ingredients'].astype(str).apply(lambda s: [i.strip().lower() for i in s.split(',') if i.strip()])
        else:
            df['ingredients_list'] = [[] for _ in range(len(df))]
        if 'cook_minutes' in df.columns:
            df['cook_time'] = pd.to_numeric(df['cook_minutes'], errors='coerce').fillna(999).astype(int)
        else:
            df['cook_time'] = df.get('cook_time', 999)
        df['tags_list'] = df.get('state', '').fillna('').apply(lambda s: [s.lower().strip()] if str(s).strip() else [])
        df['main_ingredient'] = df['ingredients_list'].apply(lambda ings: ings[0] if ings else '')
        return df, "raw"
    return None, "nodata"

def pantry_match(ings, pantry_set):
    if not ings: return 0.0
    return sum(1 for i in ings if i in pantry_set) / len(ings)

def recommend(df, pantry, time_limit=None, k=6, variety=True):
    pset = set([p.lower().strip() for p in pantry])
    df = df.copy()
    df['pantry_match'] = df['ingredients_list'].apply(lambda ings: pantry_match(ings, pset))
    df['is_quick'] = (df['cook_time'] <= 20).astype(int)
    df['score'] = 1.0 * df['pantry_match'] + 0.25 * df['is_quick'] - 0.01 * df['cook_time']
    if time_limit:
        df = df[df['cook_time'] <= time_limit]
    df = df.sort_values('score', ascending=False).reset_index(drop=True)
    if variety:
        picks=[]; seen=set()
        for _, r in df.iterrows():
            mi = r.get('main_ingredient','')
            if mi in seen: continue
            picks.append(r)
            seen.add(mi)
            if len(picks) >= k: break
        if len(picks) < k:
            extra = df[~df['main_ingredient'].isin(seen)].head(k-len(picks))
            picks += extra.to_dict('records')
        return pd.DataFrame(picks)
    else:
        return df.head(k)

# ---------------- UI Header (handwritten) ----------------
st.markdown("<div style='display:flex;align-items:center;gap:18px'>", unsafe_allow_html=True)
st.markdown("<div style='flex:1'><h1>Nibedita's Kitchen</h1><div class='small'>A tiny helper — choose what to cook today using what you already have.</div></div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)
st.markdown("<br/>", unsafe_allow_html=True)

# ---------------- Toolbox (top controls made like your own design) ----------------
st.markdown("<div class='toolbox'>", unsafe_allow_html=True)
# Pantry input + presets
preset_style = "style='margin-right:8px;padding:6px 10px;border-radius:999px;border:none;background:#fff7f4;color:#b53f2a;font-weight:700;cursor:pointer;'"
st.markdown("<div class='control' style='flex:2'>", unsafe_allow_html=True)
st.markdown("<div style='display:flex;justify-content:space-between;align-items:center'>", unsafe_allow_html=True)
st.markdown("<div><strong style='font-family:Inter, sans-serif'>Pantry</strong><div class='small'>type items separated by commas (or use presets)</div></div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)
# preset buttons (clicking will set text via st.session_state)
col1, col2, col3 = st.columns([1,1,1])
if col1.button("Quick"):
    st.session_state['pantry_text'] = "onion,tomato,garlic,oil,salt"
if col2.button("Veg"):
    st.session_state['pantry_text'] = "onion,tomato,potato,carrot,spinach"
if col3.button("Rice"):
    st.session_state['pantry_text'] = "rice,dal,ghee,onion,garlic"
pantry_text = st.text_input("", value=st.session_state.get('pantry_text', "onion,tomato,garlic,oil,salt"), key="pantry_input")
st.markdown("</div>", unsafe_allow_html=True)

# Filters control
st.markdown("<div class='control' style='flex:1'>", unsafe_allow_html=True)
st.markdown("<div style='display:flex;align-items:center;justify-content:space-between'><div><strong>Filters</strong><div class='small'>time & output</div></div></div>", unsafe_allow_html=True)
time_limit = st.number_input("Max minutes (0 = no limit)", min_value=0, max_value=240, value=45, key="time_input")
k = st.selectbox("Suggestions", [3,4,5,6,8], index=2, key="k_input")
variety = st.checkbox("Prefer variety", True, key="var_input")
st.markdown("</div>", unsafe_allow_html=True)

# Action button in toolbox
st.markdown("<div class='control' style='flex:0.8;display:flex;flex-direction:column;justify-content:center;align-items:center'>", unsafe_allow_html=True)
if st.button("Recommend 🍳", key="go_button"):
    st.session_state['do_recommend'] = True
st.markdown("<div style='margin-top:8px' class='small'>Tip: press Recommend once — results appear below.</div>", unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)

st.markdown("</div>", unsafe_allow_html=True)  # toolbox end
st.markdown("<br/>", unsafe_allow_html=True)

# ---------------- Load data ----------------
df, status = load_recipes()
if df is None:
    st.error("No recipe data found. Put indian_state_recipes_utf8.csv in project folder and run app again (or run data_cleaning.py manually).")
    st.stop()
else:
    if status == "featured":
        st.info("Loaded preprocessed dataset.")
    elif status == "created":
        st.success("Created and loaded dataset from your CSV.")
    else:
        st.warning("Using raw CSV without full preprocessing.")

# Quick dataset info (small badges)
st.markdown(f"<div class='card'><div style='display:flex;gap:18px;align-items:center'><div class='badge'>Recipes: {len(df)}</div><div class='badge'>Avg time: {int(df['cook_time'].mean()) if 'cook_time' in df.columns else '?'} min</div><div class='badge'>Regions: {', '.join(list({t for lst in df.get('tags_list',[]) for t in (lst if isinstance(lst, list) else [])})[:4])}</div></div></div>", unsafe_allow_html=True)
st.markdown("<br/>", unsafe_allow_html=True)

# ---------------- Do recommendation if asked ----------------
if st.session_state.get('do_recommend', False):
    pantry = [p.strip().lower() for p in pantry_text.split(',') if p.strip()]
    with st.spinner("Matching recipes to your pantry..."):
        recs = recommend(df, pantry, time_limit=(time_limit if time_limit>0 else None), k=k, variety=variety)
    if recs.empty:
        st.info("No matches found. Try a broader pantry or remove time limit.")
    else:
        # show cards (vertical)
        for idx, row in recs.reset_index(drop=True).iterrows():
            st.markdown("<div class='card'>", unsafe_allow_html=True)
            st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center'><div><h3 style='margin:0'>{idx+1}. {row['title']}</h3><div class='meta'>{', '.join(row.get('tags_list',[])[:2]) if row.get('tags_list') else ''}</div></div><div style='text-align:right'><div class='badge'>{int(row.get('cook_time',0))} min</div></div></div>", unsafe_allow_html=True)
            ing_preview = ", ".join(row.get('ingredients_list', [])[:10])
            st.markdown(f"<div style='margin-top:8px; color:#333'>{shorten(ing_preview, width=220, placeholder='...')}</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='margin-top:8px' class='small'>Pantry match: <strong>{row.get('pantry_match',0):.0%}</strong> • Score: {row.get('score',0):.2f}</div>", unsafe_allow_html=True)
            with st.expander("Full ingredient list & notes"):
                st.write(row.get('ingredients_list', []))
                st.write("Notes: adapt spices & salt to taste — this is a suggestion to get you started.")
            st.markdown("</div>", unsafe_allow_html=True)
        # compact table and download
        st.markdown("<br/>", unsafe_allow_html=True)
        compact = recs[['title','cook_time','pantry_match','score']].rename(columns={'cook_time':'Minutes','pantry_match':'PantryMatch'})
        st.dataframe(compact.reset_index(drop=True))
        csv = recs.to_csv(index=False).encode('utf-8')
        st.download_button("Download suggestions (CSV)", csv, file_name="suggestions.csv", mime="text/csv", key="dl1")

# ---------------- Footer (your signature) ----------------
st.markdown("<div class='footer'>Made with ❤️ by <strong>Nibedita</strong>. You can edit this UI to match your portfolio style — tell me what color/fonts you prefer and I’ll update it.</div>", unsafe_allow_html=True)
