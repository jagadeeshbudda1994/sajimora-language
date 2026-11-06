#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

void brokenParameter(int first, , int second) {}

int after() { return 2; }
