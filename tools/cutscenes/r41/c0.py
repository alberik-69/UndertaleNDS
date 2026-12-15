import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType, WaitTypes
else:
    from CutsceneTypes import *


def cutscene(c: Cutscene):
    c.player_control(False)
    c.set_collider_enabled(1, False)
    c.dialogue_centered(10, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="snd_txtpap.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.dialogue_centered(20, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="snd_txtsans.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.set_flag(9, 1)
    c.player_control(True)
