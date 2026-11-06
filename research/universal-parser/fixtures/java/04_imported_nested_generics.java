import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    List<String> names;
    java.util.Map<String, List<Integer>> grouped;

    static int after() { return 2; }
}
