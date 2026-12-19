import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, WaitTypes, Target, TargetType, SpriteIDs
else:
    from CutsceneTypes import *

def cutscene(c: Cutscene):
    c.player_control(False)
    c.load_sprite_relative(
        SpriteIDs.SPR_EXC_ROOM, 5, -13, "room_sprites/spr_exc",
        Target(TargetType.PLAYER),
    )
    c.play_sfx("snd_b.wav")
    c.wait(WaitTypes.FRAMES, 25)
    c.unload_sprite(SpriteIDs.SPR_EXC_ROOM)

    c.start_battle([9], 0, 56, 63, 144, 75)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_battle1.wav", True)
    c.wait(WaitTypes.ENTER)

    loop_pos = c.wtr.tell()
    c.battle_action(11)
    c.wait(WaitTypes.BATTLE_ACTION)

    c.cmp_enemy_hp(0, "<=", 0)
    won_jump = c.jump_if()

    c.start_battle_attacks()
    c.wait(WaitTypes.BATTLE_ATTACK)
    c.jump(loop_pos)

    c.bind(won_jump)
    c.stop_bgm()
    c.exit_battle(won=True)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_ruins.wav", True)
    c.player_control(True)
