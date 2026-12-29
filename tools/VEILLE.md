# Veille des versions

[Rapports GitHub Actions](https://github.com/Darknior/Bato-Minecraft/actions/workflows/pack-watch.yml) · [Notifications](https://github.com/settings/notifications)

La tâche quotidienne de 06 h 17 UTC et le bouton **Run workflow** lisent des métadonnées publiques. Le rapport compare les références validées aux versions stables des éditeurs, même sans changement de Minecraft. Il indique les déclarations de compatibilité Fabric ou des packs de ressources pour le jeu actuel et pour la dernière version Mojang. Une déclaration ne remplace pas un essai en jeu. Les produits réservés aux abonnés restent hors périmètre.

Une nouvelle publication ou une source indisponible produit une alerte via un échec GitHub Actions. Activer les courriels Actions pour les exécutions échouées. Le cache limite les rappels identiques tant que GitHub conserve son entrée. Le résumé reste disponible sur chaque exécution. Vérifier la planification en cas d’inactivité prolongée du dépôt public.

Pour examiner une alerte, lire la colonne des tests puis vérifier les trois dérivés multijoueurs ensemble. Après validation, actualiser la recette de distribution et les identifiants de référence dans `tools/pack-watch.json`. Les identifiants Modrinth désignent des publications précises. Ne jamais remplacer automatiquement les JAR personnalisés par les versions amont.

En local, lancer `python3 tools/watch_pack.py`. Le code de sortie vaut 1 si une intervention est nécessaire. Cette tâche n’installe rien et ne crée aucune publication.
