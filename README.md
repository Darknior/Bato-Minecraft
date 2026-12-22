# Minecraft Lab for Batocera

**[Couchcraft Omega with Iris](https://github.com/Darknior/CouchcraftOmega)** · [Multi-view Iris](https://github.com/Darknior/Iris) · [Benchmark data and graphs](docs/benchmarks/README.md)

This repository contains the Batocera launcher, build tools and [Sodium terrain patch](tools/sodium/README.md) for the four-player fork. Minecraft, player worlds and shader packs are distributed separately. The launcher expects an existing installation. For the history of the project, see [Couchcraft](https://github.com/zortos293/Couchcraft) and [Couchcraft Omega](https://github.com/Vasissualiyp/CouchcraftOmega).

![Four-player terrain benchmarks](docs/benchmarks/terrain.png)

The [experimental shadow branch](https://github.com/Darknior/minecraft-lab-batocera/tree/codex/terrain-shadows/docs/benchmarks) records why we kept independent shadows. The short stress test fell from 53.19 to 44.24 FPS.

## Utilisation sur Batocera

Le mode Coop Iris utilise les versions adaptées de Couchcraft Omega et d’Iris. Le partage de géométrie concerne uniquement le calcul de certaines sections opaques. Chaque joueur conserve ses propres ombres.


## Jouer

Dans Windows → SSD → Minecraft Lab, le menu de la bouteille démarre Java nativement via la directive ENV de autorun.cmd. Le port Minecraft d'origine conserve son installation. Le dossier de travail des scripts est drive_c/Minecraft. Les trois modes utilisent saves → ../worlds. Sur Batocera, worlds pointe vers /userdata/saves/minecraft/saves, commun au port Thomsonite. Un dossier worlds local reste accepté sur une installation autonome. Sauvegarder le contenu réel avant de déplacer la bouteille.

- Solo charge Iris, Complementary Unbound et Controlify. Le rendu utilise les textures Vanilla.
- Coop locale charge Couchcraft Omega et Visual Brilliance. SELECT attribue une manette à J1. START permet de rejoindre la partie à J2, J3 et J4. Les deux modes utilisent Sodium et Fabric API.
- HOTKEY + START sur une seule manette demande la fermeture de la fenêtre Java. Le lanceur attend la sauvegarde. Il peut demander l'arrêt normal de Java si la fenêtre ne répond pas. Le gestionnaire relit les périphériques à la reconnexion, sans les monopoliser.
- Le réglage Batocera propre au jeu est windows["Minecraft Lab.wine"].force_mouse=1. Le lanceur affiche le pointeur en solo et masque le pointeur système pour la coop avec manette, où Omega dessine les curseurs.

## Versions et mises à jour

La recherche se fait en arrière-plan à chaque ouverture du menu. Pour jouer hors connexion, lancer directement un mode. La recherche au démarrage peut être désactivée sur la troisième ligne de la page des versions. La première ligne relance le contrôle à la demande. Une source inaccessible est indiquée comme non vérifiée.

Si des versions plus récentes sont disponibles, sélectionner LANCER pour les installer ensemble, ou ANNULER pour garder les versions actuelles. Dans la page des versions, choisir Tout mettre à jour ou sélectionner directement une ligne de composant puis confirmer. Les numéros affichés sont relus après installation. Attendre la fin de l'opération avant de couper le courant.

Le gestionnaire suit les versions stables de Sodium, Iris, Controlify, YACL, Fabric API, Complementary Unbound et Visual Brilliance sur Modrinth, et de Couchcraft Omega sur GitHub. Le socle Minecraft 26.3, Java 25 et Fabric Loader 0.20.1 reste fixe. Changer ce socle nécessiterait de revalider les mondes, le lancement et les mods ensemble.

Avant l'installation, le gestionnaire vérifie les empreintes des archives publiées, leur contenu, les versions et les dépendances déclarées des mods gérés pour chaque mode. Une incompatibilité ou un correctif impossible à reproduire interrompt le lot. La compatibilité graphique en jeu reste à tester après chaque nouvelle version. Si nécessaire, installer des composants indépendants séparément.

## Correctifs locaux à conserver

1. Couchcraft Omega 0.2.0 dessine le pointeur interne de J1 dès qu'une manette lui est affectée. Le changement de condition dans CouchHud reprend le principe utilisé dans le port de Thomson. La classe est vérifiée par empreinte avant adaptation.
2. Le pack coop Visual Brilliance 1.0.1 fournit systématiquement les variables du brouillard dans les deux shaders de terrain de Sodium 0.9.4. Sans cela le terrain échoue à la compilation sur Vulkan et OpenGL.
3. En coop, la passe finale envoie directement l'image composée à la sortie, sans mélanger les images des caméras successives. La lumière, les reflets et l'eau sont conservés. Le pack solo n'est pas modifié.
4. Si la structure d'un nouveau fichier ne correspond plus, examiner la différence et tester sur une copie avant d'adapter updates.py. Le script historique backups/coop-cursor-taa/apply.py documente la première adaptation. Le gestionnaire est autonome et n'appelle pas ce script.

## Restaurer

« Restaurer la version précédente » annule le dernier lot installé. Une nouvelle restauration permet d'inverser cette action. Les anciennes archives restent dans backups/updates. Les références aux packs dans les réglages suivent les nouveaux noms. Les mondes et les profils de joueurs restent en place. Si une transaction est interrompue, relancer le menu pour récupérer l'état antérieur. Les traces se trouvent dans logs/updates.log.

La référence complète v1.0 est dans .lab-backups/Minecraft-Lab-v1.0.tar à la racine de Minecraft Lab.wine. Cette archive privée comprend les mondes au moment de la sauvegarde. Vérifier SHA256SUMS dans ce dossier avec sha256sum -c SHA256SUMS. Pour revenir à la v1.0 complète, jeu fermé, extraire l'archive dans un dossier vide hors des ROMs, puis préserver séparément les mondes récents avant tout échange des deux installations. Ne jamais extraire directement sur la partie active. Cette sauvegarde locale ne protège pas contre la panne du SSD.

## Développement

Le dépôt Git contient uniquement les scripts et la documentation. Le tag v1.0 correspond aux scripts initiaux. Pour vérifier le gestionnaire, utiliser python3 -m unittest -v test_updates avec Python et packaging. Les tests travaillent dans des dossiers temporaires. Ne pas publier les fichiers privés de la bouteille, les archives, les mondes ou les journaux.

See the [TV capture protocol](docs/capture.md) before recording Minecraft Lab.
