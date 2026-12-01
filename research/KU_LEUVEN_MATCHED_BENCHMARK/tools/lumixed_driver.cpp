#include "VBench.h"
#include "bench_io.hpp"
#include "verilated.h"
#include <algorithm>
#include <deque>
#include <iostream>

namespace {
constexpr uint32_t X = 0x00100000, W = 0x01000000, O = 0x03000008;
struct Response { uint64_t due, data; unsigned source; };
}

int main(int argc, char **argv) {
    try {
        if (argc != 12) throw std::runtime_error("Usage: LUMIXED R K N B RF YS activationBits latency X W out");
        const unsigned r = std::stoul(argv[1]), k = std::stoul(argv[2]), n = std::stoul(argv[3]);
        const unsigned b = std::stoul(argv[4]), rf = std::stoul(argv[5]), ys = std::stoul(argv[6]);
        const unsigned bits = std::stoul(argv[7]), latency = std::stoul(argv[8]);
        auto x = read_bytes(argv[9]), weights = read_bytes(argv[10]);
        if (x.size() != r * k * (bits / 8) || weights.size() != (k * n + 3) / 4 || !latency)
            throw std::runtime_error("Invalid fixture size or service latency");
        x.resize((x.size() + 7) & ~size_t(7), 0);
        weights.resize((weights.size() + 7) & ~size_t(7), 0);
        std::vector<uint8_t> guarded((r * n * 4 + 23) & ~size_t(7), 0xa5);
        std::vector<unsigned> writes(r * n * 4);
        VerilatedContext context;
        context.randReset(0);
        VBench dut(&context);
        std::deque<Response> pending;
        uint64_t cycle = 0, x_reads = 0, w_reads = 0, stores = 0, high_water = 0;
        dut.io_resp_ready = 1;
        dut.auto_tl_out_a_ready = 1;
        auto tick = [&]() {
            if (cycle > 20000000) throw std::runtime_error("LUMIXED timeout");
            dut.clock = 0;
            const bool response = !pending.empty() && pending.front().due <= cycle;
            dut.auto_tl_out_d_valid = response;
            if (response) {
                dut.auto_tl_out_d_bits_data = pending.front().data;
                dut.auto_tl_out_d_bits_source = pending.front().source;
            }
            dut.eval();
            const bool request = dut.auto_tl_out_a_valid;
            const bool ready = dut.io_cmd_ready;
            const uint32_t address = dut.auto_tl_out_a_bits_address;
            const unsigned id = dut.auto_tl_out_a_bits_source, opcode = dut.auto_tl_out_a_bits_opcode;
            const unsigned mask = dut.auto_tl_out_a_bits_mask;
            const uint64_t data = dut.auto_tl_out_a_bits_data;
            dut.clock = 1;
            context.timeInc(1);
            dut.eval();
            if (response) pending.pop_front();
            if (request) {
                uint64_t returned = 0;
                if (opcode == 4 && address >= X && uint64_t(address - X) + 8 <= x.size()) {
                    returned = load_le(&x[address - X], 8);
                    ++x_reads;
                } else if (opcode == 4 && address >= W && uint64_t(address - W) + 8 <= weights.size()) {
                    returned = load_le(&weights[address - W], 8);
                    ++w_reads;
                } else if ((opcode == 0 || opcode == 1) && address >= O - 8 &&
                           uint64_t(address - (O - 8)) + 8 <= guarded.size()) {
                    for (unsigned byte = 0; byte < 8; ++byte) {
                        if (!(mask & (1u << byte))) continue;
                        const auto offset = uint64_t(address) + byte - O;
                        if (offset >= writes.size()) throw std::runtime_error("Output guard write");
                        guarded[offset + 8] = data >> (8 * byte);
                        ++writes[offset];
                    }
                    ++stores;
                } else {
                    throw std::runtime_error("Unexpected TileLink transaction: " + std::to_string(address));
                }
                if (std::any_of(pending.begin(), pending.end(), [id](auto p) { return p.source == id; }))
                    throw std::runtime_error("TileLink source ID reused before response");
                pending.push_back({cycle + latency, returned, id});
                high_water = std::max(high_water, uint64_t(pending.size()));
            }
            dut.clock = 0;
            context.timeInc(1);
            dut.eval();
            ++cycle;
            if (context.gotFinish()) throw std::runtime_error("Unexpected LUMIXED finish");
            return ready;
        };
        dut.reset = 1;
        tick();
        dut.reset = 0;
        tick();
        auto command = [&](unsigned funct, uint64_t rs1, uint64_t rs2, bool read = false) {
            dut.io_cmd_valid = 1;
            dut.io_cmd_bits_inst_funct = funct;
            dut.io_cmd_bits_inst_opcode = 0x0b;
            dut.io_cmd_bits_inst_rs1 = 1;
            dut.io_cmd_bits_inst_rs2 = 2;
            dut.io_cmd_bits_inst_xs1 = 1;
            dut.io_cmd_bits_inst_xs2 = 1;
            dut.io_cmd_bits_inst_xd = read;
            dut.io_cmd_bits_inst_rd = read ? 1 : 0;
            dut.io_cmd_bits_rs1 = rs1;
            dut.io_cmd_bits_rs2 = rs2;
            while (!tick()) {}
            dut.io_cmd_valid = 0;
        };
        const unsigned slice = b * rf * 64;
        command(0, X, W);
        command(1, O, n);
        command(2, uint64_t(k) | (uint64_t(r) << 32), ys | (uint64_t((r + ys - 1) / ys) << 32));
        const uint64_t execution = slice | (uint64_t(slice / 4) << 16) |
            (uint64_t((k + slice - 1) / slice) << 32) | (uint64_t(bits) << 48) | (2ULL << 54);
        command(3, execution, 0);
        const uint64_t setup = cycle;
        command(4, 0, 0);
        while (!dut.io_busy) tick();
        const uint64_t active_start = cycle;
        command(5, 0, 0);
        while (dut.io_busy || !pending.empty()) tick();
        const uint64_t done = cycle;
        const auto invalid = std::count_if(writes.begin(), writes.end(), [](unsigned count) { return count != 1; });
        if (invalid) throw std::runtime_error("Missing or repeated output bytes: " + std::to_string(invalid));
        uint64_t counters[6];
        for (unsigned i = 0; i < 6; ++i) {
            command(5, 1, i, true);
            while (!dut.io_resp_valid) tick();
            if (dut.io_resp_bits_rd != 1) throw std::runtime_error("Invalid counter response");
            counters[i] = dut.io_resp_bits_data;
            tick();
        }
        const uint64_t measured = counters[0] + counters[1] + counters[4] + counters[5];
        if (done - active_start < measured || counters[3] > counters[5])
            throw std::runtime_error("Invalid phase accounting");
        dut.final();
        write_bytes(argv[11], guarded.data() + 8, writes.size());
        std::cout << "{\"cycles\":" << done << ",\"setup_cycles\":" << setup
                  << ",\"active_cycles\":" << done - active_start << ",\"load_x\":" << counters[0]
                  << ",\"generate\":" << counters[1] << ",\"load_w\":" << counters[2]
                  << ",\"select_with_pipe\":" << counters[3] << ",\"store_output\":" << counters[4]
                  << ",\"weight_select_overlap\":" << counters[5] << ",\"window_without_selection\":" << counters[5] - counters[3]
                  << ",\"unclassified_active\":" << done - active_start - measured
                  << ",\"dma_x_beats\":" << x_reads << ",\"dma_w_beats\":" << w_reads
                  << ",\"dma_o_beats\":" << stores << ",\"dma_pending_peak\":" << high_water
                  << ",\"service_latency\":" << latency << "}\n";
    } catch (const std::exception &error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
