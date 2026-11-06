import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    static int read(java.io.InputStream input) throws java.io.IOException {
        try (java.io.InputStream stream = input) { return stream.read(); }
        catch (java.io.IOException error) { throw error; }
        finally { int done = 1; }
    }

    static int after() { return 2; }
}
