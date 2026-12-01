#pragma once
#include <cstdint>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <string>
#include <vector>

inline std::vector<uint8_t> read_bytes(const char *path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) throw std::runtime_error(std::string("Cannot open ") + path);
    return {std::istreambuf_iterator<char>(input), {}};
}

inline void write_bytes(const char *path, const uint8_t *data, size_t count) {
    std::ofstream output(path, std::ios::binary);
    output.write(reinterpret_cast<const char *>(data), count);
    if (!output) throw std::runtime_error(std::string("Cannot write ") + path);
}

inline uint64_t load_le(const uint8_t *bytes, unsigned count) {
    uint64_t word = 0;
    for (unsigned index = 0; index < count; ++index)
        word |= uint64_t(bytes[index]) << (8 * index);
    return word;
}

inline void store_le(uint8_t *bytes, uint64_t word, unsigned count) {
    for (unsigned index = 0; index < count; ++index)
        bytes[index] = word >> (8 * index);
}
