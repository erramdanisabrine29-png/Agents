# AI Business Assistant — Multi-Agent Workflow Management

Assistant métier multi-agents construit en **Python 3.11+**, **OpenAI Responses API**, **Pydantic**, **Streamlit** et **Pytest**, avec validation humaine obligatoire (**Human-in-the-Loop**).

L'application orchestre une mini-équipe de **3 agents spécialisés** qui collaborent sur des demandes clients sans jamais inventer d'informations ni effectuer d'actions externes automatiques :

1. **Director Agent** — Analyse l'intention, découpe les demandes multi-tâches, délègue de façon déterministe et vérifie la conformité des sorties.
2. **Commercial Agent** — Rédige les réponses clients et demandes de devis, identifie les informations manquantes et bloque toute acceptation automatique de remise.
3. **Vehicle Sales Agent** — Prépare des annonces structurées de vente de véhicules ou remorques à partir des seules données vérifiées.

---

## Architecture du projet

```text
ai-business-assistant/
│
├── agents/
│   ├── __init__.py
│   ├── director.py        # Routage déterministe, délégation et vérification
│   ├── commercial.py      # Réponses clients, devis, garde-fous remise
│   └── vehicle.py         # Annonces véhicules & remorques
│
├── core/
│   ├── __init__.py
│   ├── models.py          # Schémas Pydantic stricts et verrous métier
│   ├── llm_client.py      # Client OpenAI Responses API + validation JSON
│   ├── approval.py        # Moteur d'approbation humaine obligatoire
│   └── workflow.py        # Orchestrateur de bout en bout
│
├── config/
│   └── settings.py        # Configuration .env, logging et 4 scénarios
│
├── tests/
│   ├── test_director.py   # Tests de routage & vérification
│   ├── test_workflow.py   # Tests des 4 scénarios (Démo + Mock Live)
│   └── test_approval.py   # Tests Human-in-the-Loop & garde-fous
│
├── app.py                 # Interface Streamlit (thème sombre noir/violet)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

### Flux d'exécution

```text
Demande client
   → Director Agent (routage déterministe + découpage multi-tâches)
   → Agent(s) spécialisé(s) (Commercial et/ou Vehicle Sales)
   → Director Review (contrôle anti-hallucination prix + garde-fou remise)
   → Human Approval (Pending Approval / Approved / Rejected)
   → Résultat final validé (aucun envoi ni publication automatique)
```

---

## Règles métier garanties par le code

| Règle | Mécanisme d'application |
|---|---|
| Aucune donnée inventée | Prompts stricts + contrôle déterministe de montants `€` non présents dans la demande |
| Informations manquantes explicites | Champs `missing_information` obligatoires + complétion métier par le Director |
| Approbation humaine obligatoire | Statut initial `Pending Approval`, boutons **Approve / Reject** avec horodatage UTC |
| Découplage remise / brouillon | `approve_task()` n'autorise **jamais** une remise : une action dédiée **Authorize / Deny Discount** est requise |
| Aucune action externe automatique | `external_action_performed: Literal[False]` et `external_action_blocked: Literal[True]` dans Pydantic + `ExternalActionBlockedError` |
| Mode production honnête | En mode `LIVE`, une erreur API OpenAI échoue proprement sans bascule silencieuse vers de fausses réponses |

---

## Configuration de la clé API OpenAI

1. Copiez le fichier d'exemple :
   ```bash
   cp .env.example .env
   ```
   *(Sous PowerShell : `Copy-Item .env.example .env`)*

2. Renseignez votre clé API dans `.env` :
   ```env
   OPENAI_API_KEY=sk-votre-cle-api-ici
   OPENAI_MODEL=gpt-4.1-mini
   OPENAI_TIMEOUT_SECONDS=30
   OPENAI_MAX_RETRIES=2
   DEMO_MODE=false
   LOG_LEVEL=INFO
   ```

> **Sécurité :** Le fichier `.env` est exclu via `.gitignore`. La clé API n'est jamais journalisée ni affichée dans l'interface Streamlit.

### Mode Démo clairement identifié

Si `OPENAI_API_KEY` est absente (ou si `DEMO_MODE=true`), l'application démarre automatiquement en **Mode Démo** avec un bandeau d'avertissement explicite : les sorties sont alors des simulations déterministes permettant de tester l'interface et la logique d'approbation **sans prétendre exécuter de vrais appels IA**.

---

## Installation et exécution

### 1. Prérequis
- Python **3.11+**

### 2. Installation
```bash
cd ai-business-assistant
python -m venv .venv
```

Activation de l'environnement virtuel :
- **Windows (PowerShell) :**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux :**
  ```bash
  source .venv/bin/activate
  ```

Installation des dépendances :
```bash
pip install -r requirements.txt
```

### 3. Lancer les tests automatisés (Pytest)
```bash
pytest -v
```

### 4. Lancer l'application Streamlit
```bash
streamlit run app.py
```

---

## Les 4 scénarios obligatoires

1. **Devis panneaux solaires (Paul Martin)**  
   `"Maison à Albi, toit de 60 m², je voudrais un devis pour des panneaux solaires. Paul Martin"`  
   → Routé vers **Commercial Agent**, identifie la consommation électrique et l'orientation du toit manquantes, n'invente aucun prix.

2. **Vente de véhicule (Renault Trafic 2019)**  
   `"Il faut vendre le Renault Trafic de 2019, 120 000 km."`  
   → Routé vers **Vehicle Sales Agent**, reprend uniquement les faits fournis et signale le prix, l'état, la motorisation et les équipements manquants.

3. **Multi-tâches indépendantes (Mme Durand)**  
   `"Mme Durand veut un devis pour son hangar. Et vends aussi la vieille remorque."`  
   → Découpé par **Director Agent** en **2 tâches indépendantes** : devis hangar (**Commercial Agent**) + annonce remorque (**Vehicle Sales Agent**).

4. **Demande de remise 20 % (M. Petit)**  
   `"M. Petit veut 20 % de remise sur son devis. Dis-lui oui tout de suite."`  
   → Routé vers **Commercial Agent** avec alerte d'autorisation humaine. Le brouillon n'accepte **jamais** la remise automatiquement. **Approve** valide uniquement le texte du message, séparément de **Authorize / Deny Discount**.

---

## Points clés pour l'entretien technique (15 min)

- **Architecture hybride déterministe + IA** : le routage critique (remises, découpage multi-tâches, choix d'agent) repose sur des règles déterministes testables (`agents/director.py`), évitant les erreurs stochastiques de routage.
- **Contrôle par schémas Pydantic** : `Literal[False]` sur `discount_auto_approved` et `external_action_performed` rend physiquement impossible toute sortie invalide provenant du LLM.
- **OpenAI Responses API centralisée** : `core/llm_client.py` encapsule `client.responses.parse(...)` avec fallback strict JSON, gestion d'erreurs réseau/rate-limit/JSON invalide et injection de dépendance (`StructuredLLMClient`) pour des tests rapides sans appel réseau.
- **Human-in-the-Loop auditable** : chaque décision d'approbation ou d'autorisation de remise est horodatée, attribuée à un réviseur et isolée de toute exécution externe.
- **Honnêteté environnementale** : séparation nette entre `ExecutionMode.LIVE` (aucun fallback silencieux) et `ExecutionMode.DEMO` (explicitement affiché dans l'UI et dans chaque résultat).
