#include "Battle/Enemies/Napstablook.hpp"
#include "Battle/Battle.hpp"
#include "Battle/BattleAttacks/NapstablookAttack.hpp"
#include "Engine/Sprite.hpp"
#include <cmath>
#include <memory>

Napstablook::Napstablook(Battle *battle) : Enemy(battle) {
  loadName(4);
  _maxHp = 88;
  _hp = _maxHp;
  _defense = 4;
  _goldOnWin = 0;
  _expOnKill = 0;
  _actOptionCount = 4;
  loadActText(4);

  _spr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_spr, "battle/spr_napstabattle");
  _spr->_wx = kX << 8;
  _spr->_wy = kY << 8;
  _spr->_layer = 1;
}

void Napstablook::enter() { Engine::spriteSetShown(_spr, true); }

void Napstablook::update() {
  _animTimer++;
  int bob = static_cast<int>(std::sin(_animTimer * 0.06f) * 4.0f);
  _spr->_wy = (kY + bob) << 8;
  _spr->setFrame((_animTimer / 18) % 2);
}

std::shared_ptr<Engine::Sprite> Napstablook::getSprite(u8 spriteId) {
  (void)spriteId;
  return _spr;
}

bool Napstablook::damageAnimation() {
  if (_spr->_texture == nullptr)
    return true;
  return defaultDamageAnimation(kX << 8, kY << 8, _spr->_texture->getWidth(),
                                _spr->_texture->getHeight());
}

bool Napstablook::canBeSpared() { return _cheerCount >= 3; }

void Napstablook::doAct(int actId) {
  auto act = static_cast<NapstablookActs>(actId);
  if (act == NapstablookActs::CHEER || act == NapstablookActs::FLIRT)
    _cheerCount++;
}

void Napstablook::enemyCommand(u8 command) {
  if (static_cast<NapstablookCommands>(command) ==
      NapstablookCommands::ADVANCE_CHEER) {
    _cheerCount++;
    if (_cheerCount >= 3)
      _spared = true;
  }
}

std::unique_ptr<BattleAttack> Napstablook::getBattleAttack() {
  return std::make_unique<BtlAttacks::NapstablookAttack>(_battle,
                                                         _attackTurn++);
}

void Napstablook::shakeSprites(s32 dx) { _spr->_wx = (kX << 8) + dx; }

void Napstablook::setSpritesForMosaicAndTransparency() { _spr->_mosaic = true; }

void Napstablook::hideSpritesDisintegrated() {
  Engine::spriteSetShown(_spr, false);
}
