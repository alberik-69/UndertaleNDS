//
// Created by cervi on 28/08/2023.
//
#include "Cutscene/Dialogue.hpp"
#include "Engine/Sprite.hpp"
#include <memory>

DialogueLeftAligned::DialogueLeftAligned(
    SaveData *save, u16 cutsceneId, u16 roomId, u16 textId,
    std::shared_ptr<Engine::Sprite> target, const std::string &targetIdle,
    const std::string &targetTalk, const std::string &typeSndPath,
    const std::string &fontTxt, u16 framesPerLetter,
    Engine::TextBGManager &txtManager, Engine::AllocationMode heartAlloc,
    s32 startingX, s32 startingY)
    : Dialogue(save, cutsceneId, roomId, textId, target, targetIdle, targetTalk,
               typeSndPath, fontTxt, framesPerLetter, txtManager, heartAlloc) {
  _startingX = startingX >> 8;
  _x = _startingX;
  _startingY = startingY >> 8;
  _y = _startingY;
  _lastClearStartingX = _startingX;
}

DialogueLeftAligned::DialogueLeftAligned(
    SaveData *save, const std::string &text_,
    std::shared_ptr<Engine::Sprite> target, const std::string &targetIdle,
    const std::string &targetTalk, const std::string &typeSndPath,
    const std::string &fontTxt, u16 framesPerLetter,
    Engine::TextBGManager &txtManager, Engine::AllocationMode heartAlloc,
    s32 startingX, s32 startingY)
    : Dialogue(save, text_, target, targetIdle, targetTalk, typeSndPath,
               fontTxt, framesPerLetter, txtManager, heartAlloc) {
  _startingX = startingX >> 8;
  _x = _startingX;
  _startingY = startingY >> 8;
  _y = _startingY;
  _lastClearStartingX = _startingX;
  _originalStartingX = _startingX;
}

void DialogueLeftAligned::onClear() {
  Dialogue::onClear();
  _x = _startingX;
  _y = _startingY;
  _lastClearStartingX = _startingX;
  if (_bubbleSpr != nullptr)
    _textManager->setColor(8); // black text inside white speech bubble
}

void DialogueLeftAligned::updateBubbleAnchor() {
  if (_bubbleSpr == nullptr || _anchorSpr == nullptr ||
      _anchorSpr->_texture == nullptr)
    return;
  int ex = _anchorSpr->_wx >> 8;
  int ey = _anchorSpr->_wy >> 8;
  int ew = _anchorSpr->_texture->getWidth();
  int bx = ex + ew + 4;
  if (bx + 76 > 254)
    bx = 254 - 76;
  if (bx < 8)
    bx = 8;
  int by = ey + 2;
  if (by + 48 > 190)
    by = 190 - 48;
  if (by < 4)
    by = 4;
  _bubbleSpr->_wx = bx << 8;
  _bubbleSpr->_wy = by << 8;
}

bool DialogueLeftAligned::update() {
  updateBubbleAnchor();
  return Dialogue::update();
}

void DialogueLeftAligned::enableSpeechBubble(
    const std::string &spritePath, int bubbleX, int bubbleY, int textX,
    int textY, int maxTextWidth, std::shared_ptr<Engine::Sprite> anchorSpr) {
  _bubbleSpr = std::make_shared<Engine::Sprite>(Engine::AllocatedOAM);
  Engine::spriteLoadTexture(_bubbleSpr, spritePath);
  _bubbleSpr->_wx = bubbleX << 8;
  _bubbleSpr->_wy = bubbleY << 8;
  _bubbleSpr->_layer = 2; // behind BG1 priority-1 text, above BG3 battle bg
  _anchorSpr = std::move(anchorSpr);
  updateBubbleAnchor();
  Engine::spriteSetShown(_bubbleSpr, true);

  _startingX = textX;
  _startingY = textY;
  _originalStartingX = textX;
  _lastClearStartingX = textX;
  _maxTextWidth = maxTextWidth;
  _x = textX;
  _y = textY;
  _textManager->setColor(8); // black text
}

DialogueLeftAligned::~DialogueLeftAligned() {
  if (_bubbleSpr != nullptr) {
    Engine::spriteSetShown(_bubbleSpr, false);
    _textManager->clear();
    _textManager->setColor(15);
  }
}

void DialogueLeftAligned::draw(bool draw_, bool clear_) {
  (void)draw_;
  (void)clear_;
  char c = *(_textPos - 1);
  if (_maxTextWidth > 0 && _fnt != nullptr) {
    // Word-wrap cleanly inside speech bubble width
    if (c == ' ' && _x + _fnt->getGlyphWidth(' ') > _startingX + _maxTextWidth) {
      _x = _startingX;
      _y += _lineSpacing;
      return;
    }
    if (_x > _startingX && (_textPos - 1 == _text.begin() || *(_textPos - 2) == ' ' || *(_textPos - 2) == '\n')) {
      int wordW = 0;
      for (auto it = _textPos - 1; it != _text.end() && *it != ' ' && *it != '\n' && *it != '@'; ++it) {
        wordW += _fnt->getGlyphWidth(*it) + 1;
      }
      if (_x + wordW > _startingX + _maxTextWidth) {
        _x = _startingX;
        _y += _lineSpacing;
      }
    } else if (_x > _startingX && _x + _fnt->getGlyphWidth(c) > _startingX + _maxTextWidth) {
      _x = _startingX;
      _y += _lineSpacing;
    }
  }
  if (_bubbleSpr != nullptr && _y > _startingY + 30) {
    _textManager->clear();
    _x = _startingX;
    _y = _startingY;
    _textManager->setColor(8);
  }
  _textManager->drawGlyph(*_fnt, c, _x, _y);
  _x += 1;
}

void DialogueLeftAligned::onLineBreak() {
  Dialogue::onLineBreak();
  _x = _startingX;
  if (_bubbleSpr != nullptr && _y > _startingY + 30) {
    _textManager->clear();
    _y = _startingY;
    _textManager->setColor(8);
  }
}

void DialogueLeftAligned::handleInline(std::string::iterator &pos,
                                       bool doEffect) {
  char cChar = *pos++;
  if (cChar == '|') {
    _startingX = _x;
  } else if (cChar == '<') {
    _startingX = _originalStartingX;
  } else if (cChar == 'w' && _bubbleSpr != nullptr) {
    _textManager->setColor(8); // black text instead of white inside bubble
  } else
    Dialogue::handleInline(--pos, doEffect);
}

void DialogueLeftAligned::doRedraw() {
  _startingX = _lastClearStartingX;
  Dialogue::doRedraw();
  if (_bubbleSpr != nullptr)
    _textManager->setColor(8);
}
