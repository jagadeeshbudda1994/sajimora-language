import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

const limit: number = 3;
let total = 0;
let label: string;

function after(): number { return 2; }
