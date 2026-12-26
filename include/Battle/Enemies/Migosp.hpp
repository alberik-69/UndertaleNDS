#ifndef MIGOSP_HPP
#define MIGOSP_HPP

#include "Battle/Enemy.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

enum class MigospActs { CHECK = 0, TALK = 1 };

class Migosp : public Enemy {
public:
  explicit Migosp(Battle *battle);
  void enter() final;
  bool damageAnimation() final;
  bool canBeSpared() final;
  std::unique_ptr<BattleAttack> getBattleAttack() final;
  std::shared_ptr<Engine::Sprite> getSprite(u8 spriteId) final;

protected:
  void shakeSprites(s32 dx) final;
  void setSpritesForMosaicAndTransparency() final;
  void hideSpritesDisintegrated() final;

private:
  static constexpr int kX = 102, kY = 44;
  std::shared_ptr<Engine::Sprite> _spr;
  int _attackTurn = 0;
};

#endif
