#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

int combine(int left, int right = 2) {
    return left + right;
}

int after() { return 2; }
