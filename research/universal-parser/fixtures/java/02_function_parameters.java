import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static int sum(int first, int... rest) {
        int total = first;
        for (int item : rest) { total += item; }
        return total;
    }

    static int after() { return 2; }
}
