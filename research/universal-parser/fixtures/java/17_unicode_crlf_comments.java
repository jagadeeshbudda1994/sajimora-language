// Unicode offset probe: café, λ, 東京.
import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    /** Return a length: café, λ, 東京. */
    static int documented(String value) {
        // Unicode stays in comments: naïve résumé.
        return value.length();
    }

    static int after() { return 2; }
}
