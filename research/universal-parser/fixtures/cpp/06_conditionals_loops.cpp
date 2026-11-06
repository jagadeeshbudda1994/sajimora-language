#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

int countUp() {
    int total = 0;
    for (int value = 0; value < 4; ++value) {
        if (value == 2) { continue; }
        total += value;
    }
    while (total < 8) { ++total; }
    do { --total; } while (total > 8);
    return total;
}

int after() { return 2; }
