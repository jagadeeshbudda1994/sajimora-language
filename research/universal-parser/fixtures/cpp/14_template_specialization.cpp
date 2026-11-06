#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

template <typename T> struct Holder { T value; };
template <> struct Holder<bool> { bool value; };
Holder<Holder<int>> nestedHolder;

int after() { return 2; }
