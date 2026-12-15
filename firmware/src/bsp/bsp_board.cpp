/**
 * @file bsp_board.cpp
 * @brief Safe Hardware Initialization & Hardware Watchdog Implementation.
 */
#include "bsp_board.h"
#include <Arduino.h>

#if defined(ESP32)
#include <esp_task_wdt.h>
#elif defined(__AVR__)
#include <avr/wdt.h>
#endif

namespace bsp {

static bool s_led_state = false;

void init_gpio_safe_defaults() {
    // Set safe output levels BEFORE enabling output drivers to prevent relay glitching at boot
    digitalWrite(PIN_RS485_DE_RE, PIN_RS485_DE_RE_INIT_LEVEL);
    pinMode(PIN_RS485_DE_RE, OUTPUT);

    digitalWrite(PIN_RELAY_K1_DRV, PIN_RELAY_K1_DRV_INIT_LEVEL);
    pinMode(PIN_RELAY_K1_DRV, OUTPUT);

    digitalWrite(PIN_STATUS_LED, PIN_STATUS_LED_INIT_LEVEL);
    pinMode(PIN_STATUS_LED, OUTPUT);

    pinMode(PIN_DI_24V_PROX_1, INPUT_PULLUP);
}

void init_watchdog(uint32_t timeout_seconds) {
#if defined(ESP32)
    esp_task_wdt_init(timeout_seconds, true);
    esp_task_wdt_add(NULL);
#elif defined(__AVR__)
    (void)timeout_seconds;
    wdt_enable(WDTO_2S);
#else
    (void)timeout_seconds;
#endif
}

void feed_watchdog() {
#if defined(ESP32)
    esp_task_wdt_reset();
#elif defined(__AVR__)
    wdt_reset();
#endif
}

void set_relay_k1(bool enabled) {
    digitalWrite(
        PIN_RELAY_K1_DRV,
        enabled ? PIN_RELAY_K1_DRV_ACTIVE_LEVEL : PIN_RELAY_K1_DRV_INACTIVE_LEVEL
    );
}

bool read_prox_sensor_1() {
    return digitalRead(PIN_DI_24V_PROX_1) == PIN_DI_24V_PROX_1_ACTIVE_LEVEL;
}

void toggle_heartbeat_led() {
    s_led_state = !s_led_state;
    digitalWrite(
        PIN_STATUS_LED,
        s_led_state ? PIN_STATUS_LED_ACTIVE_LEVEL : PIN_STATUS_LED_INACTIVE_LEVEL
    );
}

} // namespace bsp
