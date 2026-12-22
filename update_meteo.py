import json
import requests
import pandas as pd
from pathlib import Path

# 1. Charger les normales 1993-2013 figées
normales = json.loads(Path("normales_beaufort.json").read_text(encoding="utf-8"))

# 2. Trouver l'URL du fichier le plus récent ("latest") pour le département 26
api_url = "https://www.data.gouv.fr/api/1/datasets/donnees-climatologiques-de-base-horaires/"
data = requests.get(api_url, timeout=30).json()
res_latest = [
    r for r in data.get("resources", [])
    if "departement_26" in r.get("title", "").lower() and "latest" in r.get("url", "").lower()
]

# 3. Télécharger et lire le fichier récent directement
url_latest = res_latest[0]["url"]
df_recent = pd.read_csv(
    url_latest,
    sep=";",
    usecols=["NOM_USUEL", "AAAAMMJJHH", "T"],
    low_memory=False
)

# 4. Filtrer Beaufort-sur-Gervanne et agréger par jour
df_bg = df_recent[df_recent["NOM_USUEL"].str.upper().str.contains("BEAUFORT-S", na=False)].copy()
df_bg["date"] = pd.to_datetime(df_bg["AAAAMMJJHH"].astype(str), format="%Y%m%d%H", errors="coerce")
df_bg = df_bg.dropna(subset=["date", "T"])

df_jour = (
    df_bg.set_index("date")["T"]
    .resample("D")
    .mean()
    .dropna()
    .reset_index()
)
df_jour["annee"] = df_jour["date"].dt.year
df_jour["mmdd"] = df_jour["date"].dt.strftime("%m-%d")

annees_disponibles = sorted([int(a) for a in df_jour["annee"].unique()], reverse=True)
donnees_annees = {
    str(a): df_jour[df_jour["annee"] == a].set_index("mmdd")["T"].round(1).to_dict()
    for a in annees_disponibles
}

# 5. Générer index.html (ici tu reprends le même template HTML/Chart.js)
normales_json = json.dumps(normales)
annees_json = json.dumps(donnees_annees)
liste_annees_json = json.dumps([str(a) for a in annees_disponibles])

# ... (colle ton bloc html_content = f"""...""" ici) ...

Path("index.html").write_text(html_content, encoding="utf-8")
print("index.html mis à jour avec succès !")
