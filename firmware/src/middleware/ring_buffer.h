/**
 * @file ring_buffer.h
 * @brief Deterministic Static Lock-Free SPSC (ISR-to-Task) Ring Buffer.
 * @note Zero heap allocation (no malloc/new), power-of-two capacity mask.
 */
#pragma once

#include <stddef.h>
#include <stdint.h>

template <typename T, size_t Capacity>
class StaticRingBuffer {
    static_assert((Capacity & (Capacity - 1)) == 0, "Capacity must be a power of 2");

public:
    constexpr StaticRingBuffer() : head_(0), tail_(0) {}

    bool push_from_isr(const T& item) volatile {
        const size_t next = (head_ + 1U) & kMask;
        if (next == tail_) {
            return false; // Buffer full
        }
        buffer_[head_] = item;
        head_ = next;
        return true;
    }

    bool pop(T& out_item) volatile {
        if (tail_ == head_) {
            return false; // Buffer empty
        }
        out_item = buffer_[tail_];
        tail_ = (tail_ + 1U) & kMask;
        return true;
    }

    size_t available() const volatile {
        return (head_ - tail_) & kMask;
    }

    void clear() volatile {
        tail_ = head_;
    }

private:
    static constexpr size_t kMask = Capacity - 1U;
    T buffer_[Capacity];
    volatile size_t head_;
    volatile size_t tail_;
};
