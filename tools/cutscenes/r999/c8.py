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

    c.start_battle([8], 0, 56, 63, 144, 75)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_battle1.wav", True)
    c.wait(WaitTypes.ENTER)

    c.battle_action(10)
    c.wait(WaitTypes.BATTLE_ACTION)

    c.stop_bgm()
    c.exit_battle(won=True)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_ruins.wav", True)
    c.player_control(True)
