# TFT War Room — Diamond → Challenger Automated Game Review

Outil local de **Game Review TFT** conçu pour passer de **Diamant à Challenger** à partir de tes enregistrements complets `.mp4` (TFTAcademy / Outplayed / OBS).

- **Architecture hybride** : découpage vidéo local gratuit (`FFmpeg + OpenCV + Tesseract OCR`) + analyse IA ciblée (zéro verrouillage fournisseur).
- **Coaching strict & punitif** : calibré **Diamant → Challenger**, axé sur les **moments tournants**, **choix d'Augments (`2-1` / `3-2` / `4-2`)**, **positionnement** et **fréquence de scouting**.
- **Suivi multi-games des récidives** : taxonomie normalisée d'erreurs, calcul d'**Indice de Discipline**, **LP brûlés cumulés** et alertes visuelles impossibles à ignorer tant qu'une erreur critique persiste.
- **Single-Page War Room** : 1 seule interface React + TailwindCSS (lecteur vidéo synchronisé sur les timestamps, panneau Settings coulissant, calibrateur HUD visuel, export/import universel de prompts).

---

## Démarrage rapide (VS Code + Dev Container)

1. Clone ce dépôt GitHub et ouvre-le dans **VS Code**.
2. Lance la commande VS Code : **`Dev Containers: Reopen in Container`**.
   - Docker construit automatiquement l'environnement avec **Python 3.12**, **Node 22**, **FFmpeg**, **OpenCV**, **Tesseract OCR (FR/EN)** et installe les dépendances backend & frontend.
3. Dans le terminal du container :
   ```bash
   make dev
   ```
4. Ouvre **http://localhost:5173** dans ton navigateur.
   - 3 games Diamant de démonstration sont pré-chargées pour explorer immédiatement le cockpit, la timeline, les récidives critiques et le panneau Settings.

---

## Comment analyser une vraie game `.mp4` (3 modes sans lock-in)

1. Dépose ton `.mp4` via le bouton **`+ Importer .mp4`** (ou dans `replays/`).
2. *(Première game uniquement)* Ouvre **Calibrer HUD** pour vérifier en 30 secondes les zones du HUD (Stage, HP, Augments, Arène) sur ta résolution / ton overlay.
3. Choisis ton mode d'analyse dans **Settings** (y compris la case **`Analyse avancée (Deep Audit)`**) :

### Mode 1 — Antigravity / Agent VS Code *(recommandé, 0 € avec Google AI Pro ou tier gratuit)*
Installe l'extension Antigravity (ou Copilot Agent) dans VS Code. La Skill [`.agents/skills/tft-review/SKILL.md`](.agents/skills/tft-review/SKILL.md) est détectée automatiquement. Dis simplement :
> *"Analyse ma dernière game TFT"*

L'agent extrait les planches clés selon tes Settings, inspecte les images, rédige le verdict impitoyable et met à jour l'interface web instantanément.

### Mode 2 — Universel (Gemini web gratuit, ChatGPT, Claude, Copilot…)
Clique sur **Pack IA** dans l'interface :
- Télécharge les **planches contact** (compactes pour économiser les pièces jointes/tokens) + copie le **prompt prêt à l'emploi**.
- Colle le JSON généré par l'IA dans **Importer JSON** -> l'analyse et tes récidives se mettent à jour dans SQLite.

### Mode 3 — Ollama Local (GPU) *(100 % hors-ligne & illimité)*
Sur la machine hôte (Windows/Linux avec GPU) :
```bash
ollama pull qwen2.5vl:7b
ollama serve
```
Dans **Settings**, sélectionne le moteur **Ollama Local** (le Dev Container pointe automatiquement vers `http://host.docker.internal:11434`), puis clique sur **Lancer Analyse Ollama**.

---

## Connecter ton dossier TFTAcademy (sous-dossiers `.mp4`) & `.env`

1. Copie `.env.example` vers `.env` et configure tes paramètres :
   ```dotenv
   TFT_REPLAYS_DIR=/replays-tftacademy
   RIOT_ID=Yoyo#5525
   RIOT_REGION=europe
   RIOT_API_KEY=RGAPI-...
   ```
2. **Avec le Dev Container** : monte ton dossier Windows/Linux `TFTAcademy` en ajoutant cette section dans `.devcontainer/devcontainer.json` :
   ```json
   "mounts": [
     "source=C:/Users/TON_USER/Videos/TFTAcademy,target=/replays-tftacademy,type=bind,readonly"
   ]
   ```
3. Clique ensuite sur **`Replays`** dans la barre du haut : l'app scanne **récursivement tous les sous-dossiers TFTAcademy**, trie du plus récent au plus ancien et charge tes `.mp4` **sans les dupliquer**.

---

## API Riot (Optionnel)

- **Données du Set actuel (champions, traits, items, augments)** : chargées automatiquement et gratuitement via **CommunityDragon** (aucune clé requise).
- **Enrichissement Match-V1 (top final & compos exactes du lobby)** : renseigne ton `Riot ID` (`Nom#TAG`), ta région et une clé dev gratuite de `developer.riotgames.com` dans **Settings**. Si vide ou expirée, l'outil fonctionne 100 % en autonome sur le `.mp4`.

---

## Structure du dépôt

```text
.devcontainer/          # Environnement Docker clé en main pour VS Code
.agents/skills/         # Skill Antigravity + taxonomie d'erreurs + scripts CLI
backend/                # FastAPI + SQLite + extracteur FFmpeg/OpenCV + analytics + Ollama + Riot
frontend/               # React + TypeScript + Vite + TailwindCSS (Single-Page War Room)
replays/                # Tes fichiers .mp4 TFTAcademy
data/                   # Base SQLite, frames extraites, planches contact, cache Set
```

---

## Copyright & Mentions légales

**Copyright © 2026 `Yoy017` — Tous droits réservés (`All Rights Reserved`).**  
Voir le fichier [LICENSE](./LICENSE) pour les conditions complètes. Ce code est publié à des fins de consultation ; toute copie, redistribution, modification ou utilisation commerciale sans autorisation écrite préalable de l'auteur est interdite.

> *TFT War Room isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, Teamfight Tactics, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.*
