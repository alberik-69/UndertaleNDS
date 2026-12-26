#include "Battle/Enemies/Whimsun.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/RuinsEnemyAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

Whimsun::Whimsun(Battle *battle) : Enemy(battle) {
  loadName(5);
  _maxHp = 10;
  _hp = _maxHp;
  _defense = 0;
  _expOnKill = 2;
  _goldOnWin = 2;
  _actOptionCount = 3;
  loadActText(5);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_whimsun");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Whimsun::enter() { Engine::spriteSetShown(_spr, true); }

std::shared_ptr<Engine::Sprite> Whimsun::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Whimsun::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Whimsun::canBeSpared() { return _canBeSpared; }

void Whimsun::doAct(int actId) {
  if (static_cast<WhimsunActs>(actId) == WhimsunActs::CONSOLE)
    _canBeSpared = true;
}

std::unique_ptr<BattleAttack> Whimsun::getBattleAttack() {
  return std::make_unique<BtlAttacks::RuinsEnemyAttack>(
      _battle, BtlAttacks::RuinsAttackKind::WHIMSUN, _attackTurn++);
}

void Whimsun::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Whimsun::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Whimsun::hideSpritesDisintegrated() { Engine::spriteSetShown(_spr, false); }
