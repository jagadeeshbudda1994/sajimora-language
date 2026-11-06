import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static int nested(boolean flag) {
        int[] values = {1, 2, 3};
        return (flag ? values[1] : 4) + (int) ((2 + 3) * 4);
    }

    static int after() { return 2; }
}
