#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

int brokenExpression = 1 + ;

int after() { return 2; }
