import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function brokenParameter(first: number, , second: number) {}

function after(): number { return 2; }
