//
// Created by cervi on 10/10/2023.
//
#include "Engine/WAV.hpp"
#include "Engine/Audio.hpp"
#include "Engine/Engine.hpp"
#include <cstdio>
#include <cstring>
#include <memory>
#include <vector>

constexpr bool enableAdpcm = true;
constexpr u32 kMaxCachedWavBytes = 32 * 1024;
constexpr u32 kMaxWavCacheTotalBytes = 256 * 1024;
constexpr size_t kMaxWavCacheEntries = 12;

namespace Audio2 {
namespace {
struct CachedWav {
  std::string name;
  std::shared_ptr<const std::vector<u8>> bytes;
  u32 dataStart = 0;
  u32 dataEnd = 0;
  u32 sampleRate = 0;
  u16 blockAlign = 0;
  SoundFormat format = SoundFormat_8Bit;
  u8 bitsPerSample = 8;
  bool stereo = false;
};

std::vector<CachedWav> sShortWavCache;
u32 sWavCacheTotalBytes = 0;

const CachedWav *findCachedWav(const std::string &name) {
  for (const auto &entry : sShortWavCache) {
    if (entry.name == name)
      return &entry;
  }
  return nullptr;
}

void storeCachedWav(CachedWav entry) {
  const u32 sz = static_cast<u32>(entry.bytes->size());
  if (sz == 0 || sz > kMaxCachedWavBytes)
    return;
  while ((sShortWavCache.size() >= kMaxWavCacheEntries ||
          sWavCacheTotalBytes + sz > kMaxWavCacheTotalBytes) &&
         !sShortWavCache.empty()) {
    sWavCacheTotalBytes -= static_cast<u32>(sShortWavCache.front().bytes->size());
    sShortWavCache.erase(sShortWavCache.begin());
  }
  sWavCacheTotalBytes += sz;
  sShortWavCache.push_back(std::move(entry));
}
} // namespace

void WAV::load(const std::string &name) {
  if (name.empty()) // Loading an empty WAV is the same as freeing it
    return;
  free_();

  _loops = 0;
  _filename = name;

  if (const CachedWav *cached = findCachedWav(name)) {
    _sampleRate = cached->sampleRate;
    _blockAlign = cached->blockAlign;
    _bitsPerSample = cached->bitsPerSample;
    _format = cached->format;
    _stereo = cached->stereo;
    _dataStart = cached->dataStart;
    _dataEnd = cached->dataEnd;
    _memData = cached->bytes;
    _memPos = _dataStart;
    _stream = nullptr;

    allocateBuffers();
    _rotateBuffer = true;
    for (u8 id = 0; id < 3; id++) {
      _fileBufferGood[id] = false;
      renew_file_buffer(id, true);
    }
    _loaded = true;
    return;
  }

  std::string realPath = "nitro:/z_audio/" + name;
  FILE *f = fopen(realPath.c_str(), "rb");
  if (f == nullptr)
    Engine::throw_("Error opening WAV #r" + name);

  char header[4];

  const char riffHeader[4] = {'R', 'I', 'F', 'F'};
  const char waveHeader[4] = {'W', 'A', 'V', 'E'};
  const char fmtHeader[4] = {'f', 'm', 't', ' '};
  const char dataHeader[4] = {'d', 'a', 't', 'a'};

  fread(header, 4, 1, f);
  if (memcmp(header, riffHeader, 4) != 0) {
    fclose(f);
    Engine::throw_("Error opening WAV #r" + name + "#x: Invalid RIFF header.");
  }

  u32 fileSize;
  fread(&fileSize, 4, 1, f);

  fread(header, 4, 1, f);
  if (memcmp(header, waveHeader, 4) != 0) {
    fclose(f);
    Engine::throw_("Error opening WAV #r" + name + "#x: Invalid WAVE header.");
  }

  // fmt header
  fread(header, 4, 1, f);
  if (memcmp(header, fmtHeader, 4) != 0) {
    fclose(f);
    Engine::throw_("Error opening WAV #r" + name + "#x: Invalid FMT header.");
  }

  u32 chunkSize = 0;
  fread(&chunkSize, 4, 1, f); // skip chunk size == 0x10
  u32 chunkEnd = ftell(f) + chunkSize;

  u16 format, channels, bitsPerSample;
  u32 sampleRate;
  fread(&format, 2, 1, f);
  fread(&channels, 2, 1, f);
  fread(&sampleRate, 4, 1, f);
  _sampleRate = sampleRate;
  fseek(f, 4, SEEK_CUR); // skip byte rate == self.sample_rate *
                         // self.bits_per_sample * self.num_channels // 8
  fread(&_blockAlign, 2, 1,
        f); // TODO: Needed to be taken into account when decoding PCM?
  fread(&bitsPerSample, 2, 1, f);
  _bitsPerSample = bitsPerSample;

  if (format == 1) {
    if (_bitsPerSample == 8) {
      _format = SoundFormat_8Bit;
    } else if (_bitsPerSample == 16) {
      _format = SoundFormat_16Bit;
    } else {
      fclose(f);
      Engine::throw_("Error opening WAV #r" + name +
                     "#x: Invalid bits per sample.");
    }
  } else if (format == 0x11 && enableAdpcm) {
    _format = SoundFormat_ADPCM;
    if (_bitsPerSample != 4) {
      fclose(f);
      Engine::throw_("Error opening WAV #r" + name +
                     "#x: Invalid bits per sample.");
    }
  } else {
    fclose(f);
    Engine::throw_("Error opening WAV #r" + name + "#x: Invalid format.");
  }

  if (channels > 2) {
    fclose(f);
    Engine::throw_("Error opening WAV #r" + name + "#x: Invalid channels.");
  }

  _stereo = channels == 2;

  fseek(f, chunkEnd, SEEK_SET);

  // data chunk
  while (ftell(f) < fileSize + 8) {
    fread(header, 4, 1, f);
    fread(&chunkSize, 4, 1, f);
    if (memcmp(header, dataHeader, 4) == 0)
      break;
    fseek(f, chunkSize, SEEK_CUR);
  }
  if (chunkSize == 0) {
    fclose(f);
    Engine::throw_("Error opening WAV #r" + name +
                   "#x: Couldn't find DATA chunk.");
  }

  _dataEnd = ftell(f) + chunkSize;
  _dataStart = ftell(f);

  const u32 totalFileBytes = fileSize + 8;
  if (totalFileBytes <= kMaxCachedWavBytes && _dataEnd <= totalFileBytes) {
    auto bytes = std::make_shared<std::vector<u8>>(totalFileBytes);
    fseek(f, 0, SEEK_SET);
    size_t nRead = fread(bytes->data(), 1, totalFileBytes, f);
    fclose(f);
    f = nullptr;
    if (nRead == totalFileBytes) {
      CachedWav entry;
      entry.name = name;
      entry.bytes = bytes;
      entry.dataStart = _dataStart;
      entry.dataEnd = _dataEnd;
      entry.sampleRate = _sampleRate;
      entry.blockAlign = _blockAlign;
      entry.format = _format;
      entry.bitsPerSample = _bitsPerSample;
      entry.stereo = _stereo;
      storeCachedWav(std::move(entry));

      _memData = std::move(bytes);
      _memPos = _dataStart;
      _stream = nullptr;
      allocateBuffers();
      _rotateBuffer = true;
      for (u8 id = 0; id < 3; id++) {
        _fileBufferGood[id] = false;
        renew_file_buffer(id, true);
      }
      _loaded = true;
      return;
    }
    f = fopen(realPath.c_str(), "rb");
    if (f == nullptr)
      Engine::throw_("Error opening WAV #r" + name);
    fseek(f, _dataStart, SEEK_SET);
  }

  allocateBuffers();

  _stream = f;

  _rotateBuffer = true;
  for (u8 id = 0; id < 3; id++) {
    _fileBufferGood[id] = false;
    renew_file_buffer(id, true);
  }

  _loaded = true;
}

void WAV::resetPlaying() {
  if (_rotateBuffer) {
    if (_memData != nullptr)
      _memPos = _dataStart;
    else if (_stream != nullptr)
      fseek(_stream, _dataStart, SEEK_SET);

    for (u8 id = 0; id < 3; id++) {
      _fileBufferGood[id] = false;
      renew_file_buffer(id, false);
    }
  }

  _cFileBufferId = 0;
  _sourceBufferPos = 0;
  _sampleBufferPos = 0;
  _expectedSampleBufferPos = 0;
  _fileBufferSamplePos = 0;
}

WAV::~WAV() {
  free_();
}

void WAV::free_() {
  if (_stream != nullptr) {
    fclose(_stream);
    _stream = nullptr;
  }
  _memData.reset();
  _memPos = 0;
  _filename = "";
}

SoundFormat WAV::getAllocFormat() {
  if (_format == SoundFormat_ADPCM)
    return SoundFormat_16Bit;
  return _format;
}

u8 WAV::getBitsPerSample() {
  if (_format == SoundFormat_ADPCM)
    return 16;
  return _bitsPerSample;
}

ITCM_CODE
void WAV::progress(u16 samples) {
  while (samples > 0) {
    u32 remainingFileBuffer =
        _fileBufferSampleEnd[_cFileBufferId] - _fileBufferSamplePos;
    u32 remainingLeftBuffer = kAudioBuffer - _sampleBufferPos % kAudioBuffer;
    u32 max_copy = remainingFileBuffer < remainingLeftBuffer
                       ? remainingFileBuffer
                       : remainingLeftBuffer;
    max_copy = samples < max_copy ? samples : max_copy;

    copy_from_file_buffer(max_copy);

    _fileBufferSamplePos += max_copy;
    _sampleBufferPos += max_copy;
    _sourceBufferPos += max_copy;

    if (_fileBufferSamplePos >= _fileBufferSampleEnd[_cFileBufferId]) {
      u8 next = (_cFileBufferId + 1) % 3;

      if (_isFileEnd[_cFileBufferId]) {
        if (_loops == 0) {
          if (_expectedSampleBufferPos > _sampleBufferPos)
            stop();
          break;
        } else if (_loops > 0)
          _loops--;

        if (_rotateBuffer)
          next = 0;
      }

      _fileBufferGood[_cFileBufferId] = false;
      _cFileBufferId = next;
      _fileBufferSamplePos = 0;
    }

    samples -= max_copy;
  }
}

ITCM_CODE
void WAV::updateSync() {
  for (u8 id = 0; id < 3; id++)
    renew_file_buffer((_cFileBufferId + id) % 3, false);
}

ITCM_CODE
void WAV::copy_from_file_buffer(u16 copy_length_samples) {
  if (!_stereo) {
    switch (_format) {
    case SoundFormat_8Bit:
      progress_pcm8_mono(copy_length_samples);
      break;
    case SoundFormat_16Bit:
      progress_pcm16_mono(copy_length_samples);
      break;
    case SoundFormat_ADPCM:
      progress_ima_adpcm_mono(copy_length_samples);
      break;
    default:
      Engine::throw_("WAV: Format " + std::to_string(_format) +
                     " not implemented");
    }
  } else {
    switch (_format) {
    case SoundFormat_8Bit:
      progress_pcm8_stereo(copy_length_samples);
      break;
    case SoundFormat_16Bit:
      progress_pcm16_stereo(copy_length_samples);
      break;
    case SoundFormat_ADPCM:
      progress_ima_adpcm_stereo(copy_length_samples);
      break;
    default:
      Engine::throw_("WAV: Format " + std::to_string(_format) +
                     " not implemented");
    }
  }
}

ITCM_CODE
void WAV::renew_file_buffer(u8 bufferId, bool isFirst) {
  if (_fileBufferGood[bufferId])
    return;

  _fileBufferGood[bufferId] = true;

  if (!_rotateBuffer)
    return;

  u32 pos = (_memData != nullptr) ? _memPos : static_cast<u32>(ftell(_stream));
  u32 maxReadSize = _dataEnd - pos;
  if (maxReadSize >= kAudioBuffer)
    maxReadSize = kAudioBuffer;
  if (_format == SoundFormat_ADPCM && _blockAlign > 0)
    maxReadSize = (maxReadSize / _blockAlign) * _blockAlign;
  if (_memData != nullptr) {
    if (maxReadSize > 0) {
      std::memcpy(_fileBuffer[bufferId], _memData->data() + _memPos, maxReadSize);
      _memPos += maxReadSize;
    }
  } else {
    fread(_fileBuffer[bufferId], maxReadSize, 1, _stream);
  }

  // Calculate _fileBufferSampleEnd
  if (!_stereo) {
    switch (_format) {
    case SoundFormat_8Bit:
      _fileBufferSampleEnd[bufferId] = maxReadSize;
      break;
    case SoundFormat_16Bit:
      _fileBufferSampleEnd[bufferId] = maxReadSize / 2;
      break;
    case SoundFormat_ADPCM: {
      u32 samplesPerBlock = (_blockAlign * 2) - 7;
      _fileBufferSampleEnd[bufferId] =
          (maxReadSize * samplesPerBlock) / (u32)_blockAlign;
      break;
    }
    default:
      Engine::throw_("WAV: Format (2) " + std::to_string(_format) +
                     " not implemented");
    }
  } else {
    switch (_format) {
    case SoundFormat_8Bit:
      _fileBufferSampleEnd[bufferId] = maxReadSize / 2;
      break;
    case SoundFormat_16Bit:
      _fileBufferSampleEnd[bufferId] = maxReadSize / 4;
      break;
    case SoundFormat_ADPCM: {
      u32 samplesPerBlock = (_blockAlign * 2) / 2 - 7;
      _fileBufferSampleEnd[bufferId] =
          (maxReadSize * samplesPerBlock) / (u32)_blockAlign;
      break;
    }
    default:
      Engine::throw_("WAV: Format (2) " + std::to_string(_format) +
                     " not implemented");
    }
  }

  if (pos + maxReadSize >= _dataEnd) {
    _isFileEnd[bufferId] = true;

    if (isFirst) {
      _rotateBuffer = false;
    } else if (_memData != nullptr) {
      _memPos = _dataStart;
    } else {
      fseek(_stream, _dataStart, SEEK_SET);
    }
  } else
    _isFileEnd[bufferId] = false;
}

void playBGMusic(const std::string &filename, bool loop) {
  stopBGMusic();
  if (!cBGMusic) {
    Engine::log_("BGMusic is nullptr!");
    return;
  }
  cBGMusic->load(filename);
  cBGMusic->setLoops(loop ? -1 : 0);
  if (cBGMusic->getLoaded())
    audioManager.play(cBGMusic);
}

void stopBGMusic() { cBGMusic->stop(); }

std::shared_ptr<WAV> cBGMusic = nullptr;
} // namespace Audio2
