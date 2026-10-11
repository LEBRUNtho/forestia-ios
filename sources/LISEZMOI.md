# Reconstruire les applications

Pour simplement jouer, le **préparateur** (dossier `preparateur/` et page des versions) suffit : il ajoute les
fichiers de votre CD à une application déjà construite. Ce dossier sert à ceux qui veulent refaire le moteur.

Il faut un Mac (Apple Silicon), Xcode complet, Homebrew et CMake. Le moteur part de cet état de ScummVM :

```
commit be8894515085e26aa3392d76ef66a968ba104dca   (https://github.com/scummvm/scummvm)
```

`tools/scummvm-director-forestia.patch` contient toutes les modifications du moteur Director (celles faites pour
les jeux 4 et 5 de [l'oncle Ernest](https://github.com/LEBRUNtho/oncle-ernest-ios), puis celles des trois Forestia).

```
git clone https://github.com/scummvm/scummvm.git ~/forestia-build/scummvm
cd ~/forestia-build/scummvm
git checkout be8894515085e26aa3392d76ef66a968ba104dca
git apply chemin/vers/sources/tools/scummvm-director-forestia.patch
```

1. `tools/build-freetype-ios.sh` : compile FreeType pour iOS (textes nets et accentués), une fois pour toutes.
2. Préparer le dossier de chaque jeu avec le préparateur, option `--dossier` (il convertit au passage les sons et
   les vidéos que ScummVM ne lit pas) :
   ```
   python3 preparateur/preparer.py Forestia.cue --dossier ~/forestia-build/game1
   python3 preparateur/preparer.py Junior.iso --dossier ~/forestia-build/game2
   python3 preparateur/preparer.py CD1.cue CD2.cue --dossier ~/forestia-build/game3
   ```
3. `tools/build-ios.sh forestia|junior|revoltozoo ipa` : construit l'application iPhone dans `releases/`
   (`sim` ou `simrun` pour le simulateur).

## Signature

Sans réglage, les applications sortent non signées : votre outil de sideloading s'en charge. Pour signer soi-même,
créer `~/.config/oncle-ernest/signature.sh` qui définit `SIGN_IDENTITY`, `SIGN_TEAM`, `SIGN_PROFILE` et
`BUNDLE_PREFIX` (voir l'en-tête de `build-ios.sh`).
