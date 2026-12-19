#!/usr/bin/env python3
"""
General Undertale -> UndertaleNDS area converter (Waterfall, Hotland, CORE, New Home).
Reads Steam v1.08 data.win + UndertaleDecomp (NXTALE.yyp + Alarm_2.gml door rules)
and outputs ROOM v13 JSONs, 1:1 PNG BGs, and 22.05kHz stereo IMA-ADPCM WAVs
to work/generated_<area>/{rooms,bg,audio}/ without touching UndertaleNDS/.
"""

import argparse
import io
import json
import os
import re
import struct
import subprocess
import sys
from collections import deque
from PIL import Image

DATA_WIN = "/home/alberik/.local/share/Steam/steamapps/common/Undertale/data.win"
STEAM_DIR = "/home/alberik/.local/share/Steam/steamapps/common/Undertale"
DECOMP_DIR = "/home/alberik/Documents/4jcraft/undertale NDS port/references/UndertaleDecomp"
WORK_DIR = "/home/alberik/Documents/4jcraft/undertale NDS port/work"
TOOLS_DIR = "/home/alberik/Documents/4jcraft/undertale NDS port/UndertaleNDS/tools"

# Area slices in NXTALE.yyp RoomOrderNodes: (start_yyp_idx, end_yyp_idx_inclusive, nds_start_id, prev_room_name, next_room_name)
AREAS = {
    "waterfall": (83, 137, 77, "room_fogroom", "room_fire1"),
    "hotland": (138, 188, 132, "room_water_undynefinal3", "room_fire_precore"),
    "core": (189, 216, 183, "room_fire_elevator_r3", "room_castle_elevatorout"),
    "newhome": (217, 239, 211, "room_fire_finalelevator", None),
}

AREA_OGGS = {
    "waterfall": [
        "mus_waterfall.ogg", "mus_quietwater.ogg", "mus_undynetwo.ogg",
        "mus_undynefast.ogg", "mus_undyneboss.ogg", "mus_napstahouse.ogg",
        "mus_napstachords.ogg", "mus_temvillage.ogg", "mus_temshop.ogg",
        "mus_shop.ogg", "mus_birdsong.ogg", "mus_musicbox.ogg",
    ],
    "hotland": [
        "mus_lab.ogg", "mus_anothermedium.ogg", "mus_mettaton.ogg",
        "mus_mtgameshow.ogg", "mus_news.ogg", "mus_spider.ogg",
        "mus_hotel.ogg", "mus_hotel_battle.ogg", "mus_confession.ogg",
        "mus_operahouse.ogg", "mus_shop.ogg",
    ],
    "core": [
        "mus_core.ogg", "mus_core_ambience.ogg", "mus_mettaton_pretransform.ogg",
        "mus_mettaton_ex.ogg", "mus_elevator.ogg",
    ],
    "newhome": [
        "mus_bergentruckung.ogg", "mus_vsasgore.ogg",
        "mus_barrier.ogg", "mus_z_ending.ogg",
    ],
}

