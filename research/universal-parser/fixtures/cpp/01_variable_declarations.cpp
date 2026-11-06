#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

const int limit = 3;
int counter = 0;
int* pointer = nullptr;

int after() { return 2; }
