import typing

if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import (
        Cutscene,
        WaitTypes,
        FlagOffsets,
        BtlActionOff,
        EnemyID,
        Target,
        TargetType,
    )
else:
    from CutsceneTypes import *

NAPSTABLOOK_DONE_FLAG = 12
NAPSTABLOOK_CHEER_FLAG = 221


def cutscene(c: Cutscene):
    c.player_control(False)
    c.set_collider_enabled(1, False)

    c.dialogue_centered(10, "", 0, 0, "", "", Target(TargetType.NULL), "", "",
                        type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)

    c.start_battle([EnemyID.NAPSTABLOOK], 0, 56, 63, 144, 75)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_ghostbattle.wav", True)
    c.wait(WaitTypes.ENTER)

    loop_pos = c.wtr.tell()
    c.battle_action(5)
    c.wait(WaitTypes.BATTLE_ACTION)

    c.cmp_enemy_hp(0, "<=", 0)
    won_jump = c.jump_if()

    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT)
    check_jump = c.jump_if()

    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 1)
    cheer_jump = c.jump_if()

    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 2)
    flirt_jump = c.jump_if()

    attack_phase = c.jump()

    c.bind(check_jump)
    c.dialogue_flavor(20, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    att_from_check = c.jump()

    c.bind(cheer_jump)
    c.bind(flirt_jump)
    c.enemy_command(0, 0)  # ADVANCE_CHEER
    c.add_flag(NAPSTABLOOK_CHEER_FLAG, 1)
    c.cmp_flag(NAPSTABLOOK_CHEER_FLAG, ">=", 3)
    spared_jump = c.jump_if()
    c.dialogue_flavor(30, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)

    c.bind(attack_phase)
    c.bind(att_from_check)
    c.dialogue_flavor(40, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.start_battle_attacks()
    c.wait(WaitTypes.BATTLE_ATTACK)
    c.jump(loop_pos)

    c.bind(spared_jump)
    c.stop_bgm()
    c.dialogue_flavor(50, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)

    c.bind(won_jump)
    c.stop_bgm()
    c.set_flag(NAPSTABLOOK_DONE_FLAG, 1)
    c.exit_battle(won=True)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_ruins.wav", True)
    c.player_control(True)
