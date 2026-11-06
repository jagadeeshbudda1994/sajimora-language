import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

const withoutSemicolon = 3
function noTerminator() {
    return withoutSemicolon
}

function after(): number { return 2; }
