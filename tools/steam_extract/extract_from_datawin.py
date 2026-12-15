import struct, os, sys, io
from PIL import Image

DATA_WIN = "/home/alberik/.local/share/Steam/steamapps/common/Undertale/data.win"
OUT_SPR = "/home/alberik/Documents/4jcraft/undertale NDS port/UndertaleNDS/tools/spr/battle/spr_slice_o.png"
OUT_AUDIO = "/home/alberik/Documents/4jcraft/undertale NDS port/UndertaleNDS/nitrofs/z_audio"

WANT_WAVS = {"snd_chug", "snd_damage", "snd_fall2", "snd_hurt1", "snd_laz"}

with open(DATA_WIN, "rb") as f:
    data = f.read()

def read_u32(off): return struct.unpack_from("<I", data, off)[0]
def read_u16(off): return struct.unpack_from("<H", data, off)[0]
def read_cstr(off):
    end = data.index(b"\x00", off)
    return data[off:end].decode("latin1")

# Parse FORM chunks
assert data[:4] == b"FORM"
pos = 8
chunks = {}
while pos < len(data):
    name = data[pos:pos+4].decode("latin1")
    size = read_u32(pos + 4)
    chunks[name] = (pos + 8, size)
    pos += 8 + size

# 1. Extract AUDO entries
audo_off, _ = chunks["AUDO"]
audo_cnt = read_u32(audo_off)
audo_ptrs = [read_u32(audo_off + 4 + 4*i) for i in range(audo_cnt)]

sond_off, _ = chunks["SOND"]
sond_cnt = read_u32(sond_off)
os.makedirs(OUT_AUDIO, exist_ok=True)
for i in range(sond_cnt):
    p = read_u32(sond_off + 4 + 4*i)
    name = read_cstr(read_u32(p))
    if name in WANT_WAVS:
        # SOND entry: namePtr(0), flags(4), typePtr(8), filePtr(12), effects(16), vol(20), pitch(24), groupId(28), audioId(32)
        audio_id = struct.unpack_from("<i", data, p + 32)[0]
        if 0 <= audio_id < audo_cnt:
            ap = audo_ptrs[audio_id]
            alen = read_u32(ap)
            raw = data[ap+4:ap+4+alen]
            out_path = os.path.join(OUT_AUDIO, name + ".wav")
            with open(out_path, "wb") as wf:
                wf.write(raw)
            print(f"Extracted {name}.wav ({alen} bytes, magic={raw[:4]})")

# 2. Extract TXTR PNGs
txtr_off, _ = chunks["TXTR"]
txtr_cnt = read_u32(txtr_off)
txtr_imgs = {}
def get_txtr(idx):
    if idx not in txtr_imgs:
        p = read_u32(txtr_off + 4 + 4*idx)
        # GMS1.4 TXTR entry: scaled(0), blobOffset(4) -> or generatedMips(4), blobOffset(8)? Check PNG magic
        off1 = read_u32(p + 4)
        off2 = read_u32(p + 8) if p + 12 <= len(data) else 0
        blob_off = off1 if data[off1:off1+4] == b"\x89PNG" else off2
        assert data[blob_off:blob_off+4] == b"\x89PNG", f"Bad PNG at {idx}"
        txtr_imgs[idx] = Image.open(io.BytesIO(data[blob_off:])).convert("RGBA")
    return txtr_imgs[idx]

# 3. Extract spr_slice_o from SPRT
sprt_off, _ = chunks["SPRT"]
sprt_cnt = read_u32(sprt_off)
for i in range(sprt_cnt):
    p = read_u32(sprt_off + 4 + 4*i)
    name = read_cstr(read_u32(p))
    if name == "spr_slice_o":
        w, h = read_u32(p + 4), read_u32(p + 8)
        # In GMS 1.4 SPRT: name(0), w(4), h(8), left(12), right(16), bottom(20), top(24),
        # transparent(28), smooth(32), preload(36), bboxMode(40), sepMasks(44), originX(48), originY(52), tpagCount(56), tpagPtrs(60...)
        cnt = read_u32(p + 56)
        sheet = Image.new("RGBA", (w, h * cnt), (0, 0, 0, 0))
        for fi in range(cnt):
            tp = read_u32(p + 60 + 4*fi)
            sx, sy, sw, sh, tx, ty, tw, th, bw, bh, tid = struct.unpack_from("<11H", data, tp)
            atlas = get_txtr(tid)
            crop = atlas.crop((sx, sy, sx + sw, sy + sh))
            sheet.paste(crop, (tx, fi * h + ty))
        sheet.save(OUT_SPR)
        print(f"Extracted spr_slice_o.png ({w}x{h} x {cnt} frames)")
        break
