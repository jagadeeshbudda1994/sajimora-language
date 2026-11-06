import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static class Base { int value; }
    static class Child extends Base implements Runnable {
        @Override public void run() { value++; }
    }

    static int after() { return 2; }
}
