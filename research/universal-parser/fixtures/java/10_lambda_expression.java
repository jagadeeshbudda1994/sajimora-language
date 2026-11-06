import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    java.util.function.IntUnaryOperator twice = (int value) -> value * 2;

    static int after() { return 2; }
}
