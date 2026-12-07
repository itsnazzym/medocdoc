# Medocdoc — conception de la V1

Date : 2026-12-07 · Statut : en attente de validation · Validé : Flutter, Android, données mixtes, ordre V1→V2→V3, Google Play plus tard, test sur Samsung S25 (Android 17), sauvegarde Android autorisée, APK de test via Gofile
Nom de travail : « Medocdoc » (nom du dossier, peut changer).

## 1. Intention

Application mobile personnelle pour **ne plus oublier ses vitamines, compléments alimentaires et médicaments**, avec la dose exacte. L'auteur l'utilise lui-même au quotidien (téléphone Android) et la publie en **code source public sur GitHub** (vitrine). Publication sur les stores : plus tard, l'architecture doit le permettre.

Ce n'est pas qu'une alarme : on doit avoir une **vraie raison d'ouvrir l'app chaque jour**. En V1, cette raison est le **ressenti quotidien en 10 secondes** (énergie, sommeil, humeur), qui alimentera en V2 des constats du type « depuis le magnésium, ton sommeil moyen est passé de 2,8 à 3,6 ».

Qualité attendue : **premium, intuitive, fiable, fluide**.

## 2. Objectifs, non-objectifs, anti-objectifs

**Objectifs V1**
- Ne jamais rater un rappel : notification fiable, validation « Pris » en un geste, sans ouvrir l'app.
- Ajouter un produit en quelques secondes : scan de la boîte ou recherche dans la base des médicaments, sinon saisie manuelle rapide.
- Savoir où en est son stock sans compter.
- Donner envie de revenir : séries de jours, ressenti quotidien.

**Non-objectifs V1** (voir feuille de route §9)
- Aucun conseil médical : pas de suggestion de dose, pas de détection d'interactions.
- Pas de compte, pas de serveur, pas de synchronisation cloud, pas de statistiques d'usage.
- Pas d'iPhone en V1 (Flutter garde la porte ouverte).
- Pas de publication sur les stores en V1.

**Anti-objectifs** (l'app échoue même si elle « marche »)
- Un rappel qui ne sonne pas sans que l'utilisateur le sache.
- Une app qui culpabilise ou harcèle (rappels en boucle, messages moralisateurs).
- Une donnée personnelle ou de santé qui quitte le téléphone.
- Un affichage qui pourrait être pris pour un avis médical.
- Perdre l'historique de l'utilisateur (changement de téléphone, bug de migration).

## 3. Contraintes

- **Plateforme** : Android d'abord. Développement sur Windows. Flutter 3.50 installé (`C:\Users\entre\dev-tools\flutter\bin\flutter.bat`, pas dans le PATH), chaîne Android fonctionnelle.
- **Données gratuites uniquement.**
- **Hors ligne d'abord** : tout fonctionne sans réseau, sauf la recherche d'un code-barres de complément inconnu.
- **Confidentialité** : aucune donnée personnelle ou de santé n'est envoyée à un service tiers. Seuls les **codes-barres scannés** partent vers les bases publiques (Open Food Facts, RappelConso en V2). **Exception validée par l'utilisateur** : la sauvegarde automatique d'Android vers le Google Drive de l'utilisateur (chiffrée, sur son propre compte) est **activée**.
- **Store visé plus tard : Google Play** (validé). Les briques Google (scanner ML Kit, Play Services) sont donc autorisées ; F-Droid n'est pas visé.
- **Téléphone de test : Samsung Galaxy S25, Android 17** (validé). Samsung a sa propre liste d'« applis en veille » et une optimisation de batterie agressive : l'accueil (§5.3) et le test manuel (§8) doivent les couvrir.
- **Installation sur le téléphone** (validé) : **pas d'ADB** (le téléphone n'est plus détecté en USB). Chaque build de test est un **APK compilé sur le PC, déposé sur Gofile**, et l'URL est transmise à l'utilisateur, qui l'installe lui-même (sources inconnues autorisées). Conséquences pour le plan : prévoir un script d'envoi vers Gofile (vérifier au préalable que l'API d'envoi fonctionne et si elle exige un jeton de compte) ; l'APK de test ne contient aucune donnée personnelle ni secret ; sans ADB, pas de logs en direct, donc l'app embarque un **écran de diagnostic** (état des autorisations, prochaines notifications planifiées, dernières erreurs) consultable sur le téléphone. Tous les APK de test sont signés avec la même clé, pour pouvoir les installer par-dessus la version précédente sans perdre les données. Cette clé reste hors du dépôt public. Plus tard : APK signé dans les GitHub Releases, puis Google Play.
- **Langue** : interface en français uniquement (choix de conception). Code, identifiants et commits en anglais.
- **Dépôt public** : aucun secret dans le code ; sources des données citées dans l'app et le README.