DOOR_MARKERS = {
    "obj_doorA": "obj_markerA",
    "obj_doorAmusicfade": "obj_markerA",
    "obj_doorB": "obj_markerB",
    "obj_doorBmusicfade": "obj_markerB",
    "obj_doorC": "obj_markerD",
    "obj_doorD": "obj_markerC",
    "obj_door_s_musfade": "obj_markers",
    "obj_door_t": "obj_markert",
    "obj_door_u": "obj_markeru",
    "obj_door_v": "obj_markerv",
    "obj_door_w": "obj_markerw",
    "obj_door_ruins13": "obj_markerX",
    "obj_doorXmusicfade": "obj_markerX",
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


def load_yyp_rooms() -> list[str]:
    with open(os.path.join(DECOMP_DIR, "NXTALE.yyp")) as f:
        yyp = json.loads(re.sub(r",(\s*[}\]])", r"\1", f.read()))
    return [r["roomId"]["name"] for r in yyp.get("RoomOrderNodes", [])]


def load_door_rules() -> dict[str, dict[str, list[str]]]:
    """Parse if (room == X ...) room_goto(Y) from UndertaleDecomp Alarm_2.gml for special doors."""
    rules: dict[str, dict[str, list[str]]] = {}
    for dname in ("obj_door_s_musfade", "obj_door_t", "obj_door_u", "obj_door_v", "obj_door_w", "obj_door_ruins13", "obj_doorXmusicfade"):
        p = os.path.join(DECOMP_DIR, "objects", dname, "Alarm_2.gml")
        if not os.path.exists(p):
            continue
        mapping: dict[str, list[str]] = {}
        cur_room = None
        for line in open(p):
            m_if = re.search(r"\broom\s*==\s*(room_\w+)", line)
            if m_if:
                cur_room = m_if.group(1)
            m_go = re.search(r"room_goto\((room_\w+)\)", line)
            if m_go and cur_room:
                mapping.setdefault(cur_room, []).append(m_go.group(1))
        rules[dname] = mapping
    return rules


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
        "obj_overworld", "obj_encounter", "obj_savepoint", "obj_npc_marker",
        "obj_plot", "obj_unfader", "obj_readable", "obj_interactable",
        "obj_trigger", "obj_event", "obj_trophy", "obj_fader", "obj_boundary",
        "obj_warp", "obj_watermusic", "obj_firemusic", "obj_coremusic",
        "obj_castlemusic", "obj_housemusic", "obj_tundramusic", "obj_townmusic",
        "obj_sansmusic", "obj_mettmusic", "obj_asgmusic", "obj_mus",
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


def area_music(area: str, rname: str) -> str:
    if area == "waterfall":
        if "temvillage" in rname or "temshop" in rname:
            return "mus_temvillage.wav"
        if "blookhouse" in rname:
            return "mus_napstahouse.wav"
        if "undynehouse" in rname:
            return "mus_undynefast.wav"
        if "preundyne" in rname or "undynebridge" in rname:
            return "mus_undynetwo.wav"
        if "quietwater" in rname or "statue" in rname or "piano" in rname or "waterfall" in rname:
            return "mus_quietwater.wav"
        return "mus_waterfall.wav"
    if area == "hotland":
        if "lab" in rname:
            return "mus_lab.wav"
        if "hotel" in rname or "restaurant" in rname:
            return "mus_hotel.wav"
        if "spider" in rname:
            return "mus_spider.wav"
        if "cookingshow" in rname or "newsreport" in rname:
            return "mus_mettaton.wav"
        return "mus_anothermedium.wav"
    if area == "core":
        if "elevator" in rname:
            return "mus_elevator.wav"
        return "mus_core.wav"
    if area == "newhome":
        if "throneroom" in rname or "prebarrier" in rname:
            return "mus_bergentruckung.wav"
        if "barrier" in rname:
            return "mus_barrier.wav"
        return "mus_undertale.wav"
    return ""


def overlap(r1, r2):
    x1, y1, w1, h1 = r1
    x2, y2, w2, h2 = r2
    return not (x1 + w1 <= x2 or x2 + w2 <= x1 or y1 + h1 <= y2 or y2 + h2 <= y1)


def nudge_clear(pt: list[int], room_w: int, room_h: int, colliders: list[dict]) -> list[int]:
    walls = [c["rect"] for c in colliders]
    px, py = pt
    if not any(overlap((px, py + 20, 19, 9), w) for w in walls):
        return [px, py]
    for rad in range(4, 96, 4):
        for dx, dy in ((0, -rad), (0, rad), (-rad, 0), (rad, 0), (-rad, -rad), (rad, -rad), (-rad, rad), (rad, rad)):
            nx = max(0, min(room_w - 20, px + dx))
            ny = max(0, min(room_h - 30, py + dy))
            if not any(overlap((nx, ny + 20, 19, 9), w) for w in walls):
                return [nx, ny]
    return [px, py]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--area", required=True, choices=list(AREAS.keys()))
    args = parser.parse_args()
    area = args.area

    yyp_rooms = load_yyp_rooms()
    door_rules = load_door_rules()
    dw = DataWin(DATA_WIN)

    s_idx, e_idx, nds_start, prev_room, next_room = AREAS[area]
    chain = [(nds_start + k, yyp_rooms[s_idx + k]) for k in range(e_idx - s_idx + 1)]
    name_to_nds = {name: nid for nid, name in chain}
    if prev_room:
        name_to_nds[prev_room] = nds_start - 1
    if next_room:
        name_to_nds[next_room] = nds_start + len(chain)

    out_base = os.path.join(WORK_DIR, f"generated_{area}")
    out_rooms = os.path.join(out_base, "rooms")
    out_bg = os.path.join(out_base, "bg")
    out_audio = os.path.join(out_base, "audio")
    os.makedirs(out_rooms, exist_ok=True)
    os.makedirs(out_bg, exist_ok=True)
    os.makedirs(out_audio, exist_ok=True)

    generated = {}
    for k, (nds_id, rname) in enumerate(chain):
        yyp_i = s_idx + k
        r = dw.rooms[rname]
        render_room_bg(dw, r, os.path.join(out_bg, f"room{nds_id:04d}.png"))

        colliders = []
        for o in r["objs"]:
            on = o["name"]
            if on.startswith(("obj_solid", "obj_sdl", "obj_sdr", "obj_sul", "obj_sur", "obj_plotwall")) or on == "obj_savepoint":
                _, bw, bh, _ = dw.sprts[o["spr_id"]] if o["spr_id"] >= 0 else ("", 20, 20, 0)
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
            oname = o["name"]
            if oname not in DOOR_MARKERS:
                continue
            target_name = None
            if oname in ("obj_doorA", "obj_doorAmusicfade"):
                target_name = yyp_rooms[yyp_i + 1] if yyp_i + 1 < len(yyp_rooms) else None
            elif oname in ("obj_doorB", "obj_doorBmusicfade"):
                target_name = yyp_rooms[yyp_i - 1] if yyp_i - 1 >= 0 else None
            elif oname == "obj_doorC":
                target_name = yyp_rooms[yyp_i + 2] if yyp_i + 2 < len(yyp_rooms) else None
            elif oname == "obj_doorD":
                target_name = yyp_rooms[yyp_i - 2] if yyp_i - 2 >= 0 else None
            else:
                cands = [c for c in door_rules.get(oname, {}).get(rname, []) if c in name_to_nds]
                target_name = cands[-1] if cands else None

            if not target_name or target_name not in name_to_nds or target_name not in dw.rooms:
                continue
            target_id = name_to_nds[target_name]
            spawn_pt = find_marker(dw.rooms[target_name], DOOR_MARKERS[oname])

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

        sprites = [
            {"texture": "room_sprites/savepoint", "pos": [o["x"], o["y"]], "animation": "idle"}
            for o in r["objs"] if o["name"] == "obj_savepoint"
        ]

        generated[nds_id] = {
            "name": rname,
            "w": r["w"],
            "h": r["h"],
            "json": {
                "bg": f"rooms/room{nds_id:04d}",
                "music": area_music(area, rname),
                "spawn": find_marker(r, "obj_markerA"),
                "exits": exits,
                "sprites": sprites,
                "colliders": colliders,
            },
        }

    nudged = 0
    for nds_id, info in generated.items():
        d = info["json"]
        ns = nudge_clear(d["spawn"], info["w"], info["h"], d["colliders"])
        if ns != d["spawn"]:
            d["spawn"] = ns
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

        with open(os.path.join(out_rooms, f"room{nds_id:04d}.json"), "w") as jf:
            json.dump(d, jf, indent=2)

    # Validate jsonToRoom.py + BFS + collider audit
    sys.path.insert(0, TOOLS_DIR)
    import jsonToRoom
    tmp_out = f"/tmp/test_{area}_out/rooms"
    os.makedirs(tmp_out, exist_ok=True)
    for nds_id in sorted(generated.keys()):
        jsonToRoom.convert(
            os.path.join(out_rooms, f"room{nds_id:04d}.json"),
            os.path.join(tmp_out, f"room{nds_id:04d}.room"),
        )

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
                        bad.append((nid, "exit", e["room_id"]))
        for c in d["colliders"]:
            ct = c.get("type", {})
            if isinstance(ct, dict) and ct.get("type") == "exit":
                adj[nid].add(ct["room_id"])
                if ct["room_id"] in generated:
                    sx, sy = ct["spawn"]
                    for tc in generated[ct["room_id"]]["json"]["colliders"]:
                        if overlap((sx, sy + 20, 19, 9), tc["rect"]):
                            bad.append((nid, "door", ct["room_id"]))

    seen = {nds_start}
    q = deque([nds_start])
    while q:
        u = q.popleft()
        for v in sorted(adj.get(u, [])):
            if v in generated and v not in seen:
                seen.add(v)
                q.append(v)

    # Convert audio to 22.05kHz stereo IMA-ADPCM WAV (compact for 128MB ROM budget)
    wavs = []
    for ogg in AREA_OGGS[area]:
        src = os.path.join(STEAM_DIR, ogg)
        dst = os.path.join(out_audio, ogg.replace(".ogg", ".wav"))
        if os.path.exists(src):
            subprocess.run(
                ["ffmpeg", "-y", "-i", src, "-ar", "22050", "-ac", "2", "-c:a", "adpcm_ima_wav", dst],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            wavs.append((os.path.basename(dst), os.path.getsize(dst)))

    total_wav_mb = sum(sz for _, sz in wavs) / (1024 * 1024)
    print(f"\n=== {area.upper()} SUMMARY ===")
    print(f"Rooms: room{nds_start:04d}..room{nds_start + len(chain) - 1:04d} ({len(chain)} rooms)")
    print(f"Nudged spawns: {nudged}, Bad spawns after audit: {len(bad)}")
    print(f"BFS reachable from room{nds_start:04d}: {len(seen)}/{len(chain)} -> unreachable: {sorted(set(generated.keys()) - seen)}")
    print(f"IMA-ADPCM WAVs ({len(wavs)}, total {total_wav_mb:.2f} MB): {[w for w, _ in wavs]}")


if __name__ == "__main__":
    main()
