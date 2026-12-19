#include "Battle/BattleAttacks/RuinsEnemyAttack.hpp"
#include "Battle/Battle.hpp"
#include "Engine/Audio.hpp"
#include "Engine/Engine.hpp"
#include "Engine/WAV.hpp"
#include "Engine/math.hpp"
#include "Save.hpp"
#include <cmath>
#include <cstdlib>

namespace BtlAttacks {

RuinsEnemyAttack::RuinsEnemyAttack(Battle *battle, RuinsAttackKind kind)
    : BattleAttack(battle), _kind(kind) {
  Engine::spriteSetShown(_battle->_playerSpr, true);
}

void RuinsEnemyAttack::spawnBullet() {
  int bx = _battle->_boardX;
  int by = _battle->_boardY;
  int bw = _battle->_boardW;
  int ox = (bw > 24) ? (std::rand() % (bw - 24)) + 12 : bw / 2;

  RuinsBullet b;
  b.spr = std::make_shared<Engine::Sprite>(Engine::Allocated3D);
  const char *tex = (_kind == RuinsAttackKind::WHIMSUN ||
                     _kind == RuinsAttackKind::MOLDSMAL)
                        ? "battle/spr_teardrop"
                        : "battle/attack_pellets";
  Engine::spriteLoadTexture(b.spr, tex);
  b.spr->_layer = 2;
  b.baseX = (bx + ox) << 8;
  b.spr->_wx = b.baseX;
  b.phase = std::rand() % 256;

  switch (_kind) {
  case RuinsAttackKind::WHIMSUN:
    b.spr->_wy = (by - 4) << 8;
    b.vy = (1 << 8) + (1 << 6);
    break;
  case RuinsAttackKind::MOLDSMAL:
    b.spr->_wy = (by + _battle->_boardH - 4) << 8;
    b.vy = -((1 << 8) + (1 << 5));
    break;
  case RuinsAttackKind::LOOX:
    b.spr->_wx = (bx + ((std::rand() & 1) ? 4 : bw - 12)) << 8;
    b.spr->_wy = (by + 8 + (std::rand() % (_battle->_boardH > 20 ? _battle->_boardH - 20 : 8))) << 8;
    b.vx = ((b.spr->_wx >> 8) < bx + bw / 2) ? (1 << 8) + (1 << 6) : -((1 << 8) + (1 << 6));
    b.vy = ((std::rand() % 3) - 1) << 7;
    break;
  case RuinsAttackKind::VEGETOID:
    b.spr->_wy = (by - 4) << 8;
    b.vy = (1 << 8) + (1 << 7);
    b.vx = ((std::rand() % 3) - 1) << 6;
    break;
  case RuinsAttackKind::MIGOSP:
    b.spr->_wy = (by + 6) << 8;
    b.vx = ((std::rand() & 1) ? 1 : -1) * ((1 << 8) + (1 << 5));
    b.vy = (1 << 8);
    break;
  }

  Engine::spriteSetShown(b.spr, true);
  _bullets.push_back(std::move(b));
}

bool RuinsEnemyAttack::update() {
  _timer++;
  if (_invulnFrames > 0) {
    _invulnFrames--;
    Engine::spriteSetShown(_battle->_playerSpr,
                           _invulnFrames == 0 || ((_invulnFrames / 4) % 2 == 0));
  }

  int interval = (_kind == RuinsAttackKind::VEGETOID) ? 14 : 18;
  if (_timer % interval == 1 && _timer < kMaxTimer - 20)
    spawnBullet();

  s32 hx = _battle->_playerSpr->_wx + (9 << 7);
  s32 hy = _battle->_playerSpr->_wy + (9 << 7);
  s32 minX = _battle->_boardX << 8;
  s32 maxX = (_battle->_boardX + _battle->_boardW - 10) << 8;
  s32 minY = _battle->_boardY << 8;
  s32 maxY = (_battle->_boardY + _battle->_boardH - 10) << 8;

  for (auto &b : _bullets) {
    if (!b.active)
      continue;
    if (_kind == RuinsAttackKind::WHIMSUN) {
      b.phase += 12;
      int dx = static_cast<int>(std::sin(b.phase * 0.049f) * 10.0f);
      b.spr->_wx = b.baseX + (dx << 8);
      b.spr->_wy += b.vy;
    } else if (_kind == RuinsAttackKind::MIGOSP) {
      b.spr->_wx += b.vx;
      b.spr->_wy += b.vy;
      if (b.spr->_wx <= minX || b.spr->_wx >= maxX)
        b.vx = -b.vx;
      if (b.spr->_wy <= minY || b.spr->_wy >= maxY)
        b.vy = -b.vy;
    } else {
      b.spr->_wx += b.vx;
      b.spr->_wy += b.vy;
    }

    if (b.spr->_wy > maxY + (16 << 8) || b.spr->_wy < minY - (16 << 8) ||
        b.spr->_wx > maxX + (16 << 8) || b.spr->_wx < minX - (16 << 8)) {
      b.active = false;
      Engine::spriteSetShown(b.spr, false);
      continue;
    }

    if (_invulnFrames == 0) {
      s32 fx = b.spr->_wx + (5 << 8);
      s32 fy = b.spr->_wy + (5 << 8);
      if (distSquared_fp(fx, fy, hx, hy) <= (6 * 6) << 8) {
        b.active = false;
        Engine::spriteSetShown(b.spr, false);
        _invulnFrames = 45;
        Engine::triggerScreenShake(4, 10);
        if (_battle->_save->hp > 3)
          _battle->_save->hp -= 3;
        else
          _battle->_save->hp = 1;
        _battle->showHp();
        auto sfx = std::make_shared<Audio2::WAV>();
        sfx->load("snd_hurt1.wav");
        Audio2::audioManager.play(std::move(sfx));
      }
    }
  }

  return _timer >= kMaxTimer;
}

} // namespace BtlAttacks
