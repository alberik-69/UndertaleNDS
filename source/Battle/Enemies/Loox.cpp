#include "Battle/Enemies/Loox.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/RuinsEnemyAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

Loox::Loox(Battle *battle) : Enemy(battle) {
  loadName(7);
  _maxHp = 50;
  _hp = _maxHp;
  _defense = 4;
  _expOnKill = 7;
  _goldOnWin = 5;
  _actOptionCount = 3;
  loadActText(7);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_loox");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Loox::enter() { Engine::spriteSetShown(_spr, true); }

std::shared_ptr<Engine::Sprite> Loox::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Loox::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Loox::canBeSpared() { return _canBeSpared; }

void Loox::doAct(int actId) {
  if (static_cast<LooxActs>(actId) == LooxActs::DONT_PICK_ON)
    _canBeSpared = true;
}

std::unique_ptr<BattleAttack> Loox::getBattleAttack() {
  return std::make_unique<BtlAttacks::RuinsEnemyAttack>(
      _battle, BtlAttacks::RuinsAttackKind::LOOX, _attackTurn++);
}

void Loox::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Loox::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Loox::hideSpritesDisintegrated() { Engine::spriteSetShown(_spr, false); }
