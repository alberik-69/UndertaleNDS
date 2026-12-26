#include "Battle/Enemies/Vegetoid.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/RuinsEnemyAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

Vegetoid::Vegetoid(Battle *battle) : Enemy(battle) {
  loadName(8);
  _maxHp = 72;
  _hp = _maxHp;
  _defense = 0;
  _expOnKill = 6;
  _goldOnWin = 1;
  _actOptionCount = 4;
  loadActText(8);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_vegetoid");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Vegetoid::enter() { Engine::spriteSetShown(_spr, true); }

std::shared_ptr<Engine::Sprite> Vegetoid::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Vegetoid::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Vegetoid::canBeSpared() { return _canBeSpared; }

void Vegetoid::doAct(int actId) {
  if (static_cast<VegetoidActs>(actId) == VegetoidActs::DINNER)
    _canBeSpared = true;
}

std::unique_ptr<BattleAttack> Vegetoid::getBattleAttack() {
  return std::make_unique<BtlAttacks::RuinsEnemyAttack>(
      _battle, BtlAttacks::RuinsAttackKind::VEGETOID, _attackTurn++);
}

void Vegetoid::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Vegetoid::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Vegetoid::hideSpritesDisintegrated() { Engine::spriteSetShown(_spr, false); }
