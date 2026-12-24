// Host simulation of dispatch, cancellation and the dispatch-to-callback gap.
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <thread>
#include <IOKit/IOLib.h>
#include <kern/thread_call.h>
#include <linux/workqueue.h>

using namespace std::chrono_literals;
struct MockThreadCall {
    std::mutex mu;
    std::condition_variable cv;
    std::thread worker;
    thread_call_func_t fn;
    thread_call_param_t arg;
    bool pending = false;
    bool running = false;
    bool ending = false;
    bool pauseBeforeCallback = false;
    bool dispatched = false;
};
static bool pauseOnAllocate = false;
void IOSleep(unsigned ms) { std::this_thread::sleep_for(std::chrono::milliseconds(ms)); }
extern "C" void rn_yield(void) { std::this_thread::yield(); }
thread_call_t thread_call_allocate(thread_call_func_t fn, thread_call_param_t arg) {
    auto *c = new MockThreadCall;
    c->fn = fn; c->arg = arg;
    c->pauseBeforeCallback = pauseOnAllocate;
    c->worker = std::thread([c] {
        std::unique_lock<std::mutex> lk(c->mu);
        for (;;) {
            c->cv.wait(lk, [c] { return c->ending || c->pending; });
            if (c->ending) break;
            c->pending = false; c->running = true; c->dispatched = true;
            c->cv.notify_all();
            c->cv.wait(lk, [c] { return !c->pauseBeforeCallback; });
            lk.unlock(); c->fn(c->arg, nullptr); lk.lock();
            c->running = false; c->cv.notify_all();
        }
    });
    return c;
}
bool thread_call_enter(thread_call_t c) {
    std::lock_guard<std::mutex> lk(c->mu);
    bool was = c->pending; c->pending = true; c->cv.notify_all(); return was;
}
bool thread_call_enter_delayed(thread_call_t c, uint64_t) { return thread_call_enter(c); }
bool thread_call_cancel(thread_call_t c) {
    std::lock_guard<std::mutex> lk(c->mu);
    if (!c->pending) return false;
    c->pending = false; return true;
}
bool thread_call_free(thread_call_t c) {
    {
        std::lock_guard<std::mutex> lk(c->mu);
        if (c->pending || c->running) return false;
        c->ending = true; c->cv.notify_all();
    }
    c->worker.join(); delete c; return true;
}
static void increment(work_struct *w) {
    auto *count = reinterpret_cast<int *>(w + 1);
    __atomic_add_fetch(count, 1, __ATOMIC_SEQ_CST);
}
struct Fixture { work_struct work; int count = 0; };
int main() {
    // A pending item can be cancelled and the same work item reused.
    Fixture a{}; rn_work_init(&a.work, increment);
    assert(schedule_work(&a.work));
    auto *ac = static_cast<MockThreadCall *>(a.work.impl);
    {
        std::unique_lock<std::mutex> lk(ac->mu);
        ac->cv.wait(lk, [ac] { return ac->dispatched; });
    }
    (void)flush_work(&a.work);
    while (__atomic_load_n(&a.work.active, __ATOMIC_SEQ_CST) != 0) IOSleep(1);
    assert(a.count == 1);
    rn_work_destroy(&a.work);

    // A dispatched callback may not yet have entered runWork. Cancellation
    // must wait through that gap, even though running is still zero.
    Fixture b{}; rn_work_init(&b.work, increment);
    pauseOnAllocate = true;
    assert(schedule_work(&b.work));
    pauseOnAllocate = false;
    auto *bc = static_cast<MockThreadCall *>(b.work.impl);
    {
        std::unique_lock<std::mutex> lk(bc->mu);
        bc->cv.wait(lk, [bc] { return bc->dispatched; });
    }
    std::thread stopper([&] { cancel_work_sync(&b.work); });
    for (unsigned i = 0; i < 1000 && !__atomic_load_n(&b.work.closing, __ATOMIC_SEQ_CST); ++i) IOSleep(1);
    assert(__atomic_load_n(&b.work.closing, __ATOMIC_SEQ_CST) == 1);
    assert(!schedule_work(&b.work));
    assert(__atomic_load_n(&b.work.active, __ATOMIC_SEQ_CST) > 0);
    IOSleep(10);
    assert(stopper.joinable());
    {
        std::lock_guard<std::mutex> lk(bc->mu);
        bc->pauseBeforeCallback = false; bc->cv.notify_all();
    }
    stopper.join();
    assert(b.work.active == 0);
    rn_work_destroy(&b.work);
}
