#include "Battle/BattleAttacks/TorielAttack.hpp"
#include "Battle/Battle.hpp"
#include "Engine/Audio.hpp"
#include "Engine/Engine.hpp"
#include "Engine/WAV.hpp"
#include "Engine/math.hpp"
#include "Save.hpp"
#include <cmath>
#include <cstdlib>

namespace BtlAttacks {

TorielAttack::TorielAttack(Battle *battle, TorielAttackPattern pattern)
    : BattleAttack(battle), _pattern(pattern) {
  _hurtSnd = std::make_shared<Audio2::WAV>();
  _hurtSnd->load("snd_hurt1.wav");

  if (_pattern == TorielAttackPattern::NONE) {
    _maxTimer = 20;
    return;
  }

  Engine::spriteSetShown(_battle->_playerSpr, true);

  if (_pattern == TorielAttackPattern::SWEEPING_HAND) {
    _maxTimer = 200;
    _handSpr = std::make_shared<Engine::Sprite>(Engine::Allocated3D);
    Engine::spriteLoadTexture(_handSpr, "battle/spr_handbullet");
    _handSpr->_wx = _battle->_boardX << 8;
    _handSpr->_wy = (_battle->_boardY - 22) << 8;
    _handSpr->_layer = 2;
    Engine::spriteSetShown(_handSpr, true);
  } else {
    _maxTimer = 140;
  }
}

void TorielAttack::spawnHelixPair() {
  int bx = _battle->_boardX;
  int bw = _battle->_boardW;
  int by = _battle->_boardY;
  int offset = (std::rand() % (bw > 32 ? bw - 32 : 16)) + 16;

  for (int side = -1; side <= 1; side += 2) {
    FireBullet b;
    b.spr = std::make_shared<Engine::Sprite>(Engine::Allocated3D);
    Engine::spriteLoadTexture(b.spr, "battle/spr_firebullet");
    b.baseX = (bx + offset) << 8;
    b.spr->_wx = b.baseX;
    b.spr->_wy = (by - 8) << 8;
    b.spr->_layer = 2;
    b.vy = (1 << 8) + (1 << 7); // 1.5 px/frame
    b.phase = (side > 0) ? 0 : 128;
    Engine::spriteSetShown(b.spr, true);
    _bullets.push_back(std::move(b));
  }
}

void TorielAttack::spawnHandBullet(s32 x, s32 y, s32 vx, s32 vy) {
  FireBullet b;
  b.spr = std::make_shared<Engine::Sprite>(Engine::Allocated3D);
  Engine::spriteLoadTexture(b.spr, "battle/spr_firebullet");
  b.spr->_wx = x;
  b.spr->_wy = y;
  b.spr->_layer = 2;
  b.vx = vx;
  b.vy = vy;
  Engine::spriteSetShown(b.spr, true);
  _bullets.push_back(std::move(b));
}

void TorielAttack::checkCollision(FireBullet &b) {
  if (!b.active || _invulnFrames > 0)
    return;

  // Player heart center (9x9) vs fireball center (16x16)
  s32 hx = _battle->_playerSpr->_wx + (9 << 7);
  s32 hy = _battle->_playerSpr->_wy + (9 << 7);
  s32 fx = b.spr->_wx + (8 << 8);
  s32 fy = b.spr->_wy + (8 << 8);

  if (distSquared_fp(fx, fy, hx, hy) <= (7 * 7) << 8) {
    if (_pattern == TorielAttackPattern::MERCY_AVOID)
      return;
    b.active = false;
    Engine::spriteSetShown(b.spr, false);
    _invulnFrames = 45;
    Engine::triggerScreenShake(4, 10);

    if (_battle->_save->hp > 5)
      _battle->_save->hp -= 5;
    else
      _battle->_save->hp = 1; // Toriel avoids dealing a lethal blow on mercy path

    _battle->showHp();
    auto sfx = std::make_shared<Audio2::WAV>();
    sfx->load("snd_hurt1.wav");
    Audio2::audioManager.play(std::move(sfx));
  }
}

bool TorielAttack::update() {
  _timer++;
  if (_invulnFrames > 0) {
    _invulnFrames--;
    Engine::spriteSetShown(_battle->_playerSpr,
                           _invulnFrames == 0 || ((_invulnFrames / 4) % 2 == 0));
  }

  if (_pattern == TorielAttackPattern::HELIX_RAIN ||
      _pattern == TorielAttackPattern::MERCY_AVOID) {
    if (_timer % 18 == 1 && _timer < _maxTimer - 25)
      spawnHelixPair();

    s32 hx = _battle->_playerSpr->_wx + (9 << 7);
    s32 hy = _battle->_playerSpr->_wy + (9 << 7);
    for (auto &b : _bullets) {
      if (!b.active)
        continue;
      if (_pattern == TorielAttackPattern::HELIX_RAIN) {
        b.phase += 10;
        int dx = static_cast<int>(std::sin(b.phase * 0.049f) * 18.0f);
        b.spr->_wx = b.baseX + (dx << 8);
        b.spr->_wy += b.vy;
      } else {
        // Mercy avoidance: curve away from SOUL
        s32 fx = b.spr->_wx + (8 << 8);
        s32 fy = b.spr->_wy + (8 << 8);
        if (distSquared_fp(fx, fy, hx, hy) < (24 * 24) << 8) {
          b.vx += (fx >= hx) ? (1 << 6) : -(1 << 6);
        }
        b.spr->_wx += b.vx;
        b.spr->_wy += b.vy;
      }
      if (b.spr->_wy > (_battle->_boardY + _battle->_boardH + 10) << 8) {
        b.active = false;
        Engine::spriteSetShown(b.spr, false);
      } else {
        checkCollision(b);
      }
    }
  } else if (_pattern == TorielAttackPattern::SWEEPING_HAND) {
    if (_handSpr) {
      s32 minX = _battle->_boardX << 8;
      s32 maxX = (_battle->_boardX + _battle->_boardW - 32) << 8;
      _handSpr->_wx += _handDir * (2 << 8);
      if (_handSpr->_wx >= maxX) {
        _handSpr->_wx = maxX;
        _handDir = -1;
      } else if (_handSpr->_wx <= minX) {
        _handSpr->_wx = minX;
        _handDir = 1;
      }
      if (_timer % 14 == 1 && _timer < _maxTimer - 30) {
        s32 vx = ((std::rand() % 3) - 1) << 7;
        spawnHandBullet(_handSpr->_wx + (20 << 8), _handSpr->_wy + (24 << 8),
                        vx, (1 << 8) + (1 << 6));
      }
    }
    for (auto &b : _bullets) {
      if (!b.active)
        continue;
      b.spr->_wx += b.vx;
      b.spr->_wy += b.vy;
      if (b.spr->_wy > (_battle->_boardY + _battle->_boardH + 10) << 8) {
        b.active = false;
        Engine::spriteSetShown(b.spr, false);
      } else {
        checkCollision(b);
      }
    }
  }

  return _timer >= _maxTimer;
}

} // namespace BtlAttacks
