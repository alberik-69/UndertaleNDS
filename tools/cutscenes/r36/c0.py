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

TORIEL_BEATEN_FLAG = 7
TORIEL_SPARE_COUNT_FLAG = 220  # Battle-scoped flag (cleared on battle start)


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
        Target(TargetType.PLAYER),
        "",
        "",
        type_sound="snd_txttor.wav",
    )
    c.wait(WaitTypes.DIALOGUE)

    c.start_battle([EnemyID.TORIEL], 0, 56, 63, 144, 75)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_boss1.wav", True)
    c.wait(WaitTypes.ENTER)

    # Battle turn loop
    loop_pos = c.wtr.tell()
    c.battle_action(4)
    c.wait(WaitTypes.BATTLE_ACTION)

    # Check if Toriel was defeated
    c.cmp_enemy_hp(0, "<=", 0)
    won_jump = c.jump_if()

    # Check if player chose ACT -> Check
    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT)
    check_jump = c.jump_if()

    # Check if player chose ACT -> Talk
    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 1)
    talk_jump = c.jump_if()

    # Check if player chose SPARE
    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.SPARE)
    spare_jump = c.jump_if()

    attack_phase = c.jump()

    # == CHECK ==
    c.bind(check_jump)
    c.dialogue_flavor(20, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    attack_phase_from_check = c.jump()

    # == TALK ==
    c.bind(talk_jump)
    c.dialogue_flavor(30, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    attack_phase_from_talk = c.jump()

    # == SPARE ==
    c.bind(spare_jump)
    c.enemy_command(0, 0)  # TorielCommands::ADVANCE_SPARE
    c.add_flag(TORIEL_SPARE_COUNT_FLAG, 1)
    c.cmp_flag(TORIEL_SPARE_COUNT_FLAG, ">=", 14)
    spared_jump = c.jump_if()

    c.dialogue_flavor(40, type_sound="snd_txttor.wav")
    c.wait(WaitTypes.DIALOGUE)

    # == ENEMY ATTACK PHASE ==
    c.bind(attack_phase)
    c.bind(attack_phase_from_check)
    c.bind(attack_phase_from_talk)
    c.dialogue_flavor(40, type_sound="snd_txttor.wav")
    c.wait(WaitTypes.DIALOGUE)
    c.start_battle_attacks()
    c.wait(WaitTypes.BATTLE_ATTACK)
    c.jump(loop_pos)

    # == SPARED ==
    c.bind(spared_jump)
    c.stop_bgm()
    c.dialogue_flavor(50, type_sound="snd_txttor.wav")
    c.wait(WaitTypes.DIALOGUE)

    # == VICTORY / EXIT BATTLE ==
    c.bind(won_jump)
    c.stop_bgm()
    c.set_flag(TORIEL_BEATEN_FLAG, 1)
    c.exit_battle(won=True)
    c.wait(WaitTypes.EXIT)
    c.player_control(True)
