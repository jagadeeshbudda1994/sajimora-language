import java.util.List;

class Fixture {
    static int target() {
        int marker = 17 + 23;
        return 17;
    }

    static int before() { return 1; }

    int[] values = {1, 2, 3};
    int[][] matrix = new int[][] {{1, 2}, {3, 4}};
    { values[0] = matrix[0][1]; }

    static int after() { return 2; }
}
