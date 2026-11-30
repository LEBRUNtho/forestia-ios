# Forestia sur iOS

**Les trois jeux Forestia de Daddyoak (1998-2002), jouables sur iPhone et iPad, en plein écran et au doigt.**
Version bêta.

| | Jeu | App |
|---|---|---|
| 1 | Forestia (1998) | Forestia |
| 2 | Forestia Junior (1999) | Forestia Jr |
| 3 | Forestia : Révoltozoo (2002) | Révoltozoo |

## Ce que ça apporte

- Les jeux d'origine, complets, qui tournent nativement sur iPhone et iPad récents (pas d'émulation Windows).
- Des contrôles pensés pour le doigt : toucher pour cliquer, glisser pour déplacer, et un petit coup de pouce quand
  le doigt tombe juste à côté d'un objet.
- L'image recadrée sur ce qui compte à chaque écran, agrandie au maximum.
- Le clavier de l'iPhone qui s'ouvre pour écrire son prénom, et pour les jeux qui se jouent au clavier, un pavé
  directionnel et des boutons à l'écran (on peut en tenir plusieurs à la fois).
- Les objets que le jeu fait prendre en deux clics peuvent aussi se glisser d'un seul geste, et les toutes petites
  cibles se touchent plus facilement.
- Le bouton Imprimer des jeux ouvre la fenêtre d'impression d'iOS, d'où l'on peut aussi enregistrer l'image.
- Les iPhone pliants sont gérés, plié comme déplié.
- Une reprise instantanée : en quittant l'app, le jeu reste en pause en arrière-plan (comme un lecteur de musique,
  sans couper la vôtre) au lieu d'être fermé par iOS. Et si iOS la ferme quand même, la partie est sauvegardée et
  l'app repart directement dessus.
- Des sauvegardes visibles dans l'app Fichiers.
- Les sons, musiques et vidéos que les ordinateurs d'aujourd'hui ne savent plus lire sont convertis pendant la
  préparation.

## Installation

Il faut **votre propre CD du jeu** (ou son image) : les jeux ne sont pas fournis ici.

1. Téléchargez le **préparateur** dans la [dernière version](../../releases) et dézippez-le.
2. Installez [Python 3](https://www.python.org/downloads/) si vous ne l'avez pas (la version 3.12 de préférence :
   voir plus bas pour les musiques de Junior).
3. Lancez le préparateur en double-cliquant sur le fichier de votre système (macOS, Windows ou Linux), glissez
   l'image de votre CD dans la fenêtre, appuyez sur Entrée. Pour Révoltozoo, qui tient sur deux CD, il demande
   ensuite le second.
   Sur macOS, la première fois, le Mac refuse d'ouvrir le lanceur (il ne vient pas de l'App Store) : ouvrez
   Réglages Système > Confidentialité et sécurité, tout en bas, et cliquez sur « Ouvrir quand même ».
4. Quelques secondes à quelques minutes plus tard, l'application `.ipa` est dans le dossier `apps`.
5. Installez-la avec votre outil de sideloading habituel (Feather, AltStore, Sideloadly...).

Le préparateur reconnaît le jeu tout seul et accepte une image `.iso`, une image brute `.bin` ou `.img` (ou son
`.cue` / `.ccd`), une archive `.7z` ou `.zip` qui la contient, ou le dossier du CD. Une archive `.rar` doit d'abord
être dépliée.

## Bêta : ce qu'il faut savoir

- Les jeux sont rejoués par des parcours automatiques sur Mac et au simulateur d'iPad : Révoltozoo jusqu'à son
  générique, Forestia Junior activité par activité, Forestia chapitre par chapitre (sauf la sirène, jouée seulement
  sur son premier niveau). Les essais sur de vrais iPhone et iPad restent peu nombreux : des surprises sont possibles.
- La sirène de Forestia est un jeu d'action d'époque, laissé tel quel : il reste difficile.
- Le préparateur a été vérifié sur macOS ; les lanceurs Windows et Linux restent à éprouver.
- Les musiques de Forestia Junior sont rejouées avec une banque de sons libre (Roland SC-55, celle de ScummVM),
  proche du synthétiseur de QuickTime d'époque. L'outil qui les joue n'existe pas encore pour Python 3.13 et plus,
  ni pour Windows sur processeur ARM : dans ce cas le jeu marche, mais ses musiques sont muettes. Avec Python 3.12,
  pas de souci.
- Révoltozoo n'avait pas ses polices sur le CD : les textes s'affichent dans une police proche.

Un souci, une idée ? Ouvrez une *issue* en précisant le jeu, votre appareil et ce qui s'est passé.

## Pour les curieux

Le dossier `sources/` contient de quoi reconstruire les applications sur un Mac : les modifications apportées à
[ScummVM](https://www.scummvm.org) (moteur Director) et le script de construction. Le mode d'emploi est dans
[`sources/LISEZMOI.md`](sources/LISEZMOI.md).

## D'où ça vient

Petit projet perso : ces jeux ne tournaient plus nulle part, alors je m'amuse avec une IA (Claude) à les faire
revivre sur iPhone et iPad, comme je l'ai fait pour [l'oncle Ernest](https://github.com/LEBRUNtho/oncle-ernest-ios).
Rien de professionnel, aucune prétention.

## Droits

Les jeux, leurs personnages, images, musiques, voix et textes appartiennent à leurs ayants droit : le studio
Daddyoak, leurs éditeurs (LaserMedia, Emme) et leurs successeurs. Ce projet n'a aucun lien avec eux, n'est pas
officiel, ne fournit aucun fichier des jeux et ne rapporte rien à personne.

Si vous êtes ayant droit et que quelque chose ici vous gêne, ouvrez une *issue* : le contenu concerné sera retiré
rapidement, sans discussion.

Merci à toute l'équipe de Daddyoak pour ces jeux.

## Licence

Les applications et les modifications de ScummVM sont sous licence GPL version 3 ou ultérieure (voir `LICENSE`),
comme ScummVM, projet indépendant qui n'a rien à voir avec ce portage. La banque de sons Roland SC-55
(`preparateur/soundfont`) vient de ScummVM et est elle aussi sous GPL version 3.
