//
// Created by cervi on 01/09/2022.
//
#include "Room/InGameMenu.hpp"
#include "Cutscene/Cutscene.hpp"
#include "Engine/Audio.hpp"
#include "Engine/Background.hpp"
#include "Engine/DataBank.hpp"
#include "Engine/Font.hpp"
#include "Engine/Sprite.hpp"
#include "Engine/TextBGManager.hpp"
#include "Engine/WAV.hpp"
#include "Room/Room.hpp"
#include "Save.hpp"
#include <memory>
#include <string>

void InGameMenu::load() {
  _fnt = Engine::fontManager.loadFont("fnt_maintext.font");
  updateBg();

  Engine::spriteLoadTexture(_selectedMenuHeartSpr, "spr_heartsmall");
  Engine::spriteLoadTexture(_listHeartSpr, "spr_heartsmall");
}

void InGameMenu::unload() { hide(); }

void InGameMenu::hide() {
  if (!_shown)
    return;
  _shown = false;
  _inTorielPhone = false;
  Engine::textSub.clear();
  Engine::clearSub();
  Engine::spriteSetShown(_selectedMenuHeartSpr, false);
  Engine::spriteSetShown(_listHeartSpr, false);
}

void InGameMenu::show() {
  if (_shown)
    return;

  _shown = true;
  Engine::textSub.clear();
  Engine::textSub.setColor(15);
  updateBg();
  updateSelectMenuHeart();
  drawName();
  drawLv();
  drawExp();
  updateHp();

  clipOption();
  if (_selectedMenu == MENU_ITEMS)
    drawItems();
  else
    drawCell();
}

void InGameMenu::updateBg() {
  _bgLoadedCell = _save->flags[FlagIds::OWNS_PHONE] == 1;

  if (_bgLoadedCell)
    _bg.loadPath("ingame_menu/bg");
  else
    _bg.loadPath("ingame_menu/bg_no_cell");

  if (_shown)
    _bg.loadBgTextSub();
}

void InGameMenu::updateSelectMenuHeart() {
  Engine::spriteSetShown(_selectedMenuHeartSpr, true);
  _selectedMenuHeartSpr->_wx =
      kSelectedMenuX + kSelectedMenuSeparation * _selectedMenu;
  _selectedMenuHeartSpr->_wy = kSelectedMenuY;
}

void InGameMenu::drawName() {
  int x = kNameX, y = kNameY;
  for (char *pName = _save->name; *pName != 0; pName++) {
    Engine::textSub.drawGlyph(*_fnt, *pName, x, y);
  }
}

void InGameMenu::drawLv() {
  char buffer[16];
  sprintf(buffer, "%d", _save->lv);
  int x = kLvX, y = kLvY;
  for (char *pName = buffer; *pName != 0; pName++) {
    Engine::textSub.drawGlyph(*_fnt, *pName, x, y);
  }
}

void InGameMenu::drawExp() {
  char buffer[16];
  sprintf(buffer, "%d", _save->exp);
  int x = kExpX, y = kExpY;
  for (char *pName = buffer; *pName != 0; pName++) {
    Engine::textSub.drawGlyph(*_fnt, *pName, x, y);
  }
}

void InGameMenu::drawItems() {
  if (!_shown)
    return;
  if (_save->items[0] == 0) {
    Engine::spriteSetShown(_listHeartSpr, false);
    int x = kItemsX, y = kItemsY;
    const char *emptyTxt = "(Empty)";
    Engine::textSub.setColor(15);
    for (const char *p = emptyTxt; *p != 0; p++)
      Engine::textSub.drawGlyph(*_fnt, *p, x, y);
  } else {
    drawItemPage();
    drawItemDesc();
    Engine::spriteSetShown(_listHeartSpr, true);
    setItemHeartPos();
  }
}

