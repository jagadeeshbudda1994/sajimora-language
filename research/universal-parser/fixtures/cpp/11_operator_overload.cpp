#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

struct Number {
    int value;
    Number operator+(const Number& other) const {
        return Number{value + other.value};
    }
};

int after() { return 2; }
