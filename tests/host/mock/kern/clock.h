#pragma once
#include <cstdint>
inline void clock_interval_to_deadline(uint32_t interval, uint32_t scale, uint64_t *deadline) {
    *deadline = static_cast<uint64_t>(interval) * scale;
}
