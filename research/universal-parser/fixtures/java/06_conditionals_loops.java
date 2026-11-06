import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static int countUp() {
        int total = 0;
        for (int i = 0; i < 4; i++) {
            if (i == 2) { continue; }
            total += i;
        }
        while (total < 8) { total++; }
        do { total--; } while (total > 8);
        return total;
    }

    static int after() { return 2; }
}
