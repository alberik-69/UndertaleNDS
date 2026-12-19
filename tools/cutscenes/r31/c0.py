import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType, WaitTypes, FlagOffsets
else:
    from CutsceneTypes import *


def cutscene(c: Cutscene):
    c.player_control(False)
    c.set_collider_enabled(9, False)
    c.play_sfx("snd_heal_c.wav")
    c.max_health()
    c.dialogue_centered(10, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.cmp_flag(FlagOffsets.DIALOGUE_OPTION, "==", 0)  # Yes
    no_jump = c.jump_if_not()
    c.add_item(7)  # BUTTERSCOTCH_PIE
    c.dialogue_centered(20, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.bind(no_jump)
    c.set_flag(14, 1)
    c.player_control(True)
