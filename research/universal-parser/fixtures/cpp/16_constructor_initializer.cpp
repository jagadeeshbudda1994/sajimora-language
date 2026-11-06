#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

class Pair {
    int left;
    int right;
public:
    Pair(int a, int b) : left(a), right(b) {}
    ~Pair() = default;
    int sum() const { return left + right; }
};

int after() { return 2; }
