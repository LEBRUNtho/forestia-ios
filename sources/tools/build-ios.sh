#!/bin/zsh
# Construit l'application iPhone d'un des trois Forestia : ScummVM patché (moteur Director seul, copie ~/forestia-build/scummvm)
# + données du jeu embarquées ($WORK/game1, game2, game3 : préparées par preparateur/preparer.py --dossier). Noms d'apps PROVISOIRES (titres des jeux) : le choix final revient au mainteneur.
# Usage : tools/build-ios.sh forestia|junior|revoltozoo [app|ipa|install|sim|simrun]
#   app       compile + paquet signé dans ~/forestia-build/build-ios/<App>.app
#   ipa       + releases/<App>-iOS.ipa (à installer avec Feather)
#   install   + installation directe sur l'iPhone branché (devicectl)
#   sim       version simulateur (sans fenêtre, son coupé, télécommande de test) installée sur « iPhone Forestia »
#   simrun    idem puis lancement
set -e
[ -f "$HOME/.config/oncle-ernest/signature.sh" ] && source "$HOME/.config/oncle-ernest/signature.sh"
BUNDLE_PREFIX=${BUNDLE_PREFIX:-com.example}
PROJ=${0:A:h:h}
WORK=${WORK:-$HOME/forestia-build}
JEU=${1:?forestia, junior ou revoltozoo}; MODE=${2:-app}
case $JEU in
  forestia) APPNAME=Forestia; DISPLAY="Forestia"; BUNDLE_ID="${BUNDLE_PREFIX}.forestia"; SRC=$WORK/game1
    EXCL=(--exclude '/_*' --exclude '/SETUP.*' --exclude '/DATA1.CAB' --exclude '/DATA.TAG' --exclude '/LAYOUT.BIN' --exclude '/OS.DAT' --exclude '/LANG.DAT'
          --exclude '/*.BMP' --exclude '/*.ICO' --exclude '/AUTORUN.INF' --exclude '/DADDY' --exclude '/LISEZMOI.TXT' --exclude '/FINDER.DAT');;
  junior) APPNAME=ForestiaJunior; DISPLAY="Forestia Jr"; BUNDLE_ID="${BUNDLE_PREFIX}.forestiajunior"; SRC=$WORK/game2
    EXCL=(--exclude '/DADDY' --exclude '/Quickt302' --exclude '/AUTORUN.INF'
          --exclude '/FJPC/_*' --exclude '/FJPC/[sS][eE][tT][uU][pP].*' --exclude '/FJPC/data1.cab' --exclude '/FJPC/DATA.TAG' --exclude '/FJPC/layout.bin'
          --exclude '/FJPC/os.dat' --exclude '/FJPC/lang.dat' --exclude '/FJPC/QT3Mix.dll' --exclude '/FJPC/LisezMoi.txt' --exclude '/FJPC/Forestia Junior.INI');;
  revoltozoo) APPNAME=Revoltozoo; DISPLAY="Révoltozoo"; BUNDLE_ID="${BUNDLE_PREFIX}.revoltozoo"; SRC=$WORK/game3
    # les deux CD fusionnés dans DATA ; vidéos et sons convertis par tools/convert_rz.sh
    EXCL=(--exclude '/INSTPC/_*' --exclude '/INSTPC/[sS][eE][tT][uU][pP].*' --exclude '/INSTPC/data1.cab' --exclude '/INSTPC/DATA.TAG'
          --exclude '/INSTPC/layout.bin' --exclude '/INSTPC/os.dat' --exclude '/INSTPC/lang.dat' --exclude '/INSTPC/LisezMoi.txt'
          --exclude '/DATA/*.bmp' --exclude '/DATA/*.ico');;
  *) echo "jeu inconnu : $JEU"; exit 1;;
esac

