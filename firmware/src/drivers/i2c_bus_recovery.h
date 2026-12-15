/**
 * @file i2c_bus_recovery.h
 * @brief Deterministic 9-Clock I2C Bus Hang Recovery Utility (Zero Blocking delay()).
 *        Recovers stuck I2C slave holding SDA LOW across unexpected MCU resets.
 */
#pragma once

#include <Arduino.h>
#include <stdint.h>

namespace drivers {

inline void spin_wait_us(uint32_t delay_us) {
    const uint32_t start = micros();
    while ((micros() - start) < delay_us) {
        // Bounded microsecond bus timing pulse (typically 5us for 100kHz recovery)
    }
}

inline bool recover_i2c_bus(uint8_t sda_pin, uint8_t scl_pin) {
    pinMode(sda_pin, INPUT_PULLUP);
    pinMode(scl_pin, INPUT_PULLUP);
    spin_wait_us(10U);

    if (digitalRead(sda_pin) == HIGH) {
        return true; // Bus already idle
    }

    // Pulse SCL up to 9 clock cycles until slave releases SDA
    pinMode(scl_pin, OUTPUT);
    for (uint8_t i = 0; i < 9U; ++i) {
        digitalWrite(scl_pin, LOW);
        spin_wait_us(5U);
        digitalWrite(scl_pin, HIGH);
        spin_wait_us(5U);
        if (digitalRead(sda_pin) == HIGH) {
            break;
        }
    }

    // Generate I2C STOP condition (SDA LOW -> HIGH while SCL HIGH)
    pinMode(sda_pin, OUTPUT);
    digitalWrite(sda_pin, LOW);
    spin_wait_us(5U);
    digitalWrite(scl_pin, HIGH);
    spin_wait_us(5U);
    digitalWrite(sda_pin, HIGH);
    spin_wait_us(5U);

    pinMode(sda_pin, INPUT_PULLUP);
    pinMode(scl_pin, INPUT_PULLUP);
    return digitalRead(sda_pin) == HIGH;
}

} // namespace drivers
