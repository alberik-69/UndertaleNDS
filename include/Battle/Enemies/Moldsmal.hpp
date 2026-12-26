#ifndef MOLDSMAL_HPP
#define MOLDSMAL_HPP

#include "Battle/Enemy.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

enum class MoldsmalActs { CHECK = 0, IMITATE = 1, FLIRT = 2 };

class Moldsmal : public Enemy {
public:
  explicit Moldsmal(Battle *battle);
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
  static constexpr int kX = 102, kY = 48;
  std::shared_ptr<Engine::Sprite> _spr;
  bool _canBeSpared = true;
  int _attackTurn = 0;
};

#endif
