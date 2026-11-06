import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    enum State {
        READY(1), DONE(2);
        final int code;
        State(int code) { this.code = code; }
    }

    static int after() { return 2; }
}