void InGameMenu::drawItemExplain() {
  Engine::textSub.drawHollowRect(17 - 2, 102 - 2, 222 + 4, 57 + 4, 2, 15);
  Engine::textSub.drawRect(17, 102, 222, 57, 0);
}

void InGameMenu::clipOption() {
  if (_selectedMenu == MENU_ITEMS) {
    for (_optionCount = 0; _save->items[_optionCount] != 0; _optionCount++)
      ;
    _pageCount = ((_optionCount - 1) / 2) + 1;
    if (_itemPage > _pageCount - 1)
      _itemPage = _pageCount - 1;
    if (_optionSelected > _optionCount - _itemPage * 2 - 1)
      _optionSelected = _optionCount - _itemPage * 2 - 1;
  } else {
    if (!_inTorielPhone) {
      _optionCount = 1;
      _optionSelected = 0;
    } else {
      for (_optionCount = 0; _save->cell[_optionCount] != 0; _optionCount++)
        ;
      if (_optionCount == 0)
        _optionSelected = 0;
      else if (_optionSelected > _optionCount - 1)
        _optionSelected = _optionCount - 1;
    }
  }
}

void InGameMenu::drawItemPage() {
  int x = 5;
  if (_itemPage > 0)
    Engine::textSub.drawGlyph(*_fnt, '<', x, kPageChangeY);
  else
    Engine::textSub.clearRect(x, kPageChangeY, 16, 16);
    
  x = 256 - 15;
  if (_itemPage < (_optionCount - 1) / 2)
    Engine::textSub.drawGlyph(*_fnt, '>', x, kPageChangeY);
  else
    Engine::textSub.clearRect(x, kPageChangeY, 16, 16);

  int y = kItemsY;
  for (int i = 0; i < 2; i++) {
    int itemIdx = (_itemPage * 2) + i;
    if (itemIdx >= _optionCount)
      break;
    int item = _save->items[itemIdx];

    std::string name =
        textBank.getText("items/name" + std::to_string(item) + ".txt");
    x = kItemsX;
    for (auto pName = name.begin(); *pName != '\n'; pName++)
      Engine::textSub.drawGlyph(*_fnt, *pName, x, y);
    y += kItemSpacingY;
  }
}

void InGameMenu::setItemHeartPos() {
  _listHeartSpr->_wx = (kItemsX - 12) << 8;
  _listHeartSpr->_wy = (kItemsY + _optionSelected * kItemSpacingY + 4) << 8;
}

void InGameMenu::drawItemDesc() {
  drawItemExplain();
  int itemIdx = _itemPage * 2 + _optionSelected;
  int item = _save->items[itemIdx];
  std::string desc =
      textBank.getText("items/desc" + std::to_string(item) + ".txt");
  int x = 23, y = 104;
  for (auto &c : desc) {
    if (c == '\n') {
      y += 17;
      x = 23;
      continue;
    }
    Engine::textSub.drawGlyph(*_fnt, c, x, y);
  }
}

void InGameMenu::drawCell() {
  clipOption();
  drawCellPage();
  Engine::spriteSetShown(_listHeartSpr, true);
  setItemHeartPos();
}

void InGameMenu::drawCellPage() {
  int x, y = kItemsY;

  if (!_inTorielPhone) {
    const char *contact = "Toriel's Phone";
    x = kItemsX;
    for (const char *p = contact; *p != 0; p++)
      Engine::textSub.drawGlyph(*_fnt, *p, x, y);
    return;
  }

  for (int i = 0; i < _optionCount; i++) {
    int cellOption = _save->cell[i];

    auto cellText =
        textBank.getText("cell/name" + std::to_string(cellOption) + ".txt");

    x = kItemsX;
    for (auto pName = cellText.begin(); *pName != '\n'; pName++)
      Engine::textSub.drawGlyph(*_fnt, *pName, x, y);
    y += kItemSpacingY;
  }
}

void InGameMenu::pageClear() {
  Engine::textSub.clearRect(0, kItemsY, 256, kItemsH);
}

