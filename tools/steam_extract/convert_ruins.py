#!/usr/bin/env python3
"""
Convert remaining Undertale Ruins rooms (room_ruins12A -> room_ruinsexit,
mapped to UndertaleNDS room0014 -> room0038) from Steam v1.08 data.win
+ UndertaleDecomp room order/door rules into ROOM v13 JSONs and 1:1 PNG BGs.

Outputs to work/generated_ruins/{rooms,bg}/ without touching UndertaleNDS/.
"""

import io
import json
import os
import struct
import sys
from PIL import Image

DATA_WIN = "/home/alberik/.local/share/Steam/steamapps/common/Undertale/data.win"
OUT_BASE = "/home/alberik/Documents/4jcraft/undertale NDS port/work/generated_ruins"
OUT_ROOMS = os.path.join(OUT_BASE, "rooms")
OUT_BG = os.path.join(OUT_BASE, "bg")

# Ordered Ruins rooms from room_ruins12A (NDS room0014) to room_ruinsexit (NDS room0038),
# skipping unused room_ruins18OLD.
RUINS_CHAIN = [
    (14, "room_ruins12A"),
    (15, "room_ruins12"),
    (16, "room_ruins12B"),
    (17, "room_ruins13"),
    (18, "room_ruins14"),
    (19, "room_ruins15A"),
    (20, "room_ruins15B"),
    (21, "room_ruins15C"),
    (22, "room_ruins15D"),
    (23, "room_ruins15E"),
    (24, "room_ruins16"),
    (25, "room_ruins17"),
    (26, "room_ruins19"),
    (27, "room_torhouse1"),
    (28, "room_torhouse2"),
    (29, "room_torhouse3"),
    (30, "room_torielroom"),
    (31, "room_asrielroom"),
    (32, "room_kitchen"),
    (33, "room_basement1"),
    (34, "room_basement2"),
    (35, "room_basement3"),
    (36, "room_basement4"),
    (37, "room_basement5"),
    (38, "room_ruinsexit"),
]

# Full GM room progression for room_next / room_previous (matches NXTALE.yyp)
GM_RUINS_PREV = {
    "room_ruins12A": (13, "room_ruins11"),
    "room_ruins12": (14, "room_ruins12A"),
    "room_ruins12B": (15, "room_ruins12"),
    "room_ruins13": (16, "room_ruins12B"),
    "room_ruins14": (17, "room_ruins13"),
    "room_ruins15A": (18, "room_ruins14"),
    "room_ruins15B": (19, "room_ruins15A"),
    "room_ruins15C": (20, "room_ruins15B"),
    "room_ruins15D": (21, "room_ruins15C"),
    "room_ruins15E": (22, "room_ruins15D"),
    "room_ruins16": (23, "room_ruins15E"),
    "room_ruins17": (24, "room_ruins16"),
    "room_ruins19": (25, "room_ruins17"),  # skips room_ruins18OLD
    "room_torhouse1": (26, "room_ruins19"),
    "room_torhouse2": (27, "room_torhouse1"),
    "room_torhouse3": (28, "room_torhouse2"),
    "room_torielroom": (29, "room_torhouse3"),
    "room_asrielroom": (30, "room_torielroom"),
    "room_kitchen": (31, "room_asrielroom"),
    "room_basement1": (32, "room_kitchen"),
    "room_basement2": (33, "room_basement1"),
    "room_basement3": (34, "room_basement2"),
    "room_basement4": (35, "room_basement3"),
    "room_basement5": (36, "room_basement4"),
    "room_ruinsexit": (37, "room_basement5"),
}

NAME_TO_NDS = {name: nds_id for nds_id, name in RUINS_CHAIN}
NAME_TO_NDS["room_ruins11"] = 13

# Special obj_door_ruins13 pairs (from UndertaleDecomp obj_door_ruins13/Alarm_2.gml)
DOOR_RUINS13_TARGET = {
    "room_ruins12": "room_ruins13",
    "room_ruins13": "room_ruins12",
    "room_ruins15E": "room_ruins15A",
    "room_ruins16": "room_ruins19",
    "room_ruins19": "room_ruins16",
    "room_torhouse1": "room_basement1",
    "room_basement1": "room_torhouse1",
    "room_torhouse2": "room_kitchen",
    "room_kitchen": "room_torhouse2",
}

