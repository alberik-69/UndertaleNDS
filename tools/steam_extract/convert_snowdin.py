#!/usr/bin/env python3
"""
Convert Snowdin rooms (room_tundra1 -> room_fogroom, mapped to UndertaleNDS
room0039 -> room0076) from Steam v1.08 data.win + UndertaleDecomp door rules
into ROOM v13 JSONs, 1:1 PNG BGs, and 22.05kHz stereo PCM WAV audio.

Outputs to work/generated_snowdin/{rooms,bg,audio}/ without touching UndertaleNDS/.
"""

import io
import json
import os
import struct
import subprocess
from collections import deque
from PIL import Image

DATA_WIN = "/home/alberik/.local/share/Steam/steamapps/common/Undertale/data.win"
STEAM_DIR = "/home/alberik/.local/share/Steam/steamapps/common/Undertale"
OUT_BASE = "/home/alberik/Documents/4jcraft/undertale NDS port/work/generated_snowdin"
OUT_ROOMS = os.path.join(OUT_BASE, "rooms")
OUT_BG = os.path.join(OUT_BASE, "bg")
OUT_AUDIO = os.path.join(OUT_BASE, "audio")

# Ordered Snowdin rooms from NXTALE.yyp indices 45..82 -> NDS room0039..room0076
SNOWDIN_CHAIN = [
    (39, "room_tundra1"),
    (40, "room_tundra2"),
    (41, "room_tundra3"),
    (42, "room_tundra3A"),
    (43, "room_tundra4"),
    (44, "room_tundra5"),
    (45, "room_tundra6"),
    (46, "room_tundra6A"),
    (47, "room_tundra7"),
    (48, "room_tundra8"),
    (49, "room_tundra8A"),
    (50, "room_tundra9"),
    (51, "room_tundra_spaghetti"),
    (52, "room_tundra_snowpuzz"),
    (53, "room_tundra_xoxosmall"),
    (54, "room_tundra_xoxopuzz"),
    (55, "room_tundra_randoblock"),
    (56, "room_tundra_lesserdog"),
    (57, "room_tundra_icehole"),
    (58, "room_tundra_iceentrance"),
    (59, "room_tundra_iceexit_new"),
    (60, "room_tundra_iceexit"),
    (61, "room_tundra_poffzone"),
    (62, "room_tundra_dangerbridge"),
    (63, "room_tundra_town"),
    (64, "room_tundra_town2"),
    (65, "room_tundra_dock"),
    (66, "room_tundra_inn"),
    (67, "room_tundra_inn_2f"),
    (68, "room_tundra_grillby"),
    (69, "room_tundra_library"),
    (70, "room_tundra_garage"),
    (71, "room_tundra_sanshouse"),
    (72, "room_tundra_paproom"),
    (73, "room_tundra_sansroom_dark"),
    (74, "room_tundra_sansroom"),
    (75, "room_tundra_sansbasement"),
    (76, "room_fogroom"),
]

NAME_TO_NDS = {name: nds_id for nds_id, name in SNOWDIN_CHAIN}
NAME_TO_NDS["room_ruinsexit"] = 38

SNOWDIN_OGGS = [
    "mus_snowy.ogg",
    "mus_town.ogg",
    "mus_papyrus.ogg",
    "mus_papyrusboss.ogg",
    "mus_muscle.ogg",
    "mus_tone2.ogg",
    "mus_sansdate.ogg",
    "mus_shop.ogg",
]


