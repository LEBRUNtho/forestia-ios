#!/usr/bin/env python3
# Préparateur Forestia pour iOS : transforme le CD d'un des trois jeux (Forestia, Forestia Junior, Révoltozoo) en
# application iPhone (.ipa) non signée, à installer avec un outil de sideloading.
# Accepte une image .iso, une image brute .bin/.img (ou son .cue/.ccd), une archive .7z/.zip qui en contient une,
# ou le dossier du CD. Révoltozoo a deux CD : donner les deux (le préparateur demande le second s'il manque).
# Usage : python preparer.py CD [CD2] [--sortie DOSSIER_DES_APPS]
#         python preparer.py CD [CD2] --dossier DOSSIER_DU_JEU   (dossier du jeu converti seul, pour build-ios.sh)
import os, io, re, sys, shutil, struct, zipfile, tempfile, subprocess, fnmatch, wave, array

ICI = os.path.dirname(os.path.abspath(__file__))
COQUILLES = os.path.join(ICI, 'coquilles')
BANQUE_SON = os.path.join(ICI, 'soundfont', 'Roland_SC-55.sf2')

JEUX = {
    'forestia':   ('Forestia', 'Forestia'),
    'junior':     ('Forestia Junior', 'ForestiaJunior'),
    'revoltozoo': ('Forestia : Révoltozoo', 'Revoltozoo'),
}

FORMATS = ('image .iso, image brute .bin/.img (ou son .cue/.ccd), archive .7z ou .zip qui contient l\'image, '
           'ou dossier du CD')

def dire(*a):
    print(*a, flush=True)

# ---------------------------------------------------------------- lecture des sources

class Source:
    """Arborescence d'un CD : chemins relatifs (avec la casse d'origine) -> lecture du contenu."""
    def __init__(self, fichiers, extraire):
        self.fichiers = fichiers
        self._extraire = extraire
        self.min = {p.lower(): p for p in fichiers}
    def trouve(self, chemin):
        return self.min.get(chemin.lower())
    def extraire(self, chemin, dest):
        os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
        self._extraire(chemin, dest)

class SecteursBruts(io.RawIOBase):
    """Image brute de CD (secteurs de 2 352 octets, mode 1 ou mode 2) vue comme une ISO (secteurs de 2 048)."""
    def __init__(self, chemin):
        self.f = open(chemin, 'rb')
        self.taille_brute = os.path.getsize(chemin)
        self.n = self.taille_brute // 2352
        self.f.seek(16 * 2352 + 15)
        self.debut = 24 if self.f.read(1) == b'\x02' else 16
        self.pos = 0
    def readable(self): return True
    def seekable(self): return True
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.n * 2048 + off)
        return self.pos
    def tell(self): return self.pos
    def readinto(self, b):
        out = 0; m = memoryview(b)
        while out < len(b) and self.pos < self.n * 2048:
            sec, dans = divmod(self.pos, 2048)
            k = min(2048 - dans, len(b) - out)
            self.f.seek(sec * 2352 + self.debut + dans)
            d = self.f.read(k)
            if not d: break
            m[out:out + len(d)] = d; out += len(d); self.pos += len(d)
        return out

def est_brute(chemin):
    """Une image brute commence chaque secteur de 2 352 octets par l'en-tête de synchronisation 00 FF...FF 00."""
    try:
        if os.path.getsize(chemin) % 2352 or os.path.getsize(chemin) < 17 * 2352: return False
        with open(chemin, 'rb') as f:
            f.seek(16 * 2352)
            return f.read(12) == b'\x00' + b'\xff' * 10 + b'\x00'
    except OSError:
        return False

def source_iso(chemin):
    import pycdlib
    iso = pycdlib.PyCdlib()
    if est_brute(chemin):
        iso.open_fp(io.BufferedReader(SecteursBruts(chemin), 1 << 20))
    else:
        iso.open(chemin)
    ns = 'rr_path' if iso.has_rock_ridge() else ('joliet_path' if iso.has_joliet() else 'iso_path')
    vrai = {}
    for racine, dossiers, fichiers in iso.walk(**{ns: '/'}):
        for f in fichiers:
            nom = f.split(';')[0].rstrip('.') if ns == 'iso_path' else f
            vrai[(racine.rstrip('/') + '/' + nom).lstrip('/')] = racine.rstrip('/') + '/' + f
    def extraire(p, dest):
        iso.get_file_from_iso(dest, **{ns: vrai[p]})
    return Source(list(vrai), extraire)

