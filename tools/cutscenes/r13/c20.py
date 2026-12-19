import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType
else:
    from CutsceneTypes import *

SPIKE_IDS = [1, 2, 3, 4, 5, 6]

def cutscene(c: Cutscene):
    c.player_control(True)
    c.cmp_flag(6, "!=", 3)
    not_done = c.jump_if()

    for i in SPIKE_IDS:
        c.set_animation(Target(TargetType.SPRITE, i), "down")
    c.set_collider_enabled(3, False)
    c.play_sfx("snd_screenshake.wav")
    c.screen_shake(5, 18)

    c.bind(not_done)
