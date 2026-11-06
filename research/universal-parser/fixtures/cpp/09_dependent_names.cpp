#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

template <typename T>
typename T::value_type first(T& values) {
    return values.template get<0>();
}

int after() { return 2; }
