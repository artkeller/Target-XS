// Target-XS - C++ test app: the shared core, without any board or screen in it
// Version: P1V1R17 | Magic: TGXS-P1V1R17-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#pragma once
#include <cstdint>

class Counter {
  public:
    void add(uint8_t n);
    uint32_t value() const { return value_; }

  private:
    uint32_t value_ = 0;
};
