#include "Battle/Enemies/Migosp.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/RuinsEnemyAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

Migosp::Migosp(Battle *battle) : Enemy(battle) {
  loadName(9);
  _maxHp = 40;
  _hp = _maxHp;
  _defense = 4;
  _expOnKill = 5;
  _goldOnWin = 4;
  _actOptionCount = 2;
  loadActText(9);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_migosp");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Migosp::enter() { Engine::spriteSetShown(_spr, true); }

std::shared_ptr<Engine::Sprite> Migosp::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Migosp::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Migosp::canBeSpared() { return true; } // Spareable immediately when alone

std::unique_ptr<BattleAttack> Migosp::getBattleAttack() {
  return std::make_unique<BtlAttacks::RuinsEnemyAttack>(
      _battle, BtlAttacks::RuinsAttackKind::MIGOSP, _attackTurn++);
}

void Migosp::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Migosp::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Migosp::hideSpritesDisintegrated() { Engine::spriteSetShown(_spr, false); }