if [[ $MODE = sim* ]]; then SDKN=iphonesimulator; B=$WORK/build-iossim; MINV='-mios-simulator-version-min=15.0'
else SDKN=iphoneos; B=$WORK/build-ios; MINV='-miphoneos-version-min=15.0'; fi
SDK=$(xcrun --sdk $SDKN --show-sdk-path)
T=/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin
mkdir -p $B && cd $B
if [ ! -f config.mk ]; then
  echo "== Configuration iOS ($SDKN, Director seul, FreeType pour des textes nets et accentués)"
  # FreeType compilée pour iOS dans $WORK/freetype-ios/<sdk> (source officielle 2.13.3, sans zlib/png/harfbuzz)
  PKG_CONFIG_LIBDIR=$WORK/freetype-ios/$SDKN/lib/pkgconfig PKG_CONFIG_PATH= \
  CC="$T/clang -isysroot $SDK" CXX="$T/clang++ -isysroot $SDK" AR="$T/ar" RANLIB="$T/ranlib" STRIP="$T/strip" \
  ../scummvm/configure --host=ios7-arm64 --backend=ios7 --disable-all-engines --enable-engine=director \
    --disable-debug --enable-release --enable-static \
    --disable-mt32emu --disable-png --disable-jpeg --enable-freetype2 --disable-vorbis --disable-tremor --disable-flac \
    --disable-mad --disable-faad --disable-fluidsynth --disable-libcurl --disable-sdlnet --disable-theoradec --disable-vpx \
    --disable-gif --disable-fribidi --disable-readline --disable-tts --disable-cloud --disable-libunity --disable-discord \
    --disable-sparkle --disable-lua --disable-nasm --disable-opengl-game --disable-opengl-game-shaders > /tmp/forestia_ios_cfg.log
  sed -i '' "s/-miphoneos-version-min=7.1/$MINV/g" config.mk
fi
echo "== Compilation"
grep -q 'framework AVFoundation' config.mk || sed -i '' 's/-framework AudioToolbox/-framework AVFoundation -framework AudioToolbox/' config.mk
make -j$(sysctl -n hw.ncpu) > /tmp/forestia_ios_build.log 2>&1 || { grep -E " error" /tmp/forestia_ios_build.log | head; exit 1; }
make ios7bundle OSX_STATIC_LIBS="$WORK/freetype-ios/$SDKN/lib/libfreetype.a" > /tmp/forestia_ios_bundle.log 2>&1 || { tail -20 /tmp/forestia_ios_bundle.log; exit 1; }

echo "== Paquet $APPNAME.app"
APP=$B/$APPNAME.app
rm -rf $APP && cp -R $B/ScummVM.app $APP
rm -rf $APP/_CodeSignature
mkdir -p $APP/licences && mv $APP/COPYING* $APP/licences/ 2>/dev/null || true
PB=/usr/libexec/PlistBuddy
$PB -c "Set :CFBundleIdentifier $BUNDLE_ID" $APP/Info.plist
plutil -replace CFBundleDisplayName -string "$DISPLAY" $APP/Info.plist
$PB -c "Set :CFBundleName $APPNAME" $APP/Info.plist
for o in "" "~ipad"; do
  $PB -c "Delete :UISupportedInterfaceOrientations$o" $APP/Info.plist 2>/dev/null || true
  $PB -c "Add :UISupportedInterfaceOrientations$o array" $APP/Info.plist
  $PB -c "Add :UISupportedInterfaceOrientations$o:0 string UIInterfaceOrientationLandscapeLeft" $APP/Info.plist
  $PB -c "Add :UISupportedInterfaceOrientations$o:1 string UIInterfaceOrientationLandscapeRight" $APP/Info.plist
done
$PB -c "Set :UIRequiresFullScreen true" $APP/Info.plist 2>/dev/null || $PB -c "Add :UIRequiresFullScreen bool true" $APP/Info.plist
# lecteur audio d'arrière-plan : iOS ne ferme plus l'app quand on en sort (reprise instantanée)
$PB -c "Delete :UIBackgroundModes" $APP/Info.plist 2>/dev/null || true
$PB -c "Add :UIBackgroundModes array" $APP/Info.plist
$PB -c "Add :UIBackgroundModes:0 string audio" $APP/Info.plist
for key in UIStatusBarHidden UIViewControllerBasedStatusBarAppearance; do $PB -c "Delete :$key" $APP/Info.plist 2>/dev/null || true; done
$PB -c "Add :UIStatusBarHidden bool true" $APP/Info.plist
$PB -c "Add :UIViewControllerBasedStatusBarAppearance bool false" $APP/Info.plist
# écran de démarrage noir moderne (sinon mode compatibilité iPhone 5)
cp -R $PROJ/tools/launch/LaunchScreen.storyboardc $APP/
# iCloud évince parfois ce paquet (copie vide = app en mode compatibilité) : secours hors iCloud
[ -f $APP/LaunchScreen.storyboardc/Info.plist ] || { rm -rf $APP/LaunchScreen.storyboardc; cp -R $WORK/launch-local/LaunchScreen.storyboardc $APP/; }
[ -f $APP/LaunchScreen.storyboardc/Info.plist ] || { echo '!! écran de démarrage absent'; exit 1; }
rm -f $APP/LaunchImage*.png
for key in UILaunchImages UILaunchImages~ipad UILaunchImages~iphone UILaunchImageFile UILaunchImageFile~ipad UILaunchStoryboardName; do
  $PB -c "Delete :$key" $APP/Info.plist 2>/dev/null || true
