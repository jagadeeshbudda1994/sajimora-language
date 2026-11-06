import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static int code(int value) {
        switch (value) {
            case 0: return 1;
            case 1: break;
            default: return 2;
        }
        return 0;
    }

    static int after() { return 2; }
}
