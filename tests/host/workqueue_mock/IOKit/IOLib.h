#pragma once
#include <mutex>
using IOLock = std::mutex;
inline IOLock *IOLockAlloc() { return new IOLock; }
inline void IOLockFree(IOLock *lock) { delete lock; }
inline void IOLockLock(IOLock *lock) { lock->lock(); }
inline void IOLockUnlock(IOLock *lock) { lock->unlock(); }
void IOSleep(unsigned);
