#ifndef WHIMSUN_HPP
#define WHIMSUN_HPP

#include "Battle/Enemy.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

enum class WhimsunActs { CHECK = 0, CONSOLE = 1, TERRORIZE = 2 };

class Whimsun : public Enemy {
public:
  explicit Whimsun(Battle *battle);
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
  static constexpr int kX = 102, kY = 44;
  std::shared_ptr<Engine::Sprite> _spr;
  bool _canBeSpared = true;
  int _attackTurn = 0;
};

#endif
