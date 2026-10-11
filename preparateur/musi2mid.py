#!/usr/bin/env python3
"""Forestia Junior : traduit une piste musicale QuickTime (« musi », QuickTime Music Architecture) en fichier MIDI standard.
Usage : musi2mid.py entree.mov sortie.mid   -> affiche la durée du film en secondes."""
import struct, sys

def atoms(d, o, e):
    while o + 8 <= e:
        sz, t = struct.unpack('>I4s', d[o:o+8])
        if sz < 8: break
        yield t, o, o + sz
        o += sz

def find(d, path, o=0, e=None):
    e = len(d) if e is None else e
    for t, a, b in atoms(d, o, e):
        if t == path[0]:
            return (a, b) if len(path) == 1 else find(d, path[1:], a + 8, b)

d = open(sys.argv[1], 'rb').read()
mv = find(d, [b'moov', b'mvhd']); mvts, mvdur = struct.unpack('>II', d[mv[0]+20:mv[0]+28])
tr = find(d, [b'moov', b'trak'])
md = find(d, [b'mdia', b'mdhd'], tr[0]+8, tr[1]); ts = struct.unpack('>I', d[md[0]+20:md[0]+24])[0]
stbl = find(d, [b'mdia', b'minf', b'stbl'], tr[0]+8, tr[1])
sd = find(d, [b'stsd'], stbl[0]+8, stbl[1])
desc = d[sd[0]+16:sd[1]]            # entrée « musi »
hdr = desc[20:]                      # après taille, type, réservé, index, flags
def box(name):
    a = find(d, [name], stbl[0]+8, stbl[1]); return d[a[0]+16:a[1]], struct.unpack('>I', d[a[0]+12:a[0]+16])[0]
stco, nc = box(b'stco'); offs = struct.unpack(f'>{nc}I', stco[:4*nc])
stsc, ns = box(b'stsc'); runs = [struct.unpack('>III', stsc[12*i:12*i+12]) for i in range(ns)]
a = find(d, [b'stsz'], stbl[0]+8, stbl[1]); ssize, n = struct.unpack('>II', d[a[0]+12:a[0]+20])
sizes = [ssize] * n if ssize else list(struct.unpack(f'>{n}I', d[a[0]+20:a[0]+20+4*n]))
stts, nt = box(b'stts'); starts, t0 = [], 0
for i in range(nt):
    cnt, dl = struct.unpack('>II', stts[8*i:8*i+8])
    for _ in range(cnt): starts.append(t0); t0 += dl
samples, k = [], 0
for ci, o in enumerate(offs):
    per = [r[1] for r in runs if r[0] <= ci + 1][-1]
    for _ in range(per):
        if k < n: samples.append(d[o:o+sizes[k]]); o += sizes[k]; k += 1
parts, chans, ev = {}, {}, []      # parts : numéro -> instrument GM (16384+ = batterie)
def channel(p):
    if p not in chans:
        ins = parts.get(p, 1)
        if ins >= 16384: c = 9
        else:
            used = set(chans.values()); c = next(i for i in range(16) if i != 9 and i not in used)
        chans[p] = c
        if c == 9:
            ev.append((0, 0, bytes([0xB0 | 9, 0, 0])))
            ev.append((0, 0, bytes([0xC0 | 9, max(ins - 16385, 0) & 0x7F])))
        else:
            ev.append((0, 0, bytes([0xC0 | c, (ins - 1) & 0x7F])))
    return chans[p]

def run(buf, timed, t=0):
    i = 0
    while i + 4 <= len(buf):
        w = struct.unpack('>I', buf[i:i+4])[0]; k = w >> 28
        if k in (0, 1): t += w & 0xFFFFFF; i += 4
        elif k in (2, 3):
            note(t, (w >> 24) & 0x1F, ((w >> 18) & 0x3F) + 32, (w >> 11) & 0x7F, w & 0x7FF); i += 4
        elif k in (4, 5):
            ctrl(t, (w >> 24) & 0x1F, (w >> 16) & 0xFF, (w >> 8) & 0xFF, w & 0xFF); i += 4
        elif k in (6, 7):
            pass                      # marqueurs (temps, fin) : rien à jouer
            i += 4
        elif k == 9:
            x = struct.unpack('>I', buf[i+4:i+8])[0]
            note(t, (w >> 16) & 0xFFF, w & 0xFFFF if (w & 0xFFFF) < 128 else (w >> 8) & 0xFF, (x >> 22) & 0x7F, x & 0x3FFFFF); i += 8
        elif k == 0xA:
            x = struct.unpack('>I', buf[i+4:i+8])[0]
            ctrl(t, (w >> 16) & 0xFFF, (x >> 16) & 0x3FFF, (x >> 8) & 0xFF, x & 0xFF); i += 8
        elif k == 0xF:
            ln = w & 0xFFFF; p = (w >> 16) & 0xFFF
            if ln < 2: break
            body = buf[i+4:i+4*(ln-1)]; sub = struct.unpack('>H', buf[i+4*(ln-1):i+4*(ln-1)+2])[0] & 0x3FFF
            if sub == 1 and len(body) >= 84: parts[p] = struct.unpack('>I', body[80:84])[0]
            i += 4 * ln
        else: i += 8 if k >= 8 else 4
    return t

def note(t, p, pitch, vel, dur):
    c = channel(p)
    if vel == 0: return
    ev.append((t, 1, bytes([0x90 | c, pitch & 0x7F, vel])))
    ev.append((t + dur, 0, bytes([0x80 | c, pitch & 0x7F, 0])))

def ctrl(t, p, num, hi, lo):
    c = channel(p)
    if num == 0: return
    if num == 32:
        v = max(-0x200, min(0x1FF, struct.unpack('>h', bytes([hi, lo]))[0])) + 0x200; v *= 16
        ev.append((t, 1, bytes([0xE0 | c, v & 0x7F, v >> 7])))
    elif num < 128:
        ev.append((t, 1, bytes([0xB0 | c, num, hi & 0x7F])))

run(hdr, False)
end = max([run(b, True, starts[j]) for j, b in enumerate(samples)] + [t0])
ev.sort(key=lambda e: (e[0], e[1]))
trk, last = bytearray(), 0
def vlq(v):
    b = [v & 0x7F]; v >>= 7
    while v: b.insert(0, 0x80 | (v & 0x7F)); v >>= 7
    return bytes(b)
trk += vlq(0) + b'\xff\x51\x03' + (1000000).to_bytes(3, 'big')   # une noire = 1 s, division = unités du film
for t, _, m in ev:
    trk += vlq(t - last) + m; last = t
trk += vlq(max(end - last, 0)) + b'\xff\x2f\x00'
div = ts
while div > 32767: div //= 2   # sécurité, jamais vu
open(sys.argv[2], 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 0, 1, div) + b'MTrk' + struct.pack('>I', len(trk)) + trk)
print(f'{mvdur / mvts:.3f}')
sys.stderr.write(f'{sys.argv[1]}: échelle {ts}, parties {parts}, fin {end / ts:.2f} s, film {mvdur / mvts:.2f} s, {len(ev)} évts\n')
