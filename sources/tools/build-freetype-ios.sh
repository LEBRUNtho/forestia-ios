#!/bin/zsh
# Compile FreeType 2.13.3 en bibliothèque statique pour iOS (appareil + simulateur), sans zlib/png/harfbuzz :
# build-ios.sh l'utilise pour des textes nets et accentués. Résultat dans $WORK/freetype-ios/<sdk>.
set -e
WORK=${WORK:-$HOME/forestia-build}; F=$WORK/freetype-ios; V=2.13.3
mkdir -p $F/src && cd $F/src
[ -f ft.tar.gz ] || curl -L -o ft.tar.gz https://download.savannah.gnu.org/releases/freetype/freetype-$V.tar.gz
[ -d freetype-$V ] || tar xzf ft.tar.gz
for sdk in iphoneos iphonesimulator; do
  cmake -S freetype-$V -B $F/b-$sdk -DCMAKE_SYSTEM_NAME=iOS -DCMAKE_OSX_SYSROOT=$sdk -DCMAKE_OSX_ARCHITECTURES=arm64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0 -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DCMAKE_INSTALL_PREFIX=$F/$sdk \
    -DFT_DISABLE_ZLIB=ON -DFT_DISABLE_BZIP2=ON -DFT_DISABLE_PNG=ON -DFT_DISABLE_HARFBUZZ=ON -DFT_DISABLE_BROTLI=ON >/dev/null 2>&1
  cmake --build $F/b-$sdk --target install -j >/dev/null 2>&1
  echo "$sdk : $F/$sdk/lib/libfreetype.a"
done
