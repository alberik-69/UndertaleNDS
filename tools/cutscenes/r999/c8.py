import typing
if typing.TYPE_CHECKING:
    from tools.CutsceneTypes import (
        Cutscene,
        WaitTypes,
        Target,
        TargetType,
        SpriteIDs,
        FlagOffsets,
        BtlActionOff,
    )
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

    loop_pos = c.wtr.tell()
    c.battle_action(10)
    c.wait(WaitTypes.BATTLE_ACTION)

    c.cmp_enemy_hp(0, "<=", 0)
    won_jump = c.jump_if()

    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.FLEE)
    flee_jump = c.jump_if()

    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.SPARE)
    spare_jump = c.jump_if()

    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 0)
    act0_jump = c.jump_if()
    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 1)
    act1_jump = c.jump_if()
    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 2)
    act2_jump = c.jump_if()
    c.cmp_flag(FlagOffsets.BATTLE_ACTION, "==", BtlActionOff.ACT + 3)
    act3_jump = c.jump_if()

    attack_phase = c.jump()

    c.bind(act0_jump)
    c.dialogue_flavor(20, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    act0_done = c.jump()
    c.bind(act1_jump)
    c.dialogue_flavor(21, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    act1_done = c.jump()
    c.bind(act2_jump)
    c.dialogue_flavor(22, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    act2_done = c.jump()
    c.bind(act3_jump)
    c.dialogue_flavor(23, type_sound="SND_TXT1.wav")
    c.wait(WaitTypes.DIALOGUE)
    act3_done = c.jump()

    c.bind(attack_phase)
    c.bind(act0_done)
    c.bind(act1_done)
    c.bind(act2_done)
    c.bind(act3_done)
    c.start_battle_attacks()
    c.wait(WaitTypes.BATTLE_ATTACK)
    c.jump(loop_pos)

    c.bind(won_jump)
    c.bind(flee_jump)
    c.bind(spare_jump)
    c.stop_bgm()
    c.exit_battle(won=True)
    c.wait(WaitTypes.EXIT)
    c.start_bgm("mus_ruins.wav", True)
    c.player_control(True)
