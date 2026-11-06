import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    Runnable task = new Runnable() {
        @Override public void run() { int value = 1; }
    };

    static int after() { return 2; }
}
