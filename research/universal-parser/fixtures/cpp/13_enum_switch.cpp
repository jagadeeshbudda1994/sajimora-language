#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

enum class State { Ready, Done };
int code(State state) {
    switch (state) {
        case State::Ready: return 1;
        case State::Done: return 2;
    }
    return 0;
}

int after() { return 2; }
