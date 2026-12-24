#pragma once
#include <cstdint>
struct MockThreadCall;
using thread_call_t = MockThreadCall *;
using thread_call_param_t = void *;
using thread_call_func_t = void (*)(thread_call_param_t, thread_call_param_t);
thread_call_t thread_call_allocate(thread_call_func_t, thread_call_param_t);
bool thread_call_enter(thread_call_t);
bool thread_call_enter_delayed(thread_call_t, uint64_t);
bool thread_call_cancel(thread_call_t);
bool thread_call_free(thread_call_t);
