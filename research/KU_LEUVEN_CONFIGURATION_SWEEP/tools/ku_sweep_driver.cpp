#include "VBench.h"
#include "bench_io.hpp"
#include "verilated.h"
#include <algorithm>
#include <iostream>

int main(int argc, char **argv) {
    try {
        if (argc != 12) throw std::runtime_error("Usage: KU R K N tileN tables keys mu activationBytes X keys out");
        const unsigned r = std::stoul(argv[1]), k = std::stoul(argv[2]), n = std::stoul(argv[3]);
        const unsigned tile_n = std::stoul(argv[4]), l = std::stoul(argv[5]), j = std::stoul(argv[6]);
        const unsigned mu = std::stoul(argv[7]), a_bytes = std::stoul(argv[8]), groups = (k + mu - 1) / mu;
        const unsigned border = (mu == 2 ? 4 : 40), key_bits = (mu == 2 ? 4 : 7);
        const auto x = read_bytes(argv[9]);
        const auto keys = read_bytes(argv[10]);
        if (x.size() != r * k * a_bytes || keys.size() != groups * n || l > 4 || j > 4 || (mu != 2 && mu != 4) || a_bytes != 1)
            throw std::runtime_error("Invalid canonical shape or fixture length");

        std::vector<uint8_t> output(r * n * 4);
        VerilatedContext context;
        context.randReset(0);
        VBench dut(&context);
        uint32_t* key_ports[] = {&dut.io_keys_0, &dut.io_keys_1, &dut.io_keys_2, &dut.io_keys_3};
        auto clear_keys = [&]() { uint32_t v=0; for(unsigned lane=0; lane<j; ++lane) v |= uint32_t(border) << (key_bits*lane); for(unsigned tbl=0; tbl<4; ++tbl) *key_ports[tbl]=v; };

        uint64_t ticks = 0, reset_cycles = 0, core_cycles = 0, retire_cycles = 0;
        uint64_t readout_cycles = 0, act_words = 0, key_words = 0, invocations = 0;
        uint64_t distinct_act_loads = 0, scheduled_terms = 0;
        auto tick = [&]() {
            dut.clock = 0;
            dut.eval();
            dut.clock = 1;
            context.timeInc(1);
            dut.eval();
            dut.clock = 0;
            context.timeInc(1);
            dut.eval();
            ++ticks;
            if (context.gotFinish()) throw std::runtime_error("Unexpected HDL finish");
        };
        auto activation = [&](unsigned row, unsigned index) -> uint64_t {
            return index < k ? load_le(&x[(row * k + index) * a_bytes], a_bytes) : 0;
        };
        for (unsigned row = 0; row < r; ++row) {
            for (unsigned col = 0; col < n; col += tile_n) {
                ++invocations;
                dut.io_start = 0;
                clear_keys();
                dut.reset = 1;
                tick();
                dut.reset = 0;
                tick();
                reset_cycles += 2;
                const auto begin = ticks;
                dut.io_start = 1;
                tick();
                dut.io_start = 0;
                unsigned phase = 0;
                unsigned prev_act = k + 1;
                while (!dut.io_done) {
                    if (ticks - begin > uint64_t(groups + 8) * (tile_n + 4))
                        throw std::runtime_error("KU done timeout");
                    const unsigned act = dut.io_actIndex;
                    if (act != prev_act && act < k) ++distinct_act_loads;
                    prev_act = act;
                    for (unsigned tbl = 0; tbl < l; ++tbl) {
                        unsigned idx = act + mu * tbl;
                        uint32_t word = 0; for(unsigned a=0; a<mu; ++a) word |= uint32_t(activation(row,idx+a)) << (8*a);
                        switch (tbl) {
                            case 0: dut.io_activations_0 = word; break;
                            case 1: dut.io_activations_1 = word; break;
                            case 2: dut.io_activations_2 = word; break;
                            case 3: dut.io_activations_3 = word; break;
                        }
                    }
                    act_words += mu * l;

                    for (unsigned tbl = 0; tbl < l; ++tbl) {
                        uint32_t packed = 0;
                        for (unsigned lane = 0; lane < j; ++lane) {
                            const unsigned kg = dut.io_keyGroup + tbl;
                            const unsigned kc = dut.io_keyColumn + lane;
                            const bool live = (phase > 0) && kg < groups && kc < tile_n && col + kc < n;
                            const uint8_t key = live ? keys[kg * n + col + kc] : border;
                            packed |= uint32_t(key) << (key_bits * lane);
                        }
                    *key_ports[tbl] = packed;
                    }
                    key_words += l * j;

                    if (dut.io_enable) {
                        const unsigned mask = dut.io_enable;
                        if (mask & (mask - 1)) throw std::runtime_error("KU multiple enabled output groups");
                        ++retire_cycles;
                        scheduled_terms += mu * l * j;
                    }
                    tick();
                    ++phase;
                }
                core_cycles += ticks - begin;
                // The adapter exposes one result word per explicit collection cycle.
                // The integer controller can carry its last registered enable into idle.
                // Supply the zero key outside the active schedule before clocking readout.
                clear_keys();
                for (unsigned lane = 0; lane < std::min(tile_n, n - col); ++lane) {
                    dut.io_readColumn = lane;
                    tick();
                    store_le(&output[(row * n + col + lane) * 4], dut.io_result, 4);
                    ++readout_cycles;
                }
            }
        }
        dut.final();
        write_bytes(argv[11], output.data(), output.size());
        std::cout << "{\"cycles\":" << ticks << ",\"core_cycles\":" << core_cycles
                  << ",\"reset_cycles\":" << reset_cycles << ",\"retire_cycles\":" << retire_cycles
                  << ",\"readout_cycles\":" << readout_cycles << ",\"activation_port_bytes\":" << a_bytes * act_words
                  << ",\"key_port_bits\":" << key_bits * key_words << ",\"distinct_activation_groups\":" << distinct_act_loads
                  << ",\"scheduled_terms\":" << scheduled_terms << ",\"invocations\":" << invocations << "}\n";
    } catch (const std::exception &error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
