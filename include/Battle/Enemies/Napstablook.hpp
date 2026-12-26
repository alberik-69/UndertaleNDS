#ifndef NAPSTABLOOK_HPP
#define NAPSTABLOOK_HPP

#include "Battle/Enemy.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

enum class NapstablookCommands { ADVANCE_CHEER = 0 };
enum class NapstablookActs { CHECK = 0, CHEER = 1, FLIRT = 2, THREAT = 3 };

class Napstablook : public Enemy {
public:
  explicit Napstablook(Battle *battle);
  void enter() final;
  void update() final;
  bool damageAnimation() final;
  bool canBeSpared() final;
  void doAct(int actId) final;
  void enemyCommand(u8 command) final;
  std::shared_ptr<Engine::Sprite> getSprite(u8 spriteId) final;
  std::unique_ptr<BattleAttack> getBattleAttack() final;

protected:
  void shakeSprites(s32 dx) final;
  void setSpritesForMosaicAndTransparency() final;
  void hideSpritesDisintegrated() final;

private:
  static constexpr int kX = 99, kY = 30;
  std::shared_ptr<Engine::Sprite> _spr;
  int _cheerCount = 0;
  int _animTimer = 0;
  int _attackTurn = 0;
};

#endif
