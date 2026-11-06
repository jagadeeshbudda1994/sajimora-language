import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

function guarded(): number {
    try { throw new Error("failure"); }
    catch (error) { return 0; }
    finally { void 0; }
}

function after(): number { return 2; }
