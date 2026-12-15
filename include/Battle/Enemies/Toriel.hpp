#ifndef TORIEL_HPP
#define TORIEL_HPP

#include "Battle/Enemy.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

enum class TorielCommands {
  ADVANCE_SPARE = 0,
  RESET_IDLE = 1,
};

enum class TorielActs { CHECK = 0, TALK = 1 };

class Toriel : public Enemy {
public:
  explicit Toriel(Battle *battle);
  void enter() final;
  bool damageAnimation() final;
  bool canBeSpared() final;
  void doAct(int actId) final;
  void enemyCommand(u8 command) final;
  std::shared_ptr<Engine::Sprite> getSprite(u8 spriteId) final;
  std::unique_ptr<BattleAttack> getBattleAttack() final;

protected:
  void slashFinished() final;
  void damageAnimationEnd_StillAlive() final;
  void shakeSprites(s32 dx) final;
  void setSpritesForMosaicAndTransparency() final;
  void hideSpritesDisintegrated() final;

private:
  static constexpr int kX = 92, kY = 18;
  std::shared_ptr<Engine::Sprite> _spr;
  int _spareCount = 0;
  int _talkCount = 0;
  int _attackTurn = 0;
};

#endif