# obj_doorC (+2) / obj_doorD (-2) in Ruins
DOOR_C_TARGET = {
    "room_ruins15D": "room_ruins16",
    "room_torhouse1": "room_torhouse3",
    "room_torhouse3": "room_asrielroom",
}
DOOR_D_TARGET = {
    "room_ruins16": "room_ruins15D",
    "room_torhouse3": "room_torhouse1",
    "room_asrielroom": "room_torhouse3",
}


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
            l, r, b, t = struct.unpack_from("<4i", self.data, p + 12)
            tcnt = self.u32(p + 56)
            tp0 = self.u32(p + 60) if tcnt > 0 else 0
            res.append((name, w, h, (l, t, r, b), tp0))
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

    # 1. Background layers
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

    # 2. Tile layers sorted by depth descending (highest depth = furthest back)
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

    # 3. Static decorative/prop sprites (visible=true only; skip solids, editor icons, and dynamic story NPCs)
    skip_prefixes = (
        "obj_solid", "obj_sdl", "obj_sdr", "obj_sul", "obj_sur",
        "obj_door", "obj_demodoor", "obj_marker", "obj_mainchara",
        "obj_overworld", "obj_encounter", "obj_ruinsmusic", "obj_housemusic",
        "obj_basementmusic", "obj_savepoint", "obj_npc_marker", "obj_plot",
        "obj_torieltrigger", "obj_floweytrigger", "obj_unfader",
        "obj_readable", "obj_interactable", "obj_trigger", "obj_event",
        "obj_trophy", "obj_fader", "obj_boundary", "obj_warp",
        "obj_stair", "obj_downstairs",
        "obj_papyrus", "obj_sans", "obj_toriel", "obj_toroverworld",
        "obj_undyne", "obj_napstablook", "obj_alphys", "obj_mettaton",
        "obj_asgore", "obj_flowey", "obj_froggit", "obj_smallfrog", "obj_dummy",
    )
    for o in room["objs"]:
        nl = o["name"].lower()
        if not o["vis"] or o["spr_id"] < 0 or any(nl.startswith(p) for p in skip_prefixes) or "npc" in nl:
            continue
        _, sw, sh, _, tp0 = dw.sprts[o["spr_id"]]
        if tp0 == 0:
            continue
        simg = dw.crop_tpag(tp0)
        if o["sx"] != 1.0 or o["sy"] != 1.0:
            nw = max(1, int(round(simg.width * abs(o["sx"]))))
            nh = max(1, int(round(simg.height * abs(o["sy"]))))
            simg = simg.resize((nw, nh), Image.NEAREST)
        canvas.alpha_composite(simg, (o["x"], o["y"]))

    # Convert RGBA -> RGB (black background, compatible with pngToCbgf.py)
    canvas.convert("RGB").save(out_png)