done
$PB -c "Add :UILaunchStoryboardName string LaunchScreen" $APP/Info.plist
# sauvegardes visibles dans l'app Fichiers
for key in UIFileSharingEnabled LSSupportsOpeningDocumentsInPlace; do
  $PB -c "Delete :$key" $APP/Info.plist 2>/dev/null || true
  $PB -c "Add :$key bool true" $APP/Info.plist
done

# Données du jeu : dossier « game » détecté et lancé directement par ScummVM iOS (sans installeur Windows ni fichiers du CD inutiles)
# (AAAFORES.TXT / AABFORES.TXT sont les fichiers témoins du CD, cherchés par le jeu au démarrage : à garder)
mkdir -p $APP/game
rsync -a "${EXCL[@]}" $SRC/ $APP/game/
cp $PROJ/tools/scummvm-ios.ini $APP/scummvm.ini
# Révoltozoo (Director 8.5) : couleurs vraies ; agrandissement lissé seul (sans doublage des pixels avant)
[ $JEU = revoltozoo ] && printf "true_color=true\nscale_factor=1\n" >> $APP/scummvm.ini
if [[ $MODE = sim* ]]; then
  sed -i '' 's/^\[scummvm\]$/[scummvm]\
album_remote=true\
mute=true/' $APP/scummvm.ini
fi
[ -d $PROJ/tools/icon_$JEU ] && cp $PROJ/tools/icon_$JEU/AppIcon*.png $APP/ 2>/dev/null || true

echo "== Signature"
if [[ $MODE = sim* ]]; then
  codesign --force --sign - $APP >/dev/null 2>&1
  SIMNAME=${SIMNAME:-iPhone Forestia}; SIMTYPE=${SIMTYPE:-com.apple.CoreSimulator.SimDeviceType.iPhone-17-Pro}
  UDID=$(xcrun simctl list devices | awk -F'[()]' -v n="$SIMNAME" 'index($0,n" (") {print $2; exit}')
  if [ -z "$UDID" ]; then
    RT=$(xcrun simctl list runtimes | awk '/iOS/ {id=$NF} END {print id}')
    UDID=$(xcrun simctl create "$SIMNAME" $SIMTYPE $RT)
  fi
  xcrun simctl boot $UDID 2>/dev/null || true
  xcrun simctl uninstall $UDID $BUNDLE_ID 2>/dev/null || true
  xcrun simctl install $UDID $APP
  echo "Simulateur $UDID prêt"
  [ "$MODE" = simrun ] && xcrun simctl launch $UDID $BUNDLE_ID
  exit 0
fi
if [ -n "$SIGN_IDENTITY" ]; then
  security find-identity -v -p codesigning | grep -q "$SIGN_IDENTITY" || { echo "!! certificat absent du trousseau"; exit 1; }
  cp "$SIGN_PROFILE" $APP/embedded.mobileprovision
  cat > $B/ent.plist <<EOP
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>application-identifier</key><string>$SIGN_TEAM.$BUNDLE_ID</string>
  <key>com.apple.developer.team-identifier</key><string>$SIGN_TEAM</string>
  <key>get-task-allow</key><true/>
</dict></plist>
EOP
  codesign --force --sign "$SIGN_IDENTITY" --timestamp=none --entitlements $B/ent.plist $APP
else
  echo "   (pas de signature personnelle : app non signée, à signer avec un outil de sideloading)"
  rm -f $APP/embedded.mobileprovision
  codesign --force --sign - --timestamp=none $APP
fi
codesign --verify --verbose=1 $APP
echo "== App prête : $APP ($(du -sh $APP | cut -f1))"

if [ "$MODE" = ipa ] || [ "$MODE" = install ]; then
  STAGE=$(mktemp -d); mkdir -p $STAGE/Payload
  ditto --norsrc --noextattr $APP $STAGE/Payload/$APPNAME.app
  IPA=$PROJ/releases/$APPNAME-iOS.ipa; mkdir -p $PROJ/releases; rm -f $IPA
  (cd $STAGE && zip -qry -X $IPA Payload); rm -rf $STAGE
  echo "== IPA : $IPA ($(du -h $IPA | cut -f1))"
fi
if [ "$MODE" = install ]; then
  DEV=$(xcrun devicectl list devices 2>/dev/null | awk '/connected/ {print $3; exit}')
  [ -n "$DEV" ] || { echo "!! aucun iPhone branché/déverrouillé"; exit 1; }
  xcrun devicectl device install app --device $DEV $APP
fi
