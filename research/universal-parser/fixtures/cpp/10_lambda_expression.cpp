#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

int runLambda() {
    int offset = 2;
    auto add = [offset](int value) -> int { return value + offset; };
    return add(3);
}

int after() { return 2; }
