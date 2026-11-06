#include <cstddef>

int target() {
    int marker = 17 + 23;
    return 17;
}

int before() { return 1; }

struct Widget {};
Widget makeWidget();
void declaration() {
    Widget local(Widget());
}

int after() { return 2; }