class DataWin:
    def __init__(self, path: str) -> None:
        with open(path, "rb") as f:
            self.data = f.read()
        self.chunks = {}
        pos = 8
        while pos < len(self.data):
            n = self.data[pos:pos + 4].decode("latin1")
            s = self.u32(pos + 4)
            self.chunks[n] = (pos + 8, s)
            pos += 8 + s

        self._txtr_cache = {}
        self.obj_names, self.obj_sprs, self.obj_vis = self._load_objt()
        self.bgnds = self._load_bgnd()
        self.sprts = self._load_sprt()
        self.rooms = self._load_rooms()

    def u32(self, o: int) -> int:
        return struct.unpack_from("<I", self.data, o)[0]

    def cstr(self, o: int) -> str:
        end = self.data.index(b"\x00", o)
        return self.data[o:end].decode("latin1")

    def get_txtr(self, idx: int) -> Image.Image:
        if idx not in self._txtr_cache:
            txtr_off, _ = self.chunks["TXTR"]
            p = self.u32(txtr_off + 4 + 4 * idx)
            off1 = self.u32(p + 4)
            off2 = self.u32(p + 8) if p + 12 <= len(self.data) else 0
            blob = off1 if self.data[off1:off1 + 4] == b"\x89PNG" else off2
            self._txtr_cache[idx] = Image.open(io.BytesIO(self.data[blob:])).convert("RGBA")
        return self._txtr_cache[idx]

    def crop_tpag(self, tp: int) -> Image.Image:
        sx, sy, sw, sh, tx, ty, tw, th, bw, bh, tid = struct.unpack_from("<11H", self.data, tp)
        atlas = self.get_txtr(tid)
        crop = atlas.crop((sx, sy, sx + sw, sy + sh))
        if tx == 0 and ty == 0 and sw == bw and sh == bh:
            return crop
        out = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        out.paste(crop, (tx, ty))
        return out

    def _load_objt(self):
        off, _ = self.chunks["OBJT"]
        cnt = self.u32(off)
        names, sprs, vis = [], [], []
        for i in range(cnt):
            p = self.u32(off + 4 + 4 * i)
            names.append(self.cstr(self.u32(p)))
            sprs.append(struct.unpack_from("<i", self.data, p + 4)[0])
            vis.append(self.u32(p + 8) != 0)
        return names, sprs, vis

    def _load_bgnd(self):
        off, _ = self.chunks["BGND"]
        cnt = self.u32(off)
        res = []
        for i in range(cnt):
            p = self.u32(off + 4 + 4 * i)
            name = self.cstr(self.u32(p))
            tp = self.u32(p + 16)
            res.append((name, tp))
        return res

    def _load_sprt(self):
        off, _ = self.chunks["SPRT"]
        cnt = self.u32(off)
        res = []
        for i in range(cnt):
            p = self.u32(off + 4 + 4 * i)
            name = self.cstr(self.u32(p))
            w, h = self.u32(p + 4), self.u32(p + 8)
            tcnt = self.u32(p + 56)
            tp0 = self.u32(p + 60) if tcnt > 0 else 0
            res.append((name, w, h, tp0))
        return res

    def _load_rooms(self):
        off, _ = self.chunks["ROOM"]
        cnt = self.u32(off)
        rooms = {}
        for i in range(cnt):
            p = self.u32(off + 4 + 4 * i)
            name = self.cstr(self.u32(p))
            w, h = self.u32(p + 8), self.u32(p + 12)
            bgs_p, _, objs_p, tiles_p = struct.unpack_from("<4I", self.data, p + 40)

            bgs = []
            for k in range(self.u32(bgs_p)):
                bp = self.u32(bgs_p + 4 + 4 * k)
                en, fg, bgid, x, y, tx, ty, sx, sy, stretch = struct.unpack_from("<IIiiiIIiiI", self.data, bp)
                if en and bgid >= 0:
                    bgs.append({"fg": fg, "bgid": bgid, "x": x, "y": y, "tileX": tx, "tileY": ty})

            objs = []
            for k in range(self.u32(objs_p)):
                op = self.u32(objs_p + 4 + 4 * k)
                x, y, oid, iid, cc, sx, sy, col, rot = struct.unpack_from("<iiiIiffIf", self.data, op)
                objs.append({
                    "name": self.obj_names[oid],
                    "spr_id": self.obj_sprs[oid],
                    "vis": self.obj_vis[oid],
                    "x": x, "y": y, "sx": sx, "sy": sy,
                })

            tiles = []
            for k in range(self.u32(tiles_p)):
                tp = self.u32(tiles_p + 4 + 4 * k)
                x, y, bgid, srcx, srcy, tw, th, depth, iid, sx, sy, col = struct.unpack_from("<iiiiiiiIiffI", self.data, tp)
                tiles.append({
                    "x": x, "y": y, "bgid": bgid,
                    "srcx": srcx, "srcy": srcy, "w": tw, "h": th,
                    "depth": depth, "sx": sx, "sy": sy,
                })

            rooms[name] = {"w": w, "h": h, "bgs": bgs, "objs": objs, "tiles": tiles}
        return rooms


