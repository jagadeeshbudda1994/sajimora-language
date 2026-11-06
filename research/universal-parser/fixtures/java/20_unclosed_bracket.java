import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static int brokenBracket() {
        int[] values = {1, 2};
        return values[0;
    }

    static int after() { return 2; }
}
