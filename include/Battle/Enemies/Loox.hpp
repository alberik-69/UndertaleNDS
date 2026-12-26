#ifndef LOOX_HPP
#define LOOX_HPP

#include "Battle/Enemy.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

enum class LooxActs { CHECK = 0, PICK_ON = 1, DONT_PICK_ON = 2 };

class Loox : public Enemy {
public:
  explicit Loox(Battle *battle);
  void enter() final;
  bool damageAnimation() final;
  bool canBeSpared() final;
  void doAct(int actId) final;
  std::unique_ptr<BattleAttack> getBattleAttack() final;
  std::shared_ptr<Engine::Sprite> getSprite(u8 spriteId) final;

protected:
  void shakeSprites(s32 dx) final;
  void setSpritesForMosaicAndTransparency() final;
  void hideSpritesDisintegrated() final;

private:
  static constexpr int kX = 102, kY = 42;
  std::shared_ptr<Engine::Sprite> _spr;
  bool _canBeSpared = false;
  int _attackTurn = 0;
};

#endif
