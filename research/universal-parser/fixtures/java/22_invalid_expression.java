import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    int brokenExpression = 1 + ;

    static int after() { return 2; }
}