def source_dossier(racine):
    fichiers = []
    for dp, dn, fn in os.walk(racine):
        for f in fn:
            fichiers.append(os.path.relpath(os.path.join(dp, f), racine).replace(os.sep, '/'))
    return Source(fichiers, lambda p, dest: shutil.copyfile(os.path.join(racine, p), dest))

def image_de(chemin):
    """Pour un .cue / .ccd, l'image de données qui va avec."""
    bas = chemin.lower()
    if bas.endswith('.cue'):
        for l in open(chemin, 'r', errors='replace'):
            m = re.match(r'\s*FILE\s+"?(.+?)"?\s+BINARY', l, re.I)
            if m:
                p = os.path.join(os.path.dirname(chemin), m.group(1))
                if os.path.exists(p): return p
    base = os.path.splitext(chemin)[0]
    for ext in ('.img', '.bin', '.IMG', '.BIN', '.iso', '.ISO'):
        if os.path.exists(base + ext): return base + ext
    sys.exit('!! L\'image qui accompagne « %s » est introuvable (même nom, en .bin ou .img).' % os.path.basename(chemin))

IMAGES = ('.iso', '.bin', '.img', '.mdf')

def images_sous(dossier):
    return sorted(os.path.join(dp, f) for dp, dn, fn in os.walk(dossier) for f in fn
                  if f.lower().endswith(IMAGES) and (f.lower().endswith('.iso') or est_brute(os.path.join(dp, f))))

def ouvrir(chemin, temp):
    """Renvoie la liste des CD (Source) trouvés à cet endroit."""
    if not os.path.exists(chemin):
        sys.exit('!! Introuvable : %s\n   Formats acceptés : %s.' % (chemin, FORMATS))
    if os.path.isdir(chemin):
        cd = source_dossier(chemin)
        if reconnaitre(cd): return [cd]
        imgs = images_sous(chemin)
        if imgs: return [source_iso(i) for i in imgs]
        return [cd]
    bas = chemin.lower()
    if bas.endswith(('.cue', '.ccd')):
        return [source_iso(image_de(chemin))]
    if bas.endswith(IMAGES):
        return [source_iso(chemin)]
    if bas.endswith(('.7z', '.zip')):
        dest = tempfile.mkdtemp(prefix='archive_', dir=temp)
        dire('   dépliage de l\'archive (quelques minutes)...')
        if bas.endswith('.7z'):
            import py7zr
            with py7zr.SevenZipFile(chemin, 'r') as z: z.extractall(dest)
        else:
            with zipfile.ZipFile(chemin) as z: z.extractall(dest)
        return ouvrir(dest, temp)
    if bas.endswith('.rar'):
        sys.exit('!! Les archives .rar ne sont pas lues directement : dépliez-la d\'abord (double-clic, 7-Zip, '
                 'The Unarchiver...) puis donnez l\'image .img/.bin/.iso ou le .cue/.ccd qu\'elle contient.')
    try:
        return [source_iso(chemin)]
    except Exception:
        sys.exit('!! Impossible de lire « %s ».\n   Formats acceptés : %s.' % (os.path.basename(chemin), FORMATS))

def reconnaitre(src):
    """Fichiers témoins posés à la racine des CD par Daddyoak."""
    if src.trouve('AAAFORES.TXT'): return 'forestia'
    if src.trouve('AABFORES.TXT'): return 'junior'
    if src.trouve('DATA/ZZ1FORES.TXT'): return 'revoltozoo-1'
    if src.trouve('DATA/ZZ2FORES.TXT'): return 'revoltozoo-2'
    return None

# ---------------------------------------------------------------- recettes : quels fichiers vont dans l'app

