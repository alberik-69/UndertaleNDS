import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType, WaitTypes
else:
    from CutsceneTypes import *

def cutscene(c: Cutscene):
    c.player_control(False)
    c.set_collider_enabled(9, False)
    c.dialogue_centered(
        10,
        "speaker/flowey", (256 - 50) // 2, (192 - 39) // 4, "talkIdle", "talkTalk",
        Target(TargetType.NULL),
        "",
        "",
        type_sound="snd_floweytalk1.wav",
    )
    c.wait(WaitTypes.DIALOGUE)
    c.set_flag(18, 1)
    c.player_control(True)
