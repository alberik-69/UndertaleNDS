#include "Battle/BattleAttacks/NapstablookAttack.hpp"
#include "Battle/Battle.hpp"
#include "Engine/Audio.hpp"
#include "Engine/Engine.hpp"
#include "Engine/WAV.hpp"
#include "Engine/math.hpp"
#include "Save.hpp"
#include <cstdlib>

namespace BtlAttacks {

NapstablookAttack::NapstablookAttack(Battle *battle, int variant)
    : BattleAttack(battle), _variant(variant & 1) {
  Engine::spriteSetShown(_battle->_playerSpr, true);
}

void NapstablookAttack::spawnTear() {
  int bx = _battle->_boardX;
  int bw = _battle->_boardW;
  int by = _battle->_boardY;

  TearBullet t;
  t.spr = std::make_shared<Engine::Sprite>(Engine::Allocated3D);
  Engine::spriteLoadTexture(t.spr, "battle/spr_teardrop");
  t.spr->_layer = 2;

  if (_variant == 0) {
    // A: Gentle teardrop rain falling straight down
    int ox = (bw > 24) ? (std::rand() % (bw - 24)) + 12 : bw / 2;
    t.spr->_wx = (bx + ox) << 8;
    t.spr->_wy = (by - 4) << 8;
    t.vx = ((std::rand() % 3) - 1) << 6;
    t.vy = (1 << 8) + (1 << 6);
  } else {
    // B: Sweeping diagonal tear arcs from alternating top corners
    bool fromLeft = ((_timer / 16) % 2) == 0;
    t.spr->_wx = (fromLeft ? bx + 6 : bx + bw - 14) << 8;
    t.spr->_wy = (by + 2) << 8;
    t.vx = fromLeft ? ((1 << 8) + (1 << 5)) : -((1 << 8) + (1 << 5));
    t.vy = (1 << 8) + (1 << 4);
  }

  Engine::spriteSetShown(t.spr, true);
  _tears.push_back(std::move(t));
}

bool NapstablookAttack::update() {
  _timer++;
  if (_invulnFrames > 0) {
    _invulnFrames--;
    Engine::spriteSetShown(_battle->_playerSpr,
                           _invulnFrames == 0 || ((_invulnFrames / 4) % 2 == 0));
  }

  if (_timer % 16 == 1 && _timer < kMaxTimer - 20)
    spawnTear();

  s32 hx = _battle->_playerSpr->_wx + (9 << 7);
  s32 hy = _battle->_playerSpr->_wy + (9 << 7);

  for (auto &t : _tears) {
    if (!t.active)
      continue;
    t.spr->_wx += t.vx;
    t.spr->_wy += t.vy;
    if (t.spr->_wy > (_battle->_boardY + _battle->_boardH + 8) << 8) {
      t.active = false;
      Engine::spriteSetShown(t.spr, false);
      continue;
    }
    if (_invulnFrames == 0) {
      s32 tx = t.spr->_wx + (6 << 8);
      s32 ty = t.spr->_wy + (6 << 8);
      if (distSquared_fp(tx, ty, hx, hy) <= (6 * 6) << 8) {
        t.active = false;
        Engine::spriteSetShown(t.spr, false);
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