# Fichiers d'installation Windows écartés (motifs à la manière de rsync : depuis la racine du CD, sensibles à la casse,
# « * » ne traverse pas les dossiers, un dossier écarté l'est avec tout son contenu)
EXCLUS = {
    'forestia': ['_*', 'SETUP.*', 'DATA1.CAB', 'DATA.TAG', 'LAYOUT.BIN', 'OS.DAT', 'LANG.DAT', '*.BMP', '*.ICO',
                 'AUTORUN.INF', 'DADDY', 'LISEZMOI.TXT', 'FINDER.DAT'],
    'junior': ['DADDY', 'Quickt302', 'AUTORUN.INF', 'FJPC/_*', 'FJPC/[sS][eE][tT][uU][pP].*', 'FJPC/data1.cab',
               'FJPC/DATA.TAG', 'FJPC/layout.bin', 'FJPC/os.dat', 'FJPC/lang.dat', 'FJPC/QT3Mix.dll',
               'FJPC/LisezMoi.txt', 'FJPC/Forestia Junior.INI'],
    'revoltozoo': ['Installation.exe', 'QUICKTIME6PC', 'INSTPC/_*', 'INSTPC/[sS][eE][tT][uU][pP].*', 'INSTPC/data1.cab',
                   'INSTPC/DATA.TAG', 'INSTPC/layout.bin', 'INSTPC/os.dat', 'INSTPC/lang.dat', 'INSTPC/LisezMoi.txt',
                   'DATA/*.bmp', 'DATA/*.ico'],
}

# Xtras du projecteur de Forestia : ScummVM n'a besoin que de leur présence (fichiers vides)
XTRAS_FORESTIA = ['FILEIO.X32', 'Pomlite.x32', 'SCRNXTRA.X32', 'SMXTRA.X32', 'SWADCMPR.X32', 'SWASTRM.X32']

def exclu(chemin, motifs):
    parties = chemin.split('/')
    for m in motifs:
        mp = m.split('/')
        if len(mp) <= len(parties) and all(fnmatch.fnmatchcase(parties[i], mp[i]) for i in range(len(mp))):
            return True
    return False

# ---------------------------------------------------------------- conversions (sons et vidéos que ScummVM ne lit pas)

def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def flux(chemin):
    r = subprocess.run([ffmpeg(), '-nostdin', '-hide_banner', '-i', chemin], stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, text=True, errors='replace')
    return '\n'.join(l for l in r.stderr.splitlines() if 'Stream' in l)

def ff(args):
    subprocess.run([ffmpeg(), '-nostdin', '-hide_banner', '-loglevel', 'error', '-y'] + args, check=True)

def junior_video(chemin, temp):
    """Son QDesign des vidéos de Junior -> ADPCM, image copiée telle quelle."""
    if 'Audio: qdmc' not in flux(chemin): return False
    sortie = os.path.join(temp, 'conv.mov')
    ff(['-i', chemin, '-map', '0:v?', '-map', '0:a?', '-c:v', 'copy', '-c:a', 'adpcm_ima_qt', '-f', 'mov', sortie])
    os.replace(sortie, chemin)
    return True

def musique_possible():
    try:
        import tinysoundfont   # noqa: F401
        return True
    except ImportError:
        return False

def junior_musique(chemin, temp):
    """Musique QuickTime « musi » -> MIDI -> audio (banque Roland SC-55) -> film son seul, même durée."""
    if not os.path.basename(chemin).upper().startswith('FTH'): return False
    if b'musi' not in open(chemin, 'rb').read(): return False
    mid = os.path.join(temp, 'm.mid'); wav = os.path.join(temp, 'm.wav'); mov = os.path.join(temp, 'm.mov')
    r = subprocess.run([sys.executable, os.path.join(ICI, 'musi2mid.py'), chemin, mid], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, text=True, check=True)
    duree = float(r.stdout.strip())
    if not musique_possible():
        # sans synthétiseur : piste muette de même durée (le jeu attend la fin de ces films)
        ff(['-f', 'lavfi', '-i', 'anullsrc=r=22050:cl=stereo', '-t', '%.3f' % duree, '-c:a', 'adpcm_ima_qt', '-f', 'mov', mov])
        os.replace(mov, chemin)
        return True
    # rendu dans un processus à part : la bibliothèque de synthèse plante quand elle libère un synthétiseur
    subprocess.run([sys.executable, os.path.abspath(__file__), '--rendre-midi', mid, wav, str(duree + 1)], check=True)
    ff(['-i', wav, '-t', '%.3f' % duree, '-c:a', 'adpcm_ima_qt', '-f', 'mov', mov])
    os.replace(mov, chemin)
    return True

def rz_pistes(chemin):
    """Pistes image et son d'un film, dans l'ordre du fichier, pistes externes comprises : [(rang, type, codec)]."""
    r = subprocess.run([ffmpeg(), '-nostdin', '-hide_banner', '-enable_drefs', '1', '-i', chemin],
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors='replace')
    return [(int(n), t, c) for n, t, c in re.findall(r'Stream #0:(\d+)[^\n]*?: (Video|Audio): (\w+)', r.stderr)]

