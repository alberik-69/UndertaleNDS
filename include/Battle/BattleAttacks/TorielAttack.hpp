#ifndef TORIEL_ATTACK_HPP
#define TORIEL_ATTACK_HPP

#include "Battle/BattleAttack.hpp"
#include "Engine/Sprite.hpp"
#include "Engine/WAV.hpp"
#include <memory>
#include <vector>

namespace BtlAttacks {

enum class TorielAttackPattern {
  HELIX_RAIN = 0,
  SWEEPING_HAND = 1,
  MERCY_AVOID = 2,
  NONE = 3,
};

struct FireBullet {
  std::shared_ptr<Engine::Sprite> spr;
  s32 vx = 0; // 24.8 fixed point
  s32 vy = 0; // 24.8 fixed point
  s32 baseX = 0;
  int phase = 0;
  bool active = true;
};

class TorielAttack : public BattleAttack {
public:
  TorielAttack(Battle *battle, TorielAttackPattern pattern);
  bool update() override;

private:
  TorielAttackPattern _pattern;
  int _timer = 0;
  int _maxTimer = 140;
  int _invulnFrames = 0;
  std::shared_ptr<Engine::Sprite> _handSpr;
  s32 _handDir = 1;
  std::vector<FireBullet> _bullets;
  std::shared_ptr<Audio2::WAV> _hurtSnd;

  void spawnHelixPair();
  void spawnHandBullet(s32 x, s32 y, s32 vx, s32 vy);
  void checkCollision(FireBullet &b);
};

} // namespace BtlAttacks

#endif
