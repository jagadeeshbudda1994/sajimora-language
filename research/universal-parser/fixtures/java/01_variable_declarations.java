import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static final int LIMIT = 3;
    int count = 0;
    String label;

    static int after() { return 2; }
}