def rz_externe(chemin):
    """Vrai si une piste du film est rangée dans un autre fichier (les voix des dialogues, dans MOV/VF)."""
    r = subprocess.run([ffmpeg(), '-nostdin', '-hide_banner', '-v', 'verbose', '-i', chemin],
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors='replace')
    return 'Skipped opening external track' in r.stderr

def mov_pistes(d):
    """Dans un film QuickTime : [position de l'en-tête de piste (tkhd), type de piste], dans l'ordre du fichier."""
    out = []
    def dans_piste(o, e, tk):
        while o + 8 <= e:
            s, t = struct.unpack('>I4s', d[o:o + 8])
            if s < 8: break
            if t == b'tkhd': tk[0] = o + 8
            if t == b'hdlr' and tk[1] is None and d[o + 16:o + 20] in (b'vide', b'soun', b'text', b'tmcd', b'sbtl'):
                tk[1] = d[o + 16:o + 20]
            if t in (b'mdia', b'minf', b'edts'): dans_piste(o + 8, o + s, tk)
            o += s
    def atomes(o, e):
        while o + 8 <= e:
            s, t = struct.unpack('>I4s', d[o:o + 8]); h = 8
            if s == 1: s = struct.unpack('>Q', d[o + 8:o + 16])[0]; h = 16
            if s < 8 or o + s > e: break
            if t == b'trak':
                tk = [None, None]; dans_piste(o + h, o + s, tk); out.append(tk)
            elif t == b'moov':
                atomes(o + h, o + s)
            o += s
    atomes(0, len(d))
    return [t for t in out if t[0] is not None and t[1] in (b'vide', b'soun')]

def rz_pistes_actives(origine, sortie):
    """Recopie l'état « piste active » du film d'origine (ffmpeg active d'office la première piste de chaque type)."""
    a = open(origine, 'rb').read(); b = bytearray(open(sortie, 'rb').read())
    to, tc = mov_pistes(a), mov_pistes(b)
    if [t[1] for t in to] != [t[1] for t in tc]: return
    change = False
    for (po, _), (pc, _) in zip(to, tc):
        if (b[pc + 3] & 1) != (a[po + 3] & 1):
            b[pc + 3] = (b[pc + 3] & 0xFE) | (a[po + 3] & 1); change = True
    if change: open(sortie, 'wb').write(bytes(b))

def rz_media(chemin, temp):
    """Révoltozoo : vidéo Sorenson 3 -> Sorenson 1, son MP3/QDesign -> ADPCM, sons .mp3 seuls -> WAV ADPCM.
    Toutes les pistes sont gardées dans leur ordre (le jeu choisit la voix par son rang : la présentation des numéros
    a neuf voix, toutes inactives au départ), les voix rangées dans un autre fichier sont incorporées, et la luminance
    garde sa plage (le décodeur Sorenson 1 de ScummVM la lit en plage pleine : sinon image délavée)."""
    if chemin.lower().endswith('.mp3'):
        info = flux(chemin)
        if 'Video' in info or open(chemin, 'rb').read(4) == b'RIFF': return False
        sortie = os.path.join(temp, 's.wav')
        ff(['-i', chemin, '-c:a', 'adpcm_ima_wav', '-f', 'wav', sortie])
        os.replace(sortie, chemin)
        return True
    pistes = rz_pistes(chemin)
    svq3 = any(t == 'Video' and c == 'svq3' for _, t, c in pistes)
    son = any(t == 'Audio' and c in ('mp3', 'qdm2', 'qdmc') for _, t, c in pistes)
    if not (svq3 or son or rz_externe(chemin)): return False
    v = (['-vf', 'setparams=range=tv,format=yuv410p', '-c:v', 'svq1', '-qscale:v', '2']
         if svq3 else ['-c:v', 'copy']) + ['-fps_mode', 'passthrough']
    a = ['-c:a', 'adpcm_ima_qt'] if son else ['-c:a', 'copy']
    cartes = [x for n, _, _ in pistes for x in ('-map', '0:%d' % n)]
    sortie = os.path.join(temp, 'v.mov')
    ff(['-enable_drefs', '1', '-i', chemin] + cartes + v + a + ['-f', 'mov', sortie])
    rz_pistes_actives(chemin, sortie)
    # posé à côté : un autre film peut encore lire une de ses pistes dans celui-ci ; tout est remplacé à la fin du lot
    os.replace(sortie, chemin + '.converti')
    return True