def render_room_bg(dw: DataWin, room: dict, out_png: str) -> None:
    w, h = room["w"], room["h"]
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))

    for bg in room["bgs"]:
        if bg["fg"]:
            continue
        _, tp = dw.bgnds[bg["bgid"]]
        img = dw.crop_tpag(tp)
        bw, bh = img.size
        if bg["tileX"] or bg["tileY"]:
            xs = range(bg["x"] % bw - bw, w, bw) if bg["tileX"] else [bg["x"]]
            ys = range(bg["y"] % bh - bh, h, bh) if bg["tileY"] else [bg["y"]]
            for xx in xs:
                for yy in ys:
                    canvas.alpha_composite(img, (xx, yy))
        else:
            canvas.alpha_composite(img, (bg["x"], bg["y"]))

    bgnd_imgs = {}
    for t in sorted(room["tiles"], key=lambda x: -x["depth"]):
        if t["bgid"] < 0:
            continue
        if t["bgid"] not in bgnd_imgs:
            _, tp = dw.bgnds[t["bgid"]]
            bgnd_imgs[t["bgid"]] = dw.crop_tpag(tp)
        sheet = bgnd_imgs[t["bgid"]]
        crop = sheet.crop((t["srcx"], t["srcy"], t["srcx"] + t["w"], t["srcy"] + t["h"]))
        if t["sx"] != 1.0 or t["sy"] != 1.0:
            nw = max(1, int(round(t["w"] * abs(t["sx"]))))
            nh = max(1, int(round(t["h"] * abs(t["sy"]))))
            crop = crop.resize((nw, nh), Image.NEAREST)
            if t["sx"] < 0:
                crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
            if t["sy"] < 0:
                crop = crop.transpose(Image.FLIP_TOP_BOTTOM)
        canvas.alpha_composite(crop, (t["x"], t["y"]))

    skip_prefixes = (
        "obj_solid", "obj_sdl", "obj_sdr", "obj_sul", "obj_sur",
        "obj_door", "obj_demodoor", "obj_marker", "obj_mainchara",
        "obj_overworld", "obj_encounter", "obj_tundramusic", "obj_townmusic",
        "obj_sansmusic", "obj_savepoint", "obj_npc_marker", "obj_plot",
        "obj_unfader", "obj_readable", "obj_interactable", "obj_trigger",
        "obj_event", "obj_trophy", "obj_fader", "obj_boundary", "obj_warp",
        "obj_stair", "obj_downstairs",
        "obj_papyrus", "obj_sans", "obj_toriel", "obj_toroverworld",
        "obj_undyne", "obj_napstablook", "obj_alphys", "obj_mettaton",
        "obj_asgore", "obj_flowey", "obj_froggit", "obj_smallfrog", "obj_dummy",
    )
    for o in room["objs"]:
        nl = o["name"].lower()
        if not o["vis"] or o["spr_id"] < 0 or any(nl.startswith(p) for p in skip_prefixes) or "npc" in nl:
            continue
        _, sw, sh, tp0 = dw.sprts[o["spr_id"]]
        if tp0 == 0:
            continue
        simg = dw.crop_tpag(tp0)
        if o["sx"] != 1.0 or o["sy"] != 1.0:
            nw = max(1, int(round(simg.width * abs(o["sx"]))))
            nh = max(1, int(round(simg.height * abs(o["sy"]))))
            simg = simg.resize((nw, nh), Image.NEAREST)
        canvas.alpha_composite(simg, (o["x"], o["y"]))

    canvas.convert("RGB").save(out_png)