void InGameMenu::updateHp() {
  if (!_shown)
    return;

  char buffer[16];

  sprintf(buffer, "%d/%d", _save->hp, _save->maxHp);
  Engine::textSub.clearRect(kHpX, kHpY, 48, 14);
  int x = kHpX, y = kHpY;
  for (char *p = buffer; *p != 0; p++)
    Engine::textSub.drawGlyph(*_fnt, *p, x, y);
}

void InGameMenu::update(Room &room) {
  if (!_shown)
    return;
  u32 down = keysDown();
  if (_selectedMenu == MENU_CELL && _inTorielPhone && (down & KEY_B)) {
    _inTorielPhone = false;
    _optionSelected = 0;
    pageClear();
    drawCell();
    return;
  }
  if (_selectedMenu == MENU_ITEMS) {
    if ((down & (KEY_R)) && _save->flags[FlagIds::OWNS_PHONE] == 1) {
      _selectedMenu = MENU_CELL;
      _inTorielPhone = false;
      updateSelectMenuHeart();
      _optionSelected = 0;
      pageClear();
      drawCell();
      return;
    }
    if (_save->items[0] != 0) {
      if (down & KEY_DOWN) {
        if (_optionSelected == 0 && _itemPage * 2 + 1 < _optionCount) {
          _optionSelected = 1;
          setItemHeartPos();
          drawItemDesc();
        }
      } else if (down & KEY_UP) {
        if (_optionSelected > 0) {
          _optionSelected = 0;
          setItemHeartPos();
          drawItemDesc();
        }
      } else if (down & KEY_RIGHT) {
        if (_itemPage < _pageCount - 1) {
          _itemPage++;
          pageClear();
          clipOption();
          drawItemPage();
          setItemHeartPos();
          drawItemDesc();
        }
      } else if (down & KEY_LEFT) {
        if (_itemPage > 0) {
          _itemPage--;
          pageClear();
          clipOption();
          drawItemPage();
          setItemHeartPos();
          drawItemDesc();
        }
      } else if (down & KEY_A) {
        int slot = _itemPage * 2 + _optionSelected;
        if (slot < _optionCount) {
          u8 itemId = _save->items[slot];
          int heal = itemHealAmount(itemId);
          if (heal > 0) {
            _save->hp = (_save->hp + heal > _save->maxHp) ? _save->maxHp
                                                           : (_save->hp + heal);
            _save->removeItem(slot);
            auto sfx = std::make_shared<Audio2::WAV>();
            sfx->load("snd_heal_c.wav");
            Audio2::audioManager.play(std::move(sfx));
            updateHp();
            pageClear();
            clipOption();
            drawItems();
          }
        }
        return;
      }
    }
  } else if (_selectedMenu == MENU_CELL) {
    if (down & KEY_L) {
      _selectedMenu = MENU_ITEMS;
      _inTorielPhone = false;
      updateSelectMenuHeart();
      _optionSelected = 0;
      _itemPage = 0;
      pageClear();
      drawItems();
      return;
    }
    if (down & KEY_DOWN) {
      if (_inTorielPhone && _optionSelected + 1 < _optionCount) {
        _optionSelected++;
        setItemHeartPos();
      }
    } else if (down & KEY_UP) {
      if (_inTorielPhone && _optionSelected > 0) {
        _optionSelected--;
        setItemHeartPos();
      }
    } else if (down & KEY_A) {
      if (!_inTorielPhone) {
        _inTorielPhone = true;
        _optionSelected = 0;
        pageClear();
        drawCell();
      } else if (room._cutscene == nullptr && _optionSelected < _optionCount) {
        room._cutscene = std::make_unique<Cutscene>(
            _save->cell[_optionSelected], 1000, &room);
      }
      return;
    }
  }
  if (down & KEY_TOUCH) {
    touchPosition touch;
    touchRead(&touch);
    if (_selectedMenu == MENU_ITEMS)
      processTouchItems(touch);
    else
      processTouchCell(touch, room);
  }
}

