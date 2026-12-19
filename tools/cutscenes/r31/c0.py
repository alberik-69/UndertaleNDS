import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType, WaitTypes
else:
    from CutsceneTypes import *

def cutscene(c: Cutscene):
    c.player_control(False)
    c.set_collider_enabled(9, False)
    c.play_sfx("snd_heal_c.wav")
    c.max_health()
    c.dialogue_centered(
        10,
        "", 0, 0, "", "",
        Target(TargetType.NULL),
        "",
        "",
        type_sound="snd_heal_c.wav",
    )
    c.wait(WaitTypes.DIALOGUE)
    c.set_flag(14, 1)
    c.player_control(True)
