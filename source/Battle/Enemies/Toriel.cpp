#include "Battle/Enemies/Toriel.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/TorielAttack.hpp"
#include "Engine/Audio.hpp"
#include "Engine/Sprite.hpp"
#include "Save.hpp"
#include <memory>

Toriel::Toriel(Battle *battle) : Enemy(battle) {
  loadName(3);
  _maxHp = 440;
  _hp = _maxHp;
  _defense = 1;
  _actOptionCount = 2;
  loadActText(3);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_torielboss");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Toriel::enter() {
  Engine::spriteSetShown(_spr, true);
  _spr->setAnimation(_spr->nameToAnimId("gfx"));
}

std::shared_ptr<Engine::Sprite> Toriel::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Toriel::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  if (_hp <= 150)
    _defense = 0;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Toriel::canBeSpared() { return _spareCount >= 14; }

void Toriel::doAct(int actId) {
  auto act = static_cast<TorielActs>(actId);
  if (act == TorielActs::TALK)
    _talkCount++;
}

void Toriel::enemyCommand(u8 command) {
  auto cmd = static_cast<TorielCommands>(command);
  if (cmd == TorielCommands::ADVANCE_SPARE) {
    _spareCount++;
    if (_spareCount == 12 || _spareCount == 13) {
      _spr->setAnimation(_spr->nameToAnimId("sidesad"));
    } else if (_spareCount == 14) {
      Audio2::stopBGMusic();
      _spr->setAnimation(_spr->nameToAnimId("sad"));
    } else if (_spareCount >= 15 && _spareCount < 25) {
      _spr->setAnimation(_spr->nameToAnimId("sadhappy"));
    } else if (_spareCount >= 25) {
      _spared = true;
    }
  } else if (cmd == TorielCommands::RESET_IDLE) {
    if (_spareCount < 12)
      _spr->setAnimation(_spr->nameToAnimId("gfx"));
  }
}

std::unique_ptr<BattleAttack> Toriel::getBattleAttack() {
  if (_spareCount >= 14)
    return std::make_unique<BtlAttacks::TorielAttack>(
        _battle, BtlAttacks::TorielAttackPattern::NONE);

  if (_battle->_save->hp <= 2)
    return std::make_unique<BtlAttacks::TorielAttack>(
        _battle, BtlAttacks::TorielAttackPattern::MERCY_AVOID);

  _attackTurn++;
  auto pattern = (_attackTurn % 2 == 1)
                     ? BtlAttacks::TorielAttackPattern::HELIX_RAIN
                     : BtlAttacks::TorielAttackPattern::SWEEPING_HAND;
  return std::make_unique<BtlAttacks::TorielAttack>(_battle, pattern);
}

void Toriel::slashFinished() {
  _spr->setAnimation(_spr->nameToAnimId("hurt"));
}

void Toriel::damageAnimationEnd_StillAlive() {
  if (_hp <= 0)
    return;
  if (_spareCount >= 14)
    _spr->setAnimation(_spr->nameToAnimId("sad"));
  else
    _spr->setAnimation(_spr->nameToAnimId("gfx"));
}

void Toriel::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Toriel::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Toriel::hideSpritesDisintegrated() { Engine::spriteSetShown(_spr, false); }
