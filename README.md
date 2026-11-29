# Langfuse sur GitHub + Render

Déploiement de Langfuse v4 en production sur Render, versionné sur GitHub.
Le fichier `render.yaml` de ce dépôt est le Blueprint : Render lit ce fichier et
crée tous les services d'un coup.

Source du Blueprint : <https://github.com/render-examples/langfuse4-template>
(maintenu par Render, support communautaire — non testé par l'équipe Langfuse).

---

## 1. Ce que le Blueprint crée

```
                 Internet
                    │
        ┌───────────┴────────────┐
        │                        │
   langfuse (web)          langfuse-minio
   2 Go / 1 CPU            public (URLs présignées)
        │                        │
        ├── Postgres 18 (managé)
        ├── Key Value / Redis
        ├── ClickHouse (pserv privé, disque 10 Go)
        └── MinIO (S3, disque 10 Go)
                    ▲
                    │ file d'attente Redis
             langfuse-worker
```

| Ressource | Type Render | Rôle |
|---|---|---|
| `langfuse` | Web (image `langfuse/langfuse:4`) | Interface + API |
| `langfuse-worker` | Background Worker | Traitement asynchrone des traces |
| `langfuse-clickhouse` | Private Service | Stockage OLAP des traces |
| `langfuse-minio` | Web (public) | Stockage S3 (événements, médias) |
| `langfuse-key-value` | Key Value | File d'attente + cache |
| `langfuse-postgres` | Postgres managé | Données transactionnelles |

Toutes les images sont **préconstruites** : Render ne compile rien, il télécharge
et démarre. Le déploiement prend 10 à 15 minutes.

---

## 2. Prérequis

- Un compte **GitHub**
- Un compte **Render** avec un moyen de paiement (aucun plan gratuit ne suffit)
- Un nom de domaine (optionnel, mais recommandé pour un usage commercial)

---

## 3. Déploiement, étape par étape

### Étape 1 — Forker le dépôt

Utilise ce dépôt tel quel, ou forke-le pour pouvoir modifier `render.yaml`.

### Étape 2 — Créer le Blueprint sur Render

1. Render Dashboard → **New** → **Blueprint**
2. Connecte ton compte GitHub si ce n'est pas fait
3. Sélectionne le dépôt `langfuse-render`
4. Render lit `render.yaml` et affiche les 6 ressources avec leur prix
5. Clique **Apply**

> Lien direct : <https://render.com/deploy?repo=https://github.com/Frankenstein-Labs/langfuse-render>

### Étape 3 — Attendre le premier déploiement

Suis les logs de `langfuse`. Les migrations Postgres et ClickHouse s'exécutent
automatiquement au démarrage du conteneur `web`.

Le service est prêt quand ceci répond `{"status":"ok"}` :

```bash
curl https://<ton-service>.onrender.com/api/public/health
```

### Étape 4 — Créer le premier compte

Ouvre `https://<ton-service>.onrender.com`, clique **Sign up** et crée ton compte.
Le premier utilisateur devient administrateur de l'instance.

**Fais-le immédiatement après le déploiement** : tant qu'aucun compte n'existe,
l'inscription est ouverte à tous.

### Étape 5 — Créer un projet et des clés API

1. **Settings → Projects → New project**
2. **Settings → API Keys → Create new API keys**
3. Note `pk-lf-...` (clé publique) et `sk-lf-...` (clé secrète)

### Étape 6 — Envoyer une première trace

```bash
pip install langfuse
export LANGFUSE_PUBLIC_KEY="pk-lf-..."
export LANGFUSE_SECRET_KEY="sk-lf-..."
export LANGFUSE_HOST="https://<ton-service>.onrender.com"

python examples/trace_demo.py
```

La trace apparaît dans l'interface en quelques secondes.

---

## 4. Coût réel

Prix Render vérifiés (novembre 2026), par mois :

| Ressource | Plan du Blueprint | Prix |
|---|---|---|
| `langfuse` (web) | Standard — 2 Go / 1 CPU | 25 $ |
| `langfuse-worker` | Standard — 2 Go / 1 CPU | 25 $ |
| `langfuse-clickhouse` | Pro — 4 Go / 2 CPU | 85 $ |
| `langfuse-minio` | Starter — 512 Mo | 7 $ |
| `langfuse-key-value` | Starter — 256 Mo | 10 $ |
| `langfuse-postgres` | Basic-1GB | 19 $ |
| Disques (10 + 10 + 5 Go) | 0,25 $/Go | 6,25 $ |
| **Total** | | **≈ 177 $/mois** |

Ajoute le workspace **Pro à 25 $/mois** si tu factures des clients
(le plan Hobby est réservé aux projets personnels et prototypes).

### Version économique (≈ 95 $/mois)

Modifie ces valeurs dans `render.yaml` avant d'appliquer le Blueprint :

| Changement | Économie | Risque |
|---|---|---|
| ClickHouse : `pro` → `standard` (2 Go) | −60 $ | OK en dessous de ~50 traces/s |
| MinIO → Cloudflare R2 (10 Go gratuits) | −9,50 $ | Aucun, c'est même plus durable |
| Postgres : `basic-1gb` → `basic-256mb` | −13 $ | Seulement si tu restes sous 256 Mo |

Avec R2, supprime le service `langfuse-minio` et remplace les variables
`LANGFUSE_S3_*` par l'endpoint, la région `auto`, la clé et le secret R2.
Garde `LANGFUSE_S3_EVENT_UPLOAD_FORCE_PATH_STYLE: false`.

> Les plans gratuits ne fonctionnent pas : la base Postgres gratuite est
> supprimée au bout de 30 jours, les services gratuits s'endorment après
> 15 minutes d'inactivité, et le Key Value gratuit plafonne à 25 Mo.

---

## 5. Exploitation

### Sauvegardes

- **Postgres** : Render fait des sauvegardes automatiques (3 jours en Hobby,
  7 jours en Pro). Vérifie **Postgres → Recovery**.
- **ClickHouse et MinIO** : ce sont des disques attachés à un seul service.
  **Aucune sauvegarde automatique.** Prévois un export périodique, ou remplace
  MinIO par R2/S3 pour obtenir la durabilité du fournisseur.

### Mises à jour

Change le tag d'image dans `render.yaml` (`langfuse/langfuse:4` → une version
précise, par exemple `:4.88.0`), commit, push : Render redéploie.

