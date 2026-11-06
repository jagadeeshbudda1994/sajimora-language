#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

int guarded() {
    try { throw 3; }
    catch (int value) { return value; }
    catch (...) { return 0; }
}

int after() { return 2; }
