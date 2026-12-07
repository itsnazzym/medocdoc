# Medocdoc

Application Android personnelle de rappels pour vitamines, compléments et médicaments : programmation des prises, notifications, scan de codes-barres, widget d'accueil.

> **Avertissement :** Medocdoc n'est pas un dispositif médical et ne remplace pas l'avis d'un professionnel de santé.

## Sources de données

- **Base de données publique des médicaments** (ANSM / BDPM) : réutilisation libre, sous réserve de citer la source et la date des données.
- **Open Food Facts** : données sous licence ODbL.

## Compilation

Flutter est requis. Un APK `release` doit être signé avec la clé décrite dans `android/key.properties` (non versionné, le build échoue sans lui).

```
flutter build apk --release --dart-define=GITHUB_REPO=owner/name
```

`GITHUB_REPO` (`owner/name`) indique le dépôt GitHub utilisé par l'application ; il peut être omis.

## APK de test

```
pwsh tool/release_test_apk.ps1 [-GithubRepo owner/name]
```

Le script compile un APK `release` arm64 signé, l'envoie sur Gofile et affiche l'URL de la page de téléchargement. Si Gofile exige un jeton, définir `GOFILE_TOKEN` dans l'environnement (jamais dans le dépôt).

## Licence

MIT, voir [LICENSE](LICENSE).
