#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

using Operation = int (*)(int, int);
int apply(Operation operation, int value) {
    return operation(value, 2);
}

int after() { return 2; }
