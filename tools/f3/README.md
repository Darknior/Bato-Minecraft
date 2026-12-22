# Compteur Minecraft Lab 26.3

F3 passe du compteur compact au diagnostic habituel, puis le masque. Le temps moyen affiché est 1000 / FPS. Couchcraft permet de désactiver ce cycle avec Compact F3. Le solo Controlify ne charge que l'extension lab-f3.jar. Les raccourcis HOTKEY + SELECT et HOTKEY + START sont gérés dans hotkey.py sur Batocera. La bouteille sélectionne le périphérique AMD 1002:7550 pour lire la charge et la mémoire globales. La branche Couchcraft codex/compact-f3-pr est indépendante des changements Iris.

Pour reconstruire avec le JDK 27, utiliser un dossier vide avec shared/ (bibliothèques et client selon java.template), original/omega.jar (0.2.0), coop-base.jar (Omega 0.2.0 avec correction du curseur) et iris-coop-base.jar (Omega expérimental avant compteur). Exécuter bash /chemin/tools/f3/build.sh /chemin/CouchcraftOmega depuis ce dossier. Utiliser codex/progressive-joins pour reconstruire les trois profils. Une mise à jour d'Omega doit réintégrer ces classes après validation de la compatibilité.

Pour revenir en arrière, fermer le jeu puis restaurer les fichiers de backups/before-compact-f3/ à la racine de Minecraft Lab, en conservant les sous-dossiers. Déplacer solo/mods/lab-f3.jar hors de mods. Aucun changement de monde requis.

En coop, le diagnostic complet et le viseur F3 sont réservés au premier joueur par défaut. Activer « Diagnostic par joueur » dans les paramètres de Couchcraft pour les afficher dans toutes les vues. Le réglage debugPerPlayer est enregistré dans config/couchcraft.json pour chaque mode coop. Le compteur compact reste unique dans les deux cas.

Le curseur Champ de vision de Minecraft utilise une valeur par profil invité (30 à 110 degrés) dans config/couchcraft-profiles.json. Chaque profil sans valeur hérite du champ de vision de l’hôte à sa première connexion. J1 conserve le réglage de options.txt. Les modes coop et iris-coop conservent leurs listes de profils distinctes. Le code de la branche codex/profile-fov remplace codex/compact-f3 pour les compilations intégrant ce réglage.

## Performances de la coop

Les deux JAR d’Omega contiennent les extensions pour Sodium 0.9.4. La version avec Iris utilise également les appels locaux de reconstruction pour une vue invitée dans la même dimension. Vérifier les signatures de ChunkBuilder, ChunkJobQueue et des deux appels Iris avant chaque montée de version.

Le nombre de tâches concurrentes par vue suit la capacité choisie par Sodium divisée par le nombre de vues, arrondie au plus proche et avec un minimum de un. Les autres travailleurs attendent sans retenir de tâche. Le journal indique « active terrain workers per view » à chaque changement. Les lignes « Started 10 worker threads » comptent aussi les travailleurs en attente. L’affichage, la simulation et les shaders sont inchangés.

Pour revenir à la version précédente, jeu fermé, restaurer uniquement les deux JAR sous backups/before-coop-performance dans les mêmes chemins relatifs. Cette opération conserve les profils et les mondes.

## Progressive joins

Build from CouchcraftOmega `codex/progressive-joins` (753217f).
Install only the two coop outputs. Keep the existing solo mod.
See [upstream review notes](../../docs/upstream.md) for branch boundaries and tests.
To roll back with the game closed, restore both JARs from
`drive_c/Minecraft/backups/before-progressive-joins/` to the same relative
locations under `drive_c/Minecraft/`. Leave options, profiles and saves intact.
