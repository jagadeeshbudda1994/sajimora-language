import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    interface Named {
        String name();
        default boolean ready() { return true; }
    }

    static int after() { return 2; }
}
