#include "Battle/BattleAction.hpp"
#include "Engine/OAMManager.hpp"

bool BattleAction::updateChoosingAction() {
  int prevAction = _cAction;
  if (keysDown() & KEY_LEFT)
    _cAction &= ~1; // FIGHT (0) or ITEM (2)
  else if (keysDown() & KEY_RIGHT)
    _cAction |= 1; // ACT (1) or MERCY (3)
  else if (keysDown() & KEY_UP)
    _cAction &= ~2; // FIGHT (0) or ACT (1)
  else if (keysDown() & KEY_DOWN)
    _cAction |= 2; // ITEM (2) or MERCY (3)

  if (prevAction != _cAction)
    setBtn();

  bool confirm = (keysDown() & KEY_A) != 0;
  if (keysDown() & KEY_TOUCH) {
    touchPosition touch;
    touchRead(&touch);
    for (int i = 0; i < 4; i++) {
      int bx = _btn[i]->_wx >> 8;
      int by = _btn[i]->_wy >> 8;
      int bw = (_btn[i]->_texture != nullptr) ? _btn[i]->_texture->getWidth() : 110;
      int bh = (_btn[i]->_texture != nullptr) ? _btn[i]->_texture->getHeight() : 42;
      if (touch.px >= bx && touch.px < bx + bw && touch.py >= by &&
          touch.py < by + bh) {
        _cAction = i;
        setBtn();
        confirm = true;
        break;
      }
    }
  }

  if (confirm) {
    for (int i = 0; i < 4; i++) {
      Engine::spriteSetShown(_btn[i], false);
    }
    switch (_cAction) {
    case ACTION_FIGHT:
    case ACTION_ACT:
      enter(CHOOSING_TARGET);
      break;
    case ACTION_MERCY:
      enter(CHOOSING_MERCY);
      break;
    case ACTION_ITEM:
      enter(CHOOSING_ITEM);
      break;
    }
  }
  return false;
}
