# Coop Iris expérimentale pour Minecraft Java 26.3

Dépôts voisins de minecraft-lab-batocera

- CouchcraftOmega, branche codex/iris-split-screen, 1e65c8f (Omega 0.2.0)
- Iris, branche codex/couchcraft-views, ffea550 (Iris 1.12.3)

Depuis un dossier de travail vide, préparer shared/ avec les JAR du client et ses bibliothèques selon java.template, original/omega.jar et original/iris.jar avec les versions Fabric de référence, et annotations.jar (JetBrains 26.0.2). Lancer `bash /chemin/vers/minecraft-lab-batocera/tools/iris/build.sh` avec JDK 27 et Python 3. Ce prototype remplace les classes compilées pour Java 25 dans deux copies des JAR de référence. Utiliser uniquement la paire ainsi produite. Aucune publication automatique.

Le choix 3 apparaît en présence de iris-coop/READY. Il utilise le lien iris-coop/saves vers les mondes communs de Ports et Minecraft Lab, les textures vanilla, Fabric API 0.170.0, Sodium 0.9.4 et Complementary Unbound 5.10.1. Les mises à jour du menu laissent ce profil intact. Renommer READY pour le masquer. Pour restaurer le menu précédent, jeu fermé, recopier menu.py et launch.py depuis backups/before-iris-coop.

Le moteur sélectionne le rendu selon le joueur et la dimension. Les états de caméra suivent les changements de contexte. Les réglages du pack et certains états globaux du moteur restent communs. Tester les changements de dimension, les départs et les longues sessions en mouvement avant une PR. Ajouter les invités un par un, la connexion simultanée de deux invités peut échouer avec Fabric.

## Mesures sur RX 9070 XT

Vulkan, écran virtuel 1920 × 1080, VSync désactivée, FPS libres, distance 12 et simulation 8, profil HIGH, monde enneigé fixe. Ajouter au lancement JVM de la copie de test `-Dcouchcraft.autoGuests=2 -Dcouchcraft.measurePlayers=3` pour trois joueurs. Adapter les valeurs à N-1 et N. Entrer dans le monde, attendre 12 s de chauffe et 20 s de mesure. Le compositeur mesure la cadence des images assemblées. Le 1 % bas est l'inverse de la moyenne des durées du centième le plus lent.

| Joueurs | FPS | 1 % bas | Pic VRAM globale en Mio |
|---|---:|---:|---:|
| 2 | 362.24 | 161.29 | 2011 |
| 3 | 220.25 | 109.14 | 2781 |
| 4 | 155.73 | 84.56 | 3038 |

Le profil jouable réactive VSync et fixe la limite à 120. Aucun essai avec quatre manettes physiques. Avertissement de Complementary pour BIOME_ICE_CAVES. Sur la référence Visual Brilliance à quatre, échec de l'effet minecraft:end_of_frame, donc comparaison non fiable.
