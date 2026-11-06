import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    java.util.function.Function<String, Integer> measure = String::length;

    static int after() { return 2; }
}
