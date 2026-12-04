# Musichi.

Lecteur de musique hors ligne pour iPhone (pensé pour l'iPhone Duo, écran fermé et ouvert).

- Ta musique reste sur ton téléphone : import depuis l'app Fichiers (MP3, M4A, WAV…)
- Chaque morceau colore l'écran avec les couleurs de sa pochette
- Pochette à balayer pour changer de morceau, double-tap pour les favoris
- Forme d'onde réelle du morceau, à glisser pour avancer
- Bibliothèque à tirer vers le haut : récents, artistes, favoris, playlists
- Transitions mixées entre les morceaux, répétition de la liste par défaut
- Fonctionne sans internet une fois installée

## Installation

1. Ouvrir https://dihe91.github.io/Musichi/ dans Safari
2. Partager → Sur l'écran d'accueil
3. Lancer une première fois avec internet

## Fichiers

- `index.html` : toute l'app
- `sw.js` : mise en cache pour le hors ligne
- `manifest.webmanifest`, `icon-*.png` : installation sur l'écran d'accueil
- `jsmediatags.min.js` : lecture des titres et pochettes dans les fichiers audio
- `unbounded-*.woff2` : police des titres
