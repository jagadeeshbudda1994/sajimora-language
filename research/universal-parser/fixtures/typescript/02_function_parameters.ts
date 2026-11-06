import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function combine(left: number, right = 2, ...rest: number[]): number {
    return left + right + rest.length;
}

function after(): number { return 2; }
