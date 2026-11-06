#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

struct Base { int value; };
class Child : public Base {
public:
    explicit Child(int input) { value = input; }
    int get() const { return value; }
};

int after() { return 2; }
