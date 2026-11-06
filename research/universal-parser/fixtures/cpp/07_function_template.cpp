#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

template <typename T>
T maximum(T left, T right) {
    return left > right ? left : right;
}

int after() { return 2; }
