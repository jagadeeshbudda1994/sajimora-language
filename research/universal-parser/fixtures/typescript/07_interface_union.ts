import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

interface Named { name: string; readonly id?: number; }
type Outcome = Named | null;

function after(): number { return 2; }