def find_marker(room: dict, marker_name: str) -> list[int]:
    for o in room["objs"]:
        if o["name"] == marker_name:
            return [max(0, min(room["w"] - 20, o["x"])), max(0, min(room["h"] - 30, o["y"]))]
    for m in ("obj_markerA", "obj_markerB", "obj_markerX", "obj_markers", "obj_markert", "obj_markeru", "obj_markerv", "obj_markerw", "obj_markerC", "obj_markerD"):
        for o in room["objs"]:
            if o["name"] == m:
                return [max(0, min(room["w"] - 20, o["x"])), max(0, min(room["h"] - 30, o["y"]))]
    return [room["w"] // 2, room["h"] // 2]


def room_music(room_name: str, room: dict) -> str:
    obj_names = {o["name"] for o in room["objs"]}
    if "obj_townmusic" in obj_names or room_name in ("room_tundra_town", "room_tundra_town2", "room_tundra_dock", "room_tundra_inn", "room_tundra_inn_2f", "room_tundra_library"):
        return "mus_town.wav"
    if "obj_sansmusic" in obj_names or room_name in ("room_tundra_sanshouse", "room_tundra_paproom", "room_tundra_sansroom", "room_tundra_sansroom_dark", "room_tundra_garage", "room_tundra_sansbasement"):
        return "mus_muscle.wav"
    if room_name == "room_tundra_grillby":
        return "mus_sansdate.wav"
    if room_name == "room_fogroom":
        return "mus_tone2.wav"
    return "mus_snowy.wav"


def resolve_door(rname: str, idx: int, obj: dict) -> tuple[str | None, str]:
    oname = obj["name"]
    ox = obj["x"]
    if oname in ("obj_doorA", "obj_doorAmusicfade", "obj_papdoor"):
        return (SNOWDIN_CHAIN[idx + 1][1] if idx + 1 < len(SNOWDIN_CHAIN) else None), "obj_markerA"
    if oname in ("obj_doorB", "obj_doorBmusicfade"):
        if rname == "room_tundra1":
            return "room_ruinsexit", "obj_markerB"
        return (SNOWDIN_CHAIN[idx - 1][1] if idx - 1 >= 0 else None), "obj_markerB"
    if oname == "obj_doorC":
        return (SNOWDIN_CHAIN[idx + 2][1] if idx + 2 < len(SNOWDIN_CHAIN) else None), "obj_markerD"
    if oname == "obj_doorD":
        return (SNOWDIN_CHAIN[idx - 2][1] if idx - 2 >= 0 else None), "obj_markerC"
    if oname == "obj_door_ruins13":
        pairs = {
            "room_tundra_town": "room_tundra_town2",
            "room_tundra_town2": "room_tundra_town",
            "room_tundra_iceentrance": "room_tundra_poffzone",
            "room_tundra_poffzone": "room_tundra_iceentrance",
        }
        return pairs.get(rname), "obj_markerX"
    if oname == "obj_doorXmusicfade":
        if rname == "room_tundra_town" and ox > 1000:
            return "room_fogroom", "obj_markerX"
        if rname == "room_fogroom":
            return "room_tundra_town", "obj_markerX"
        return None, "obj_markerX"
    if oname == "obj_door_s_musfade":
        pairs = {
            "room_tundra1": "room_ruinsexit",
            "room_tundra_sanshouse": "room_tundra_town",
            "room_tundra_town": "room_tundra_sansbasement",
            "room_tundra_sansbasement": "room_tundra_town",
        }
        return pairs.get(rname), "obj_markers"
    if oname == "obj_door_t":
        pairs = {
            "room_tundra_town": "room_tundra_inn",
            "room_tundra_inn": "room_tundra_town",
            "room_tundra_sanshouse": "room_tundra_sansroom",
            "room_tundra_sansroom": "room_tundra_sanshouse",
            "room_tundra_sansroom_dark": "room_tundra_sanshouse",
        }
        return pairs.get(rname), "obj_markert"
    if oname == "obj_door_u":
        pairs = {"room_tundra_town": "room_tundra_library", "room_tundra_library": "room_tundra_town"}
        return pairs.get(rname), "obj_markeru"
    if oname == "obj_door_v":
        pairs = {"room_tundra_garage": "room_tundra_town"}
        return pairs.get(rname), "obj_markerv"
    if oname == "obj_door_w":
        pairs = {"room_tundra_town": "room_tundra_grillby", "room_tundra_grillby": "room_tundra_town"}
        return pairs.get(rname), "obj_markerw"
    return None, "obj_markerA"


def overlap(r1, r2):
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    return not (x1 + w1 <= x2 or x2 + w2 <= x1 or y1 + h1 <= y2 or y2 + h2 <= y1)


def nudge_clear(pt: list[int], room_w: int, room_h: int, colliders: list[dict]) -> list[int]:
    walls = [c["rect"] for c in colliders]
    px, py = pt
    if not any(overlap((px, py + 20, 19, 9), w) for w in walls):
        return [px, py]
    for rad in range(4, 64, 4):
        for dx, dy in ((0, -rad), (0, rad), (-rad, 0), (rad, 0), (-rad, -rad), (rad, -rad), (-rad, rad), (rad, rad)):
            nx = max(0, min(room_w - 20, px + dx))
            ny = max(0, min(room_h - 30, py + dy))
            if not any(overlap((nx, ny + 20, 19, 9), w) for w in walls):
                return [nx, ny]
    return [px, py]


def main():
    os.makedirs(OUT_ROOMS, exist_ok=True)
    os.makedirs(OUT_BG, exist_ok=True)
    os.makedirs(OUT_AUDIO, exist_ok=True)
    dw = DataWin(DATA_WIN)

    generated = {}
    for idx, (nds_id, rname) in enumerate(SNOWDIN_CHAIN):
        r = dw.rooms[rname]
        render_room_bg(dw, r, os.path.join(OUT_BG, f"room{nds_id:04d}.png"))

        colliders = []
        for o in r["objs"]:
            on = o["name"]
            if on.startswith(("obj_solid", "obj_sdl", "obj_sdr", "obj_sul", "obj_sur", "obj_plotwall")) or on == "obj_savepoint":
                if o["spr_id"] >= 0:
                    _, bw, bh, _ = dw.sprts[o["spr_id"]]
                else:
                    bw, bh = 20, 20
                x, y = o["x"], o["y"]
                if on == "obj_solidlong":
                    cw = r["w"] - x
                    ch = max(1, int(round(bh * abs(o["sy"]))))
                elif on == "obj_solidlongleft":
                    cw = x + bw
                    x = 0
                    ch = max(1, int(round(bh * abs(o["sy"]))))
                elif on == "obj_solidtall":
                    cw = max(1, int(round(bw * abs(o["sx"]))))
                    ch = r["h"] - y
                else:
                    cw = max(1, int(round(bw * abs(o["sx"]))))
                    ch = max(1, int(round(bh * abs(o["sy"]))))
                x = max(0, x)
                y = max(0, y)
                if x < r["w"] and y < r["h"]:
                    cw = min(cw, r["w"] - x)
                    ch = min(ch, r["h"] - y)
                    if cw > 0 and ch > 0:
                        colliders.append({"rect": [x, y, cw, ch]})

        exits = []
        seen_sides = set()
        for o in r["objs"]:
            target_name, marker = resolve_door(rname, idx, o)
            if not target_name or target_name not in NAME_TO_NDS:
                continue
            target_id = NAME_TO_NDS[target_name]
            target_room = dw.rooms[target_name]
            spawn_pt = find_marker(target_room, marker)

            dw_w = max(1, int(round(20 * abs(o["sx"]))))
            dw_h = max(1, int(round(20 * abs(o["sy"]))))
            ox, oy = o["x"], o["y"]

            side = None
            if ox <= 5:
                side = "left"
            elif ox + dw_w >= r["w"] - 5:
                side = "right"
            elif oy <= 5:
                side = "up"
            elif oy + dw_h >= r["h"] - 5:
                side = "down"

            if side and (side, target_id) not in seen_sides:
                seen_sides.add((side, target_id))
                exits.append({"room_id": target_id, "spawn": spawn_pt, "side": side})
            elif not side:
                cx = max(0, min(r["w"] - 1, ox))
                cy = max(0, min(r["h"] - 1, oy))
                cw = min(dw_w, r["w"] - cx)
                ch = min(dw_h, r["h"] - cy)
                if cw > 0 and ch > 0:
                    colliders.append({
                        "rect": [cx, cy, cw, ch],
                        "type": {"type": "exit", "room_id": target_id, "spawn": spawn_pt},
                    })

        sprites = []
        for o in r["objs"]:
            if o["name"] == "obj_savepoint":
                sprites.append({
                    "texture": "room_sprites/savepoint",
                    "pos": [o["x"], o["y"]],
                    "animation": "idle",
                })

        generated[nds_id] = {
            "name": rname,
            "w": r["w"],
            "h": r["h"],
            "json": {
                "bg": f"rooms/room{nds_id:04d}",
                "music": room_music(rname, r),
                "spawn": find_marker(r, "obj_markerA"),
                "exits": exits,
                "sprites": sprites,
                "colliders": colliders,
            },
        }

    # Nudge any spawn-in-collider clear across all Snowdin rooms
    nudged = 0
    for nds_id, info in generated.items():
        d = info["json"]
        new_sp = nudge_clear(d["spawn"], info["w"], info["h"], d["colliders"])
        if new_sp != d["spawn"]:
            d["spawn"] = new_sp
            nudged += 1
        for e in d["exits"]:
            tid = e["room_id"]
            if tid in generated:
                ti = generated[tid]
                ns = nudge_clear(e["spawn"], ti["w"], ti["h"], ti["json"]["colliders"])
                if ns != e["spawn"]:
                    e["spawn"] = ns
                    nudged += 1
        for c in d["colliders"]:
            ct = c.get("type", {})
            if isinstance(ct, dict) and ct.get("type") == "exit":
                tid = ct["room_id"]
                if tid in generated:
                    ti = generated[tid]
                    ns = nudge_clear(ct["spawn"], ti["w"], ti["h"], ti["json"]["colliders"])
                    if ns != ct["spawn"]:
                        ct["spawn"] = ns
                        nudged += 1

        with open(os.path.join(OUT_ROOMS, f"room{nds_id:04d}.json"), "w") as jf:
            json.dump(d, jf, indent=2)

    # Audit BFS + collider overlap
    adj = {nid: set() for nid in generated}
    bad = []
    for nid, info in generated.items():
        d = info["json"]
        for e in d["exits"]:
            adj[nid].add(e["room_id"])
            if e["room_id"] in generated:
                sx, sy = e["spawn"]
                for c in generated[e["room_id"]]["json"]["colliders"]:
                    if overlap((sx, sy + 20, 19, 9), c["rect"]):
                        bad.append((nid, "exit", e["room_id"], (sx, sy), c["rect"]))
        for c in d["colliders"]:
            ct = c.get("type", {})
            if isinstance(ct, dict) and ct.get("type") == "exit":
                adj[nid].add(ct["room_id"])
                if ct["room_id"] in generated:
                    sx, sy = ct["spawn"]
                    for tc in generated[ct["room_id"]]["json"]["colliders"]:
                        if overlap((sx, sy + 20, 19, 9), tc["rect"]):
                            bad.append((nid, "door", ct["room_id"], (sx, sy), tc["rect"]))

    seen = {39}
    q = deque([39])
    while q:
        u = q.popleft()
        for v in sorted(adj.get(u, [])):
            if v in generated and v not in seen:
                seen.add(v)
                q.append(v)

    # Convert Snowdin OGGs -> 22.05kHz stereo WAV
    converted_audio = []
    for ogg in SNOWDIN_OGGS:
        src = os.path.join(STEAM_DIR, ogg)
        dst = os.path.join(OUT_AUDIO, ogg.replace(".ogg", ".wav"))
        if os.path.exists(src):
            subprocess.run(
                ["ffmpeg", "-y", "-i", src, "-ar", "22050", "-ac", "2", "-c:a", "pcm_s16le", dst],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            converted_audio.append(os.path.basename(dst))

    print(f"Generated {len(generated)} Snowdin rooms (room0039..room0076), nudged={nudged}, bad_spawns={len(bad)}")
    print(f"BFS reachable from room0039: {len(seen)}/{len(generated)} -> unreachable: {sorted(set(generated.keys()) - seen)}")
    print(f"Converted {len(converted_audio)} WAVs: {converted_audio}")


if __name__ == "__main__":
    main()