def find_marker(room: dict, marker_name: str) -> list[int]:
    for o in room["objs"]:
        if o["name"] == marker_name:
            return [max(0, min(room["w"] - 20, o["x"])), max(0, min(room["h"] - 30, o["y"]))]
    return [room["w"] // 2, room["h"] // 2]


def find_default_spawn(room: dict) -> list[int]:
    for m in ("obj_markerA", "obj_markerB", "obj_markerX", "obj_markerC", "obj_markerD"):
        for o in room["objs"]:
            if o["name"] == m:
                return [max(0, min(room["w"] - 20, o["x"])), max(0, min(room["h"] - 30, o["y"]))]
    return [room["w"] // 2, room["h"] // 2]


def room_music(room_name: str, room: dict) -> str:
    obj_names = {o["name"] for o in room["objs"]}
    if "obj_housemusic" in obj_names or room_name.startswith(("room_torhouse", "room_torielroom", "room_asrielroom", "room_kitchen")):
        return "mus_house1.wav"
    if "obj_basementmusic" in obj_names or room_name.startswith("room_basement"):
        return "mus_intronoise.wav"
    if room_name == "room_ruinsexit":
        return ""
    return "mus_ruins.wav"


def main():
    os.makedirs(OUT_ROOMS, exist_ok=True)
    os.makedirs(OUT_BG, exist_ok=True)
    dw = DataWin(DATA_WIN)

    missing_bgm = set()
    z_audio_dir = "/home/alberik/Documents/4jcraft/undertale NDS port/UndertaleNDS/nitrofs/z_audio"

    for idx, (nds_id, rname) in enumerate(RUINS_CHAIN):
        r = dw.rooms[rname]
        bg_out = os.path.join(OUT_BG, f"room{nds_id:04d}.png")
        render_room_bg(dw, r, bg_out)

        music = room_music(rname, r)
        if music and not os.path.exists(os.path.join(z_audio_dir, music)):
            missing_bgm.add(music)

        # Colliders from obj_solid*, slopes, and solid props (respecting runtime image_xscale/yscale)
        solid_props = (
            "obj_savepoint", "obj_cheesetable1", "obj_candydish1",
            "obj_kitchentable", "obj_chairiel", "obj_lchair", "obj_rchair",
            "obj_asrielbed",
        )
        colliders = []
        for o in r["objs"]:
            on = o["name"]
            if on.startswith(("obj_solid", "obj_sdl", "obj_sdr", "obj_sul", "obj_sur", "obj_plotwall")) or on in solid_props:
                if o["spr_id"] >= 0:
                    _, bw, bh, _, _ = dw.sprts[o["spr_id"]]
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

        # Exits (both side exits for screen-edge doors and exit colliders for interior doors)
        exits = []
        seen_sides = set()
        for o in r["objs"]:
            oname = o["name"]
            target_name = None
            marker = "obj_markerA"
            if oname in ("obj_doorA", "obj_doorAmusicfade"):
                if idx + 1 < len(RUINS_CHAIN):
                    target_name = RUINS_CHAIN[idx + 1][1]
                marker = "obj_markerA"
            elif oname in ("obj_doorB", "obj_doorBmusicfade"):
                if rname in GM_RUINS_PREV:
                    target_name = GM_RUINS_PREV[rname][1]
                marker = "obj_markerB"
            elif oname == "obj_doorC":
                target_name = DOOR_C_TARGET.get(rname)
                marker = "obj_markerD"
            elif oname == "obj_doorD":
                target_name = DOOR_D_TARGET.get(rname)
                marker = "obj_markerC"
            elif oname == "obj_door_ruins13":
                target_name = DOOR_RUINS13_TARGET.get(rname)
                marker = "obj_markerX"
            elif oname == "obj_demodoorA" and rname == "room_ruinsexit":
                # Final Ruins exit (loop to self or future Snowdin room 39)
                target_name = "room_ruinsexit"
                marker = "obj_markerA"

            if not target_name or target_name not in NAME_TO_NDS:
                continue
            target_id = NAME_TO_NDS[target_name]
            target_room = dw.rooms[target_name]
            spawn_pt = find_marker(target_room, marker)

            dw_w = max(1, int(round(20 * abs(o["sx"]))))
            dw_h = max(1, int(round(20 * abs(o["sy"]))))
            ox, oy = o["x"], o["y"]

            # Screen-edge door -> RoomSideExit; interior door -> exit collider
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

        # Sprites (save points)
        sprites = []
        for o in r["objs"]:
            if o["name"] == "obj_savepoint":
                sprites.append({
                    "texture": "room_sprites/savepoint",
                    "pos": [o["x"], o["y"]],
                    "animation": "idle",
                })

        default_spawn = find_default_spawn(r)
        room_json = {
            "bg": f"rooms/room{nds_id:04d}",
            "music": music,
            "spawn": default_spawn,
            "exits": exits,
            "sprites": sprites,
            "colliders": colliders,
        }
        with open(os.path.join(OUT_ROOMS, f"room{nds_id:04d}.json"), "w") as jf:
            json.dump(room_json, jf, indent=2)

    print(f"Generated {len(RUINS_CHAIN)} ROOM v13 JSONs and 1:1 PNGs in {OUT_BASE}")
    print(f"Missing BGM tracks in z_audio/: {sorted(missing_bgm)}")


if __name__ == "__main__":
    main()