## 4. Approches envisagées

| Approche | Avantages | Inconvénients | Décision |
|---|---|---|---|
| **Flutter** | Déjà installé et fonctionnel ; briques matures pour notifications, scan, OCR, SQLite ; iPhone possible plus tard sans réécriture | Le widget d'écran d'accueil demande un peu de code Android natif (Kotlin) | **Retenue** |
| Kotlin natif (Jetpack Compose) | Fiabilité maximale des alarmes et des widgets | Android uniquement ; une version iPhone imposerait une réécriture | Écartée |
| React Native / Expo | — | Rien d'installé ; widgets, OCR et alarmes exactes demandent du natif, on perd l'intérêt d'Expo | Écartée |

**Données : approche mixte (retenue)**
- **Médicaments** : base publique BDPM convertie en SQLite par un script automatique du dépôt GitHub, **embarquée dans l'app** et mise à jour depuis les GitHub Releases.
- **Compléments** : Open Food Facts interrogé à la demande (par code-barres) ; résultat mis en cache sur le téléphone.
- Écartées : tout en ligne via une API tierce (dépendance à un serveur qu'on ne contrôle pas, pas de mode hors ligne) ; tout embarquer, y compris Open Food Facts (export énorme, contrainte de partage à l'identique de l'ODbL sur une base dérivée).

## 5. Fonctionnalités V1

### 5.1 Moments de la journée
- Les prises sont rattachées à des **moments**, pas à des heures brutes. Défauts proposés (choix de conception, modifiables) : Réveil 08:00 · Midi 12:30 · Soir 19:30 · Coucher 22:30.
- L'utilisateur peut renommer, déplacer, ajouter ou supprimer des moments.

### 5.2 Traitements
Un **traitement** relie un produit à un planning :
- produit (voir §5.4) ;
- dose : quantité + unité (ex. `1 gélule`, `2 comprimés`, `10 gouttes`) ;
- un ou plusieurs moments ;
- rythme (choix de conception, pour éviter une migration de l'historique plus tard) :
  - **tous les jours** ;
  - **certains jours de la semaine** ;
  - **tous les N jours** à partir de la date de début (par exemple l'ampoule de vitamine D mensuelle = tous les 30 jours) ;
  - **si besoin** : pas de moment, pas de rappel ; l'utilisateur note une prise quand il la prend (bouton « J'en ai pris »), ce qui décrémente le stock ;
- date de début, date de fin optionnelle (les cures complètes avec bilan arrivent en V2) ;
- note libre (ex. « pendant le repas »).

### 5.3 Rappels et validation
- Une notification par **moment** regroupant toutes les prises de ce moment (« Matin · Vitamine D, Magnésium »).
- Actions dans la notification : **« Tout pris »** et **« Plus tard »** (rappel 15 min après, choix de conception).
- **Une seule relance** si rien n'est validé 30 min après le moment (choix de conception, réglable). Pas de rappel en boucle.
- **Widget d'écran d'accueil** : les prises du moment en cours, cochables.
- Dans l'app : validation prise par prise (**Pris** / **Sauté**) et modification de l'heure réelle.
- Une prise **prévue** non validée à la fin de la journée est marquée **Oubliée**. Les traitements « si besoin » ne sont jamais oubliés.
- **Fiabilité (critique)** : les notifications sont planifiées sur une fenêtre glissante (p. ex. 7 jours) et replanifiées au lancement de l'app, après redémarrage du téléphone, après chaque modification de planning et après chaque action. L'accueil (onboarding) demande l'autorisation des notifications et des alarmes exactes, et explique comment exclure l'app de l'optimisation de batterie. Si une autorisation manque, un **bandeau visible** le signale dans l'app (anti-objectif : un rappel qui échoue en silence). Sur **Samsung**, l'accueil guide aussi l'utilisateur pour retirer l'app des « applis en veille » et des « applis en veille prolongée », et pour régler la batterie sur « Non restreinte ».

### 5.4 Ajout d'un produit
Trois entrées, du plus rapide au plus lent :

1. **Scan**, par la caméra :
   - **Data Matrix d'une boîte de médicament** (GS1) : `(01)` GTIN-14 → CIP13 = 13 derniers chiffres ; `(17)` date de péremption AAMMJJ ; `(10)` numéro de lot ; `(21)` numéro de série (ignoré). L'ordre des champs peut varier, et le lot (longueur variable) est suivi du séparateur `<GS>`. On recherche le CIP13 dans la BDPM. Le lot et la péremption sont **mémorisés** en V1 (utilisés en V2 par l'armoire et les rappels).
   - **Code-barres EAN-13** : s'il commence par `3400`, c'est un CIP13 → BDPM. Sinon → Open Food Facts. Si rien n'est trouvé → saisie manuelle préremplie avec le code.
2. **Recherche texte** dans la BDPM (recherche plein texte, résultats au fil de la frappe, hors ligne).
3. **Saisie manuelle rapide** : nom (obligatoire), forme (gélule, comprimé, gouttes, poudre…), unités par boîte (optionnel). Objectif : moins de 15 secondes.

Fiche produit : nom, source (BDPM / Open Food Facts / manuel), forme, dosage, unités par boîte, code-barres, photo (V2).

### 5.5 Stock
- Le stock est compté en **unités de prise** (gélules, comprimés…).
- **Scanner une nouvelle boîte** d'un produit suivi propose « +30 » ; le nombre d'unités vient du libellé de présentation BDPM (ex. « plaquette(s) … de 30 comprimé(s) »), extrait automatiquement et **toujours confirmé ou modifiable** par l'utilisateur. Pour Open Food Facts ou un produit manuel : saisi par l'utilisateur.
- Chaque « Pris » décrémente le stock de la dose.
- **Formes non comptables** (gouttes, ml, poudre, cuillère…) : l'utilisateur indique une fois le **nombre de prises par flacon ou contenant**, et le stock se compte alors en prises (choix de conception). Sans cette information, pas de suivi de stock pour ce produit. L'unité de dose et l'unité de stock peuvent donc différer dans le modèle.
- Le stock est facultatif : un produit sans stock renseigné n'affiche pas de stock.
- Pour un traitement « si besoin », l'alerte en jours de stock n'est pas calculée ; seule une alerte « dernière boîte entamée » s'applique, si un stock est renseigné.
- Alerte quand il reste **≤ 7 jours** de prises (choix de conception, réglable), affichée dans l'app et une fois en notification.

### 5.6 Ressenti quotidien
- Trois notes de 1 à 5 : **Énergie, Sommeil, Humeur**, plus une note libre optionnelle. Objectif : 10 secondes.
- Proposé dans l'app après la première validation de la journée, puis présent sur l'accueil tant qu'il n'est pas rempli. Pas de notification dédiée en V1 (choix de conception, pour ne pas multiplier les rappels).
- Un seul ressenti par jour, modifiable le jour même.
- V1 : historique simple (liste ou mini-courbes). Les corrélations avec les traitements arrivent en V2.

### 5.7 Séries
- Une **journée réussie** = toutes les prises prévues sont « Pris » ou « Sauté ». Une prise **Sautée est volontaire et ne casse pas la série** ; seule une prise **Oubliée** la casse (choix de conception : l'app lutte contre l'oubli, pas contre un choix).
- Une journée sans prise prévue ne casse pas la série. Les traitements « si besoin » n'entrent pas dans les séries.
- Affichage : série en cours et meilleure série, sans message culpabilisant.

### 5.8 Sauvegarde
- **Sauvegarde automatique d'Android activée** (validé) : l'historique suit l'utilisateur sur un nouveau téléphone. La base doit pouvoir être restaurée proprement (pas de fichier en cours d'écriture pendant la sauvegarde, cache Open Food Facts et base BDPM exclus de la sauvegarde).
- **Export/import d'un fichier** (JSON) depuis les réglages, en complément (anti-objectif : perte d'historique).
- Migrations de schéma de base testées.

### 5.9 À propos et mentions
- Sources affichées : « Base de données publique des médicaments — mise à jour du JJ/MM/AAAA », « Données Open Food Facts (ODbL) ».
- Mention claire : « Medocdoc n'est pas un dispositif médical et ne remplace pas l'avis d'un professionnel de santé. »

## 6. Écrans (esquisse fonctionnelle, pas le style)

```
┌──────────────────────────────┐
│ Lundi 7 déc.      🔥 12 jours │
│ ── Réveil · 08:00 ──────────  │
│  ✓ Vitamine D3   1 gélule     │
│  ○ Magnésium     2 comprimés  │
│ ── Soir · 19:30 ────────────  │
│  ○ Oméga-3       1 capsule    │
│                               │
│ Comment tu te sens ?          │
│ Énergie ●●●○○  Sommeil ●●●●○  │
│ Humeur  ●●●○○       [Valider] │
│                               │
│ ⚠ Magnésium : 5 jours de stock│
├──────────────────────────────┤
│ Aujourd'hui  Produits  (+)  Suivi │
└──────────────────────────────┘
```
- **Aujourd'hui** : timeline par moments, ressenti du jour, alertes (stock, autorisation manquante).
- **Produits** : liste, fiche produit, traitement, stock.
- **(+)** : scanner / rechercher / saisir.
- **Suivi** : séries, historique des prises, historique du ressenti.
- **Réglages** : moments, relances, seuil de stock, sauvegarde, à propos.
- Accueil au premier lancement : autorisations (notifications, alarmes exactes, batterie), moments par défaut, premier produit.

**Direction visuelle** : premium, avec du mouvement soigné. Elle est **choisie dans une étape dédiée avant de coder l'interface** : 2 ou 3 directions, appuyées sur des références d'apps réelles, avec des maquettes à valider. Le plan d'implémentation doit faire passer la logique (données, rappels, scan) avant la mise en forme.

## 7. Données et pipeline

### 7.1 BDPM (médicaments)
- Fichiers utilisés : `CIS_bdpm.txt` (spécialités), `CIS_CIP_bdpm.txt` (présentations, CIP13, libellé de boîte), `CIS_COMPO_bdpm.txt` (composition), `CIS_GENER_bdpm.txt` (groupes génériques, utilisés en V2).
- Format : TSV sans en-tête. **Encodage à vérifier fichier par fichier** : en lecture, `CIS_CIP_bdpm.txt` semble en UTF-8 alors que les autres semblent en Latin-1. Le script doit le détecter.
- **GitHub Action mensuelle** : télécharger les fichiers, les convertir en SQLite avec un index plein texte (noms + substances), puis publier le fichier dans une GitHub Release avec la date de mise à jour de la source.
- L'app **embarque** la dernière version au moment de la compilation. Elle vérifie une nouvelle version au plus une fois par semaine si le réseau est disponible, la télécharge et la remplace de façon atomique (l'ancienne reste utilisable en cas d'échec).
- ⚠️ **Risque connu** : la BDPM devient « Info Médicament » en janvier 2027 et le format ou l'URL peuvent changer. La copie embarquée garantit que l'app continue de fonctionner ; le script devra être adapté.
- Licence : réutilisation libre, à condition de citer la source et la date de mise à jour et de ne pas altérer les données.

### 7.2 Open Food Facts (compléments)
- Appel par code-barres (`GET /api/v2/product/{code}`) avec un User-Agent du type `Medocdoc/<version> (<contact du dépôt>)` : on n'y met **pas d'adresse e-mail personnelle**, on pointe vers l'URL du dépôt GitHub.
- Limite : 100 requêtes/min par utilisateur. Largement suffisant ici.
- Réponse mise en cache localement. Licence ODbL : mention dans l'app.
- Couverture des compléments incomplète, d'où la saisie manuelle comme filet de sécurité de premier plan.

### 7.3 Modèle de données local (indicatif)
- `Moment` (id, nom, heure, ordre)
- `Product` (id, source, nom, forme, dosage, unités par boîte, cip13/gtin, cis, données brutes de la source)
- `Product` porte aussi `prises_par_contenant` (optionnel, pour les formes non comptables).
- `Regimen` (id, product_id, dose_quantité, dose_unité, moments, règle de rythme = quotidien / jours de semaine / tous les N jours / si besoin, début, fin, note, actif)
- `IntakeEvent` (id, regimen_id, date_prévue et moment_id **optionnels** — vides pour une prise « si besoin » —, statut = pris/sauté/oublié, heure_réelle)
- `StockEvent` (id, product_id, delta, raison = scan_boîte/prise/correction, lot, péremption, date)
- `DailyCheckIn` (date, énergie, sommeil, humeur, note)
- Le stock courant et les séries sont **calculés** à partir des événements, et non stockés en double.

## 8. Qualité et vérification

- **Tests unitaires obligatoires** : analyse du Data Matrix GS1 (champs dans le désordre, séparateur `<GS>`, cas réels du jeu de test France MVO), extraction des unités du libellé de boîte, calcul des prises du jour, statut Oublié, séries, stock, planification des notifications (fenêtre glissante, replanification).
- Test du script BDPM sur un extrait réel des fichiers.
- Tests de migration du schéma.
- Faux timers dans les tests, jamais de longs timers réels.
- Avant de déclarer terminé : toute la suite de tests et `flutter analyze` au vert, chiffres à l'appui.
- Test manuel sur le téléphone de l'utilisateur (Samsung) : rappel reçu app fermée, après redémarrage, après une nuit sans utiliser le téléphone, et action « Tout pris » depuis la notification. Restauration depuis la sauvegarde Android.
- Tests du calcul des rythmes : tous les N jours (passage de mois, changement d'heure), si besoin.

## 9. Feuille de route après la V1

- **V2** : cures avec bilan · corrélations entre traitements et ressenti · armoire à pharmacie et alertes de péremption (avec lot et date déjà mémorisés) · génériques reconnus (`CIS_GENER`) · alertes de rappel de produits (RappelConso par code-barres, catégorie « aliments diététiques et nutrition » ; limite : seuls les produits avec code-barres y figurent, pas les médicaments) · photo du produit comme icône.
- **V3** : lecture de l'étiquette par OCR sur le téléphone · contribution à Open Food Facts (optionnelle, avec le compte de l'utilisateur).
- **Projet à part** : total réel des apports et dépassements, alerte de doublon de nutriments, conseils de moment de prise sourcés (idées 5, 6, 11). Ils demandent une base de nutriments et de valeurs de référence construite et sourcée à la main.

## 10. Laissé au constructeur

- Choix exacts des paquets Flutter (notifications locales, scan, widget, SQLite + recherche plein texte, gestion d'état), **vérifiés dans leur documentation à jour** au moment du plan.
- Identifiant de package Android, SDK minimum, structure des dossiers.
- Licence du code du dépôt (MIT proposée).
- Détails du format d'export JSON.

## 11. Choix de conception faits sans validation explicite (à relire)

- Interface en français uniquement.
- Moments par défaut et leurs heures.
- Notification regroupée par moment, relance unique à 30 min, report de 15 min.
- Une prise sautée ne casse pas la série.
- Seuil de stock à 7 jours.
- Ressenti sans notification dédiée en V1.
- Export/import JSON en V1, pour éviter les pertes de données.
- Rythmes « tous les N jours » et « si besoin » dès la V1.
- Stock des formes non comptables compté en prises, via le nombre de prises par contenant.
- Écran de diagnostic dans l'app (à cause de l'absence d'ADB).
- Une seule clé de signature pour tous les APK de test (mise à jour sans perte de données).
