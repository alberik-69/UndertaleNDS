#ifndef NAPSTABLOOK_ATTACK_HPP
#define NAPSTABLOOK_ATTACK_HPP

#include "Battle/BattleAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>
#include <vector>

namespace BtlAttacks {

struct TearBullet {
  std::shared_ptr<Engine::Sprite> spr;
  s32 vx = 0;
  s32 vy = 0;
  bool active = true;
};

class NapstablookAttack : public BattleAttack {
public:
  explicit NapstablookAttack(Battle *battle, int variant = 0);
  bool update() override;

private:
  int _variant = 0;
  int _timer = 0;
  static constexpr int kMaxTimer = 140;
  int _invulnFrames = 0;
  std::vector<TearBullet> _tears;

  void spawnTear();
};

} // namespace BtlAttacks

#endif
