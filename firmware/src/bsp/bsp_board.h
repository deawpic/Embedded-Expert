/**
 * @file bsp_board.h
 * @brief Board Support Package (BSP) wrapping auto-generated `board_config.h` and Watchdog Timer.
 */
#pragma once

#include "board_config.h"
#include <stdint.h>

namespace bsp {

void init_gpio_safe_defaults();
void init_watchdog(uint32_t timeout_seconds);
void feed_watchdog();
void set_relay_k1(bool enabled);
bool read_prox_sensor_1();
void toggle_heartbeat_led();

} // namespace bsp