def convertir_tout(jeu, jeu_dir, temp):
    fichiers = sorted(os.path.join(dp, f) for dp, dn, fn in os.walk(jeu_dir) for f in fn)
    if jeu == 'junior':
        if not musique_possible():
            dire('   (synthétiseur absent : les musiques de Junior seront muettes ; pour les avoir, installez Python 3.12,\n'
                 '    supprimez le dossier « .venv » à côté du lanceur et relancez-le)')
        cibles = [(f, (junior_video, junior_musique)) for f in fichiers if f.lower().endswith('.mov')]
    elif jeu == 'revoltozoo':
        # les films d'abord : certains lisent leur voix dans un .mp3 voisin, qui doit encore être d'origine
        cibles = [(f, (rz_media,)) for f in fichiers if f.lower().endswith('.mov')]
        suite = [(f, (rz_media,)) for f in fichiers if f.lower().endswith('.mp3')]
    else:
        return
    dire('== Conversion des sons et des vidéos (%d fichiers à examiner, quelques minutes)'
         % (len(cibles) + (len(suite) if jeu == 'revoltozoo' else 0)))
    from concurrent.futures import ThreadPoolExecutor
    def un(k_f):
        k, (f, etapes) = k_f
        t = os.path.join(temp, 'conv%d' % k); os.makedirs(t, exist_ok=True)
        try:
            for e in etapes:
                if e(f, t): return True
            return False
        except (subprocess.CalledProcessError, ValueError) as err:
            return 'La conversion de %s a échoué (%s).' % (os.path.basename(f), err)
        finally:
            shutil.rmtree(t, ignore_errors=True)
    faits = 0; total = len(cibles) + (len(suite) if jeu == 'revoltozoo' else 0); vus = 0
    # une conversion par cœur du processeur (chaque ffmpeg est un programme à part)
    for lot in ([cibles, suite] if jeu == 'revoltozoo' else [cibles]):
        with ThreadPoolExecutor(max_workers=max(1, min(8, os.cpu_count() or 1))) as ex:
            for r in ex.map(un, enumerate(lot, vus)):
                if isinstance(r, str): sys.exit('!! ' + r)
                faits += bool(r); vus += 1
                if vus % 25 == 0 or vus == total:
                    dire('   %d / %d examinés, %d convertis' % (vus, total, faits))
        for f, _ in lot:
            if os.path.exists(f + '.converti'): os.replace(f + '.converti', f)

# ---------------------------------------------------------------- fabrication de l'IPA

def demander_second_cd(manque, temp):
    dire('')
    dire('Révoltozoo tient sur deux CD : il manque le CD %d.' % manque)
    while True:
        try:
            rep = input('Glissez ici l\'image du CD %d (ou son dossier), puis appuyez sur Entrée : ' % manque).strip()
        except EOFError:
            sys.exit('!! Le CD %d de Révoltozoo est nécessaire.' % manque)
        # le terminal ajoute des guillemets ou des \ devant les espaces : on les retire
        if not os.path.exists(rep):
            rep = re.sub(r'\\(.)', r'\1', rep.strip('"\''))
        if not os.path.exists(rep):
            dire('!! Introuvable : %s' % rep); continue
        for s in ouvrir(rep, temp):
            if reconnaitre(s) == 'revoltozoo-%d' % manque:
                return s
        dire('!! Ce n\'est pas le CD %d de Révoltozoo.' % manque)

