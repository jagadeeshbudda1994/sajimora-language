import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

async function fetchValue(load: () => Promise<number>): Promise<number> {
    const result = await load();
    return result;
}

function after(): number { return 2; }
