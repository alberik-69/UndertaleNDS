import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import Cutscene, Target, TargetType, WaitTypes, FlagOffsets
else:
    from CutsceneTypes import *


CANDY_FLAG = 19


def cutscene(c: Cutscene):
    c.player_control(False)
    c.cmp_flag(CANDY_FLAG, ">=", 4)
    spilled_jump = c.jump_if()

    c.dialogue_centered(10, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.cmp_flag(FlagOffsets.DIALOGUE_OPTION, "==", 0)  # Yes
    no_jump = c.jump_if_not()

    c.cmp_flag(CANDY_FLAG, "==", 3)
    spill_now_jump = c.jump_if()

    c.cmp_flag(CANDY_FLAG, "==", 2)
    take3_jump = c.jump_if()

    c.cmp_flag(CANDY_FLAG, "==", 1)
    take2_jump = c.jump_if()

    # Take 1 (0 -> 1)
    c.play_sfx("snd_select.wav")
    c.add_item(1)  # MONSTER_CANDY
    c.set_flag(CANDY_FLAG, 1)
    c.dialogue_centered(20, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    end1 = c.jump()

    c.bind(take2_jump)
    c.play_sfx("snd_select.wav")
    c.add_item(1)
    c.set_flag(CANDY_FLAG, 2)
    c.dialogue_centered(21, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    end2 = c.jump()

    c.bind(take3_jump)
    c.play_sfx("snd_select.wav")
    c.add_item(1)
    c.set_flag(CANDY_FLAG, 3)
    c.dialogue_centered(22, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    end3 = c.jump()

    c.bind(spill_now_jump)
    c.set_flag(CANDY_FLAG, 4)
    c.play_sfx("snd_noise.wav")
    c.dialogue_centered(30, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    end4 = c.jump()

    c.bind(spilled_jump)
    c.dialogue_centered(50, "", 0, 0, "", "",
                        Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)

    c.bind(no_jump)
    c.bind(end1)
    c.bind(end2)
    c.bind(end3)
    c.bind(end4)
    c.player_control(True)
