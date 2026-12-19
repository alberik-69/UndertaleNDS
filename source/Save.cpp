//
// Created by cervi on 24/08/2022.
//

#include "Save.hpp"
#include "DEBUG_FLAGS.hpp"
#include "card.hpp"
#include <string>
#include <unistd.h>

void SaveData::clear(ClearType clearType) {
  lv = 1;
  exp = 0;
  gold = 0;
  hp = 20;
  maxHp = 20;
  memset(items, 0, ITEM_COUNT + 1);
  lastSavedRoom = 0;
  if (clearType == INTERNAL_RESET || clearType == PLAYER_TRUE_RESET) {
    memset(name, 0, MAX_NAME_LEN + 1);
    saveExists = false;
    memset(flags, 0, 2 * FLAG_COUNT);
    cWeapon = Items::STICK;
    cArmor = Items::BANDAGE;
  } else if (clearType == PLAYER_RESET) {
    memset(flags, 0, 2 * FlagIds::PERSISTENT); // reset all but persistent flags
  }
}

bool SaveData::loadData() {
  // Initializing it like this for some reason fixes the issues
  unsigned char header[4] = {0xDE, 0xAD, 0xBE, 0xEF};
  char expectedHeader[4] = {'U', 'S', 'A', 'V'};

  if (!fCard.open("rb")) {
    // If SD/FAT is mounted but Undertale.sav does not exist yet, treat as fresh save.
    if (access("fat:/", F_OK) == 0 || access("sd:/", F_OK) == 0) {
      clear(INTERNAL_RESET);
      return true;
    }
    return false;
  }
  
  fCard.seek(0, SEEK_SET);
  fCard.read(header, 4);

  if (memcmp(header, expectedHeader, 4) != 0) {
    std::string buffer = "Save: BAD HEADER: ";
    for (int i = 0; i < 4; i++)
      buffer += std::to_string((int)header[i]) + " ";
    Engine::log_(buffer.c_str());
    fCard.close();
    clear(INTERNAL_RESET);
    return true;
  }

  u32 saveVersion_;
  fCard.read(&saveVersion_, 4);
  if (saveVersion_ != saveVersion) {
    Engine::log_("Save: BAD VERSION.");
    fCard.close();
    clear(INTERNAL_RESET);
    return true;
  }
  fCard.read(name, MAX_NAME_LEN + 1);
  fCard.read(flags, 2 * FLAG_COUNT);
  fCard.read(&maxHp, 1);
  hp = maxHp;
  fCard.read(&lv, 2);
  fCard.read(&exp, 2);
  fCard.read(&gold, 2);
  fCard.read(items, ITEM_COUNT);
  fCard.read(cell, CELL_COUNT);
  items[ITEM_COUNT] = 0;
  cell[CELL_COUNT] = 0;
  fCard.read(&cWeapon, 1);
  fCard.read(&cArmor, 1);

  saveExists = true;

  fCard.read(&lastSavedRoom, 2);
  fCard.close();

  if (lastSavedRoom > 300 || hp == 255) {
    Engine::log_("Save: CORRUPT VALUES, resetting.");
    clear(INTERNAL_RESET);
  }
  return true;
}

bool SaveData::saveData(u16 roomId) {
  char header[4] = {'U', 'S', 'A', 'V'};

  if (!fCard.open("wb"))
    return false;
  fCard.seek(0, SEEK_SET);
  fCard.write(header, 4);
  u32 saveVersion_ = saveVersion;
  fCard.write(&saveVersion_, 4);
  fCard.write(name, MAX_NAME_LEN + 1);
  fCard.write(flags, 2 * FLAG_COUNT);
  fCard.write(&maxHp, 1);
  fCard.write(&lv, 2);
  fCard.write(&exp, 2);
  fCard.write(&gold, 2);
  fCard.write(items, ITEM_COUNT);
  fCard.write(cell, CELL_COUNT);
  fCard.write(&cWeapon, 1);
  fCard.write(&cArmor, 1);
  items[ITEM_COUNT] = 0;

  lastSavedRoom = roomId;
  fCard.write(&lastSavedRoom, 2);

  saveExists = true;
  fCard.close();
  return true;
}

bool SaveData::addItem(u8 itemId) {
  for (int i = 0; i < ITEM_COUNT; i++) {
    if (items[i] == 0) {
      items[i] = itemId;
      items[i + 1] = 0;
      return true;
    }
  }
  return false;
}

void SaveData::removeItem(int index) {
  if (index < 0 || index >= ITEM_COUNT)
    return;
  for (int i = index; i < ITEM_COUNT - 1; i++)
    items[i] = items[i + 1];
  items[ITEM_COUNT - 1] = 0;
  items[ITEM_COUNT] = 0;
}

bool SaveData::writePermanentFlags() {
  if (!fCard.open("wb")) {
    Engine::log_("Error saving permanent flags!");
    return false;
  }
  fCard.seek(4 + 4 + MAX_NAME_LEN + 1 + 2 * FlagIds::PERSISTENT, SEEK_SET);
  fCard.write(&flags[FlagIds::PERSISTENT],
              (FLAG_COUNT - FlagIds::PERSISTENT) * 2);
  fCard.close();
  return true;
}
