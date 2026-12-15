/**
 * @file main.cpp
 * @brief Layered Production Reference Firmware (BSP -> Drivers -> Middleware -> App).
 *        Complies strictly with Zero-Blocking-Delay, Static Memory, I2C Bus Recovery,
 *        and Hardware Watchdog Guardrails.
 */
#include <Arduino.h>
#include "bsp/bsp_board.h"
#include "drivers/i2c_bus_recovery.h"
#include "drivers/rs485_driver.h"
#include "middleware/ring_buffer.h"

static StaticRingBuffer<uint8_t, 256> g_rs485_rx_queue;

#if defined(ESP32)
static drivers::NonBlockingRs485 g_rs485(Serial1, PIN_RS485_DE_RE, PIN_RS485_DE_RE_ACTIVE_LEVEL);
#else
static drivers::NonBlockingRs485 g_rs485(Serial, PIN_RS485_DE_RE, PIN_RS485_DE_RE_ACTIVE_LEVEL);
#endif

static uint32_t g_last_heartbeat_ms = 0;
static uint32_t g_last_io_scan_ms = 0;

void setup() {
    Serial.begin(115200);
    bsp::init_gpio_safe_defaults();
    (void)drivers::recover_i2c_bus(PIN_I2C_SDA, PIN_I2C_SCL);
    g_rs485.begin(115200, PIN_RS485_RX, PIN_RS485_TX);
    bsp::init_watchdog(3U);
}

void loop() {
    const uint32_t now_ms = millis();

    // 1. Poll Non-Blocking RS485 Transceiver State Machine
    g_rs485.poll();
    int rx_byte = g_rs485.read_byte();
    while (rx_byte >= 0) {
        (void)g_rs485_rx_queue.push_from_isr(static_cast<uint8_t>(rx_byte));
        rx_byte = g_rs485.read_byte();
    }

    // 2. Deterministic 10ms Industrial Digital Input Scan (No delay()!)
    if ((now_ms - g_last_io_scan_ms) >= 10U) {
        g_last_io_scan_ms = now_ms;
        const bool prox_active = bsp::read_prox_sensor_1();
        bsp::set_relay_k1(prox_active);
    }

    // 3. 500ms Heartbeat LED & Watchdog Feed
    if ((now_ms - g_last_heartbeat_ms) >= 500U) {
        g_last_heartbeat_ms = now_ms;
        bsp::toggle_heartbeat_led();
        bsp::feed_watchdog();
    }
}
