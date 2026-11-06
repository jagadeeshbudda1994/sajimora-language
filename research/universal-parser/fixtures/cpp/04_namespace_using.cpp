#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

namespace detail {
    using Index = unsigned long;
    const Index limit = 4;
}
using detail::Index;
Index itemCount = detail::limit;

int after() { return 2; }
