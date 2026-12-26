#include "Battle/Enemies/Moldsmal.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/RuinsEnemyAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

Moldsmal::Moldsmal(Battle *battle) : Enemy(battle) {
  loadName(6);
  _maxHp = 50;
  _hp = _maxHp;
  _defense = 0;
  _expOnKill = 3;
  _goldOnWin = 3;
  _actOptionCount = 3;
  loadActText(6);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_moldsmal");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Moldsmal::enter() { Engine::spriteSetShown(_spr, true); }

std::shared_ptr<Engine::Sprite> Moldsmal::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Moldsmal::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Moldsmal::canBeSpared() { return _canBeSpared; }

void Moldsmal::doAct(int actId) {
  if (static_cast<MoldsmalActs>(actId) == MoldsmalActs::IMITATE)
    _canBeSpared = true;
}

std::unique_ptr<BattleAttack> Moldsmal::getBattleAttack() {
  return std::make_unique<BtlAttacks::RuinsEnemyAttack>(
      _battle, BtlAttacks::RuinsAttackKind::MOLDSMAL, _attackTurn++);
}

void Moldsmal::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Moldsmal::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Moldsmal::hideSpritesDisintegrated() { Engine::spriteSetShown(_spr, false); }
