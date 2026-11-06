import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static <T extends Comparable<T>> T greater(T left, T right) {
        return left.compareTo(right) >= 0 ? left : right;
    }

    static int after() { return 2; }
}
