#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

template <typename T
struct Broken {};

int after() { return 2; }
