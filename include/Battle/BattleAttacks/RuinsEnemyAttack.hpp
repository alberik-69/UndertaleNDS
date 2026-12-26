#ifndef RUINS_ENEMY_ATTACK_HPP
#define RUINS_ENEMY_ATTACK_HPP

#include "Battle/BattleAttack.hpp"
#include "Engine/Sprite.hpp"
#include <memory>
#include <vector>

namespace BtlAttacks {

enum class RuinsAttackKind {
  WHIMSUN = 0,
  MOLDSMAL = 1,
  LOOX = 2,
  VEGETOID = 3,
  MIGOSP = 4,
};

struct RuinsBullet {
  std::shared_ptr<Engine::Sprite> spr;
  s32 vx = 0;
  s32 vy = 0;
  s32 baseX = 0;
  int phase = 0;
  bool active = true;
};

class RuinsEnemyAttack : public BattleAttack {
public:
  RuinsEnemyAttack(Battle *battle, RuinsAttackKind kind, int variant = 0);
  bool update() override;

private:
  RuinsAttackKind _kind;
  int _variant = 0;
  int _timer = 0;
  static constexpr int kMaxTimer = 130;
  int _invulnFrames = 0;
  std::vector<RuinsBullet> _bullets;

  void spawnBullet();
};

} // namespace BtlAttacks

#endif