**Épingle toujours une version précise en production.** Le tag `:4` suit les
mises à jour sans prévenir et peut casser une migration.

### Nom de domaine

**Settings → Custom Domains** sur le service `langfuse`, puis crée l'enregistrement
CNAME chez ton registrar. Render fournit le certificat TLS.

Attention : `NEXTAUTH_URL` est construit à partir de `RENDER_EXTERNAL_HOSTNAME`.
Après avoir ajouté un domaine, vérifie que la connexion fonctionne toujours.

---

## 6. Limites à connaître

| Limite | Conséquence |
|---|---|
| ClickHouse sur un seul disque | Pas de haute disponibilité. Panne du service = perte d'accès aux traces. |
| MinIO public | Obligatoire : Langfuse renvoie des URLs présignées aux navigateurs. MinIO exige quand même une signature. |
| Pas de sauvegarde ClickHouse/MinIO | À couvrir toi-même (voir ci-dessus). |
| Blueprint communautaire | Non testé par Langfuse. Les correctifs viennent de la communauté. |
| `ENCRYPTION_KEY` dérivée par SHA-256 | Comportement du Blueprint, pas de Langfuse. Ne change pas la valeur source après la mise en production, sinon les secrets stockés deviennent illisibles. |

---

## 7. Modèle économique

Un déploiement Render sert **plusieurs clients** : Langfuse gère plusieurs
organisations et projets sur une même instance, avec des clés API séparées.

| Scénario | Coût mensuel | Revenu | Marge |
|---|---|---|---|
| 1 client à 149 €/mois | 177 $ | 149 € | négative |
| 3 clients à 149 €/mois | 177 $ | 447 € | ≈ 285 € |
| 5 clients à 199 €/mois | 95 $ (version éco) | 995 € | ≈ 905 € |
| 10 clients à 199 €/mois | 177 $ | 1 990 € | ≈ 1 800 € |

Règles à respecter :

- Le cœur de Langfuse est sous **licence MIT** : héberger et revendre le service
  est autorisé.
- Les dossiers `ee/` (SSO, RBAC avancé, audit logs, SCIM) sont sous **licence
  Enterprise** : ne les active pas sans contrat avec ClickHouse.
- **Renomme le service.** La marque « Langfuse » est protégée.
- Prévois dans ton contrat : sauvegardes, rétention des données, suppression
  sur demande (RGPD).

---

## 8. Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `langfuse` redémarre en boucle | Postgres ou ClickHouse pas encore prêt | Attends ; les migrations réessaient. Vérifie les logs de `clickhouse`. |
| 502 sur l'URL publique | Health check `/api/public/health` en échec | Vérifie `DATABASE_URL` et `CLICKHOUSE_HOST` |
| Traces visibles mais vides | Worker arrêté | Vérifie `langfuse-worker` et `REDIS_CONNECTION_STRING` |
| Upload de média en échec | MinIO inaccessible | Vérifie que `LANGFUSE_S3_MEDIA_UPLOAD_ENDPOINT` pointe vers l'URL **publique** |
| `Cannot find module` au démarrage | Tag d'image incorrect | Utilise `docker.io/langfuse/langfuse:4` |
| Connexion impossible après ajout du domaine | `NEXTAUTH_URL` obsolète | Redéploie le service `web` |
