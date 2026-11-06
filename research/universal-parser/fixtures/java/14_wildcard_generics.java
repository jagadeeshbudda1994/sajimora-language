import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static void copy(List<? extends Number> source, List<? super Integer> sink) {
        sink.add(source.size());
    }

    static int after() { return 2; }
}
