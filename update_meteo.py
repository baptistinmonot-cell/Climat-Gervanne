import json
import requests
import pandas as pd
from pathlib import Path

# 1. Charger les normales 1993-2013 figées + l'historique 1993-2024
normales = json.loads(Path("normales_beaufort.json").read_text(encoding="utf-8"))
historique = json.loads(Path("historique_beaufort.json").read_text(encoding="utf-8")) if Path("historique_beaufort.json").exists() else {}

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

# Fusionner l'historique figé (1993-2024) avec les années récentes (2025-2026)
donnees_annees = {**historique, **donnees_annees}
annees_disponibles = sorted([int(a) for a in donnees_annees.keys()], reverse=True)

# 5. Préparer les données JSON pour la page HTML
normales_json = json.dumps(normales)
annees_json = json.dumps(donnees_annees)
liste_annees_json = json.dumps([str(a) for a in annees_disponibles])

# 6. Générer index.html complet
html_content = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <title>Normales de températures — Beaufort-sur-Gervanne (1993–2013)</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #f4f6f9;
      color: #2c3e50;
      margin: 0;
      padding: 20px;
    }}
    .container {{
      max-width: 1150px;
      margin: auto;
      background: white;
      padding: 25px;
      border-radius: 12px;
      box-shadow: 0 4px 15px rgba(0,0,0,0.08);
    }}
    h1 {{ margin-top: 0; font-size: 1.5rem; }}
    .subtitle {{ color: #6c757d; margin-bottom: 20px; }}
    .controls {{
      display: flex;
      flex-wrap: wrap;
      gap: 15px;
      align-items: center;
      background: #f8f9fa;
      padding: 15px;
      border-radius: 8px;
      margin-bottom: 20px;
    }}
    .mois-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 20px;
    }}
    .mois-btn {{
      padding: 7px 12px;
      border: 1px solid #ced4da;
      background: white;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.9rem;
    }}
    .mois-btn.active {{
      background: #2c3e50;
      color: white;
      border-color: #2c3e50;
    }}
    .badge {{
      padding: 6px 12px;
      border-radius: 20px;
      font-weight: bold;
      font-size: 0.9rem;
    }}
    .badge-chaud {{ background: #fdecea; color: #c0392b; }}
    .badge-froid {{ background: #e8f4fd; color: #2980b9; }}
    .badge-normal {{ background: #eafaf1; color: #27ae60; }}
    input, select {{
      padding: 6px 10px;
      border-radius: 6px;
      border: 1px solid #ced4da;
    }}
    .chart-box {{ height: 460px; position: relative; }}
  </style>
</head>
<body>
  <div class="container">
    <h1>🌡️ Normales de températures — Beaufort-sur-Gervanne</h1>
    <div class="subtitle">Référence climatique 1993–2013 (altitude 379 m) comparée aux températures récentes (mise à jour automatique)</div>

    <div class="controls">
      <div>
        <label for="selectAnnee"><b>Année comparée :</b></label>
        <select id="selectAnnee"></select>
      </div>
      <div>
        <label for="inputTemp"><b>Température du jour (°C) :</b></label>
        <input type="number" id="inputTemp" step="0.5" placeholder="ex: 8.5" style="width:80px;">
        <button onclick="verifierAujourdhui()" class="mois-btn">Comparer à aujourd'hui</button>
      </div>
      <div id="resultatBadge"></div>
    </div>

    <div class="mois-bar" id="moisBar"></div>

    <div class="chart-box">
      <canvas id="tempChart"></canvas>
    </div>
  </div>

  <script>
    const normales = {normales_json};
    const donneesAnnees = {annees_json};
    const listeAnnees = {liste_annees_json};

    const moisLabels = [
      ["00", "Année complète"], ["01", "Janv"], ["02", "Févr"], ["03", "Mars"],
      ["04", "Avr"], ["05", "Mai"], ["06", "Juin"], ["07", "Juil"],
      ["08", "Août"], ["09", "Sept"], ["10", "Oct"], ["11", "Nov"], ["12", "Déc"]
    ];

    let moisActif = "00";
    let anneeActive = listeAnnees[0] || "";
    let chart = null;
    let pointAujourdhui = null;

    const selectAnnee = document.getElementById("selectAnnee");
    listeAnnees.forEach(a => {{
      const opt = document.createElement("option");
      opt.value = a;
      opt.textContent = a;
      selectAnnee.appendChild(opt);
    }});
    selectAnnee.addEventListener("change", (e) => {{
      anneeActive = e.target.value;
      afficherGraphique();
    }});

    const moisBar = document.getElementById("moisBar");
    moisLabels.forEach(([code, nom]) => {{
      const btn = document.createElement("button");
      btn.className = "mois-btn" + (code === moisActif ? " active" : "");
      btn.textContent = nom;
      btn.onclick = () => {{
        moisActif = code;
        document.querySelectorAll("#moisBar .mois-btn").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        afficherGraphique();
      }};
      moisBar.appendChild(btn);
    }});

    function afficherGraphique() {{
      const filtre = moisActif === "00"
        ? normales
        : normales.filter(d => d.mmdd.startsWith(moisActif + "-"));

      const labels = filtre.map(d => d.mmdd);
      const normMoy = filtre.map(d => d.norm_moy);
      const normMin = filtre.map(d => d.norm_min);
      const normMax = filtre.map(d => d.norm_max);
      const courbeAnnee = filtre.map(d => (donneesAnnees[anneeActive] && donneesAnnees[anneeActive][d.mmdd] !== undefined) ? donneesAnnees[anneeActive][d.mmdd] : null);

      const ctx = document.getElementById("tempChart").getContext("2d");
      if (chart) chart.destroy();

      chart = new Chart(ctx, {{
        type: "line",
        data: {{
          labels: labels,
          datasets: [
            {{
              label: "Max moyenne (1993–2013)",
              data: normMax,
              borderColor: "rgba(231, 76, 60, 0.3)",
              backgroundColor: "rgba(231, 76, 60, 0.12)",
              fill: "+1",
              pointRadius: 0,
              borderWidth: 1
            }},
            {{
              label: "Min moyenne (1993–2013)",
              data: normMin,
              borderColor: "rgba(52, 152, 219, 0.3)",
              fill: false,
              pointRadius: 0,
              borderWidth: 1
            }},
            {{
              label: "Normale moyenne (1993–2013)",
              data: normMoy,
              borderColor: "#2c3e50",
              borderDash: [5, 5],
              fill: false,
              pointRadius: 0,
              borderWidth: 2
            }},
            {{
              label: "Année " + anneeActive,
              data: courbeAnnee,
              borderColor: "#e67e22",
              backgroundColor: "#e67e22",
              fill: false,
              pointRadius: moisActif === "00" ? 0 : 2.5,
              borderWidth: 2.2
            }},
            {{
              label: "Ma mesure d'aujourd'hui",
              data: pointAujourdhui
                ? labels.map(l => (l === pointAujourdhui.mmdd ? pointAujourdhui.temp : null))
                : [],
              borderColor: "#c0392b",
              backgroundColor: "#c0392b",
              pointRadius: 7,
              pointHoverRadius: 9,
              pointStyle: "circle",
              showLine: false
            }}
          ]
        }},
        options: {{
          responsive: true,
          maintainAspectRatio: false,
          interaction: {{ mode: "index", intersect: false }},
          scales: {{
            y: {{ title: {{ display: true, text: "Température (°C)" }} }},
            x: {{ title: {{ display: true, text: "Jour (MM-JJ)" }} }}
          }}
        }}
      }});
    }}

    function verifierAujourdhui() {{
      const val = parseFloat(document.getElementById("inputTemp").value);
      const badge = document.getElementById("resultatBadge");
      if (isNaN(val)) {{
        badge.innerHTML = "";
        pointAujourdhui = null;
        afficherGraphique();
        return;
      }}
      const now = new Date();
      const mm = String(now.getMonth() + 1).padStart(2, "0");
      const jj = String(now.getDate()).padStart(2, "0");
      const mmdd = mm + "-" + jj;

      pointAujourdhui = {{ mmdd: mmdd, temp: val }};

      if (moisActif !== "00" && moisActif !== mm) {{
        moisActif = mm;
        document.querySelectorAll("#moisBar .mois-btn").forEach(b => {{
          b.classList.toggle("active", b.textContent === moisLabels.find(m => m[0] === mm)[1]);
        }});
      }}

      afficherGraphique();

      const ref = normales.find(d => d.mmdd === mmdd) || normales[0];
      const ecart = (val - ref.norm_moy).toFixed(1);
      if (ecart > 1) {{
        badge.innerHTML = `<span class="badge badge-chaud">+${{ecart}} °C au-dessus de la normale (${{ref.norm_moy}} °C)</span>`;
      }} else if (ecart < -1) {{
        badge.innerHTML = `<span class="badge badge-froid">${{ecart}} °C sous la normale (${{ref.norm_moy}} °C)</span>`;
      }} else {{
        badge.innerHTML = `<span class="badge badge-normal">Dans les normales (${{ref.norm_moy}} °C, écart ${{ecart}} °C)</span>`;
      }}
    }}

    afficherGraphique();
  </script>
</body>
</html>
"""

Path("index.html").write_text(html_content, encoding="utf-8")
print("index.html mis à jour avec succès !")
