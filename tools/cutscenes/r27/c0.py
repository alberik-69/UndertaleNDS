import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType, WaitTypes
else:
    from CutsceneTypes import *

def cutscene(c: Cutscene):
    c.player_control(False)
    c.set_collider_enabled(1, False)
    c.dialogue_centered(
        10,
        "speaker/toriel",
        (256 - 50) // 2,
        (192 - 39) // 4,
        "talkIdle",
        "talkTalk",
        Target(TargetType.NULL),
        "",
        "",
        type_sound="snd_txttor.wav",
    )
    c.wait(WaitTypes.DIALOGUE)
    c.set_flag(11, 1)
    c.player_control(True)
