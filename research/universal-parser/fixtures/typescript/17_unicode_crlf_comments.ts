// Unicode offset probe: café, λ, 東京.
import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

/** Return a length: café, λ, 東京. */
function documented(value: string): number {
    // Unicode stays in comments: naïve résumé.
    return value.length;
}

function after(): number { return 2; }