def fabriquer(cds, sortie_dir, dossier=None):
    temp = tempfile.mkdtemp(prefix='forestia_')
    try:
        sources = []
        for cd in cds:
            dire('== Lecture du CD :', cd)
            sources += ouvrir(cd, temp)
        vus = {}
        for s in sources:
            r = reconnaitre(s)
            if r and r not in vus: vus[r] = s
        if not vus:
            sys.exit('!! Ce CD n\'est pas reconnu comme Forestia, Forestia Junior ou Révoltozoo.\n'
                     '   Vous pouvez ouvrir une « issue » sur GitHub en indiquant l\'édition de votre CD.')
        if any(r.startswith('revoltozoo') for r in vus):
            jeu = 'revoltozoo'
            for n in (1, 2):
                if 'revoltozoo-%d' % n not in vus:
                    vus['revoltozoo-%d' % n] = demander_second_cd(n, temp)
            ordre = [vus['revoltozoo-1'], vus['revoltozoo-2']]   # le CD 2 l'emporte sur les fichiers communs
        else:
            jeu = next(iter(vus)); ordre = [vus[jeu]]
        titre, app = JEUX[jeu]
        dire('   jeu reconnu :', titre)
        coquille = os.path.join(COQUILLES, app + '-coquille.ipa')
        if not dossier and not os.path.exists(coquille):
            sys.exit('!! Coquille introuvable : ' + coquille)
        dire('== Extraction des données du jeu')
        jeu_dir = os.path.join(temp, 'game')
        for src in ordre:
            for p in src.fichiers:
                if not exclu(p, EXCLUS[jeu]):
                    src.extraire(p, os.path.join(jeu_dir, *p.split('/')))
        if jeu == 'forestia':
            os.makedirs(os.path.join(jeu_dir, 'Xtras'), exist_ok=True)
            for x in XTRAS_FORESTIA:
                open(os.path.join(jeu_dir, 'Xtras', x), 'wb').close()
        convertir_tout(jeu, jeu_dir, temp)
        if dossier:
            # pour reconstruire le moteur soi-même : seulement le dossier du jeu prêt à embarquer (build-ios.sh)
            if os.path.exists(dossier): sys.exit('!! Le dossier existe déjà : ' + dossier)
            shutil.move(jeu_dir, dossier)
            dire('== Terminé : dossier du jeu prêt dans', dossier)
            return dossier
        dire('== Assemblage de l\'app')
        os.makedirs(sortie_dir, exist_ok=True)
        ipa = os.path.join(sortie_dir, app + '-iOS.ipa')
        with zipfile.ZipFile(coquille) as zc, zipfile.ZipFile(ipa, 'w', zipfile.ZIP_DEFLATED) as zo:
            racine = None
            for i in zc.infolist():
                zo.writestr(i, zc.read(i.filename))
                if racine is None and i.filename.startswith('Payload/') and i.filename.count('/') >= 2:
                    racine = '/'.join(i.filename.split('/')[:2])
            for dp, dn, fn in os.walk(jeu_dir):
                for f in sorted(fn):
                    p = os.path.join(dp, f)
                    rel = os.path.relpath(p, jeu_dir).replace(os.sep, '/')
                    zo.write(p, racine + '/game/' + rel)
        dire('== Terminé :', ipa, '(%d Mo)' % (os.path.getsize(ipa) // 2**20))
        dire('   À installer sur iPhone ou iPad avec un outil de sideloading (Feather, AltStore, Sideloadly...).')
        return ipa
    finally:
        shutil.rmtree(temp, ignore_errors=True)

def rendre_midi(mid, wav, secondes):
    import tinysoundfont
    synth = tinysoundfont.Synth(gain=-6.8, samplerate=22050)   # même volume que fluidsynth à 0,6
    synth.sfload(BANQUE_SON)
    seq = tinysoundfont.Sequencer(synth); seq.midi_load(mid)
    ech = array.array('f'); ech.frombytes(bytes(synth.generate(int(22050 * secondes))))
    pcm = array.array('h', (max(-32768, min(32767, int(x * 32767))) for x in ech))
    if sys.byteorder == 'big': pcm.byteswap()
    w = wave.open(wav, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(22050); w.writeframes(pcm.tobytes()); w.close()
    sys.stdout.flush(); os._exit(0)   # sortie immédiate, sans libérer le synthétiseur

if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == '--rendre-midi':
        rendre_midi(sys.argv[2], sys.argv[3], float(sys.argv[4]))
    try:
        import pycdlib, py7zr, imageio_ffmpeg   # noqa: F401
    except ImportError as e:
        sys.exit('!! Outil manquant (%s). Supprimez le dossier « .venv » à côté du lanceur puis relancez-le,\n'
                 '   avec une connexion Internet : il réinstallera les outils.' % e.name)
    args = sys.argv[1:]; sortie = os.path.join(os.getcwd(), 'apps'); dossier = None
    if '--sortie' in args:
        i = args.index('--sortie'); sortie = args[i + 1]; del args[i:i + 2]
    if '--dossier' in args:
        i = args.index('--dossier'); dossier = args[i + 1]; del args[i:i + 2]
    if not args:
        sys.exit('Usage : preparer CD [CD2] [--sortie DOSSIER_DES_APPS | --dossier DOSSIER_DU_JEU]\n   CD : ' + FORMATS)
    fabriquer(args, sortie, dossier)
