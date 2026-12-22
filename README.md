# 🌡️ Climat de la Gervanne — Beaufort-sur-Gervanne (1993–2026)

Ce projet propose un suivi interactif et automatisé des températures à **Beaufort-sur-Gervanne** (Drôme, station Météo-France `26035001`, altitude 379 m), comparées à sa référence climatique **1993–2013**.

🔗 **Consulter l'interface en ligne :** `https://ton-pseudo.github.io/Climat-Gervanne/` *(remplace `ton-pseudo` par ton identifiant GitHub)*

---

## Pourquoi ce projet ?

* **Une donnée locale rare et précieuse** : avoir une station météorologique officielle en continu depuis 1993 dans un village de vallée comme Beaufort-sur-Gervanne est une chance rare. Elle permet de documenter le climat réel de la vallée de la Gervanne, loin des moyennes régionales ou nationales souvent lissées.
* **Rendre le réchauffement climatique tangible** : on entend parler chaque jour d'évolution du climat et de records globaux, mais il est parfois difficile de les percevoir à l'échelle de son quotidien. Voir la courbe de l'année en cours — ou celle d'une année passée — superposée à la normale de référence permet de visualiser concrètement ces écarts, saison par saison et jour par jour.
* **Démocratiser les données publiques** : les relevés de Météo-France sont accessibles librement en *open data*, mais sous forme de fichiers bruts massifs difficiles à lire pour le grand public. L'objectif ici est de les transformer en un outil simple, lisible et partageable par tous.

---

## Méthodologie

* **Source des données** : fichiers horaires de la base climatologique de Météo-France pour le département de la Drôme (26), publiés sur [`meteo.data.gouv.fr`](https://www.data.gouv.fr/datasets/donnees-climatologiques-de-base-horaires/).
* **Station analysée** : `BEAUFORT-S-GERV` (`NUM_POSTE : 26035001`, 44.778°N, 5.139°E, 379 m d'altitude).
* **Calcul des normales (1993–2013)** : pour chaque jour de l'année (hors 29 février), calcul sur les 21 années de référence :
  * de la **normale moyenne** (moyenne des températures moyennes quotidiennes),
  * de la **min moyenne** et de la **max moyenne** (moyenne des températures minimales et maximales quotidiennes, qui forment la plage habituelle entre le matin et l'après-midi).
* **Mise à jour automatisée** : les normales (`normales_beaufort.json`) et l'historique antérieur à 2025 (`historique_beaufort.json`) sont figés. Chaque matin, un script Python exécuté via **GitHub Actions** télécharge uniquement le fichier récent (`latest`) de Météo-France et régénère la page web hébergée sur **GitHub Pages**.
