#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

template <typename T, int N>
struct Buffer {
    T values[N];
    T& at(int index) { return values[index]; }
};

int after() { return 2; }
