import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static void locked(Object lock) {
        synchronized (lock) {
            outer: for (int i = 0; i < 2; i++) {
                for (int j = 0; j < 2; j++) {
                    if (i == j) { break outer; }
                }
            }
        }
    }

    static int after() { return 2; }
}
