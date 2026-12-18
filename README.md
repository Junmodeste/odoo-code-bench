# Odoo Code Bench

[![tests](https://github.com/Junmodeste/odoo-code-bench/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Junmodeste/odoo-code-bench/actions/workflows/tests.yml)
[![Odoo 19](https://img.shields.io/badge/Odoo-19.0-714B67)](https://www.odoo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

🇫🇷 [Français](#français) · 🇬🇧 [English](#english)

## Français

**Quel LLM ou agent de code écrit vraiment des modules Odoo qui marchent ?** Odoo Code Bench donne à chaque modèle (ou agent : Claude Code, Codex, Aider…) des tâches de développement Odoo réalistes, installe le module produit dans un vrai Odoo Community sous Docker et le note avec des **tests cachés** lancés par le propre moteur de tests d'Odoo.
Pas de juge LLM, pas de comparaison de texte : un module réussit seulement s'il s'installe et passe tous les tests.

### Classement

<!-- leaderboard:start -->
| # | Model / agent | Odoo | Solved | Date |
|---|---|---|---|---|
| 1 | Claude Code (Opus) | 19.0 | 10/10 (100 %) | 2026-12-14 |
| 2 | Claude Code (Sonnet) | 19.0 | 10/10 (100 %) | 2026-12-14 |
| 3 | Claude Code (Haiku) | 19.0 | 9/10 (90 %) | 2026-12-14 |
<!-- leaderboard:end -->

Constat : avec Claude Code (abonnement Pro, `--permission-mode acceptEdits`), Opus et Sonnet réussissent les 10 tâches ; Haiku en réussit 9 et rate la cohérence des sociétés de `06_company_expense` (aucune `UserError` quand le fournisseur appartient à une autre société). Ces scores ont été mesurés sur les tâches 01 à 10 ; les tâches 11 (correction de failles), 12 (requêtes N+1) et 13 (portage 16 → 19) n'ont pas encore été notées. Les prochaines tâches viseront ce qui reste difficile : widgets OWL.

### Les tâches (Odoo 19)

| Tâche | Ce qui est testé |
|---|---|
| `01_library_book` | modèle, contraintes (ISBN unique, pages ≥ 0), vues liste/formulaire, action, menu, droits d'accès |
| `02_event_budget` | One2many, champs calculés stockés ou non, recalcul, suppression en cascade |
| `03_partner_loyalty` | héritage de `res.partner`, sélection calculée, `ValidationError`/`UserError`, héritage de vue |
| `04_repair_ticket` | `ir.sequence`, machine à états, chatter et suivi des modifications (`mail.thread`) |
| `05_partner_tag_wizard` | assistant (`TransientModel`), valeurs par défaut depuis le contexte, action liée au menu « Action » |
| `06_company_expense` | multi-société : règle d'enregistrement selon les sociétés choisies, cohérence des sociétés (`check_company`), `Monetary`, agrégation `_read_group` qui respecte les règles, rapport PDF QWeb dans `web.external_layout` |
| `07_delivery_note` | rapport PDF QWeb (une page par bon, lignes, total), action dans le menu « Imprimer » |
| `08_library_api` | contrôleurs : route HTTP publique en JSON sans fuite de champs internes, route JSON-RPC réservée aux connectés, droits portail/public |
| `09_course_catalog` | champ calculé non stocké utilisable dans les domaines, nom affiché `[CODE] Nom`, recherche par code, contraintes, statistiques `_read_group` |
| `10_library_overdue` | tâche planifiée (`ir.cron`), activités (`mail.activity`), exécution répétée sans doublon |
| `11_support_ticket_security` | audit et correction d'un module existant fourni dans l'énoncé : injection SQL, `sudo()` abusif, droits et règle d'enregistrement portail, route publique qui fuit des champs |
| `12_library_author_stats` | correction de performance d'un module existant fourni dans l'énoncé : requêtes N+1 dans des champs calculés non stockés et un rapport ; le nombre de requêtes SQL ne doit pas grandir avec le nombre d'enregistrements (3 contre 30 auteurs), valeurs à jour dans la transaction, livres archivés exclus |
| `13_equipment_loan_port` | portage vers Odoo 19 d'un module Odoo 16 fourni dans l'énoncé : vues `<tree>`, `attrs` et `states`, `view_mode` `tree,form`, `name_get` et `_name_search`, `_sql_constraints` (ignoré en 19 sans erreur), `create` à un seul dictionnaire, ancienne signature de `_read_group`, champ `numbercall` de la tâche planifiée |

Chaque tâche contient un énoncé (`prompt.md`), un module de tests cachés (`bench/`) et une solution de référence (`reference/`). La CI vérifie que le correcteur **réussit toutes les références et fait échouer un module vide** : un correcteur qui ne voit que du vert ne prouve rien.

### Prérequis

- Python 3.10+ et Docker (images `odoo:19` et `postgres:16`).
- Pour noter Claude : `pip install -e ".[anthropic]"` puis `ant auth login` (ou la variable `ANTHROPIC_API_KEY`, voir `.env.example`).

### Installation et utilisation

1. `git clone https://github.com/Junmodeste/odoo-code-bench && cd odoo-code-bench && pip install -e .`
2. Vérifier le correcteur : `odoo-code-bench run --provider reference --expect 13`
3. Noter un modèle ou un agent, puis mettre à jour le classement :

```bash
odoo-code-bench run --provider anthropic --model claude-opus-5-5 --effort high --out results
odoo-code-bench run --provider agent --label "Claude Code" --agent-cmd "claude -p 'Do the task in TASK.md'" --out results
odoo-code-bench leaderboard --readme README.md
```

Pour relire le code produit (et pas seulement le score), ajoutez `--keep generated` : chaque module est copié dans `generated/<tâche>/<module>/`, qu'il passe ou non (une copie précédente est remplacée).

### Sécurité

Le code produit par un modèle n'est jamais importé sur votre machine : il ne s'exécute que dans des conteneurs jetables, sur un réseau Docker interne (sans internet), monté en lecture seule, avec limites de mémoire, de CPU et de temps. Les chemins de fichiers des réponses sont filtrés (pas de chemin absolu ni de `..`).
Le fournisseur `agent`, lui, lance l'agent **sur votre machine** dans un dossier temporaire : lancez-le dans une machine virtuelle ou un conteneur si l'agent peut exécuter des commandes.

### Choix de mesure

- Pas de repli automatique vers un autre modèle (`fallbacks`) : le score affiché est toujours celui du modèle nommé. Un refus compte comme un échec.
- L'effort de raisonnement est enregistré avec le résultat.
- Les solutions de référence sont publiques : un modèle entraîné plus tard pourrait les avoir vues. Les prochaines versions ajouteront des tâches privées.

Licence : [MIT](LICENSE). Auteur : Koffi Modeste Junior. Projet indépendant, sans lien avec Odoo S.A.

## English

**Which LLM or coding agent actually writes Odoo modules that work?** Odoo Code Bench gives each model (or agent: Claude Code, Codex, Aider…) realistic Odoo development tasks, installs the module it writes in a real Odoo Community inside Docker and grades it with **hidden tests** run by Odoo's own test runner.
No LLM judge, no text matching: a module passes only if it installs and passes every test.

### Leaderboard

See the leaderboard above (same table for both languages). Finding: with Claude Code (Pro subscription, `--permission-mode acceptEdits`), Opus and Sonnet solve all 10 tasks; Haiku solves 9 and misses the company consistency of `06_company_expense` (no `UserError` when the supplier belongs to another company). These scores were measured on tasks 01 to 10; tasks 11 (security fixes), 12 (N+1 queries) and 13 (16 → 19 port) have not been graded yet. The next tasks will target what remains hard: OWL widgets.

### Tasks (Odoo 19)

| Task | What is tested |
|---|---|
| `01_library_book` | model, constraints (unique ISBN, pages ≥ 0), list/form views, action, menu, access rights |
| `02_event_budget` | One2many, stored and non-stored computed fields, recomputation, cascade delete |
| `03_partner_loyalty` | `res.partner` inheritance, computed selection, `ValidationError`/`UserError`, view inheritance |
| `04_repair_ticket` | `ir.sequence`, state machine, chatter and field tracking (`mail.thread`) |
| `05_partner_tag_wizard` | wizard (`TransientModel`), defaults from the context, action bound to the "Action" menu |
| `06_company_expense` | multi-company: record rule on the selected companies, company consistency (`check_company`), `Monetary`, `_read_group` aggregation that honours the rules, QWeb PDF report in `web.external_layout` |
| `07_delivery_note` | QWeb PDF report (one page per note, lines, total), action in the "Print" menu |
| `08_library_api` | controllers: public HTTP route returning JSON without leaking internal fields, JSON-RPC route for logged-in users, portal/public rights |
| `09_course_catalog` | searchable non-stored computed field, `[CODE] Name` display name, search by code, constraints, `_read_group` statistics |
| `10_library_overdue` | scheduled action (`ir.cron`), activities (`mail.activity`), repeated runs without duplicates |
| `11_support_ticket_security` | audit and fix of an existing addon given in the prompt: SQL injection, misused `sudo()`, portal access rights and record rule, public route leaking fields |
| `12_library_author_stats` | performance fix of an existing addon given in the prompt: N+1 queries in non-stored computed fields and a report; the SQL query count must not grow with the number of records (3 vs 30 authors), values kept up to date in the transaction, archived books excluded |
| `13_equipment_loan_port` | port to Odoo 19 of an Odoo 16 addon given in the prompt: `<tree>` views, `attrs` and `states`, `tree,form` view mode, `name_get` and `_name_search`, `_sql_constraints` (silently ignored in 19), single-dict `create`, old `_read_group` signature, `numbercall` field of the scheduled action |

Each task has a prompt (`prompt.md`), a hidden tests addon (`bench/`) and a reference solution (`reference/`). CI checks that the grader **passes every reference and fails an empty module**: a grader that only ever shows green proves nothing.

### Requirements

- Python 3.10+ and Docker (`odoo:19` and `postgres:16` images).
- To grade Claude: `pip install -e ".[anthropic]"`, then `ant auth login` (or the `ANTHROPIC_API_KEY` variable, see `.env.example`).

### Install and use

1. `git clone https://github.com/Junmodeste/odoo-code-bench && cd odoo-code-bench && pip install -e .`
2. Check the grader: `odoo-code-bench run --provider reference --expect 13`
3. Grade a model or an agent, then update the leaderboard (commands above). Add `--keep generated` to review the code itself: each module is copied to `generated/<task>/<module>/`, passed or not (a previous copy is replaced).

### Security

Model-written code is never imported on your machine: it only runs in throwaway containers, on an internal Docker network (no internet), mounted read-only, with memory, CPU and time limits. File paths in answers are filtered (no absolute path, no `..`).
The `agent` provider runs the agent **on your machine** in a temporary folder: run it in a VM or a container if the agent can execute commands.

### Measurement choices

- No automatic fallback to another model (`fallbacks`): the score shown is always the named model's. A refusal counts as a failure.
- The reasoning effort is stored with the result.
- Reference solutions are public: a model trained later may have seen them. Later versions will add private tasks.

License: [MIT](LICENSE). Author: Koffi Modeste Junior. Independent project, not affiliated with Odoo S.A.
