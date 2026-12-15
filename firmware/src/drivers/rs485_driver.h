/**
 * @file rs485_driver.h
 * @brief Non-Blocking Half-Duplex RS485 Driver with Automatic DE/RE Turnaround State Machine.
 */
#pragma once

#include <Arduino.h>
#include <stdint.h>

namespace drivers {

enum class Rs485State : uint8_t {
    RX_IDLE = 0,
    TX_ACTIVE = 1,
    TX_FLUSH_WAIT = 2
};

class NonBlockingRs485 {
public:
    NonBlockingRs485(HardwareSerial& serial, uint8_t de_re_pin, uint8_t tx_active_level = HIGH)
        : serial_(serial),
          de_re_pin_(de_re_pin),
          tx_level_(tx_active_level),
          rx_level_(tx_active_level == HIGH ? LOW : HIGH),
          state_(Rs485State::RX_IDLE),
          turnaround_start_us_(0) {}

    void begin(uint32_t baud, int8_t rx_pin, int8_t tx_pin) {
        pinMode(de_re_pin_, OUTPUT);
        digitalWrite(de_re_pin_, rx_level_);
#if defined(ESP32)
        serial_.begin(baud, SERIAL_8N1, rx_pin, tx_pin);
#else
        (void)rx_pin;
        (void)tx_pin;
        serial_.begin(baud);
#endif
        state_ = Rs485State::RX_IDLE;
    }

    bool send_frame(const uint8_t* data, size_t len) {
        if (state_ != Rs485State::RX_IDLE || data == nullptr || len == 0U) {
            return false;
        }
        digitalWrite(de_re_pin_, tx_level_);
        serial_.write(data, len);
        state_ = Rs485State::TX_ACTIVE;
        return true;
    }

    void poll() {
        if (state_ == Rs485State::TX_ACTIVE) {
            if (serial_.availableForWrite() >= 63) {
                turnaround_start_us_ = micros();
                state_ = Rs485State::TX_FLUSH_WAIT;
            }
        } else if (state_ == Rs485State::TX_FLUSH_WAIT) {
            // Wait ~2 character times at 115200 baud (~180us) for shift register completion
            if ((micros() - turnaround_start_us_) >= 200U) {
                digitalWrite(de_re_pin_, rx_level_);
                state_ = Rs485State::RX_IDLE;
            }
        }
    }

    int read_byte() {
        return serial_.available() > 0 ? serial_.read() : -1;
    }

private:
    HardwareSerial& serial_;
    uint8_t de_re_pin_;
    uint8_t tx_level_;
    uint8_t rx_level_;
    Rs485State state_;
    uint32_t turnaround_start_us_;
};

} // namespace drivers
