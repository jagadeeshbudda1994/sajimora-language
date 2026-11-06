#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

int nested(bool flag) {
    int values[] = {1, 2, 3};
    return (flag ? values[1] : 4) + static_cast<int>((2 + 3) * 4);
}

int after() { return 2; }
