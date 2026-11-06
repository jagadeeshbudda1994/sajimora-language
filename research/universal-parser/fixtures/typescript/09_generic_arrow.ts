import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

const identity = <T>(value: T): T => value;
const comparison = 1 < 2 && 3 > 2;

function after(): number { return 2; }
