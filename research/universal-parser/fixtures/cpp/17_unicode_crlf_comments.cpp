// Unicode offset probe: café, λ, 東京.
#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

/** Return a value: café, λ, 東京. */
int documented(int value) {
    // Unicode stays in comments: naïve résumé.
    return value;
}

int after() { return 2; }