void InGameMenu::processTouchItems(touchPosition &touch) {
  if (touch.px > 140 && touch.px < 140 + 58 && touch.py > 35 &&
      touch.py < 35 + 19) {
    if (_selectedMenu != MENU_CELL &&
        _save->flags[FlagIds::OWNS_PHONE] == 1) {
      _selectedMenu = MENU_CELL;
      _inTorielPhone = false;
      updateSelectMenuHeart();
      _optionSelected = 0;
      pageClear();
      drawCell();
    }
  } else if (touch.py > 35 + 19 && touch.py < kItemsY + kItemSpacingY * 2) {
    if (touch.px < kItemsX + kButtonWidth && touch.px > kItemsX) {
      int itemY = (touch.py - kItemsY) / kItemSpacingY;
      int itemIdx = itemY;
      if (itemIdx != _optionSelected &&
          _itemPage * 2 + itemIdx < _optionCount) {
        _optionSelected = itemIdx;
        clipOption();
        setItemHeartPos();
        drawItemDesc();
      } else if (itemIdx == _optionSelected &&
                 _itemPage * 2 + itemIdx < _optionCount) {
        int slot = _itemPage * 2 + itemIdx;
        u8 itemId = _save->items[slot];
        int heal = itemHealAmount(itemId);
        if (heal > 0) {
          _save->hp = (_save->hp + heal > _save->maxHp) ? _save->maxHp
                                                         : (_save->hp + heal);
          _save->removeItem(slot);
          auto sfx = std::make_shared<Audio2::WAV>();
          sfx->load("snd_heal_c.wav");
          Audio2::audioManager.play(std::move(sfx));
          updateHp();
          pageClear();
          clipOption();
          drawItems();
        }
      }
    } else if (touch.py > kPageChangeY - 5 && touch.py < kPageChangeY + 20) {
      if (touch.px < 15) {
        if (_itemPage > 0) {
          _itemPage--;
          pageClear();
          clipOption();
          drawItemPage();
          setItemHeartPos();
          drawItemDesc();
        }
      } else if (touch.px > 256 - 25) {
        if (_itemPage < _pageCount - 1) {
          _itemPage++;
          pageClear();
          clipOption();
          drawItemPage();
          setItemHeartPos();
          drawItemDesc();
        }
      }
    }
  }
}

void InGameMenu::processTouchCell(touchPosition &touch, Room& room) {
  if (touch.px > 53 && touch.px < 53 + 58 && touch.py > 35 &&
      touch.py < 35 + 19) {
    if (_selectedMenu != MENU_ITEMS) {
      _selectedMenu = MENU_ITEMS;
      _inTorielPhone = false;
      updateSelectMenuHeart();
      _optionSelected = 0;
      _itemPage = 0;
      pageClear();
      drawItems();
    }
  } else if (touch.px > kItemsX && touch.py > kItemsY &&
             touch.py < kItemsY + kItemSpacingY * (_optionCount + 1)) {
    int touchedOption = (touch.py - kItemsY) / kItemSpacingY;
    if (!_inTorielPhone) {
      if (touchedOption == 0) {
        _inTorielPhone = true;
        _optionSelected = 0;
        pageClear();
        drawCell();
      }
      return;
    }
    if (touchedOption >= _optionCount)
      return;
    if (touchedOption != _optionSelected) {
      _optionSelected = touchedOption;
      for (_optionCount = 0; _save->cell[_optionCount] != 0; _optionCount++)
        ;
      if (_optionSelected > _optionCount - 1)
        _optionSelected = _optionCount - 1;
      setItemHeartPos();
    } else {
      // Room 1000 for phone cutscenes
      if (room._cutscene == nullptr)
        room._cutscene = std::make_unique<Cutscene>(
            _save->cell[touchedOption], 1000, &room);
    }
  }
}

